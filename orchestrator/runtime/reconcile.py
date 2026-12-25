"""Dry-run-first runtime recovery actions and append-only audit log."""

from __future__ import annotations

import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from orchestrator.integrations.t3.store import (
    T3StoreError,
    executions_root,
    load_execution,
    scan_executions,
    write_execution,
)
from orchestrator.runtime.state import TransitionError, validate_transition

_SAFE_BASENAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,180}\.json$")
_MAX_REASON_LEN = 240


class ReconcileError(ValueError):
    """Raised when a recovery action cannot proceed safely."""


def _utc_stamp(now: datetime) -> str:
    return now.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


def _utc_iso(now: datetime) -> str:
    return now.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _validate_reason(reason: str) -> str:
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in reason):
        raise ReconcileError("reason must not contain newlines or control characters")
    cleaned = reason.strip()
    if not cleaned:
        raise ReconcileError("reason is required")
    if len(cleaned) > _MAX_REASON_LEN:
        raise ReconcileError(f"reason exceeds {_MAX_REASON_LEN} characters")
    return cleaned


def _validate_basename(filename: str) -> str:
    if not filename or "/" in filename or "\\" in filename or ".." in filename:
        raise ReconcileError(f"unsafe filename: {filename!r}")
    if not _SAFE_BASENAME.fullmatch(filename):
        raise ReconcileError(f"filename must be a plain .json basename: {filename!r}")
    return filename


def _checked_path(repo_root: Path, *parts: str, label: str) -> Path:
    cur = Path(repo_root)
    for part in parts:
        cur = cur / part
        if cur.is_symlink():
            raise ReconcileError(f"refusing symlinked {label}: {cur}")
    return cur


def _audit_log_path(repo_root: Path) -> Path:
    return _checked_path(repo_root, ".agent", "runtime", "recovery-log.jsonl", label="audit log path")


def _quarantine_dir(repo_root: Path) -> Path:
    return _checked_path(repo_root, ".agent", "executions", "t3-quarantine", label="quarantine directory")


def _append_audit(
    repo_root: Path,
    *,
    at: str,
    action: str,
    target: str,
    previous_status: str,
    new_status: str,
    reason: str,
) -> Path:
    log_path = _audit_log_path(repo_root)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "at": at,
        "action": action,
        "target": target,
        "previous_status": previous_status,
        "new_status": new_status,
        "reason": reason,
        "authority_mutation": False,
        "auto_resumed": False,
        "auto_cancelled": False,
    }
    line = json.dumps(record, sort_keys=True) + "\n"
    flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(str(log_path), flags, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(line)
            handle.flush()
            os.fsync(handle.fileno())
    except OSError as exc:
        raise ReconcileError(f"failed writing audit log: {exc}") from exc
    return log_path


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    if path.is_symlink():
        raise ReconcileError(f"refusing to write through symlink: {path}")
    text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=str(path.parent),
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, path)
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def read_recovery_log(repo_root: Path) -> list[dict[str, Any]]:
    """Read-only view of `.agent/runtime/recovery-log.jsonl`."""
    log_path = _audit_log_path(repo_root)
    if not log_path.exists():
        return []
    if not log_path.is_file():
        raise ReconcileError(f"audit log is not a regular file: {log_path}")
    entries: list[dict[str, Any]] = []
    for raw in log_path.read_text(encoding="utf-8").splitlines():
        raw = raw.strip()
        if not raw:
            continue
        try:
            item = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ReconcileError(f"corrupt audit log entry: {exc}") from exc
        if isinstance(item, dict):
            entries.append(item)
    return entries


def mark_execution_failed(
    repo_root: Path,
    execution_id: str,
    reason: str,
    *,
    apply: bool = False,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Mark a non-terminal execution run as failed (dry-run by default)."""
    repo_root = Path(repo_root)
    clean_reason = _validate_reason(reason)
    clock = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    at = _utc_iso(clock)

    try:
        doc = load_execution(repo_root, execution_id)
    except T3StoreError as exc:
        raise ReconcileError(str(exc)) from exc

    previous_status = str(doc.get("status") or "")
    try:
        validate_transition(previous_status, "failed")
    except TransitionError as exc:
        raise ReconcileError(str(exc)) from exc
    if previous_status == "failed":
        raise ReconcileError(f"execution {execution_id} is already in terminal state 'failed'")

    result: dict[str, Any] = {
        "action": "mark_failed",
        "execution_id": execution_id,
        "previous_status": previous_status,
        "new_status": "failed",
        "reason": clean_reason,
        "applied": False,
        "authority_mutation": False,
        "auto_resumed": False,
        "auto_cancelled": False,
    }
    if not apply:
        return result

    # Validate audit log path before mutating the execution record.
    _audit_log_path(repo_root)
    timeline = list(doc.get("timeline") or [])
    timeline.append({"at": at, "status": "failed", "note": f"recovery: {clean_reason}"})
    doc["timeline"] = timeline
    doc["status"] = "failed"
    doc["updated_at"] = at
    try:
        write_execution(repo_root, doc)
    except T3StoreError as exc:
        raise ReconcileError(str(exc)) from exc

    log_path = _append_audit(
        repo_root,
        at=at,
        action="mark_failed",
        target=execution_id,
        previous_status=previous_status,
        new_status="failed",
        reason=clean_reason,
    )
    result["applied"] = True
    result["audit_log"] = str(log_path)
    return result


def quarantine_corrupt_record(
    repo_root: Path,
    filename: str,
    reason: str,
    *,
    apply: bool = False,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Move a corrupt record (or unlink a symlink) into t3-quarantine (dry-run by default)."""
    repo_root = Path(repo_root)
    clean_name = _validate_basename(filename)
    clean_reason = _validate_reason(reason)
    clock = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    at = _utc_iso(clock)
    stamp = _utc_stamp(clock)

    _checked_path(repo_root, ".agent", "executions", "t3", label="execution store directory")
    _, errors = scan_executions(repo_root)
    error_by_file = {e["file"]: e["reason"] for e in errors}
    if clean_name not in error_by_file:
        raise ReconcileError(f"{clean_name} is not a corrupt or symlinked execution record")

    detected_reason = error_by_file[clean_name]
    src = executions_root(repo_root) / clean_name
    if not src.exists() and not src.is_symlink():
        raise ReconcileError(f"record not found: {clean_name}")

    q_dir = _quarantine_dir(repo_root)
    is_link = src.is_symlink()
    action = "quarantine_symlink" if is_link else "quarantine"
    dest = q_dir / (f"{stamp}-{clean_name}.symlink.json" if is_link else f"{stamp}-{clean_name}")

    result: dict[str, Any] = {
        "action": action,
        "file": clean_name,
        "detected_reason": detected_reason,
        "reason": clean_reason,
        "quarantined_path": str(dest),
        "applied": False,
        "authority_mutation": False,
        "auto_resumed": False,
        "auto_cancelled": False,
    }
    if not apply:
        return result

    _audit_log_path(repo_root)
    if dest.exists() or dest.is_symlink():
        raise ReconcileError(f"quarantine destination already exists: {dest}")
    q_dir.mkdir(parents=True, exist_ok=True)

    if is_link:
        target = os.readlink(src)
        _atomic_write_json(
            dest,
            {
                "file": clean_name,
                "reason": detected_reason,
                "operator_reason": clean_reason,
                "target": target,
                "quarantined_at": at,
            },
        )
        src.unlink()
    else:
        os.replace(src, dest)

    log_path = _append_audit(
        repo_root,
        at=at,
        action=action,
        target=clean_name,
        previous_status=detected_reason,
        new_status="quarantined",
        reason=clean_reason,
    )
    result["applied"] = True
    result["audit_log"] = str(log_path)
    return result
