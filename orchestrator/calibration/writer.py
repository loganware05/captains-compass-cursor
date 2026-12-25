"""Dry-run-first, symlink-safe writer for measured outcome calibration ledgers."""

from __future__ import annotations

import argparse
import errno
import json
import os
import stat
import sys
import tempfile
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from orchestrator.calibration.ledger import (
    CalibrationError,
    OutcomeRecord,
    _is_allowed_system_symlink,
    _is_credential_key,
    _reject_non_finite_json,
    _reject_symlink_path,
    _validate_bool,
    _validate_identifier,
    _validate_optional_non_negative_float,
    _validate_optional_non_negative_int,
    load_outcome_ledger,
)

SCHEMA_VERSION = "northstar.outcome_calibration_write.v1"
MAX_RECORD_JSON_BYTES = 64 * 1024

_ALLOWED_RECORD_KEYS = frozenset(
    {
        "record_id",
        "provider",
        "model",
        "task",
        "merged",
        "conflict_free",
        "first_pass_ci",
        "quota_pts_delta",
        "duration_minutes",
        "human_edits",
        "tests_added",
    }
)


def _guard_path(path: str | os.PathLike[str], *, label: str) -> Path:
    raw_str = os.fspath(path)
    if not isinstance(raw_str, str) or not raw_str or "\x00" in raw_str:
        raise CalibrationError(f"{label} path must be non-empty and free of null bytes")
    if raw_str.endswith(os.sep):
        raise CalibrationError(f"{label} path must be a regular file")
    path_obj = Path(raw_str)
    if not path_obj.parts or path_obj.parts[-1] in (".", ".."):
        raise CalibrationError(f"{label} path must be a regular file")
    try:
        _reject_symlink_path(path_obj)
    except CalibrationError as exc:
        msg = str(exc).replace("outcome ledger", label)
        raise CalibrationError(msg) from None
    return path_obj


def _reject_credential_keys_recursive(value: Any, *, context: str) -> None:
    if isinstance(value, Mapping):
        for key, nested in value.items():
            if not isinstance(key, str):
                raise CalibrationError(f"{context}: keys must be strings")
            if _is_credential_key(key):
                raise CalibrationError(f"{context}: credential-like key is forbidden")
            _reject_credential_keys_recursive(nested, context=f"{context}.field")
    elif isinstance(value, (list, tuple)):
        for index, item in enumerate(value):
            _reject_credential_keys_recursive(item, context=f"{context}[{index}]")


def _strict_object_pairs_hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for key, value in pairs:
        if _is_credential_key(key):
            raise CalibrationError("record: credential-like key is forbidden")
        if key in obj:
            raise CalibrationError("record JSON contains duplicate key")
        obj[key] = value
    return obj


def _record_to_dict(record: OutcomeRecord) -> dict[str, Any]:
    return {
        "record_id": record.record_id,
        "provider": record.provider,
        "model": record.model,
        "task": record.task,
        "merged": record.merged,
        "conflict_free": record.conflict_free,
        "first_pass_ci": record.first_pass_ci,
        "quota_pts_delta": record.quota_pts_delta,
        "duration_minutes": record.duration_minutes,
        "human_edits": record.human_edits,
        "tests_added": record.tests_added,
    }


def _validate_record(record: Mapping[str, Any] | OutcomeRecord) -> OutcomeRecord:
    if isinstance(record, OutcomeRecord):
        item = _record_to_dict(record)
    elif isinstance(record, Mapping):
        _reject_credential_keys_recursive(record, context="record")
        item = dict(record)
        unknown_keys = sorted(set(item.keys()) - _ALLOWED_RECORD_KEYS)
        if unknown_keys:
            raise CalibrationError(
                f"record contains unexpected keys: {', '.join(unknown_keys)}"
            )
    else:
        raise CalibrationError("record must be a mapping or OutcomeRecord")

    ctx = "record"
    record_id = _validate_identifier(item.get("record_id"), context=f"{ctx}.record_id")
    provider = _validate_identifier(item.get("provider"), context=f"{ctx}.provider")
    model = _validate_identifier(item.get("model"), context=f"{ctx}.model")
    task = _validate_identifier(item.get("task"), context=f"{ctx}.task")

    merged = _validate_bool(item, "merged", context=ctx)
    conflict_free = _validate_bool(item, "conflict_free", context=ctx)
    first_pass_ci = _validate_bool(item, "first_pass_ci", context=ctx)

    try:
        quota_pts_delta = _validate_optional_non_negative_float(
            item, "quota_pts_delta", context=ctx
        )
        duration_minutes = _validate_optional_non_negative_float(
            item, "duration_minutes", context=ctx
        )
    except OverflowError:
        raise CalibrationError(
            f"{ctx} numeric field must be a non-negative finite number"
        ) from None

    human_edits = _validate_optional_non_negative_int(
        item, "human_edits", context=ctx
    )
    tests_added = _validate_optional_non_negative_int(
        item, "tests_added", context=ctx
    )

    return OutcomeRecord(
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


def _ensure_safe_parent_dirs(ledger_path: Path) -> None:
    """Create missing parent directories without ever following a symlink."""
    _guard_path(ledger_path, label="outcome ledger")

    raw_parts = ledger_path.parts
    if ledger_path.is_absolute():
        acc = Path(raw_parts[0])
        rest = raw_parts[1:-1]
    else:
        cwd_parts = Path(os.path.abspath(os.getcwd())).parts
        acc = Path(cwd_parts[0])
        for part in cwd_parts[1:]:
            acc = acc / part
            if acc.is_symlink() and not _is_allowed_system_symlink(acc):
                raise CalibrationError(
                    "outcome ledger parent directory must not be a symlink"
                )
        rest = raw_parts[:-1]

    for part in rest:
        if part in ("", "."):
            continue
        if part == "..":
            # Already checked that no preceding component was a symlink.
            acc = acc / part
            continue
        acc = acc / part
        try:
            st = os.lstat(str(acc))
        except FileNotFoundError:
            try:
                os.mkdir(str(acc), mode=0o755)
            except FileExistsError:
                pass
            except OSError:
                raise CalibrationError(
                    "outcome ledger parent directory could not be created"
                ) from None
            try:
                st = os.lstat(str(acc))
            except OSError:
                raise CalibrationError(
                    "outcome ledger parent directory could not be verified"
                ) from None

        if stat.S_ISLNK(st.st_mode):
            if not _is_allowed_system_symlink(acc):
                raise CalibrationError(
                    "outcome ledger parent directory must not be a symlink"
                )
            continue
        if not stat.S_ISDIR(st.st_mode):
            raise CalibrationError(
                "outcome ledger parent component is not a directory"
            )


def _fsync_directory(dir_path: Path) -> None:
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
    try:
        dir_fd = os.open(str(dir_path), flags)
    except OSError:
        return
    try:
        os.fsync(dir_fd)
    except OSError:
        pass
    finally:
        os.close(dir_fd)


def _atomic_write_ledger(
    ledger_path: Path,
    records: list[OutcomeRecord],
    *,
    existing_mode: int | None,
) -> None:
    payload = {"records": [_record_to_dict(record) for record in records]}
    encoded = (json.dumps(payload, indent=2, allow_nan=False) + "\n").encode("utf-8")

    _ensure_safe_parent_dirs(ledger_path)
    _guard_path(ledger_path, label="outcome ledger")

    fd, tmp_name = tempfile.mkstemp(
        prefix=".calibration-write-",
        suffix=".tmp",
        dir=str(ledger_path.parent),
    )
    tmp_path = Path(tmp_name)
    try:
        mode = stat.S_IMODE(existing_mode) if existing_mode is not None else 0o644
        try:
            os.fchmod(fd, mode)
        except OSError:
            pass
        with os.fdopen(fd, "wb") as handle:
            fd = -1
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
        _guard_path(ledger_path, label="outcome ledger")
        os.replace(str(tmp_path), str(ledger_path))
    except CalibrationError:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    except OSError:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise CalibrationError("outcome ledger file could not be written") from None
    finally:
        if fd >= 0:
            os.close(fd)

    _fsync_directory(ledger_path.parent)


def append_outcome_record(
    path: Path,
    record: Mapping[str, Any] | OutcomeRecord,
    *,
    apply: bool = False,
) -> dict[str, Any]:
    """Validate and optionally append a measured outcome record to a ledger JSON file.

    Defaults to dry-run (``apply=False``), which performs zero filesystem writes
    and creates no parent directories. Refuses symlinked paths and symlinked
    parent directory components without leaking symlink target paths.
    """
    if not isinstance(apply, bool):
        raise CalibrationError("apply must be a boolean")

    ledger_path = _guard_path(path, label="outcome ledger")
    validated = _validate_record(record)

    existing_mode: int | None = None
    existing_records: list[OutcomeRecord]
    try:
        st = os.lstat(str(ledger_path))
    except FileNotFoundError:
        existing_records = []
    except OSError:
        raise CalibrationError("outcome ledger path could not be inspected") from None
    else:
        if stat.S_ISLNK(st.st_mode):
            raise CalibrationError("outcome ledger path must not be a symlink")
        if not stat.S_ISREG(st.st_mode):
            raise CalibrationError("outcome ledger path must be a regular file")
        existing_mode = st.st_mode
        existing_records = load_outcome_ledger(ledger_path)

    if any(existing.record_id == validated.record_id for existing in existing_records):
        raise CalibrationError(f"duplicate record_id: {validated.record_id}")

    existing_count = len(existing_records)
    new_records = [*existing_records, validated]
    new_count = len(new_records)

    if apply:
        _atomic_write_ledger(
            ledger_path,
            new_records,
            existing_mode=existing_mode,
        )
        reloaded = load_outcome_ledger(ledger_path)
        if reloaded != new_records:
            raise CalibrationError(
                "outcome ledger post-write validation failed"
            )

    return {
        "schema_version": SCHEMA_VERSION,
        "dry_run": not apply,
        "written": apply,
        "record_id": validated.record_id,
        "existing_count": existing_count,
        "new_count": new_count,
        "auto_applied": False,
        "routing_mutated": False,
        "scores_invented": False,
        "authority_mutation": False,
    }


def _read_record_json_file(path: str | os.PathLike[str]) -> str:
    record_path = _guard_path(path, label="record JSON")

    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(str(record_path), flags)
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise CalibrationError("record JSON path must not be a symlink") from None
        if exc.errno == errno.ENOENT:
            raise CalibrationError("record JSON file not found") from None
        raise CalibrationError("record JSON file could not be opened") from None

    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise CalibrationError("record JSON path must be a regular file")
        with os.fdopen(fd, "rb") as handle:
            fd = -1
            raw_bytes = handle.read(MAX_RECORD_JSON_BYTES + 1)
    except CalibrationError:
        raise
    except OSError:
        raise CalibrationError("record JSON file could not be read") from None
    finally:
        if fd >= 0:
            os.close(fd)

    if len(raw_bytes) > MAX_RECORD_JSON_BYTES:
        raise CalibrationError(
            f"record JSON exceeds maximum size of {MAX_RECORD_JSON_BYTES} bytes"
        )
    try:
        return raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        raise CalibrationError("record JSON file could not be read as UTF-8") from None


def _read_record_json_stdin() -> str:
    buffer = getattr(sys.stdin, "buffer", None)
    if buffer is not None:
        raw_bytes = buffer.read(MAX_RECORD_JSON_BYTES + 1)
        if len(raw_bytes) > MAX_RECORD_JSON_BYTES:
            raise CalibrationError(
                f"record JSON exceeds maximum size of {MAX_RECORD_JSON_BYTES} bytes"
            )
        try:
            return raw_bytes.decode("utf-8")
        except UnicodeDecodeError:
            raise CalibrationError("record JSON stdin could not be read as UTF-8") from None

    text = sys.stdin.read(MAX_RECORD_JSON_BYTES + 1)
    if len(text.encode("utf-8")) > MAX_RECORD_JSON_BYTES:
        raise CalibrationError(
            f"record JSON exceeds maximum size of {MAX_RECORD_JSON_BYTES} bytes"
        )
    return text


def _parse_record_json(raw_text: str) -> dict[str, Any]:
    try:
        parsed = json.loads(
            raw_text,
            parse_constant=_reject_non_finite_json,
            object_pairs_hook=_strict_object_pairs_hook,
        )
    except CalibrationError:
        raise
    except json.JSONDecodeError:
        raise CalibrationError("record JSON is not valid JSON") from None

    if not isinstance(parsed, dict):
        raise CalibrationError("record JSON root must be a JSON object")
    return parsed


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="python3 -m orchestrator.calibration.writer",
        description=(
            "Validate and optionally append a measured outcome record "
            "(dry-run by default)."
        ),
    )
    parser.add_argument(
        "--ledger",
        required=True,
        help="Path to measured outcome ledger JSON",
    )
    parser.add_argument(
        "--record-json",
        default=None,
        help=(
            "Path to single outcome record JSON file "
            "(if omitted, reads from stdin up to 64 KiB)"
        ),
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        default=False,
        help="Persist changes atomically to --ledger (default: dry-run)",
    )
    parser.add_argument(
        "--format",
        choices=("json",),
        default="json",
        help="Output format (default: json)",
    )

    args = parser.parse_args(argv)
    try:
        if args.record_json is not None:
            raw_text = _read_record_json_file(args.record_json)
        else:
            raw_text = _read_record_json_stdin()
        record_data = _parse_record_json(raw_text)
        result = append_outcome_record(
            args.ledger,  # type: ignore[arg-type]
            record_data,
            apply=bool(args.apply),
        )
    except CalibrationError as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(2)

    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
