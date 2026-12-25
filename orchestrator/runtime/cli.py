"""CLI for `northstar runtime status|mark-failed|quarantine|log`."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from orchestrator.runtime.reconcile import (
    ReconcileError,
    mark_execution_failed,
    quarantine_corrupt_record,
    read_recovery_log,
)
from orchestrator.runtime.recovery import inspect_runtime


def _render_status(report: dict) -> str:
    s = report["summary"]
    lines = [
        f"Runtime status ({report['checked_at']}, stale>{report['stale_minutes']}m)",
        f"  active={s['active']} stale={s['stale']} terminal={s['terminal']} corrupt={s['corrupt']}",
    ]
    for item in report["executions"]:
        auth = item.get("plan_authority")
        auth_txt = f" plan={auth['reason']}" if isinstance(auth, dict) else ""
        lines.append(
            f"  - {item['execution_id']} [{item['classification']}] "
            f"status={item['status']}{auth_txt} action={item['recommended_action']}"
        )
    for err in report.get("wave_ledger_errors") or []:
        lines.append(f"  - wave-ledger {err['plan_id']}: {err['reason']}")
    lines.append("Read-only report (auto_resumed=false, auto_cancelled=false, authority_mutation=false).")
    return "\n".join(lines)


def _emit(payload: dict, as_json: bool, text: str) -> None:
    if as_json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(text)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="northstar runtime")
    sub = parser.add_subparsers(dest="command", required=True)

    status_p = sub.add_parser("status", help="Read-only execution and ledger recovery check")
    status_p.add_argument("--repo", default=".", help="Repository path to inspect")
    status_p.add_argument("--stale-minutes", type=int, default=30, help="Staleness threshold in minutes")
    status_p.add_argument("--json", action="store_true", help="Emit JSON output")

    fail_p = sub.add_parser("mark-failed", help="Mark a non-terminal execution failed (dry-run default)")
    fail_p.add_argument("--repo", default=".", help="Repository path")
    fail_p.add_argument("--execution-id", required=True, help="Execution ID")
    fail_p.add_argument("--reason", required=True, help="Operator reason")
    fail_p.add_argument("--apply", action="store_true", help="Write changes (default: dry-run)")
    fail_p.add_argument("--json", action="store_true", help="Emit JSON output")

    quar_p = sub.add_parser("quarantine", help="Quarantine a corrupt/symlinked record (dry-run default)")
    quar_p.add_argument("--repo", default=".", help="Repository path")
    quar_p.add_argument("--file", required=True, help="Plain .json basename in .agent/executions/t3/")
    quar_p.add_argument("--reason", required=True, help="Operator reason")
    quar_p.add_argument("--apply", action="store_true", help="Write changes (default: dry-run)")
    quar_p.add_argument("--json", action="store_true", help="Emit JSON output")

    log_p = sub.add_parser("log", help="Read-only recovery audit log")
    log_p.add_argument("--repo", default=".", help="Repository path")
    log_p.add_argument("--json", action="store_true", help="Emit JSON output")

    args = parser.parse_args(argv)
    try:
        if args.command == "status":
            if args.stale_minutes <= 0:
                print("error: --stale-minutes must be > 0", file=sys.stderr)
                sys.exit(2)
            report = inspect_runtime(Path(args.repo), stale_minutes=args.stale_minutes)
            _emit(report, args.json, _render_status(report))
        elif args.command == "mark-failed":
            out = mark_execution_failed(
                Path(args.repo),
                args.execution_id,
                args.reason,
                apply=args.apply,
            )
            mode = "applied" if out["applied"] else "dry-run"
            _emit(
                out,
                args.json,
                f"[{mode}] mark-failed {out['execution_id']}: {out['previous_status']} -> {out['new_status']}",
            )
        elif args.command == "quarantine":
            out = quarantine_corrupt_record(
                Path(args.repo),
                args.file,
                args.reason,
                apply=args.apply,
            )
            mode = "applied" if out["applied"] else "dry-run"
            _emit(
                out,
                args.json,
                f"[{mode}] {out['action']} {out['file']} -> {out['quarantined_path']}",
            )
        elif args.command == "log":
            entries = read_recovery_log(Path(args.repo))
            payload = {"count": len(entries), "entries": entries, "authority_mutation": False}
            text = "\n".join(
                f"{e.get('at')} {e.get('action')} {e.get('target')} "
                f"{e.get('previous_status')}->{e.get('new_status')} ({e.get('reason')})"
                for e in entries
            ) or "No recovery log entries."
            _emit(payload, args.json, text)
    except ReconcileError as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
