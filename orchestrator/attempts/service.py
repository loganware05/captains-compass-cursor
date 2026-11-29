"""Operator service for SIM-style attempt memory."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from orchestrator.attempts.enabled import require_attempts_append_enabled
from orchestrator.attempts.store import (
    AttemptStoreError,
    list_attempts as store_list,
    load_attempt as store_load,
    write_attempt,
)


class AttemptServiceError(ValueError):
    """Operator-facing attempt errors."""


_REQUIRED_APPEND = (
    "problem_id",
    "problem_hypothesis",
    "candidate_change",
    "rationale",
    "prediction",
    "observed_outcome",
    "disposition",
)


def append_attempt(repo_root: Path, fields: dict[str, Any]) -> dict[str, Any]:
    require_attempts_append_enabled()
    payload = dict(fields)
    missing = [k for k in _REQUIRED_APPEND if not str(payload.get(k) or "").strip()]
    if missing:
        raise AttemptServiceError(f"missing required fields: {', '.join(missing)}")
    if "evidence_refs" in payload and isinstance(payload["evidence_refs"], str):
        raw = payload["evidence_refs"].strip()
        if raw.startswith("["):
            payload["evidence_refs"] = json.loads(raw)
        else:
            payload["evidence_refs"] = [x.strip() for x in raw.split(",") if x.strip()]
    payload.setdefault("evidence_refs", [])
    # Never invent metrics
    if "predicted_metric" not in payload:
        payload["predicted_metric"] = None
    if "observed_metric" not in payload:
        payload["observed_metric"] = None
    try:
        path = write_attempt(Path(repo_root), payload)
    except AttemptStoreError as exc:
        raise AttemptServiceError(str(exc)) from exc
    return {
        "status": "appended",
        "attempt": payload,
        "path": str(path),
        "auto_apply": False,
        "approved_for_execution": False,
        "authority_mutation": False,
    }


def list_attempts(
    repo_root: Path, *, problem_id: str | None = None
) -> dict[str, Any]:
    items = store_list(Path(repo_root), problem_id=problem_id)
    return {
        "status": "ok",
        "count": len(items),
        "attempts": items,
        "auto_apply": False,
        "approved_for_execution": False,
        "authority_mutation": False,
    }


def show_attempt(repo_root: Path, attempt_id: str) -> dict[str, Any]:
    try:
        doc = store_load(Path(repo_root), attempt_id)
    except AttemptStoreError as exc:
        raise AttemptServiceError(str(exc)) from exc
    return {
        "status": "ok",
        "attempt": doc,
        "auto_apply": False,
        "approved_for_execution": False,
        "authority_mutation": False,
    }


def compare_attempts(
    repo_root: Path, left_id: str, right_id: str
) -> dict[str, Any]:
    try:
        left = store_load(Path(repo_root), left_id)
        right = store_load(Path(repo_root), right_id)
    except AttemptStoreError as exc:
        raise AttemptServiceError(str(exc)) from exc

    def _metric(doc: dict[str, Any], key: str) -> Any:
        if key not in doc or doc[key] is None:
            return None
        return doc[key]

    comparison = {
        "left_id": left["attempt_id"],
        "right_id": right["attempt_id"],
        "same_problem": left.get("problem_id") == right.get("problem_id"),
        "problem_ids": {
            "left": left.get("problem_id"),
            "right": right.get("problem_id"),
        },
        "predictions": {
            "left": left.get("prediction"),
            "right": right.get("prediction"),
        },
        "observed_outcomes": {
            "left": left.get("observed_outcome"),
            "right": right.get("observed_outcome"),
        },
        "dispositions": {
            "left": left.get("disposition"),
            "right": right.get("disposition"),
        },
        "metrics": {
            "left": {
                "predicted": _metric(left, "predicted_metric"),
                "observed": _metric(left, "observed_metric"),
            },
            "right": {
                "predicted": _metric(right, "predicted_metric"),
                "observed": _metric(right, "observed_metric"),
            },
            "note": "null metrics are unscored — never invented",
        },
    }
    return {
        "status": "ok",
        "comparison": comparison,
        "auto_apply": False,
        "approved_for_execution": False,
        "authority_mutation": False,
    }
