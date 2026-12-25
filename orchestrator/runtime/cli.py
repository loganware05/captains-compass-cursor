"""Read-only CLI for `northstar runtime status`."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from orchestrator.runtime.recovery import inspect_runtime


def _render_text(report: dict) -> str:
    s = report["summary"]
    lines = [
        f"Runtime status ({report['checked_at']}, stale>{report['stale_minutes']}m)",
        f"  active={s['active']} stale={s['stale']} terminal={s['terminal']} corrupt={s['corrupt']}",
    ]
    for item in report["executions"]:
        auth = item.get("plan_authority")
        auth_txt = ""
        if isinstance(auth, dict):
            auth_txt = f" plan={auth['reason']}"
        lines.append(
            f"  - {item['execution_id']} [{item['classification']}] "
            f"status={item['status']}{auth_txt} action={item['recommended_action']}"
        )
    for err in report.get("wave_ledger_errors") or []:
        lines.append(f"  - wave-ledger {err['plan_id']}: {err['reason']}")
    lines.append("Read-only report (auto_resumed=false, auto_cancelled=false, authority_mutation=false).")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="northstar runtime")
    sub = parser.add_subparsers(dest="command", required=True)
    status_p = sub.add_parser("status", help="Read-only execution and ledger recovery check")
    status_p.add_argument("--repo", default=".", help="Repository path to inspect")
    status_p.add_argument("--stale-minutes", type=int, default=30, help="Staleness threshold in minutes")
    status_p.add_argument("--json", action="store_true", help="Emit JSON output")

    args = parser.parse_args(argv)
    if args.stale_minutes <= 0:
        print("error: --stale-minutes must be > 0", file=sys.stderr)
        sys.exit(2)
    report = inspect_runtime(Path(args.repo), stale_minutes=args.stale_minutes)
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print(_render_text(report))


if __name__ == "__main__":
    main()
