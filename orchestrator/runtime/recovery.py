"""Read-only runtime session recovery inspection cross-checked against K1."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from orchestrator.integrations.t3.store import scan_executions
from orchestrator.kernel.authority import Action, decide
from orchestrator.runtime.state import TERMINAL_STATES, is_stale


def _check_plan_authority(repo_root: Path, plan_id: str) -> dict[str, Any]:
    plan_path = repo_root / "IMPLEMENTATION_PLAN.md"
    if plan_path.is_symlink():
        return {
            "eligible": False,
            "reason": "unsafe_plan_path",
            "state": "",
            "revision": "",
        }
    if not plan_path.is_file():
        return {
            "eligible": False,
            "reason": "missing_plan",
            "state": "",
            "revision": "",
        }
    try:
        text = plan_path.read_text(encoding="utf-8")
    except OSError:
        return {
            "eligible": False,
            "reason": "unreadable_plan",
            "state": "",
            "revision": "",
        }
    decision = decide(Action.T3_START, plan_id, text)
    return {
        "eligible": decision.eligible,
        "reason": decision.reason,
        "state": decision.state,
        "revision": decision.revision,
    }


def _scan_wave_ledgers(repo_root: Path) -> list[dict[str, str]]:
    plans_dir = repo_root / ".agent" / "plans"
    if plans_dir.is_symlink() or not plans_dir.is_dir():
        return []
    errors: list[dict[str, str]] = []
    for child in sorted(plans_dir.iterdir()):
        ledger = child / "wave-ledger.json"
        if child.is_symlink() or ledger.is_symlink():
            if ledger.exists() or ledger.is_symlink():
                errors.append({"plan_id": child.name, "reason": "symlink_refused"})
            continue
        if not ledger.is_file():
            continue
        try:
            data = json.loads(ledger.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            errors.append({"plan_id": child.name, "reason": "invalid_json"})
            continue
        if not isinstance(data, dict) or data.get("plan_id") != child.name:
            errors.append({"plan_id": child.name, "reason": "plan_id_mismatch"})
    return errors


def inspect_runtime(
    repo_root: Path,
    *,
    stale_minutes: int = 30,
    now: datetime | None = None,
) -> dict[str, Any]:
    if stale_minutes <= 0:
        raise ValueError("stale_minutes must be > 0")
    repo_root = Path(repo_root)
    clock = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)

    runs, corrupt_runs = scan_executions(repo_root)
    wave_errors = _scan_wave_ledgers(repo_root)

    entries: list[dict[str, Any]] = []
    counts = {"active": 0, "stale": 0, "terminal": 0, "corrupt": 0}

    for run in runs:
        status = str(run.get("status") or "")
        plan_id = str(run.get("plan_id") or "")
        exec_id = str(run.get("execution_id") or "")
        updated_at = str(run.get("updated_at") or "")
        if status in TERMINAL_STATES:
            classification = "terminal"
            counts["terminal"] += 1
            entries.append(
                {
                    "execution_id": exec_id,
                    "plan_id": plan_id,
                    "mode": str(run.get("mode") or ""),
                    "status": status,
                    "updated_at": updated_at,
                    "classification": classification,
                    "stale_reason": "terminal",
                    "plan_authority": None,
                    "recommended_action": "none",
                }
            )
            continue

        stale, stale_reason = is_stale(
            updated_at, now=clock, stale_minutes=stale_minutes
        )
        authority = _check_plan_authority(repo_root, plan_id)
        if stale:
            classification = "stale"
            counts["stale"] += 1
        else:
            classification = "active"
            counts["active"] += 1

        if not authority["eligible"]:
            action = "reconcile_plan"
        elif stale:
            action = "collect_or_cancel"
        else:
            action = "inspect"

        entries.append(
            {
                "execution_id": exec_id,
                "plan_id": plan_id,
                "mode": str(run.get("mode") or ""),
                "status": status,
                "updated_at": updated_at,
                "classification": classification,
                "stale_reason": stale_reason,
                "plan_authority": authority,
                "recommended_action": action,
            }
        )

    for err in corrupt_runs:
        counts["corrupt"] += 1
        entries.append(
            {
                "execution_id": err.get("file", ""),
                "plan_id": "",
                "mode": "",
                "status": "corrupt",
                "updated_at": "",
                "classification": "corrupt",
                "stale_reason": err.get("reason", "corrupt"),
                "plan_authority": None,
                "recommended_action": "quarantine_corrupt",
            }
        )

    return {
        "schema_version": "northstar.runtime_recovery.v1",
        "checked_at": clock.replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "stale_minutes": stale_minutes,
        "summary": counts,
        "executions": entries,
        "wave_ledger_errors": wave_errors,
        "authority_mutation": False,
        "auto_resumed": False,
        "auto_cancelled": False,
    }
