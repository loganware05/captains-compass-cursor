"""Opt-in dictation note import with strict privacy, symlink, and secret guards."""

from __future__ import annotations

import hashlib
import os
import uuid
from pathlib import Path
from typing import Any

from orchestrator.briefing import (
    BriefingError,
    contains_secret,
    locked_briefing_fields,
    path_has_symlink,
    read_regular_text_nofollow,
    safe_absolute_path,
    safe_repo_root,
)
from orchestrator.cognitive.session_memory import SessionMemoryError, ingest_observation

SCHEMA_VERSION = "northstar.dictation_import.v1"
MAX_DICTATION_BYTES = 1_000_000
MAX_TITLE_CHARS = 200
_FORBIDDEN_SUFFIXES = (".db", ".sqlite", ".sqlite3")
_FORBIDDEN_COMPONENTS = frozenset({"recordings", "history.db", "com.pais.handy"})


def _check_private_path(raw_text: str, abs_path: Path) -> None:
    parts_to_check = list(Path(raw_text).parts) + list(abs_path.parts)
    for part in parts_to_check:
        low = part.lower()
        if low in _FORBIDDEN_COMPONENTS or low.endswith(_FORBIDDEN_SUFFIXES):
            raise BriefingError(
                "forbidden_path",
                "refusing private database or recording path",
            )


def _validate_title(title: str) -> str:
    clean = " ".join((title or "").split())
    if not clean:
        raise BriefingError("invalid_arguments", "title must be non-empty")
    if len(clean) > MAX_TITLE_CHARS:
        raise BriefingError(
            "invalid_arguments", f"title must be at most {MAX_TITLE_CHARS} characters"
        )
    if "\x00" in clean:
        raise BriefingError("invalid_arguments", "title contains invalid characters")
    if contains_secret(clean):
        raise BriefingError(
            "secret_detected",
            "refusing dictation note title containing secret-like content",
        )
    return clean


def _validate_body(raw_text: str) -> str:
    if not isinstance(raw_text, str):
        raise BriefingError("invalid_arguments", "dictation text must be a string")
    if "\x00" in raw_text:
        raise BriefingError("invalid_content", "dictation text contains NUL bytes")
    if len(raw_text.encode("utf-8")) > MAX_DICTATION_BYTES:
        raise BriefingError(
            "file_too_large",
            f"dictation text exceeds {MAX_DICTATION_BYTES} byte limit",
        )
    body = raw_text.strip()
    if not body:
        raise BriefingError("invalid_content", "dictation note text must be non-empty")
    if contains_secret(body):
        raise BriefingError(
            "secret_detected",
            "refusing dictation note containing secret-like content",
        )
    return body


def _source_ref_for(repo_root: Path, abs_path: Path) -> str:
    try:
        return abs_path.relative_to(repo_root).as_posix()
    except ValueError:
        return abs_path.name


def _summary_for(body: str, fallback_title: str) -> str:
    for line in body.splitlines():
        stripped = line.strip()
        if stripped:
            return stripped[:500]
    return fallback_title[:500]


def import_dictation_note(
    repo_root: Path | str,
    *,
    source_path: Path | str | None = None,
    text: str | None = None,
    title: str = "Captain dictation note",
    apply: bool = False,
) -> dict[str, Any]:
    """Preview (default) or import an explicit dictation note into session memory."""
    root = safe_repo_root(repo_root)
    if (source_path is None) == (text is None):
        raise BriefingError(
            "invalid_arguments", "provide exactly one of source_path or text"
        )
    clean_title = _validate_title(title)

    if source_path is not None:
        raw_path = os.fspath(source_path)
        if not raw_path or "\x00" in raw_path:
            raise BriefingError("unsafe_path", "source_path must be a non-empty path")
        # Reject private app DB/recording paths before inspecting the filesystem.
        _check_private_path(raw_path, Path(os.path.abspath(raw_path)))
        abs_path = safe_absolute_path(raw_path, label="source_path")
        _check_private_path(raw_path, abs_path)
        source_ref = _source_ref_for(root, abs_path)
        if contains_secret(source_ref):
            raise BriefingError(
                "secret_detected",
                "refusing dictation path containing secret-like content",
            )
        raw_text = read_regular_text_nofollow(
            abs_path, max_bytes=MAX_DICTATION_BYTES, label="source_path"
        )
        source_kind = "file"
        body = _validate_body(raw_text)
    else:
        assert text is not None
        source_kind = "text"
        source_ref = "stdin"
        body = _validate_body(text)

    summary = _summary_for(body, clean_title)
    content_sha256 = hashlib.sha256(body.encode("utf-8")).hexdigest()[:12]

    if not apply:
        return {
            "schema_version": SCHEMA_VERSION,
            "status": "dry_run",
            "dry_run": True,
            "written": False,
            "title": clean_title,
            "summary": summary,
            "source_kind": source_kind,
            "source_ref": source_ref,
            "char_count": len(body),
            "content_sha256": content_sha256,
            "observation_id": None,
            "path": None,
            "notes": (
                "Dry-run preview only; pass --apply with COMPASS_BRAIN_ENABLED=1 "
                "and COMPASS_SESSION_MEMORY_ENABLED=1 to persist as a session observation."
            ),
            **locked_briefing_fields(),
        }

    if (
        path_has_symlink(root, ".agent")
        or path_has_symlink(root, ".agent", "session-memory")
        or path_has_symlink(root, ".agent", "session-memory", "observations")
    ):
        raise BriefingError(
            "unsafe_path", "session-memory destination must not contain symlinks"
        )

    observation_id = f"obs-{uuid.uuid4().hex[:16]}"
    document: dict[str, Any] = {
        "observation_id": observation_id,
        "title": clean_title,
        "summary": summary,
        "body": body,
        "keywords": ["dictation", "captain-note"],
        "source": {
            "type": "cli" if source_kind == "file" else "manual",
            "origin": "dictation",
            "path": source_ref,
        },
        "approved_for_execution": False,
        "authority_mutation": False,
    }
    try:
        stored = ingest_observation(root, document=document)
    except PermissionError as exc:
        raise BriefingError("gate_disabled", str(exc)) from exc
    except SessionMemoryError as exc:
        raise BriefingError("session_memory_error", str(exc)) from exc

    return {
        "schema_version": SCHEMA_VERSION,
        "status": str(stored.get("status") or "ingested"),
        "dry_run": False,
        "written": True,
        "title": clean_title,
        "summary": summary,
        "source_kind": source_kind,
        "source_ref": source_ref,
        "char_count": len(body),
        "content_sha256": content_sha256,
        "observation_id": str(stored.get("observation_id") or observation_id),
        "path": str(stored.get("path") or ""),
        "notes": (
            "Stored as a non-authoritative session observation; repeated imports "
            "allocate fresh observation IDs and never overwrite prior notes."
        ),
        **locked_briefing_fields(),
    }
