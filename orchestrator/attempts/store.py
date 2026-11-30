"""Persist SIM-style attempt records under .agent/attempts/."""

from __future__ import annotations

import hashlib
import json
import re
import stat
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from orchestrator.schemas.validate import ValidationError, validate_document

SCHEMA_VERSION = "1"
SCHEMA_NAME = "sim-attempt.schema.json"
_SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,120}$")


class AttemptStoreError(ValueError):
    """Raised when attempt persistence is unsafe or invalid."""


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def attempts_dir(repo_root: Path) -> Path:
    return Path(repo_root) / ".agent" / "attempts"


def ensure_layout(repo_root: Path) -> None:
    path = attempts_dir(repo_root)
    path.mkdir(parents=True, exist_ok=True)
    keep = path / ".gitkeep"
    if not keep.exists():
        keep.write_text("", encoding="utf-8")


def _safe_id(value: str, *, label: str) -> str:
    if not _SAFE_ID.fullmatch(value):
        raise AttemptStoreError(f"unsafe {label}: {value!r}")
    return value


def attempt_id_for(payload: dict[str, Any]) -> str:
    material = {
        "problem_id": payload.get("problem_id"),
        "candidate_change": payload.get("candidate_change"),
        "prediction": payload.get("prediction"),
        "created_at": payload.get("created_at"),
        "plan_id": payload.get("plan_id"),
    }
    digest = hashlib.sha256(
        json.dumps(material, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()[:12]
    return f"attempt-{digest}"


def write_attempt(repo_root: Path, doc: dict[str, Any]) -> Path:
    ensure_layout(repo_root)
    payload = dict(doc)
    payload["auto_apply"] = False
    payload["approved_for_execution"] = False
    payload["authority_mutation"] = False
    payload["schema_version"] = SCHEMA_VERSION
    payload.setdefault("created_at", _utc_now())
    payload.setdefault("evidence_refs", [])
    if not payload.get("attempt_id"):
        payload["attempt_id"] = attempt_id_for(payload)
    try:
        validate_document(payload, SCHEMA_NAME)
    except ValidationError as exc:
        raise AttemptStoreError(str(exc)) from exc
    aid = _safe_id(str(payload["attempt_id"]), label="attempt_id")
    path = attempts_dir(repo_root) / f"{aid}.json"
    if path.exists():
        raise AttemptStoreError(f"attempt already exists: {aid}")
    tmp = path.with_suffix(".json.tmp")
    with tmp.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")
    tmp.replace(path)
    doc.clear()
    doc.update(payload)
    return path


def load_attempt(repo_root: Path, attempt_id: str) -> dict[str, Any]:
    path = attempts_dir(repo_root) / f"{_safe_id(attempt_id, label='attempt_id')}.json"
    if not path.is_file():
        raise AttemptStoreError(f"attempt not found: {attempt_id}")
    with path.open(encoding="utf-8") as handle:
        doc = json.load(handle)
    validate_document(doc, SCHEMA_NAME)
    return doc


def list_attempts(
    repo_root: Path, *, problem_id: str | None = None
) -> list[dict[str, Any]]:
    root = attempts_dir(repo_root)
    if not root.is_dir():
        return []
    out: list[dict[str, Any]] = []
    for path in sorted(root.glob("*.json")):
        if not _SAFE_ID.fullmatch(path.stem):
            continue
        try:
            if not stat.S_ISREG(path.lstat().st_mode):
                continue
            with path.open(encoding="utf-8") as handle:
                doc = json.load(handle)
            validate_document(doc, SCHEMA_NAME)
        except (OSError, ValueError, RecursionError):
            continue
        if doc["attempt_id"] != path.stem:
            continue
        if problem_id and str(doc.get("problem_id")) != problem_id:
            continue
        out.append(doc)
    return out
