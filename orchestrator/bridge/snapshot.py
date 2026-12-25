"""Pure read-only mission-control snapshot composing K1, Runtime, and inventory."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from orchestrator.kernel.authority import Action, decide, parse_plan_document, revision_hash
from orchestrator.runtime.reconcile import ReconcileError, read_recovery_log
from orchestrator.runtime.recovery import inspect_runtime


def _plan_title(text: str) -> str:
    for line in (text or "").splitlines():
        if line.startswith("# "):
            title = line[2:].strip()
            if title:
                return title
    return "Implementation Plan"


def _inspect_plan(repo_root: Path) -> dict[str, Any]:
    plan_path = repo_root / "IMPLEMENTATION_PLAN.md"
    if plan_path.is_symlink():
        return {
            "plan_id": "",
            "title": "Implementation Plan",
            "state": "",
            "revision": "",
            "t3_start": {"eligible": False, "reason": "unsafe_plan_path"},
            "wave_init": {"eligible": False, "reason": "unsafe_plan_path"},
        }
    if not plan_path.is_file():
        return {
            "plan_id": "",
            "title": "Implementation Plan",
            "state": "",
            "revision": "",
            "t3_start": {"eligible": False, "reason": "missing_plan"},
            "wave_init": {"eligible": False, "reason": "missing_plan"},
        }
    try:
        text = plan_path.read_text(encoding="utf-8")
    except OSError:
        return {
            "plan_id": "",
            "title": "Implementation Plan",
            "state": "",
            "revision": "",
            "t3_start": {"eligible": False, "reason": "unreadable_plan"},
            "wave_init": {"eligible": False, "reason": "unreadable_plan"},
        }

    plan_id, state = parse_plan_document(text)
    t3_dec = decide(Action.T3_START, plan_id, text)
    wave_dec = decide(Action.WAVE_INIT, plan_id, text)
    return {
        "plan_id": plan_id,
        "title": _plan_title(text),
        "state": state,
        "revision": revision_hash(text),
        "t3_start": {"eligible": t3_dec.eligible, "reason": t3_dec.reason},
        "wave_init": {"eligible": wave_dec.eligible, "reason": wave_dec.reason},
    }


def _inventory(repo_root: Path) -> dict[str, Any]:
    version = "unknown"
    v_path = repo_root / "VERSION"
    if not v_path.is_symlink() and v_path.is_file():
        try:
            version = v_path.read_text(encoding="utf-8").strip() or "unknown"
        except OSError:
            version = "unknown"

    agents_dir = repo_root / ".cursor" / "agents"
    agents = 0
    if not agents_dir.is_symlink() and agents_dir.is_dir():
        agents = sum(1 for p in agents_dir.glob("*.md") if not p.is_symlink() and p.is_file())

    skills_dir = repo_root / ".cursor" / "skills"
    skills = 0
    if not skills_dir.is_symlink() and skills_dir.is_dir():
        skills = sum(
            1
            for p in skills_dir.iterdir()
            if not p.is_symlink() and p.is_dir() and p.name != "inodes" and (p / "SKILL.md").is_file()
        )

    hooks_dir = repo_root / ".cursor" / "hooks"
    hooks = 0
    if not hooks_dir.is_symlink() and hooks_dir.is_dir():
        hooks = sum(
            1
            for p in hooks_dir.glob("*.sh")
            if not p.is_symlink() and p.is_file() and not p.name.startswith("_")
        )

    return {
        "version": version,
        "agents": agents,
        "skills": skills,
        "hooks": hooks,
    }


def build_bridge_snapshot(
    repo_root: Path,
    *,
    stale_minutes: int = 30,
    log_limit: int = 10,
    now: datetime | None = None,
) -> dict[str, Any]:
    if stale_minutes <= 0:
        raise ValueError("stale_minutes must be > 0")
    if log_limit < 0:
        raise ValueError("log_limit must be >= 0")

    root = Path(repo_root)
    clock = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    checked_at = clock.replace(microsecond=0).isoformat().replace("+00:00", "Z")

    plan = _inspect_plan(root)
    runtime = inspect_runtime(root, stale_minutes=stale_minutes, now=clock)

    audit_error: str | None = None
    audit_entries: list[dict[str, Any]] = []
    audit_count = 0
    try:
        all_entries = read_recovery_log(root)
        audit_count = len(all_entries)
        audit_entries = all_entries[-log_limit:] if log_limit else []
    except ReconcileError:
        audit_error = "audit_log_unavailable_or_unsafe"

    alerts: list[str] = []
    if plan["t3_start"]["reason"] in {
        "unsafe_plan_path",
        "missing_plan",
        "unreadable_plan",
        "conflicting_metadata",
        "missing_metadata",
    }:
        alerts.append("plan_unsafe_or_conflicting")
    if runtime["summary"]["stale"] > 0:
        alerts.append("stale_executions")
    if runtime["summary"]["corrupt"] > 0:
        alerts.append("corrupt_executions")
    if runtime.get("wave_ledger_errors"):
        alerts.append("wave_ledger_errors")
    if audit_error:
        alerts.append("audit_log_error")

    return {
        "schema_version": "northstar.captains_bridge.v1",
        "checked_at": checked_at,
        "read_only": True,
        "authority_mutation": False,
        "auto_resumed": False,
        "auto_cancelled": False,
        "attention_required": bool(alerts),
        "alerts": alerts,
        "plan": plan,
        "runtime": runtime,
        "audit": {
            "count": audit_count,
            "recent": audit_entries,
            "error": audit_error,
        },
        "inventory": _inventory(root),
    }
