"""Strict offline loader for measured outcome calibration ledgers."""

from __future__ import annotations

import errno
import json
import math
import os
import re
import stat
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_SAFE_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}")
_MACOS_SYSTEM_SYMLINKS = frozenset({"/var", "/tmp", "/etc"})

_CREDENTIAL_KEY_TOKENS = (
    "token",
    "api_key",
    "apikey",
    "secret",
    "password",
    "passwd",
    "authorization",
    "private_key",
    "bearer",
    "credential",
    "access_key",
    "client_secret",
    "session_key",
    "cookie",
)


class CalibrationError(ValueError):
    """Raised when an outcome calibration ledger or scorer input fails validation."""


@dataclass(frozen=True)
class OutcomeRecord:
    """Validated read-only measured execution outcome."""

    record_id: str
    provider: str
    model: str
    task: str
    merged: bool
    conflict_free: bool
    first_pass_ci: bool
    quota_pts_delta: float | None = None
    duration_minutes: float | None = None
    human_edits: int | None = None
    tests_added: int | None = None


def _is_credential_key(key: str) -> bool:
    normalized = re.sub(r"[\s-]+", "_", key.strip().lower())
    if normalized in {"auth", "pwd"}:
        return True
    return any(tok in normalized for tok in _CREDENTIAL_KEY_TOKENS)


def _reject_credential_keys(value: Any, *, context: str) -> None:
    if isinstance(value, dict):
        for key, nested in value.items():
            if not isinstance(key, str):
                raise CalibrationError(f"{context}: keys must be strings")
            if _is_credential_key(key):
                raise CalibrationError(f"{context}: credential-like key is forbidden")
            _reject_credential_keys(nested, context=f"{context}.field")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _reject_credential_keys(item, context=f"{context}[{index}]")


def _reject_non_finite_json(value: str) -> Any:
    raise CalibrationError(f"ledger contains non-finite numeric constant: {value}")


def _is_allowed_system_symlink(path: Path) -> bool:
    return sys.platform == "darwin" and str(path) in _MACOS_SYSTEM_SYMLINKS


def _reject_symlink_path(path: Path) -> None:
    if "\x00" in str(path):
        raise CalibrationError("outcome ledger path must not contain null bytes")
    if path.is_symlink():
        raise CalibrationError("outcome ledger path must not be a symlink")

    raw_parts = path.parts
    if not raw_parts:
        raise CalibrationError("outcome ledger path must not be empty")

    if path.is_absolute():
        acc = Path(raw_parts[0])
        rest = raw_parts[1:]
    else:
        cwd_parts = Path(os.path.abspath(os.getcwd())).parts
        acc = Path(cwd_parts[0])
        for part in cwd_parts[1:]:
            acc = acc / part
            if acc.is_symlink() and not _is_allowed_system_symlink(acc):
                raise CalibrationError(
                    "outcome ledger parent directory must not be a symlink"
                )
        rest = raw_parts

    for part in rest[:-1]:
        if part in ("", "."):
            continue
        acc = acc / part
        if acc.is_symlink() and not _is_allowed_system_symlink(acc):
            raise CalibrationError(
                "outcome ledger parent directory must not be a symlink"
            )


def _validate_identifier(value: Any, *, context: str) -> str:
    if not isinstance(value, str) or not _SAFE_ID_RE.fullmatch(value):
        raise CalibrationError(
            f"{context} must match ^[A-Za-z0-9][A-Za-z0-9._:/-]{{0,127}}$"
        )
    return value


def _validate_bool(item: dict[str, Any], key: str, *, context: str) -> bool:
    if key not in item:
        raise CalibrationError(f"{context}.{key} is required")
    value = item[key]
    if not isinstance(value, bool):
        raise CalibrationError(f"{context}.{key} must be a boolean")
    return value


def _validate_optional_non_negative_float(
    item: dict[str, Any],
    key: str,
    *,
    context: str,
) -> float | None:
    if key not in item or item[key] is None:
        return None
    value = item[key]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise CalibrationError(f"{context}.{key} must be a non-negative finite number")
    number = float(value)
    if not math.isfinite(number) or number < 0:
        raise CalibrationError(f"{context}.{key} must be a non-negative finite number")
    return number


def _validate_optional_non_negative_int(
    item: dict[str, Any],
    key: str,
    *,
    context: str,
) -> int | None:
    if key not in item or item[key] is None:
        return None
    value = item[key]
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise CalibrationError(f"{context}.{key} must be a non-negative integer")
    return value


def load_outcome_ledger(path: Path) -> list[OutcomeRecord]:
    """Load and strictly validate a read-only JSON outcome calibration ledger.

    Refuses symlinked ledger paths and symlinked parent directory components
    without leaking symlink target paths in error messages.
    """
    ledger_path = Path(path)
    _reject_symlink_path(ledger_path)

    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(str(ledger_path), flags)
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise CalibrationError("outcome ledger path must not be a symlink") from None
        if exc.errno == errno.ENOENT:
            raise CalibrationError("outcome ledger file not found") from None
        raise CalibrationError("outcome ledger file could not be opened") from None

    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise CalibrationError("outcome ledger path must be a regular file")
        with os.fdopen(fd, "r", encoding="utf-8") as handle:
            fd = -1
            raw_text = handle.read()
    except CalibrationError:
        raise
    except (OSError, UnicodeDecodeError):
        raise CalibrationError("outcome ledger file could not be read as UTF-8") from None
    finally:
        if fd >= 0:
            os.close(fd)

    try:
        data = json.loads(raw_text, parse_constant=_reject_non_finite_json)
    except CalibrationError:
        raise
    except json.JSONDecodeError:
        raise CalibrationError("outcome ledger is not valid JSON") from None

    if not isinstance(data, dict):
        raise CalibrationError("outcome ledger root must be a JSON object")

    _reject_credential_keys(data, context="ledger")

    records_raw = data.get("records")
    if not isinstance(records_raw, list):
        raise CalibrationError("outcome ledger must contain a 'records' list")

    seen_ids: set[str] = set()
    records: list[OutcomeRecord] = []

    for index, item in enumerate(records_raw):
        ctx = f"records[{index}]"
        if not isinstance(item, dict):
            raise CalibrationError(f"{ctx} must be a JSON object")

        record_id = _validate_identifier(item.get("record_id"), context=f"{ctx}.record_id")
        if record_id in seen_ids:
            raise CalibrationError(f"duplicate record_id: {record_id}")
        seen_ids.add(record_id)

        provider = _validate_identifier(item.get("provider"), context=f"{ctx}.provider")
        model = _validate_identifier(item.get("model"), context=f"{ctx}.model")
        task = _validate_identifier(item.get("task"), context=f"{ctx}.task")

        merged = _validate_bool(item, "merged", context=ctx)
        conflict_free = _validate_bool(item, "conflict_free", context=ctx)
        first_pass_ci = _validate_bool(item, "first_pass_ci", context=ctx)

        quota_pts_delta = _validate_optional_non_negative_float(
            item, "quota_pts_delta", context=ctx
        )
        duration_minutes = _validate_optional_non_negative_float(
            item, "duration_minutes", context=ctx
        )
        human_edits = _validate_optional_non_negative_int(
            item, "human_edits", context=ctx
        )
        tests_added = _validate_optional_non_negative_int(
            item, "tests_added", context=ctx
        )

        records.append(
            OutcomeRecord(
                record_id=record_id,
                provider=provider,
                model=model,
                task=task,
                merged=merged,
                conflict_free=conflict_free,
                first_pass_ci=first_pass_ci,
                quota_pts_delta=quota_pts_delta,
                duration_minutes=duration_minutes,
                human_edits=human_edits,
                tests_added=tests_added,
            )
        )

    return records
