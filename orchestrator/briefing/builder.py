"""Pure read-only Captain briefing composer with deterministic Socratic prompts."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from orchestrator.attempts.store import list_attempts
from orchestrator.briefing import (
    BriefingError,
    locked_briefing_fields,
    path_has_symlink,
    redact_text,
    safe_repo_root,
)
from orchestrator.bridge.snapshot import build_bridge_snapshot
from orchestrator.cognitive.context import build_context
from orchestrator.cognitive.decisions import load_decision_entries
from orchestrator.cognitive.enabled import brain_enabled, session_memory_enabled
from orchestrator.cognitive.session_memory import timeline_observations

SCHEMA_VERSION = "northstar.captain_briefing.v1"
_ADR_NUM_RE = re.compile(r"adr-(\d+)$", re.IGNORECASE)
_MAX_SUMMARY_CHARS = 320
_MAX_OBJECTIVE_CHARS = 400


def _validate_limit(value: int, *, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise BriefingError("invalid_arguments", f"{name} must be a non-negative integer")
    return value


def _truncate(value: Any, limit: int = _MAX_SUMMARY_CHARS) -> str:
    text = " ".join(redact_text(str(value if value is not None else "")).split())
    if len(text) <= limit:
        return text
    return text[: limit - 3].rstrip() + "..."


def _adr_sort_key(entry: dict[str, Any]) -> tuple[int, str]:
    adr_id = str(entry.get("adr_id") or "")
    match = _ADR_NUM_RE.match(adr_id)
    number = int(match.group(1)) if match else -1
    return (number, adr_id)


def _load_recent_adrs(repo_root: Path, *, max_adrs: int) -> dict[str, Any]:
    if path_has_symlink(repo_root, "DECISIONS.md"):
        return {
            "status": "error",
            "count": 0,
            "items": [],
            "error": "decisions_path_unsafe",
        }
    decisions_path = repo_root / "DECISIONS.md"
    if not decisions_path.exists():
        return {"status": "missing", "count": 0, "items": [], "error": None}
    try:
        entries = load_decision_entries(repo_root)
    except OSError:
        return {
            "status": "error",
            "count": 0,
            "items": [],
            "error": "decisions_unreadable",
        }
    entries_sorted = sorted(entries, key=_adr_sort_key, reverse=True)
    items = [
        {
            "adr_id": str(entry.get("adr_id") or ""),
            "title": _truncate(entry.get("title"), 240),
            "summary": _truncate(entry.get("summary"), _MAX_SUMMARY_CHARS),
            "source_path": "DECISIONS.md",
        }
        for entry in entries_sorted[:max_adrs]
    ]
    return {
        "status": "ok",
        "count": len(entries_sorted),
        "items": items,
        "error": None,
    }


def _load_recent_attempts(repo_root: Path, *, max_attempts: int) -> dict[str, Any]:
    if path_has_symlink(repo_root, ".agent") or path_has_symlink(
        repo_root, ".agent", "attempts"
    ):
        return {
            "status": "error",
            "count": 0,
            "items": [],
            "error": "attempts_path_unsafe",
        }
    attempts_path = repo_root / ".agent" / "attempts"
    if not attempts_path.exists():
        return {"status": "missing", "count": 0, "items": [], "error": None}
    try:
        docs = list_attempts(repo_root)
    except (OSError, ValueError):
        return {
            "status": "error",
            "count": 0,
            "items": [],
            "error": "attempts_unavailable",
        }
    docs_sorted = sorted(
        docs,
        key=lambda d: (str(d.get("created_at") or ""), str(d.get("attempt_id") or "")),
        reverse=True,
    )
    items = []
    for doc in docs_sorted[:max_attempts]:
        aid = str(doc.get("attempt_id") or "")
        items.append(
            {
                "attempt_id": aid,
                "problem_id": _truncate(doc.get("problem_id"), 120),
                "disposition": _truncate(doc.get("disposition"), 64),
                "prediction": _truncate(doc.get("prediction"), 200),
                "observed_outcome": _truncate(doc.get("observed_outcome"), 200),
                "created_at": str(doc.get("created_at") or ""),
                "plan_id": _truncate(doc.get("plan_id"), 120),
                "source_path": f".agent/attempts/{aid}.json",
            }
        )
    return {
        "status": "ok",
        "count": len(docs_sorted),
        "items": items,
        "error": None,
    }


def _load_brain_context(
    repo_root: Path,
    *,
    query: str,
    max_adrs: int,
    decisions_unsafe: bool,
) -> dict[str, Any]:
    if not brain_enabled():
        return {
            "enabled": False,
            "status": "disabled",
            "mode": "keyword",
            "query": query,
            "freshness": None,
            "snapshot_id": None,
            "evidence_linked": False,
            "hits": [],
            "decision_links": [],
            "citations": [],
            "error": None,
        }
    if decisions_unsafe:
        return {
            "enabled": True,
            "status": "error",
            "mode": "keyword",
            "query": query,
            "freshness": None,
            "snapshot_id": None,
            "evidence_linked": False,
            "hits": [],
            "decision_links": [],
            "citations": [],
            "error": "decisions_path_unsafe",
        }
    if not query:
        return {
            "enabled": True,
            "status": "skipped",
            "mode": "keyword",
            "query": "",
            "freshness": None,
            "snapshot_id": None,
            "evidence_linked": False,
            "hits": [],
            "decision_links": [],
            "citations": [],
            "error": None,
        }
    try:
        # Strictly keyword mode: never calls hosted vector or embedding backends.
        ctx = build_context(
            repo_root,
            query,
            mode="keyword",
            top_n=max(5, max_adrs),
            include_session_memory=False,
            include_attempts=False,
        )
    except (OSError, PermissionError, ValueError):
        return {
            "enabled": True,
            "status": "error",
            "mode": "keyword",
            "query": query,
            "freshness": None,
            "snapshot_id": None,
            "evidence_linked": False,
            "hits": [],
            "decision_links": [],
            "citations": [],
            "error": "brain_context_unavailable",
        }

    hits = [
        {
            "item_id": str(h.get("item_id") or ""),
            "kind": str(h.get("kind") or ""),
            "title": _truncate(h.get("title"), 200),
            "summary": _truncate(h.get("summary"), _MAX_SUMMARY_CHARS),
            "source_path": str(h.get("source_path") or ""),
            "query_score": float(h.get("query_score") or 0.0),
        }
        for h in ctx.get("hits") or []
    ]
    decision_links = [
        {
            "adr_id": str(d.get("adr_id") or ""),
            "title": _truncate(d.get("title"), 240),
            "source_path": str(d.get("source_path") or "DECISIONS.md"),
            "score": float(d.get("score") or 0.0),
        }
        for d in ctx.get("decision_links") or []
    ]
    citations = [
        {
            "kind": str(c.get("kind") or ""),
            "ref": _truncate(c.get("ref"), 180),
            "claim_kind": str(c.get("claim_kind") or ""),
        }
        for c in ctx.get("citations") or []
    ]
    return {
        "enabled": True,
        "status": "ok",
        "mode": "keyword",
        "query": query,
        "freshness": str(ctx.get("freshness") or ""),
        "snapshot_id": ctx.get("snapshot_id"),
        "evidence_linked": bool(ctx.get("evidence_linked")),
        "hits": hits,
        "decision_links": decision_links,
        "citations": citations,
        "error": None,
    }


def _load_session_observations(
    repo_root: Path, *, max_observations: int
) -> dict[str, Any]:
    if not (brain_enabled() and session_memory_enabled()):
        return {
            "enabled": False,
            "status": "disabled",
            "count": 0,
            "items": [],
            "error": None,
        }
    if (
        path_has_symlink(repo_root, ".agent")
        or path_has_symlink(repo_root, ".agent", "session-memory")
        or path_has_symlink(repo_root, ".agent", "session-memory", "observations")
    ):
        return {
            "enabled": True,
            "status": "error",
            "count": 0,
            "items": [],
            "error": "session_memory_path_unsafe",
        }
    obs_dir = repo_root / ".agent" / "session-memory" / "observations"
    if not obs_dir.exists():
        return {
            "enabled": True,
            "status": "missing",
            "count": 0,
            "items": [],
            "error": None,
        }
    try:
        for child in obs_dir.iterdir():
            if child.is_symlink():
                return {
                    "enabled": True,
                    "status": "error",
                    "count": 0,
                    "items": [],
                    "error": "session_memory_path_unsafe",
                }
        if max_observations == 0:
            timeline = timeline_observations(repo_root, limit=1)
            return {
                "enabled": True,
                "status": "ok",
                "count": len(timeline.get("results") or []),
                "items": [],
                "error": None,
            }
        timeline = timeline_observations(repo_root, limit=max_observations)
    except (OSError, PermissionError, ValueError):
        return {
            "enabled": True,
            "status": "error",
            "count": 0,
            "items": [],
            "error": "session_memory_unavailable",
        }
    rows = timeline.get("results") or []
    items = [
        {
            "observation_id": str(row.get("observation_id") or ""),
            "title": _truncate(row.get("title"), 200),
            "summary": _truncate(row.get("summary"), _MAX_SUMMARY_CHARS),
            "created_at": str(row.get("created_at") or ""),
        }
        for row in rows[:max_observations]
    ]
    return {
        "enabled": True,
        "status": "ok",
        "count": len(items),
        "items": items,
        "error": None,
    }


def _build_learning_prompts(
    *,
    bridge: dict[str, Any],
    recent_adrs: dict[str, Any],
    recent_attempts: dict[str, Any],
) -> list[dict[str, str]]:
    """Build deterministic Socratic prompts strictly from cited repo facts."""
    prompts: list[dict[str, str]] = []

    for alert in (bridge.get("alerts") or [])[:3]:
        alert_text = str(alert)
        prompts.append(
            {
                "id": f"prompt-alert-{alert_text}",
                "category": "alert_check",
                "source_ref": f"alert:{alert_text}",
                "question": (
                    f"Bridge raised alert '{alert_text}'. What condition triggered it, "
                    "and which read-only check confirms whether it is cleared before proceeding?"
                ),
                "verification_hint": "Inspect the bridge snapshot runtime, plan, and audit sections.",
            }
        )

    plan = bridge.get("plan") or {}
    plan_id = str(plan.get("plan_id") or "")
    plan_state = str(plan.get("state") or "")
    t3_start = plan.get("t3_start") or {}
    t3_reason = str(t3_start.get("reason") or "")
    if plan_id or plan_state:
        ref = f"plan:{plan_id or 'unnamed'}"
        if t3_start.get("eligible"):
            question = (
                f"Active plan '{plan_id or '(unnamed)'}' is in state '{plan_state}' "
                f"(t3_start reason: '{t3_reason}'). Which rollback checkpoint and validation "
                "layer bound the next change?"
            )
        else:
            question = (
                f"Active plan '{plan_id or '(unnamed)'}' is in state '{plan_state or '(missing)'}' "
                f"and blocked from t3_start by '{t3_reason}'. What authority step must happen "
                "before execution is eligible?"
            )
        prompts.append(
            {
                "id": f"prompt-plan-{plan_id or 'active'}",
                "category": "plan_gate",
                "source_ref": ref,
                "question": question,
                "verification_hint": "Re-read IMPLEMENTATION_PLAN.md header metadata.",
            }
        )

    for adr in (recent_adrs.get("items") or [])[:2]:
        adr_id = str(adr.get("adr_id") or "")
        adr_title = str(adr.get("title") or adr_id)
        if not adr_id:
            continue
        prompts.append(
            {
                "id": f"prompt-{adr_id}",
                "category": "adr_tradeoff",
                "source_ref": adr_id,
                "question": (
                    f"In {adr_id.upper()} ({adr_title}), what key trade-off or boundary "
                    "was accepted, and what evidence would justify reversing it?"
                ),
                "verification_hint": f"Verify against {adr.get('source_path') or 'DECISIONS.md'}.",
            }
        )

    for attempt in (recent_attempts.get("items") or [])[:2]:
        aid = str(attempt.get("attempt_id") or "")
        disposition = str(attempt.get("disposition") or "unknown")
        if not aid:
            continue
        prompts.append(
            {
                "id": f"prompt-{aid}",
                "category": "attempt_prediction",
                "source_ref": aid,
                "question": (
                    f"Attempt '{aid}' ended with disposition '{disposition}'. "
                    "How did the observed outcome compare with the original prediction, "
                    "and what constraint should carry forward?"
                ),
                "verification_hint": f"Inspect {attempt.get('source_path') or '.agent/attempts/'}.",
            }
        )

    return prompts


def build_captain_briefing(
    repo_root: Path | str,
    *,
    objective: str | None = None,
    max_adrs: int = 5,
    max_attempts: int = 5,
    max_observations: int = 5,
) -> dict[str, Any]:
    """Compose a pure read-only Captain briefing for repo_root."""
    root = safe_repo_root(repo_root)
    max_adrs = _validate_limit(max_adrs, name="max_adrs")
    max_attempts = _validate_limit(max_attempts, name="max_attempts")
    max_observations = _validate_limit(max_observations, name="max_observations")
    clean_objective = _truncate(objective, _MAX_OBJECTIVE_CHARS) if objective else None

    bridge = build_bridge_snapshot(root)
    plan = bridge.get("plan") or {}
    context_query = clean_objective or str(plan.get("title") or plan.get("plan_id") or "NorthStar")
    context_query = context_query.strip()

    recent_adrs = _load_recent_adrs(root, max_adrs=max_adrs)
    decisions_unsafe = recent_adrs.get("error") == "decisions_path_unsafe"
    brain_context = _load_brain_context(
        root,
        query=context_query,
        max_adrs=max_adrs,
        decisions_unsafe=decisions_unsafe,
    )
    recent_attempts = _load_recent_attempts(root, max_attempts=max_attempts)
    session_observations = _load_session_observations(
        root, max_observations=max_observations
    )
    learning_prompts = _build_learning_prompts(
        bridge=bridge,
        recent_adrs=recent_adrs,
        recent_attempts=recent_attempts,
    )

    return {
        "schema_version": SCHEMA_VERSION,
        "checked_at": str(bridge.get("checked_at") or ""),
        "read_only": True,
        "objective": clean_objective,
        "bridge": bridge,
        "brain_context": brain_context,
        "recent_adrs": recent_adrs,
        "recent_attempts": recent_attempts,
        "session_observations": session_observations,
        "learning_prompts": learning_prompts,
        **locked_briefing_fields(),
    }
