"""Read-only Captain's Bridge snapshot diff and dry-run action checklist."""

from __future__ import annotations

import argparse
import errno
import html
import json
import os
import re
import shlex
import stat
import sys
import tempfile
from pathlib import Path
from typing import Any

from orchestrator.bridge.snapshot import build_bridge_snapshot

DIFF_SCHEMA_VERSION = "northstar.captains_bridge_diff.v1"
CHECKLIST_SCHEMA_VERSION = "northstar.captains_bridge_checklist.v1"
WATCH_SCHEMA_VERSION = "northstar.captains_bridge_watch.v1"

_SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,160}$")
_SAFE_BASENAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,180}\.json$")
_FORBIDDEN_COMMAND_TOKENS = ("--apply", "--force", "COMPASS_CAPTAIN_APPROVE=1")
_PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}
_MACOS_SYSTEM_SYMLINKS = frozenset({"/var", "/tmp", "/etc"})
_UNSAFE_PLAN_REASONS = frozenset(
    {
        "unsafe_plan_path",
        "missing_plan",
        "unreadable_plan",
        "conflicting_metadata",
        "missing_metadata",
    }
)


class WatchError(ValueError):
    """Raised when watch inputs or output paths fail safety validation."""


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _as_int(value: Any, default: int = 0) -> int:
    if isinstance(value, bool):
        return default
    if isinstance(value, int):
        return value
    return default


def _sanitize_text(value: Any) -> str:
    text = str(value if value is not None else "")
    cleaned = "".join(" " if (ord(ch) < 32 or ord(ch) == 127) else ch for ch in text)
    return cleaned.strip()


def _esc_md(value: Any) -> str:
    """Escape untrusted dynamic text against HTML and Markdown injection."""
    text = str(value if value is not None else "")
    text = "".join(" " if (ord(ch) < 32 or ord(ch) == 127) else ch for ch in text)
    text = html.escape(text, quote=True)
    for ch, rep in (
        ("|", "&#124;"),
        ("[", "&#91;"),
        ("]", "&#93;"),
        ("(", "&#40;"),
        (")", "&#41;"),
        ("*", "&#42;"),
        ("_", "&#95;"),
        ("`", "&#96;"),
        ("\\", "&#92;"),
    ):
        text = text.replace(ch, rep)
    return text


def _safe_id(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    if not value or "/" in value or "\\" in value or ".." in value:
        return None
    if not _SAFE_ID.fullmatch(value):
        return None
    return value


def _safe_corrupt_filename(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    if not value or "/" in value or "\\" in value or ".." in value:
        return None
    if not _SAFE_BASENAME.fullmatch(value):
        return None
    return value


def _assert_read_only_command(command: str) -> str:
    for token in _FORBIDDEN_COMMAND_TOKENS:
        if token in command:
            raise WatchError(f"internal error: forbidden mutating token in command: {token}")
    return command


def _normalize_wave_errors(snapshot: dict[str, Any]) -> dict[tuple[str, str], dict[str, str]]:
    runtime = _as_dict(snapshot.get("runtime"))
    out: dict[tuple[str, str], dict[str, str]] = {}
    for raw in _as_list(runtime.get("wave_ledger_errors")):
        if isinstance(raw, dict):
            plan_id = _sanitize_text(raw.get("plan_id"))
            reason = _sanitize_text(raw.get("reason"))
        else:
            plan_id = ""
            reason = _sanitize_text(raw)
        out[(plan_id, reason)] = {"plan_id": plan_id, "reason": reason}
    return out


def _index_executions(snapshot: dict[str, Any]) -> dict[str, dict[str, str]]:
    runtime = _as_dict(snapshot.get("runtime"))
    out: dict[str, dict[str, str]] = {}
    for raw in _as_list(runtime.get("executions")):
        if not isinstance(raw, dict):
            continue
        exec_id = str(raw.get("execution_id") or "")
        if not exec_id:
            continue
        out[exec_id] = {
            "id": exec_id,
            "status": str(raw.get("status") or ""),
            "classification": str(raw.get("classification") or ""),
            "recommended_action": str(raw.get("recommended_action") or ""),
        }
    return out


def _summary_counts(snapshot: dict[str, Any]) -> dict[str, int]:
    runtime = _as_dict(snapshot.get("runtime"))
    summary = _as_dict(runtime.get("summary"))
    return {
        key: _as_int(summary.get(key), 0)
        for key in ("active", "stale", "corrupt", "terminal")
    }


def _alerts_set(snapshot: dict[str, Any]) -> set[str]:
    return {str(item) for item in _as_list(snapshot.get("alerts")) if str(item)}


def diff_snapshots(previous: dict[str, Any], current: dict[str, Any]) -> dict[str, Any]:
    """Compare two `northstar.captains_bridge.v1` snapshots (read-only)."""
    prev = _as_dict(previous)
    curr = _as_dict(current)

    prev_alerts = _alerts_set(prev)
    curr_alerts = _alerts_set(curr)
    alerts_added = sorted(curr_alerts - prev_alerts)
    alerts_resolved = sorted(prev_alerts - curr_alerts)

    prev_plan = _as_dict(prev.get("plan"))
    curr_plan = _as_dict(curr.get("plan"))
    prev_t3 = _as_dict(prev_plan.get("t3_start"))
    curr_t3 = _as_dict(curr_plan.get("t3_start"))

    prev_state = str(prev_plan.get("state") or "")
    curr_state = str(curr_plan.get("state") or "")
    prev_rev = str(prev_plan.get("revision") or "")
    curr_rev = str(curr_plan.get("revision") or "")
    prev_plan_id = str(prev_plan.get("plan_id") or "")
    curr_plan_id = str(curr_plan.get("plan_id") or "")
    prev_eligible = bool(prev_t3.get("eligible", False))
    curr_eligible = bool(curr_t3.get("eligible", False))
    t3_eligible_changed = prev_eligible != curr_eligible

    plan_changed = {
        "changed": (
            prev_state != curr_state
            or prev_rev != curr_rev
            or prev_plan_id != curr_plan_id
            or t3_eligible_changed
        ),
        "previous_state": prev_state,
        "current_state": curr_state,
        "previous_revision": prev_rev,
        "current_revision": curr_rev,
        "t3_start_eligible_changed": t3_eligible_changed,
    }

    prev_summary = _summary_counts(prev)
    curr_summary = _summary_counts(curr)
    summary_deltas = {
        key: curr_summary[key] - prev_summary[key]
        for key in ("active", "stale", "corrupt", "terminal")
    }

    prev_execs = _index_executions(prev)
    curr_execs = _index_executions(curr)
    added_ids = sorted(set(curr_execs) - set(prev_execs))
    removed_ids = sorted(set(prev_execs) - set(curr_execs))
    shared_ids = sorted(set(prev_execs) & set(curr_execs))

    added = [
        {
            "id": eid,
            "status": curr_execs[eid]["status"],
            "classification": curr_execs[eid]["classification"],
            "recommended_action": curr_execs[eid]["recommended_action"],
        }
        for eid in added_ids
    ]
    removed = [
        {
            "id": eid,
            "previous_status": prev_execs[eid]["status"],
            "previous_classification": prev_execs[eid]["classification"],
        }
        for eid in removed_ids
    ]
    transitions = []
    for eid in shared_ids:
        before = prev_execs[eid]
        after = curr_execs[eid]
        if (
            before["status"] != after["status"]
            or before["classification"] != after["classification"]
        ):
            transitions.append(
                {
                    "id": eid,
                    "previous_status": before["status"],
                    "current_status": after["status"],
                    "previous_classification": before["classification"],
                    "current_classification": after["classification"],
                    "recommended_action": after["recommended_action"],
                }
            )

    prev_wave = _normalize_wave_errors(prev)
    curr_wave = _normalize_wave_errors(curr)
    wave_added = [curr_wave[k] for k in sorted(set(curr_wave) - set(prev_wave))]
    wave_resolved = [prev_wave[k] for k in sorted(set(prev_wave) - set(curr_wave))]

    prev_audit = _as_dict(prev.get("audit"))
    curr_audit = _as_dict(curr.get("audit"))
    audit_count_delta = _as_int(curr_audit.get("count"), 0) - _as_int(prev_audit.get("count"), 0)

    changed = bool(
        alerts_added
        or alerts_resolved
        or plan_changed["changed"]
        or any(delta != 0 for delta in summary_deltas.values())
        or added
        or removed
        or transitions
        or wave_added
        or wave_resolved
        or audit_count_delta != 0
    )

    return {
        "schema_version": DIFF_SCHEMA_VERSION,
        "previous_checked_at": str(prev.get("checked_at") or ""),
        "current_checked_at": str(curr.get("checked_at") or ""),
        "changed": changed,
        "alerts_added": alerts_added,
        "alerts_resolved": alerts_resolved,
        "plan_changed": plan_changed,
        "execution_changes": {
            "summary_deltas": summary_deltas,
            "added": added,
            "removed": removed,
            "transitions": transitions,
        },
        "wave_ledger_errors_added": wave_added,
        "wave_ledger_errors_resolved": wave_resolved,
        "audit_count_delta": audit_count_delta,
        "read_only": True,
        "authority_mutation": False,
        "auto_resumed": False,
        "auto_cancelled": False,
    }


def _add_item(
    items: list[dict[str, Any]],
    *,
    priority: str,
    code: str,
    summary: str,
    command: str,
) -> None:
    if priority not in _PRIORITY_ORDER:
        raise WatchError(f"invalid priority: {priority}")
    safe_cmd = _assert_read_only_command(command)
    items.append(
        {
            "priority": priority,
            "code": code,
            "summary": _sanitize_text(summary),
            "command": safe_cmd,
            "mutating": False,
        }
    )


def build_action_checklist(snapshot: dict[str, Any]) -> dict[str, Any]:
    """Build deterministic, strictly read-only/dry-run remediation checklist items."""
    snap = _as_dict(snapshot)
    alerts = _alerts_set(snap)
    plan = _as_dict(snap.get("plan"))
    t3_start = _as_dict(plan.get("t3_start"))
    runtime = _as_dict(snap.get("runtime"))
    summary = _summary_counts(snap)
    audit = _as_dict(snap.get("audit"))

    items: list[dict[str, Any]] = []

    plan_reason = _sanitize_text(t3_start.get("reason") or "")
    if "plan_unsafe_or_conflicting" in alerts or plan_reason in _UNSAFE_PLAN_REASONS:
        detail = plan_reason or "plan_unsafe_or_conflicting"
        _add_item(
            items,
            priority="high",
            code="plan_reconcile_required",
            summary=f"Resolve plan authority issue ({detail}) before starting execution.",
            command="./scripts/northstar bridge snapshot --repo . --format markdown",
        )

    audit_error = _sanitize_text(audit.get("error") or "")
    if "audit_log_error" in alerts or audit_error:
        detail = audit_error or "audit_log_error"
        _add_item(
            items,
            priority="high",
            code="inspect_audit_log",
            summary=f"Inspect recovery audit log failure ({detail}).",
            command="./scripts/northstar runtime log --repo .",
        )

    seen_corrupt = False
    seen_stale = False
    for raw in _as_list(runtime.get("executions")):
        if not isinstance(raw, dict):
            continue
        exec_id = str(raw.get("execution_id") or "")
        classification = str(raw.get("classification") or "")
        recommended = str(raw.get("recommended_action") or "")

        if classification == "corrupt" or recommended == "quarantine_corrupt":
            seen_corrupt = True
            safe_file = _safe_corrupt_filename(exec_id)
            if safe_file:
                _add_item(
                    items,
                    priority="high",
                    code="quarantine_corrupt_execution",
                    summary=f"Preview dry-run quarantine for corrupt record {safe_file}.",
                    command=(
                        "./scripts/northstar runtime quarantine --repo . "
                        f"--file {shlex.quote(safe_file)} "
                        f"--reason {shlex.quote('corrupt execution record')}"
                    ),
                )
            else:
                _add_item(
                    items,
                    priority="high",
                    code="quarantine_corrupt_execution",
                    summary="Corrupt execution record detected (unsafe filename omitted from command).",
                    command="./scripts/northstar runtime status --repo .",
                )
        elif classification == "stale" or recommended == "collect_or_cancel":
            seen_stale = True
            safe_exec = _safe_id(exec_id)
            if safe_exec:
                _add_item(
                    items,
                    priority="medium",
                    code="review_stale_execution",
                    summary=f"Preview dry-run mark-failed for stale execution {safe_exec}.",
                    command=(
                        "./scripts/northstar runtime mark-failed --repo . "
                        f"--execution-id {shlex.quote(safe_exec)} "
                        f"--reason {shlex.quote('stale execution dry-run review')}"
                    ),
                )
            else:
                _add_item(
                    items,
                    priority="medium",
                    code="review_stale_execution",
                    summary="Stale execution detected (unsafe execution id omitted from command).",
                    command="./scripts/northstar runtime status --repo .",
                )
        elif classification == "active" and recommended == "reconcile_plan":
            safe_exec = _safe_id(exec_id)
            label = safe_exec if safe_exec else "(unsafe execution id omitted)"
            _add_item(
                items,
                priority="high",
                code="reconcile_active_execution_plan",
                summary=f"Active execution {label} requires plan authority reconciliation.",
                command="./scripts/northstar runtime status --repo .",
            )

    if ("corrupt_executions" in alerts or summary["corrupt"] > 0) and not seen_corrupt:
        _add_item(
            items,
            priority="high",
            code="corrupt_executions_detected",
            summary="Inspect corrupt execution records reported by runtime summary.",
            command="./scripts/northstar runtime status --repo .",
        )

    if ("stale_executions" in alerts or summary["stale"] > 0) and not seen_stale:
        _add_item(
            items,
            priority="medium",
            code="stale_executions_detected",
            summary="Inspect stale executions reported by runtime summary.",
            command="./scripts/northstar runtime status --repo .",
        )

    wave_errors = _as_list(runtime.get("wave_ledger_errors"))
    if wave_errors:
        for raw_err in wave_errors:
            if isinstance(raw_err, dict):
                plan_id = str(raw_err.get("plan_id") or "")
                reason = _sanitize_text(raw_err.get("reason") or "invalid_ledger")
            else:
                plan_id = ""
                reason = _sanitize_text(raw_err)
            safe_plan = _safe_id(plan_id)
            if safe_plan:
                _add_item(
                    items,
                    priority="medium",
                    code="inspect_wave_ledger",
                    summary=f"Inspect wave ledger error for plan {safe_plan} ({reason}).",
                    command=(
                        "./scripts/northstar plan waves status "
                        f"--plan-id {shlex.quote(safe_plan)} --repo ."
                    ),
                )
            else:
                _add_item(
                    items,
                    priority="medium",
                    code="inspect_wave_ledger",
                    summary=f"Wave ledger error detected ({reason}; unsafe plan id omitted).",
                    command="./scripts/northstar runtime status --repo .",
                )
    elif "wave_ledger_errors" in alerts:
        _add_item(
            items,
            priority="medium",
            code="inspect_wave_ledger",
            summary="Inspect wave ledger errors reported by bridge alerts.",
            command="./scripts/northstar runtime status --repo .",
        )

    if bool(t3_start.get("eligible", False)):
        raw_plan_id = str(plan.get("plan_id") or "")
        safe_plan = _safe_id(raw_plan_id)
        if safe_plan:
            _add_item(
                items,
                priority="low",
                code="plan_eligible",
                summary=f"Plan {safe_plan} is eligible for wave inspection.",
                command=(
                    "./scripts/northstar plan waves status "
                    f"--plan-id {shlex.quote(safe_plan)} --repo ."
                ),
            )
        else:
            _add_item(
                items,
                priority="low",
                code="plan_eligible",
                summary="Plan is eligible (unsafe or empty plan id omitted from command).",
                command="./scripts/northstar bridge snapshot --repo . --format markdown",
            )

    items.sort(key=lambda item: (_PRIORITY_ORDER[item["priority"]], item["code"], item["summary"], item["command"]))

    return {
        "schema_version": CHECKLIST_SCHEMA_VERSION,
        "read_only": True,
        "authority_mutation": False,
        "emits_mutating_flags": False,
        "item_count": len(items),
        "items": items,
    }


def render_diff_markdown(diff: dict[str, Any], checklist: dict[str, Any]) -> str:
    """Render diff and dry-run action checklist as injection-safe Markdown."""
    d = _as_dict(diff)
    c = _as_dict(checklist)
    plan_ch = _as_dict(d.get("plan_changed"))
    exec_ch = _as_dict(d.get("execution_changes"))
    deltas = _as_dict(exec_ch.get("summary_deltas"))

    alerts_added = _as_list(d.get("alerts_added"))
    alerts_resolved = _as_list(d.get("alerts_resolved"))
    wave_added = _as_list(d.get("wave_ledger_errors_added"))
    wave_resolved = _as_list(d.get("wave_ledger_errors_resolved"))

    added_txt = ", ".join(_esc_md(a) for a in alerts_added) or "none"
    resolved_txt = ", ".join(_esc_md(a) for a in alerts_resolved) or "none"

    lines = [
        "# Captain's Bridge Diff & Action Checklist",
        "",
        f"- Previous checked at: {_esc_md(d.get('previous_checked_at') or '(none)')}",
        f"- Current checked at: {_esc_md(d.get('current_checked_at') or '(none)')}",
        f"- Changed: {str(bool(d.get('changed', False))).lower()}",
        "- Mode: read-only (authority_mutation=false, auto_resumed=false, auto_cancelled=false, emits_mutating_flags=false)",
        "",
        "## Alerts Delta",
        "",
        f"- Added: {added_txt}",
        f"- Resolved: {resolved_txt}",
        "",
        "## Plan Authority Delta",
        "",
        "| Field | Value |",
        "| --- | --- |",
        f"| Changed | {str(bool(plan_ch.get('changed', False))).lower()} |",
        f"| Previous State | {_esc_md(plan_ch.get('previous_state') or '(none)')} |",
        f"| Current State | {_esc_md(plan_ch.get('current_state') or '(none)')} |",
        f"| Previous Revision | {_esc_md(plan_ch.get('previous_revision') or '(none)')} |",
        f"| Current Revision | {_esc_md(plan_ch.get('current_revision') or '(none)')} |",
        f"| T3 Start Eligible Changed | {str(bool(plan_ch.get('t3_start_eligible_changed', False))).lower()} |",
        "",
        "## Runtime Execution Delta",
        "",
        (
            f"Summary deltas: active={_as_int(deltas.get('active')):+} · "
            f"stale={_as_int(deltas.get('stale')):+} · "
            f"corrupt={_as_int(deltas.get('corrupt')):+} · "
            f"terminal={_as_int(deltas.get('terminal')):+} · "
            f"audit={_as_int(d.get('audit_count_delta')):+} "
        ).rstrip(),
        "",
    ]

    transitions = _as_list(exec_ch.get("transitions"))
    added_execs = _as_list(exec_ch.get("added"))
    removed_execs = _as_list(exec_ch.get("removed"))

    if transitions:
        lines.extend(
            [
                "### Transitions",
                "",
                "| Execution | Previous Status | Current Status | Previous Class | Current Class | Recommended |",
                "| --- | --- | --- | --- | --- | --- |",
            ]
        )
        for item in transitions:
            row = _as_dict(item)
            lines.append(
                f"| {_esc_md(row.get('id'))} | {_esc_md(row.get('previous_status'))} | "
                f"{_esc_md(row.get('current_status'))} | {_esc_md(row.get('previous_classification'))} | "
                f"{_esc_md(row.get('current_classification'))} | {_esc_md(row.get('recommended_action'))} |"
            )
        lines.append("")

    if added_execs:
        lines.extend(
            [
                "### Added Executions",
                "",
                "| Execution | Status | Class | Recommended |",
                "| --- | --- | --- | --- |",
            ]
        )
        for item in added_execs:
            row = _as_dict(item)
            lines.append(
                f"| {_esc_md(row.get('id'))} | {_esc_md(row.get('status'))} | "
                f"{_esc_md(row.get('classification'))} | {_esc_md(row.get('recommended_action'))} |"
            )
        lines.append("")

    if removed_execs:
        lines.extend(
            [
                "### Removed Executions",
                "",
                "| Execution | Previous Status | Previous Class |",
                "| --- | --- | --- |",
            ]
        )
        for item in removed_execs:
            row = _as_dict(item)
            lines.append(
                f"| {_esc_md(row.get('id'))} | {_esc_md(row.get('previous_status'))} | "
                f"{_esc_md(row.get('previous_classification'))} |"
            )
        lines.append("")

    if not (transitions or added_execs or removed_execs):
        lines.extend(["No execution transitions, additions, or removals.", ""])

    lines.extend(["## Wave Ledger Error Delta", ""])
    if wave_added or wave_resolved:
        for item in wave_added:
            row = _as_dict(item)
            lines.append(f"- Added: {_esc_md(row.get('plan_id') or '(unknown)')} ({_esc_md(row.get('reason'))})")
        for item in wave_resolved:
            row = _as_dict(item)
            lines.append(f"- Resolved: {_esc_md(row.get('plan_id') or '(unknown)')} ({_esc_md(row.get('reason'))})")
    else:
        lines.append("No wave ledger error changes.")
    lines.append("")

    lines.extend(["## Dry-Run Action Checklist", ""])
    items = _as_list(c.get("items"))
    if items:
        lines.extend(
            [
                "| Priority | Code | Summary | Command | Mutating |",
                "| --- | --- | --- | --- | --- |",
            ]
        )
        for item in items:
            row = _as_dict(item)
            lines.append(
                f"| {_esc_md(row.get('priority'))} | {_esc_md(row.get('code'))} | "
                f"{_esc_md(row.get('summary'))} | {_esc_md(row.get('command'))} | "
                f"{str(bool(row.get('mutating', False))).lower()} |"
            )
    else:
        lines.append("No remediation actions required.")
    lines.append("")
    return "\n".join(lines)


def _reject_symlink_path(path: Path, label: str) -> None:
    if path.is_symlink():
        raise WatchError(f"refusing symlinked {label}")
    abs_path = Path(os.path.abspath(str(path)))
    parts = abs_path.parts
    if not parts:
        return
    acc = Path(parts[0])
    for part in parts[1:-1]:
        acc = acc / part
        if acc.is_symlink():
            if str(acc) in _MACOS_SYSTEM_SYMLINKS:
                continue
            raise WatchError(f"refusing symlinked parent directory for {label}")


def _load_previous_snapshot(path: Path) -> dict[str, Any]:
    _reject_symlink_path(path, "previous snapshot")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(str(path), flags)
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise WatchError("refusing symlinked previous snapshot") from None
        if exc.errno == errno.ENOENT:
            raise WatchError("previous snapshot file not found") from None
        raise WatchError("unable to read previous snapshot") from None

    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise WatchError("previous snapshot must be a regular file")
        with os.fdopen(fd, "r", encoding="utf-8") as handle:
            fd = -1
            raw_text = handle.read()
    except UnicodeDecodeError:
        raise WatchError("previous snapshot is not valid UTF-8") from None
    finally:
        if fd >= 0:
            os.close(fd)

    try:
        data = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise WatchError(f"invalid JSON in previous snapshot: {exc.msg}") from None

    if not isinstance(data, dict):
        raise WatchError("previous snapshot must be a JSON object")

    # Allow feeding a previous watch JSON envelope back into --previous.
    if data.get("schema_version") == WATCH_SCHEMA_VERSION and isinstance(data.get("snapshot"), dict):
        return data["snapshot"]
    return data


def _atomic_write_text(path: Path, content: str, label: str = "output path") -> None:
    _reject_symlink_path(path, label)
    if path.exists() and not path.is_file():
        raise WatchError(f"{label} must be a regular file path")
    path.parent.mkdir(parents=True, exist_ok=True)
    _reject_symlink_path(path, label)

    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=str(path.parent),
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        if path.is_symlink():
            raise WatchError(f"refusing symlinked {label}")
        os.replace(tmp_path, path)
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="python3 -m orchestrator.bridge.watch",
        description="Read-only Captain's Bridge snapshot diff and dry-run action checklist.",
    )
    parser.add_argument("--repo", default=".", help="Repository path to inspect")
    parser.add_argument("--previous", default=None, help="Optional previous JSON snapshot path")
    parser.add_argument("--stale-minutes", type=int, default=30, help="Staleness threshold in minutes")
    parser.add_argument("--log-limit", type=int, default=10, help="Recent audit entries to include")
    parser.add_argument(
        "--format",
        choices=("markdown", "json"),
        default="markdown",
        help="Output format",
    )
    parser.add_argument("--out", default=None, help="Optional output file path (atomic, symlink-safe)")

    args = parser.parse_args(argv)
    if args.stale_minutes <= 0:
        print("error: --stale-minutes must be > 0", file=sys.stderr)
        sys.exit(2)
    if args.log_limit < 0:
        print("error: --log-limit must be >= 0", file=sys.stderr)
        sys.exit(2)

    try:
        has_previous = args.previous is not None
        previous = _load_previous_snapshot(Path(args.previous)) if has_previous else None
        if args.out is not None:
            _reject_symlink_path(Path(args.out), "output path")

        current = build_bridge_snapshot(
            Path(args.repo),
            stale_minutes=args.stale_minutes,
            log_limit=args.log_limit,
        )
        diff = diff_snapshots(previous if previous is not None else current, current)
        checklist = build_action_checklist(current)

        if args.format == "json":
            payload = {
                "schema_version": WATCH_SCHEMA_VERSION,
                "read_only": True,
                "authority_mutation": False,
                "auto_resumed": False,
                "auto_cancelled": False,
                "emits_mutating_flags": False,
                "has_previous": has_previous,
                "diff": diff,
                "checklist": checklist,
                "snapshot": current,
            }
            output = json.dumps(payload, indent=2, sort_keys=True) + "\n"
        else:
            output = render_diff_markdown(diff, checklist)

        if args.out is not None:
            _atomic_write_text(Path(args.out), output, label="output path")
        else:
            print(output, end="")
    except WatchError as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
