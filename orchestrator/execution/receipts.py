"""Content-addressed dry-run dispatch receipts and verifier (issue #440).

Everything here is offline and read-only by default. A receipt binds a
normalized dry-run dispatch plan payload to its SHA-256 digest while enforcing
the Kernel K1 / execution authority locks. Nothing in this module starts work
or grants execution, approval, or merge authority.
"""

from __future__ import annotations

import argparse
from collections.abc import Mapping
from datetime import datetime, timezone
import errno
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import stat
import sys
from typing import Any

from orchestrator.execution.contract import (
    ExecutionError,
    locked_authority_fields,
    validate_text,
)
from orchestrator.kernel.authority import valid_id

SCHEMA_VERSION = "northstar.execution_receipt.v1"

_DIGEST_PREFIX = "sha256:"
_DIGEST_RE = re.compile(r"sha256:[0-9a-f]{64}")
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
_CREDENTIAL_EXACT_KEYS = frozenset({"auth", "pwd"})

_ALLOWED_STATUSES = frozenset({"prepared", "held"})
_REQUIRED_RECEIPT_KEYS = ("schema_version", "created_at", "receipt_digest", "payload")
_LOCKED_AUTHORITY_KEYS = tuple(locked_authority_fields().keys())
_AUTHORITY_LOCK_KEYS = ("dry_run", "dispatched", *_LOCKED_AUTHORITY_KEYS)
_PAYLOAD_KEYS = (
    "status",
    "plan_id",
    "plan_revision",
    "provider",
    "model",
    "task",
    "objective",
    "reason",
    "limiting_window",
    "next_check",
    "dry_run",
    "dispatched",
    *_LOCKED_AUTHORITY_KEYS,
)
_OPTIONAL_STR_PAYLOAD_KEYS = (
    "provider",
    "model",
    "task",
    "objective",
    "reason",
    "limiting_window",
    "next_check",
)


def _is_credential_key(key: str) -> bool:
    raw = key.strip()
    camel_split = re.sub(r"(?<!^)(?=[A-Z])", "_", raw)
    normalized = re.sub(r"[\s-]+", "_", camel_split.lower())
    if normalized in _CREDENTIAL_EXACT_KEYS:
        return True
    compact = normalized.replace("_", "")
    for token in _CREDENTIAL_KEY_TOKENS:
        if token in normalized or token.replace("_", "") in compact:
            return True
    return False


def _to_plain_json_value(value: Any, *, context: str, seen: set[int]) -> Any:
    """Validate string keys, reject cycles and credential keys, copy mappings."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value

    obj_id = id(value)
    if isinstance(value, Mapping):
        if obj_id in seen:
            raise ExecutionError(f"{context}: cyclic reference is forbidden")
        seen.add(obj_id)
        try:
            out: dict[str, Any] = {}
            for key, nested in value.items():
                if not isinstance(key, str):
                    raise ExecutionError(f"{context}: keys must be strings")
                if _is_credential_key(key):
                    raise ExecutionError(f"{context}: credential-like key is forbidden")
                out[key] = _to_plain_json_value(
                    nested, context=f"{context}.field", seen=seen
                )
            return out
        finally:
            seen.remove(obj_id)

    if isinstance(value, (list, tuple)):
        if obj_id in seen:
            raise ExecutionError(f"{context}: cyclic reference is forbidden")
        seen.add(obj_id)
        try:
            return [
                _to_plain_json_value(item, context=f"{context}[{index}]", seen=seen)
                for index, item in enumerate(value)
            ]
        finally:
            seen.remove(obj_id)

    raise ExecutionError(f"{context}: value must be JSON-serializable")


def _canonical_json(value: Any) -> str:
    try:
        return json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
    except (TypeError, ValueError):
        raise ExecutionError("value must be strict finite JSON") from None


def _compute_digest(payload: Mapping[str, Any]) -> str:
    canonical = _canonical_json(payload).encode("utf-8")
    return f"{_DIGEST_PREFIX}{hashlib.sha256(canonical).hexdigest()}"


def _validate_authority_locks(mapping: Mapping[str, Any], *, context: str) -> list[str]:
    reasons: list[str] = []
    if mapping.get("dry_run") is not True:
        reasons.append(f"{context}.dry_run must be True")
    if mapping.get("dispatched") is not False:
        reasons.append(f"{context}.dispatched must be False")
    for key, expected in locked_authority_fields().items():
        if mapping.get(key) is not expected:
            reasons.append(f"{context}.{key} must be False")
    return reasons


def _validate_plan_id(value: Any) -> str:
    if value is None or value == "":
        return ""
    if not isinstance(value, str) or not valid_id(value):
        raise ExecutionError("plan_id must be a valid Kernel K1 plan identifier")
    return value


def _validate_optional_str(value: Any, name: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ExecutionError(f"{name} must be a string or None")
    return value


def _validate_created_at(value: str | None) -> str:
    if value is None:
        return (
            datetime.now(timezone.utc)
            .replace(microsecond=0)
            .isoformat()
            .replace("+00:00", "Z")
        )
    return validate_text("created_at", value)


def _json_equal(left: Any, right: Any) -> bool:
    """Strict equality that distinguishes booleans from integers/floats."""
    if isinstance(left, bool) or isinstance(right, bool):
        return type(left) is type(right) and left == right
    if isinstance(left, Mapping) and isinstance(right, Mapping):
        if set(left.keys()) != set(right.keys()):
            return False
        return all(_json_equal(left[k], right[k]) for k in left)
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(
            _json_equal(a, b) for a, b in zip(left, right)
        )
    return type(left) is type(right) and left == right


def _reject_non_finite_json(value: str) -> Any:
    raise ExecutionError(f"receipt contains non-finite numeric constant: {value}")


def _is_allowed_system_symlink(path: Path) -> bool:
    return sys.platform == "darwin" and str(path) in _MACOS_SYSTEM_SYMLINKS


def _reject_symlink_path(path: Path) -> None:
    if "\x00" in str(path):
        raise ExecutionError("receipts path must not contain null bytes")
    if path.is_symlink():
        raise ExecutionError("receipts path must not be a symlink")

    raw_parts = path.parts
    if not raw_parts:
        raise ExecutionError("receipts path must not be empty")

    if path.is_absolute():
        acc = Path(raw_parts[0])
        rest = raw_parts[1:]
    else:
        cwd_parts = Path(os.path.abspath(os.getcwd())).parts
        acc = Path(cwd_parts[0])
        for part in cwd_parts[1:]:
            acc = acc / part
            if acc.is_symlink() and not _is_allowed_system_symlink(acc):
                raise ExecutionError(
                    "receipts parent directory must not be a symlink"
                )
        rest = raw_parts

    for part in rest[:-1]:
        if part in ("", "."):
            continue
        acc = acc / part
        if acc.is_symlink() and not _is_allowed_system_symlink(acc):
            raise ExecutionError("receipts parent directory must not be a symlink")


def _read_regular_utf8(path: Path) -> str:
    receipt_path = Path(path)
    _reject_symlink_path(receipt_path)

    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(str(receipt_path), flags)
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise ExecutionError("receipts path must not be a symlink") from None
        if exc.errno == errno.ENOENT:
            raise ExecutionError("receipts file not found") from None
        raise ExecutionError("receipts file could not be opened") from None

    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise ExecutionError("receipts path must be a regular file")
        with os.fdopen(fd, "r", encoding="utf-8") as handle:
            fd = -1
            return handle.read()
    except ExecutionError:
        raise
    except (OSError, UnicodeDecodeError):
        raise ExecutionError("receipts file could not be read as UTF-8") from None
    finally:
        if fd >= 0:
            os.close(fd)


def create_receipt(
    dispatch_plan: Mapping[str, Any],
    *,
    created_at: str | None = None,
) -> dict[str, Any]:
    """Create a content-addressed receipt for a dry-run dispatch plan."""
    if not isinstance(dispatch_plan, Mapping):
        raise ExecutionError("dispatch_plan must be a mapping")

    plain_plan = _to_plain_json_value(
        dispatch_plan, context="dispatch_plan", seen=set()
    )
    # Reject NaN/Infinity anywhere in the input plan, including extra fields.
    _canonical_json(plain_plan)

    status = plain_plan.get("status")
    if not isinstance(status, str) or status not in _ALLOWED_STATUSES:
        raise ExecutionError("dispatch_plan.status must be 'prepared' or 'held'")

    lock_errors = _validate_authority_locks(plain_plan, context="dispatch_plan")
    if lock_errors:
        raise ExecutionError("; ".join(lock_errors))

    preparation = plain_plan.get("preparation")
    if isinstance(preparation, Mapping):
        prep_lock_errors = _validate_authority_locks(
            preparation, context="dispatch_plan.preparation"
        )
        if prep_lock_errors:
            raise ExecutionError("; ".join(prep_lock_errors))

    plan_id = _validate_plan_id(plain_plan.get("plan_id"))
    raw_revision = plain_plan.get("plan_revision")
    if raw_revision is None:
        plan_revision = ""
    elif isinstance(raw_revision, str):
        plan_revision = raw_revision
    else:
        raise ExecutionError("plan_revision must be a string")

    provider = _validate_optional_str(plain_plan.get("provider"), "provider")
    model = _validate_optional_str(plain_plan.get("model"), "model")
    if status == "held" and (provider is not None or model is not None):
        raise ExecutionError("held dispatch_plan must have provider=None and model=None")
    if status == "prepared" and (not provider or not model):
        raise ExecutionError(
            "prepared dispatch_plan must have non-empty provider and model"
        )

    if "task" in plain_plan:
        raw_task = plain_plan["task"]
    elif isinstance(preparation, Mapping) and "task" in preparation:
        raw_task = preparation["task"]
    else:
        raw_task = None

    if "objective" in plain_plan:
        raw_objective = plain_plan["objective"]
    elif isinstance(preparation, Mapping) and "objective" in preparation:
        raw_objective = preparation["objective"]
    else:
        raw_objective = None

    payload: dict[str, Any] = {
        "status": status,
        "plan_id": plan_id,
        "plan_revision": plan_revision,
        "provider": provider,
        "model": model,
        "task": _validate_optional_str(raw_task, "task"),
        "objective": _validate_optional_str(raw_objective, "objective"),
        "reason": _validate_optional_str(plain_plan.get("reason"), "reason"),
        "limiting_window": _validate_optional_str(
            plain_plan.get("limiting_window"), "limiting_window"
        ),
        "next_check": _validate_optional_str(plain_plan.get("next_check"), "next_check"),
        "dry_run": True,
        "dispatched": False,
        **locked_authority_fields(),
    }

    receipt_digest = _compute_digest(payload)
    timestamp = _validate_created_at(created_at)

    return {
        "schema_version": SCHEMA_VERSION,
        "created_at": timestamp,
        "receipt_digest": receipt_digest,
        "payload": payload,
    }


def verify_receipt(receipt: Any) -> dict[str, Any]:
    """Verify a receipt's schema, safety invariants, and SHA-256 digest.

    Never raises on malformed or tampered inputs.
    """
    reasons: list[str] = []
    observed_digest: str | None = None
    computed_digest: str | None = None

    if not isinstance(receipt, Mapping):
        return {
            "valid": False,
            "reasons": ["receipt must be a mapping"],
            "receipt_digest": None,
            "computed_digest": None,
        }

    raw_digest = receipt.get("receipt_digest")
    if isinstance(raw_digest, str):
        observed_digest = raw_digest

    plain_receipt: dict[str, Any] | None = None
    try:
        plain_receipt = _to_plain_json_value(receipt, context="receipt", seen=set())
    except ExecutionError as exc:
        reasons.append(str(exc))

    if plain_receipt is not None:
        try:
            _canonical_json(plain_receipt)
        except ExecutionError as exc:
            reasons.append(str(exc))

    for key in _REQUIRED_RECEIPT_KEYS:
        if key not in receipt:
            reasons.append(f"missing required key: {key}")

    if receipt.get("schema_version") != SCHEMA_VERSION:
        reasons.append(f"schema_version must be {SCHEMA_VERSION}")

    created_at = receipt.get("created_at")
    try:
        validate_text("created_at", created_at)
    except ExecutionError as exc:
        reasons.append(str(exc))

    digest_format_ok = (
        isinstance(raw_digest, str) and _DIGEST_RE.fullmatch(raw_digest) is not None
    )
    if not digest_format_ok:
        reasons.append("receipt_digest must match sha256:<64 lowercase hex>")

    payload = receipt.get("payload")
    if not isinstance(payload, Mapping):
        reasons.append("payload must be a mapping")
    else:
        for key in _PAYLOAD_KEYS:
            if key not in payload:
                reasons.append(f"payload missing required key: {key}")

        status = payload.get("status")
        if not isinstance(status, str) or status not in _ALLOWED_STATUSES:
            reasons.append("payload.status must be 'prepared' or 'held'")

        try:
            _validate_plan_id(payload.get("plan_id"))
        except ExecutionError as exc:
            reasons.append(str(exc))

        if not isinstance(payload.get("plan_revision"), str):
            reasons.append("payload.plan_revision must be a string")

        for key in _OPTIONAL_STR_PAYLOAD_KEYS:
            value = payload.get(key)
            if value is not None and not isinstance(value, str):
                reasons.append(f"payload.{key} must be a string or None")

        if status == "held":
            if payload.get("provider") is not None or payload.get("model") is not None:
                reasons.append(
                    "held payload must have provider=None and model=None"
                )
        elif status == "prepared":
            if (
                not isinstance(payload.get("provider"), str)
                or not payload.get("provider")
                or not isinstance(payload.get("model"), str)
                or not payload.get("model")
            ):
                reasons.append(
                    "prepared payload must have non-empty provider and model"
                )

        reasons.extend(_validate_authority_locks(payload, context="payload"))

        try:
            if plain_receipt is not None and isinstance(
                plain_receipt.get("payload"), Mapping
            ):
                computed_digest = _compute_digest(plain_receipt["payload"])
            else:
                # Still attempt digest calculation when an unrelated top-level
                # key failed validation (for example, an injected secret key).
                plain_payload = _to_plain_json_value(
                    payload, context="payload", seen=set()
                )
                computed_digest = _compute_digest(plain_payload)
        except ExecutionError:
            computed_digest = None

        if digest_format_ok and computed_digest is not None:
            if not hmac.compare_digest(raw_digest, computed_digest):
                reasons.append("receipt_digest mismatch")

    return {
        "valid": not reasons,
        "reasons": reasons,
        "receipt_digest": observed_digest,
        "computed_digest": computed_digest,
    }


def _is_authority_lock_broken(receipt: Any) -> bool:
    if not isinstance(receipt, Mapping):
        return False
    payload = receipt.get("payload")
    if not isinstance(payload, Mapping):
        return False
    return bool(_validate_authority_locks(payload, context="payload"))


def compare_receipts(
    expected: Mapping[str, Any],
    actual: Mapping[str, Any],
) -> dict[str, Any]:
    """Compare two receipts and report validity, diffs, and drift flags."""
    expected_result = verify_receipt(expected)
    actual_result = verify_receipt(actual)

    expected_payload = (
        expected.get("payload")
        if isinstance(expected, Mapping)
        and isinstance(expected.get("payload"), Mapping)
        else {}
    )
    actual_payload = (
        actual.get("payload")
        if isinstance(actual, Mapping)
        and isinstance(actual.get("payload"), Mapping)
        else {}
    )

    all_keys = sorted(
        {
            k
            for k in (*expected_payload.keys(), *actual_payload.keys())
            if isinstance(k, str)
        }
    )
    diffs: list[str] = []
    for key in all_keys:
        if key not in expected_payload or key not in actual_payload:
            diffs.append(key)
        elif not _json_equal(expected_payload[key], actual_payload[key]):
            diffs.append(key)

    expected_valid = bool(expected_result["valid"])
    actual_valid = bool(actual_result["valid"])
    authority_lock_broken = _is_authority_lock_broken(actual)
    matches = expected_valid and actual_valid and not diffs

    return {
        "expected_valid": expected_valid,
        "actual_valid": actual_valid,
        "matches": matches,
        "diffs": diffs,
        "plan_revision_changed": "plan_revision" in diffs,
        "provider_changed": "provider" in diffs,
        "model_changed": "model" in diffs,
        "status_changed": "status" in diffs,
        "authority_lock_broken": authority_lock_broken,
    }


def _parse_receipt_object(raw_text: str, *, context: str) -> dict[str, Any]:
    try:
        obj = json.loads(raw_text, parse_constant=_reject_non_finite_json)
    except ExecutionError:
        raise
    except json.JSONDecodeError:
        raise ExecutionError(f"{context} is not valid JSON") from None

    if not isinstance(obj, dict):
        raise ExecutionError(f"{context} must be a JSON object")

    _to_plain_json_value(obj, context=context, seen=set())
    return obj


def load_receipts(path: Path) -> list[dict[str, Any]]:
    """Load receipts from a regular JSONL file with symlink and safety guards."""
    raw_text = _read_regular_utf8(path)

    receipts: list[dict[str, Any]] = []
    seen_digests: set[str] = set()

    for line_no, line in enumerate(raw_text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped:
            continue
        obj = _parse_receipt_object(stripped, context=f"line {line_no}")
        digest = obj.get("receipt_digest")
        if isinstance(digest, str) and digest:
            if digest in seen_digests:
                raise ExecutionError("duplicate receipt_digest in receipts file")
            seen_digests.add(digest)
        receipts.append(obj)

    return receipts


def _load_single_receipt(path: Path) -> dict[str, Any]:
    """Load one receipt from a single JSON document or 1-line JSONL file."""
    raw_text = _read_regular_utf8(path)
    stripped = raw_text.strip()
    if not stripped:
        raise ExecutionError("receipt file is empty")

    try:
        return _parse_receipt_object(stripped, context="receipt")
    except ExecutionError as exc:
        if "is not valid JSON" not in str(exc):
            raise

    non_empty = [line.strip() for line in raw_text.splitlines() if line.strip()]
    if len(non_empty) != 1:
        raise ExecutionError("receipt file must contain exactly one receipt")
    return _parse_receipt_object(non_empty[0], context="receipt")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python3 -m orchestrator.execution.receipts",
        description="Verify and compare content-addressed NorthStar dispatch receipts.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    verify_parser = subparsers.add_parser(
        "verify", help="Verify all receipts in a JSONL file."
    )
    verify_parser.add_argument("--path", required=True, help="Path to JSONL receipts file.")
    verify_parser.add_argument(
        "--json", action="store_true", help="Emit JSON verification output."
    )

    compare_parser = subparsers.add_parser(
        "compare", help="Compare an expected receipt against an actual receipt."
    )
    compare_parser.add_argument(
        "--expected", required=True, help="Path to expected JSON or 1-line JSONL receipt."
    )
    compare_parser.add_argument(
        "--actual", required=True, help="Path to actual JSON or 1-line JSONL receipt."
    )
    compare_parser.add_argument(
        "--json", action="store_true", help="Emit JSON comparison output."
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    """Read-only CLI entrypoint for receipt verification and comparison."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "verify":
        try:
            receipts = load_receipts(Path(args.path))
        except ExecutionError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1

        results = [verify_receipt(item) for item in receipts]
        all_valid = bool(results) and all(item["valid"] for item in results)
        output = {
            "valid": all_valid,
            "count": len(results),
            "results": results,
        }
        if args.json:
            print(json.dumps(output, sort_keys=True, allow_nan=False))
        else:
            status_label = "valid" if all_valid else "invalid"
            print(f"receipts: {status_label} ({len(results)} checked)")
            for index, result in enumerate(results):
                if not result["valid"]:
                    joined = "; ".join(result["reasons"])
                    print(f"  [{index}] invalid: {joined}")
        return 0 if all_valid else 1

    if args.command == "compare":
        try:
            expected = _load_single_receipt(Path(args.expected))
            actual = _load_single_receipt(Path(args.actual))
        except ExecutionError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1

        comparison = compare_receipts(expected, actual)
        ok = bool(
            comparison["expected_valid"]
            and comparison["actual_valid"]
            and comparison["matches"]
        )
        if args.json:
            print(json.dumps(comparison, sort_keys=True, allow_nan=False))
        else:
            status_label = "match" if ok else "mismatch"
            diffs = ", ".join(comparison["diffs"]) if comparison["diffs"] else "none"
            print(
                f"compare: {status_label} "
                f"(expected_valid={comparison['expected_valid']}, "
                f"actual_valid={comparison['actual_valid']}, "
                f"diffs={diffs})"
            )
        return 0 if ok else 1

    print("error: unsupported command", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
