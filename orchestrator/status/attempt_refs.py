"""Bounded read-only SIM attempt refs for Project Overseer snapshots."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from orchestrator.attempts.store import attempts_dir, list_attempts

MAX_ATTEMPT_REFS = 10


def collect_attempt_refs(
    repo_root: Path, *, limit: int = MAX_ATTEMPT_REFS
) -> list[dict[str, Any]]:
    """Return newest-first attempt refs (empty if store missing)."""
    items = list_attempts(Path(repo_root))
    if not items:
        return []
    items = sorted(
        items,
        key=lambda d: (
            str(d.get("created_at") or ""),
            str(d.get("attempt_id") or ""),
        ),
        reverse=True,
    )
    root = attempts_dir(Path(repo_root))
    out: list[dict[str, Any]] = []
    for item in items[: max(0, limit)]:
        aid = str(item.get("attempt_id") or "")
        if not aid:
            continue
        out.append(
            {
                "attempt_id": aid,
                "problem_id": str(item.get("problem_id") or ""),
                "disposition": str(item.get("disposition") or ""),
                "path": str(root / f"{aid}.json"),
                "auto_apply": False,
            }
        )
    return out


def attach_attempt_refs(snapshot: dict[str, Any], repo_root: Path) -> dict[str, Any]:
    """Mutate snapshot in place with attempt_refs; return snapshot."""
    snapshot["attempt_refs"] = collect_attempt_refs(repo_root)
    return snapshot
