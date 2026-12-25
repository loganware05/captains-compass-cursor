"""Offline HMAC-SHA256 approval attestation for Kernel K1 plans (issue #449).

This module creates and verifies detached HMAC-SHA256 attestations bound to an
exact ``IMPLEMENTATION_PLAN.md`` revision and Kernel K1 plan ID when the plan's
status is unambiguously ``APPROVED``.

Trust boundary:
- Strictly stdlib-only, offline, zero network calls, and zero file writes.
- HMAC-SHA256 verifies possession of a shared local Captain key (for example,
  loaded from an environment variable). It does **not** replace Git commit
  GPG/SSH signing or external PKI, and never mutates plan authority.
"""

from __future__ import annotations

import argparse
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
import unicodedata

from orchestrator.kernel.authority import (
    parse_plan_document,
    revision_hash,
    valid_id,
)

SCHEMA_VERSION = "northstar.approval_attestation.v1"
MIN_KEY_BYTES = 16

_SIGNATURE_PREFIX = "hmac-sha256:"
_SIGNATURE_RE = re.compile(r"hmac-sha256:[0-9a-f]{64}")
_REVISION_RE = re.compile(r"[0-9a-f]{16}")
_ENV_NAME_RE = re.compile(r"[A-Z_][A-Z0-9_]*")
# Control, format (including bidi overrides), surrogate, line/paragraph separators.
_UNSAFE_CATEGORIES = frozenset({"Cc", "Cf", "Cs", "Zl", "Zp"})
_MACOS_SYSTEM_SYMLINKS = frozenset({"/var", "/tmp", "/etc"})

_PAYLOAD_KEYS = (
    "schema_version",
    "plan_id",
    "plan_revision",
    "plan_state",
    "approved_by",
    "approved_at",
)
_REQUIRED_ATTESTATION_KEYS = (
    *_PAYLOAD_KEYS,
    "signature",
    "authority_mutation",
    "replaces_git_signing",
)
_ALLOWED_ATTESTATION_KEYS = frozenset(_REQUIRED_ATTESTATION_KEYS)


class AttestationError(ValueError):
    """Raised when an approval attestation cannot be created or inputs are unsafe."""


def _validate_secret_key(secret_key: Any) -> bytes:
    """Require raw bytes of at least MIN_KEY_BYTES without leaking key material."""
    if not isinstance(secret_key, bytes):
        raise AttestationError("secret_key must be bytes")
    if len(secret_key) < MIN_KEY_BYTES:
        raise AttestationError(
            f"secret_key must be at least {MIN_KEY_BYTES} bytes"
        )
    return secret_key


def _validate_plan_id(plan_id: Any, *, name: str = "plan_id") -> str:
    if not isinstance(plan_id, str) or not valid_id(plan_id):
        raise AttestationError(
            f"{name} must be a valid Kernel K1 plan identifier"
        )
    return plan_id


def _validate_single_line_text(name: str, value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        raise AttestationError(f"{name} must be non-empty single-line text")
    if any(unicodedata.category(char) in _UNSAFE_CATEGORIES for char in value):
        raise AttestationError(
            f"{name} must be single-line text without control or bidi characters"
        )
    return value


def _validate_approved_at(approved_at: str | None) -> str:
    if approved_at is None:
        return (
            datetime.now(timezone.utc)
            .replace(microsecond=0)
            .isoformat()
            .replace("+00:00", "Z")
        )
    return _validate_single_line_text("approved_at", approved_at)


def _canonical_bytes(payload: dict[str, Any]) -> bytes:
    return json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def _compute_signature(payload: dict[str, Any], secret_key: bytes) -> str:
    digest = hmac.new(
        secret_key,
        _canonical_bytes(payload),
        hashlib.sha256,
    ).hexdigest()
    return f"{_SIGNATURE_PREFIX}{digest}"


def _require_approved_plan(plan_text: Any, expected_plan_id: str) -> str:
    if not isinstance(plan_text, str):
        raise AttestationError("plan_text must be a string")
    parsed_id, parsed_state = parse_plan_document(plan_text)
    if parsed_id != expected_plan_id:
        raise AttestationError(
            "plan_text must declare a unique Plan ID matching plan_id"
        )
    if parsed_state != "APPROVED":
        raise AttestationError(
            "plan_text must declare an unambiguous Status of APPROVED"
        )
    return revision_hash(plan_text)


def create_approval_attestation(
    plan_text: str,
    plan_id: str,
    approved_by: str,
    secret_key: bytes,
    *,
    approved_at: str | None = None,
) -> dict[str, Any]:
    """Create a detached HMAC-SHA256 attestation for an APPROVED Kernel K1 plan.

    HMAC-SHA256 proves possession of the shared local key; it does not replace
    Git commit GPG/SSH signing or external PKI, and never mutates plan authority.
    """
    validated_key = _validate_secret_key(secret_key)
    validated_plan_id = _validate_plan_id(plan_id)
    validated_approved_by = _validate_single_line_text("approved_by", approved_by)
    validated_approved_at = _validate_approved_at(approved_at)
    plan_revision = _require_approved_plan(plan_text, validated_plan_id)

    payload: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "plan_id": validated_plan_id,
        "plan_revision": plan_revision,
        "plan_state": "APPROVED",
        "approved_by": validated_approved_by,
        "approved_at": validated_approved_at,
    }
    signature = _compute_signature(payload, validated_key)

    return {
        **payload,
        "signature": signature,
        "authority_mutation": False,
        "replaces_git_signing": False,
    }


def verify_approval_attestation(
    attestation: Any,
    plan_text: str,
    expected_plan_id: str,
    secret_key: Any,
) -> dict[str, Any]:
    """Verify an approval attestation without raising on malformed/tampered inputs.

    Returns a dictionary containing ``valid``, ``reasons``, ``plan_id``,
    ``plan_revision``, and ``replaces_git_signing`` (always ``False``).
    Never includes secret key material in the return value.
    """
    reasons: list[str] = []

    valid_key: bytes | None = None
    try:
        valid_key = _validate_secret_key(secret_key)
    except AttestationError as exc:
        reasons.append(str(exc))

    expected_id_ok = False
    try:
        _validate_plan_id(expected_plan_id, name="expected_plan_id")
        expected_id_ok = True
    except AttestationError as exc:
        reasons.append(str(exc))

    computed_revision: str | None = None
    if not isinstance(plan_text, str):
        reasons.append("plan_text must be a string")
    else:
        parsed_id, parsed_state = parse_plan_document(plan_text)
        if expected_id_ok:
            if parsed_id != expected_plan_id:
                reasons.append(
                    "plan_text Plan ID is missing, conflicting, or does not match expected_plan_id"
                )
        elif not parsed_id:
            reasons.append("plan_text Plan ID is missing or conflicting")
        if parsed_state != "APPROVED":
            reasons.append("plan_text Status must be unambiguously APPROVED")
        computed_revision = revision_hash(plan_text)

    if not isinstance(attestation, dict):
        reasons.append("attestation must be a dict")
        return {
            "valid": False,
            "reasons": reasons,
            "plan_id": None,
            "plan_revision": None,
            "replaces_git_signing": False,
        }

    observed_plan_id = (
        attestation.get("plan_id")
        if isinstance(attestation.get("plan_id"), str)
        else None
    )
    observed_plan_revision = (
        attestation.get("plan_revision")
        if isinstance(attestation.get("plan_revision"), str)
        else None
    )

    missing_keys = [key for key in _REQUIRED_ATTESTATION_KEYS if key not in attestation]
    for key in missing_keys:
        reasons.append(f"missing required field: {key}")

    unexpected_keys = sorted(
        key for key in attestation.keys() if not isinstance(key, str) or key not in _ALLOWED_ATTESTATION_KEYS
    )
    if unexpected_keys:
        reasons.append("attestation contains unexpected fields")

    if attestation.get("schema_version") != SCHEMA_VERSION:
        reasons.append(f"schema_version must be {SCHEMA_VERSION}")

    if attestation.get("plan_state") != "APPROVED":
        reasons.append("plan_state must be APPROVED")

    if attestation.get("authority_mutation") is not False:
        reasons.append("authority_mutation must be False")

    if attestation.get("replaces_git_signing") is not False:
        reasons.append("replaces_git_signing must be False")

    att_plan_id_ok = False
    try:
        att_plan_id = _validate_plan_id(attestation.get("plan_id"))
        if expected_id_ok and att_plan_id != expected_plan_id:
            reasons.append("attestation plan_id does not match expected_plan_id")
        else:
            att_plan_id_ok = True
    except AttestationError as exc:
        reasons.append(str(exc))

    att_revision = attestation.get("plan_revision")
    revision_format_ok = (
        isinstance(att_revision, str)
        and _REVISION_RE.fullmatch(att_revision) is not None
    )
    if not revision_format_ok:
        reasons.append("plan_revision must be 16 lowercase hex characters")
    elif computed_revision is not None and not hmac.compare_digest(
        att_revision, computed_revision
    ):
        reasons.append("plan_revision does not match plan_text")

    approved_by_ok = False
    try:
        _validate_single_line_text("approved_by", attestation.get("approved_by"))
        approved_by_ok = True
    except AttestationError as exc:
        reasons.append(str(exc))

    approved_at_ok = False
    try:
        _validate_single_line_text("approved_at", attestation.get("approved_at"))
        approved_at_ok = True
    except AttestationError as exc:
        reasons.append(str(exc))

    raw_signature = attestation.get("signature")
    signature_format_ok = (
        isinstance(raw_signature, str)
        and _SIGNATURE_RE.fullmatch(raw_signature) is not None
    )
    if not signature_format_ok:
        reasons.append("signature must match hmac-sha256:<64 lowercase hex>")

    if (
        valid_key is not None
        and not missing_keys
        and att_plan_id_ok
        and revision_format_ok
        and approved_by_ok
        and approved_at_ok
        and signature_format_ok
        and isinstance(attestation.get("schema_version"), str)
        and isinstance(attestation.get("plan_state"), str)
    ):
        payload: dict[str, Any] = {
            "schema_version": attestation["schema_version"],
            "plan_id": attestation["plan_id"],
            "plan_revision": attestation["plan_revision"],
            "plan_state": attestation["plan_state"],
            "approved_by": attestation["approved_by"],
            "approved_at": attestation["approved_at"],
        }
        try:
            expected_signature = _compute_signature(payload, valid_key)
        except (TypeError, ValueError):
            reasons.append("attestation payload is not strict finite JSON")
        else:
            if not hmac.compare_digest(raw_signature, expected_signature):
                reasons.append("signature mismatch")

    return {
        "valid": not reasons,
        "reasons": reasons,
        "plan_id": observed_plan_id,
        "plan_revision": observed_plan_revision,
        "replaces_git_signing": False,
    }


def _is_allowed_system_symlink(path: Path) -> bool:
    return sys.platform == "darwin" and str(path) in _MACOS_SYSTEM_SYMLINKS


def _reject_symlink_path(raw_path: str, *, label: str) -> Path:
    if not raw_path or "\x00" in raw_path:
        raise AttestationError(f"{label} path must be non-empty without null bytes")
    if raw_path.endswith(os.sep) or (os.altsep and raw_path.endswith(os.altsep)):
        raise AttestationError(f"{label} path must be a regular file")

    path = Path(raw_path)
    if path.is_symlink():
        raise AttestationError(f"{label} path must not be a symlink")

    raw_parts = path.parts
    if not raw_parts:
        raise AttestationError(f"{label} path must not be empty")

    if path.is_absolute():
        acc = Path(raw_parts[0])
        rest = raw_parts[1:]
    else:
        cwd_parts = Path(os.path.abspath(os.getcwd())).parts
        acc = Path(cwd_parts[0])
        for part in cwd_parts[1:]:
            acc = acc / part
            if acc.is_symlink() and not _is_allowed_system_symlink(acc):
                raise AttestationError(
                    f"{label} parent directory must not be a symlink"
                )
        rest = raw_parts

    # Inspect every raw parent component before any ".." collapse so
    # "symlink/../sibling" is always rejected without revealing targets.
    for part in rest[:-1]:
        if part in ("", "."):
            continue
        acc = acc / part
        if acc.is_symlink() and not _is_allowed_system_symlink(acc):
            raise AttestationError(
                f"{label} parent directory must not be a symlink"
            )

    return path


def _read_regular_utf8(raw_path: str, *, label: str) -> str:
    file_path = _reject_symlink_path(raw_path, label=label)

    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(str(file_path), flags)
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise AttestationError(f"{label} path must not be a symlink") from None
        if exc.errno == errno.ENOENT:
            raise AttestationError(f"{label} file not found") from None
        raise AttestationError(f"{label} file could not be opened") from None

    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise AttestationError(f"{label} path must be a regular file")
        with os.fdopen(fd, "r", encoding="utf-8") as handle:
            fd = -1
            return handle.read()
    except AttestationError:
        raise
    except (OSError, UnicodeDecodeError):
        raise AttestationError(f"{label} file could not be read as UTF-8") from None
    finally:
        if fd >= 0:
            os.close(fd)


def _reject_non_finite_json(value: str) -> Any:
    raise AttestationError(
        f"attestation contains non-finite numeric constant: {value}"
    )


def _reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for key, value in pairs:
        if key in obj:
            raise AttestationError("attestation JSON contains duplicate keys")
        obj[key] = value
    return obj


def _parse_attestation_json(raw_text: str) -> dict[str, Any]:
    try:
        obj = json.loads(
            raw_text,
            parse_constant=_reject_non_finite_json,
            object_pairs_hook=_reject_duplicate_json_keys,
        )
    except AttestationError:
        raise
    except json.JSONDecodeError:
        raise AttestationError("attestation file is not valid JSON") from None

    if not isinstance(obj, dict):
        raise AttestationError("attestation JSON must be an object")
    return obj


def _load_key_from_env(env_name: str) -> bytes:
    if not isinstance(env_name, str) or _ENV_NAME_RE.fullmatch(env_name) is None:
        raise AttestationError(
            "key environment variable name must match ^[A-Z_][A-Z0-9_]*$"
        )
    if env_name not in os.environ:
        raise AttestationError("key environment variable is not set")
    try:
        return os.environ[env_name].encode("utf-8")
    except UnicodeEncodeError:
        raise AttestationError(
            "key environment variable could not be UTF-8 encoded"
        ) from None


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python3 -m orchestrator.kernel.attestation",
        description=(
            "Offline verifier for HMAC-SHA256 NorthStar K1 approval attestations. "
            "Does not replace Git commit GPG/SSH signing or external PKI."
        ),
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    verify_parser = subparsers.add_parser(
        "verify",
        help="Verify a detached approval attestation against a plan file.",
    )
    verify_parser.add_argument(
        "--plan", required=True, help="Path to the plan markdown file."
    )
    verify_parser.add_argument(
        "--attestation", required=True, help="Path to the attestation JSON file."
    )
    verify_parser.add_argument(
        "--plan-id", required=True, help="Expected Kernel K1 plan identifier."
    )
    verify_parser.add_argument(
        "--key-env",
        required=True,
        help="Environment variable name holding the shared HMAC key.",
    )
    verify_parser.add_argument(
        "--json", action="store_true", help="Emit JSON verification output."
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Offline read-only CLI entrypoint for approval attestation verification."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command != "verify":
        print("error: unsupported command", file=sys.stderr)
        return 2

    try:
        secret_key = _load_key_from_env(args.key_env)
        plan_text = _read_regular_utf8(args.plan, label="plan")
        attestation_text = _read_regular_utf8(args.attestation, label="attestation")
        attestation = _parse_attestation_json(attestation_text)
    except AttestationError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    result = verify_approval_attestation(
        attestation,
        plan_text,
        args.plan_id,
        secret_key,
    )

    if args.json:
        print(json.dumps(result, sort_keys=True, allow_nan=False))
    else:
        status_label = "valid" if result["valid"] else "invalid"
        print(f"attestation: {status_label}")
        if not result["valid"]:
            for reason in result["reasons"]:
                print(f"  - {reason}")
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
