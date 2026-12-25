"""Symlink-safe offline domain manifest loader and policy audit CLI (issue #441).

Pure offline and read-only: performs zero network calls, zero filesystem writes,
and zero live execution. All audit reports carry ``locked_domain_authority_fields()``.
"""

from __future__ import annotations

import argparse
import errno
import html
import json
import os
import re
import stat
import sys
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

from orchestrator.domain_sdk.contract import (
    RISK_TIERS,
    DomainError,
    DomainPack,
    locked_domain_authority_fields,
    requires_k1_gate,
    validate_domain_id,
    validate_domain_pack,
    validate_single_line_text,
)

SCHEMA_VERSION = "northstar.domain_audit.v1"

_MACOS_SYSTEM_SYMLINKS = frozenset({"/var", "/tmp", "/etc"})
_ALLOWED_TOP_LEVEL_KEYS = frozenset({"domains", "schema_version", "notes"})
_ALLOWED_ENTRY_KEYS = frozenset(
    {
        "domain_id",
        "title",
        "risk_tier",
        "description",
        "requires_approval",
        "allows_external_effects",
        "capabilities",
        "enabled_by_default",
    }
)
_REQUIRED_ENTRY_KEYS = (
    "domain_id",
    "title",
    "risk_tier",
    "description",
    "requires_approval",
    "allows_external_effects",
)
_UNSAFE_DEFAULT_RISK_TIERS = frozenset({"high", "critical"})
_MAX_JSON_DEPTH = 16
_MAX_MANIFEST_BYTES = 2 * 1024 * 1024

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


def _is_credential_key(key: str) -> bool:
    normalized = re.sub(r"[\s-]+", "_", key.strip().lower())
    if normalized in {"auth", "pwd"}:
        return True
    return any(tok in normalized for tok in _CREDENTIAL_KEY_TOKENS)


def _reject_credential_keys(value: Any, *, context: str, _depth: int = 0) -> None:
    if _depth > _MAX_JSON_DEPTH:
        raise DomainError(f"{context} exceeds maximum nesting depth")
    if isinstance(value, dict):
        for key, nested in value.items():
            if not isinstance(key, str):
                raise DomainError(f"{context}: keys must be strings")
            if _is_credential_key(key):
                raise DomainError(f"{context}: credential-like key is forbidden")
            _reject_credential_keys(nested, context=f"{context}.field", _depth=_depth + 1)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _reject_credential_keys(item, context=f"{context}[{index}]", _depth=_depth + 1)


def _reject_non_finite_json(value: str) -> Any:
    raise DomainError(f"domain manifest contains non-finite numeric constant: {value}")


def _no_duplicate_keys_hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for key, value in pairs:
        if key in obj:
            raise DomainError("domain manifest contains duplicate JSON object key")
        obj[key] = value
    return obj


def _is_allowed_system_symlink(path: Path) -> bool:
    return sys.platform == "darwin" and str(path) in _MACOS_SYSTEM_SYMLINKS


def _reject_symlink_path(path: Path) -> None:
    raw_str = str(path)
    if "\x00" in raw_str:
        raise DomainError("domain manifest path must not contain null bytes")
    if not raw_str or not path.parts:
        raise DomainError("domain manifest path must not be empty")
    if raw_str != "/" and (
        raw_str.endswith(os.sep) or (os.altsep is not None and raw_str.endswith(os.altsep))
    ):
        raise DomainError("domain manifest path must be a regular file")
    if path.is_symlink():
        raise DomainError("domain manifest path must not be a symlink")

    raw_parts = path.parts
    if path.is_absolute():
        acc = Path(raw_parts[0])
        rest = raw_parts[1:]
    else:
        cwd_parts = Path(os.path.abspath(os.getcwd())).parts
        acc = Path(cwd_parts[0])
        for part in cwd_parts[1:]:
            acc = acc / part
            if acc.is_symlink() and not _is_allowed_system_symlink(acc):
                raise DomainError("domain manifest parent directory must not be a symlink")
        rest = raw_parts

    for part in rest[:-1]:
        if part in ("", "."):
            continue
        acc = acc / part
        if acc.is_symlink() and not _is_allowed_system_symlink(acc):
            raise DomainError("domain manifest parent directory must not be a symlink")

    final_part = rest[-1]
    if final_part not in ("", "."):
        final_path = acc / final_part
        if final_path.is_symlink():
            raise DomainError("domain manifest path must not be a symlink")


def _read_manifest_json(path: Path) -> dict[str, Any]:
    if not isinstance(path, (str, Path)):
        raise DomainError("domain manifest path must be a path")
    manifest_path = Path(path)
    _reject_symlink_path(manifest_path)

    flags = (
        os.O_RDONLY
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_NONBLOCK", 0)
    )
    try:
        fd = os.open(str(manifest_path), flags)
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise DomainError("domain manifest path must not be a symlink") from None
        if exc.errno == errno.ENOENT:
            raise DomainError("domain manifest file not found") from None
        raise DomainError("domain manifest file could not be opened") from None

    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise DomainError("domain manifest path must be a regular file")
        if st.st_size > _MAX_MANIFEST_BYTES:
            raise DomainError("domain manifest exceeds maximum allowed size")
        with os.fdopen(fd, "r", encoding="utf-8") as handle:
            fd = -1
            raw_text = handle.read(_MAX_MANIFEST_BYTES + 1)
        if len(raw_text.encode("utf-8")) > _MAX_MANIFEST_BYTES:
            raise DomainError("domain manifest exceeds maximum allowed size")
    except DomainError:
        raise
    except (OSError, UnicodeDecodeError):
        raise DomainError("domain manifest file could not be read as UTF-8") from None
    finally:
        if fd >= 0:
            os.close(fd)

    try:
        data = json.loads(
            raw_text,
            parse_constant=_reject_non_finite_json,
            object_pairs_hook=_no_duplicate_keys_hook,
        )
    except DomainError:
        raise
    except RecursionError:
        raise DomainError("domain manifest exceeds maximum nesting depth") from None
    except json.JSONDecodeError:
        raise DomainError("domain manifest is not valid JSON") from None

    if not isinstance(data, dict):
        raise DomainError("domain manifest root must be a JSON object")
    return data


def _validate_notes(notes: Any) -> None:
    if isinstance(notes, str):
        validate_single_line_text("notes", notes)
        return
    if isinstance(notes, list):
        for item in notes:
            validate_single_line_text("notes entry", item)
        return
    raise DomainError("notes must be a single-line string or list of single-line strings")


def _load_domain_manifest_raw(path: Path) -> tuple[list[DomainPack], list[str]]:
    data = _read_manifest_json(path)
    _reject_credential_keys(data, context="manifest")

    unknown_top = set(data) - _ALLOWED_TOP_LEVEL_KEYS
    if unknown_top:
        raise DomainError("domain manifest contains unknown top-level key")

    if "schema_version" in data:
        validate_single_line_text("schema_version", data["schema_version"])
    if "notes" in data:
        _validate_notes(data["notes"])

    if "domains" not in data or not isinstance(data["domains"], list):
        raise DomainError("domain manifest must contain a 'domains' list")

    packs: list[DomainPack] = []
    default_enabled_ids: list[str] = []
    seen_ids: set[str] = set()

    for index, item in enumerate(data["domains"]):
        ctx = f"domains[{index}]"
        if not isinstance(item, dict):
            raise DomainError(f"{ctx} must be a JSON object")

        unknown_entry = set(item) - _ALLOWED_ENTRY_KEYS
        if unknown_entry:
            raise DomainError(f"{ctx} contains unknown key")

        for req_key in _REQUIRED_ENTRY_KEYS:
            if req_key not in item:
                raise DomainError(f"{ctx}.{req_key} is required")

        enabled_by_default = item.get("enabled_by_default", False)
        if type(enabled_by_default) is not bool:
            raise DomainError(f"{ctx}.enabled_by_default must be a boolean")

        capabilities = item["capabilities"] if "capabilities" in item else {}
        pack = DomainPack(
            domain_id=item["domain_id"],
            title=item["title"],
            risk_tier=item["risk_tier"],
            description=item["description"],
            requires_approval=item["requires_approval"],
            allows_external_effects=item["allows_external_effects"],
            capabilities=capabilities,
        )
        if pack.domain_id in seen_ids:
            raise DomainError(f"duplicate domain_id: {pack.domain_id}")
        seen_ids.add(pack.domain_id)
        packs.append(pack)
        if enabled_by_default:
            default_enabled_ids.append(pack.domain_id)

    return packs, default_enabled_ids


def load_domain_manifest(path: Path) -> list[DomainPack]:
    """Load and strictly validate a read-only JSON domain manifest.

    Refuses symlinked manifest files and symlinked parent components (including
    ``symlink/../sibling``) without leaking target paths. Rejects entries with
    ``enabled_by_default: true`` when ``risk_tier`` is ``high``/``critical`` or
    ``allows_external_effects`` is ``true``.
    """
    packs, default_enabled_ids = _load_domain_manifest_raw(path)
    default_enabled = set(default_enabled_ids)
    for pack in packs:
        if pack.domain_id in default_enabled and (
            pack.risk_tier in _UNSAFE_DEFAULT_RISK_TIERS or pack.allows_external_effects
        ):
            raise DomainError(
                f"domain '{pack.domain_id}' may not set enabled_by_default=true "
                "for high/critical risk tiers or external-effect domains"
            )
    return packs


def audit_domain_packs(
    packs: list[DomainPack],
    *,
    enabled_by_default: Iterable[str] = (),
) -> dict[str, Any]:
    """Audit validated domain packs and report deterministic policy findings."""
    if isinstance(packs, (str, bytes, Mapping)) or not isinstance(packs, Iterable):
        raise DomainError("packs must be an iterable of DomainPack")
    if isinstance(enabled_by_default, (str, bytes, Mapping)) or not isinstance(
        enabled_by_default, Iterable
    ):
        raise DomainError("enabled_by_default must be an iterable of domain IDs")

    validated_packs: list[DomainPack] = []
    pack_by_id: dict[str, DomainPack] = {}
    for raw_pack in packs:
        pack = validate_domain_pack(raw_pack)
        if pack.domain_id in pack_by_id:
            raise DomainError(f"duplicate domain_id: {pack.domain_id}")
        pack_by_id[pack.domain_id] = pack
        validated_packs.append(pack)

    default_enabled_set: set[str] = set()
    for raw_id in enabled_by_default:
        default_enabled_set.add(validate_domain_id(raw_id))

    by_risk_tier: dict[str, int] = {tier: 0 for tier in RISK_TIERS}
    k1_gated_count = 0
    external_effects_count = 0
    for pack in validated_packs:
        by_risk_tier[pack.risk_tier] += 1
        if requires_k1_gate(pack):
            k1_gated_count += 1
        if pack.allows_external_effects:
            external_effects_count += 1

    findings: list[dict[str, str]] = []
    for domain_id in sorted(default_enabled_set):
        pack = pack_by_id.get(domain_id)
        if pack is None:
            findings.append(
                {
                    "severity": "error",
                    "code": "unknown_default_enabled_domain",
                    "domain_id": domain_id,
                    "message": f"enabled_by_default references unknown domain '{domain_id}'",
                }
            )
            continue
        if pack.risk_tier != "low" or pack.allows_external_effects or pack.requires_approval:
            reasons: list[str] = []
            if pack.risk_tier != "low":
                reasons.append(f"risk_tier={pack.risk_tier}")
            if pack.allows_external_effects:
                reasons.append("allows_external_effects=true")
            if pack.requires_approval:
                reasons.append("requires_approval=true")
            findings.append(
                {
                    "severity": "error",
                    "code": "unsafe_default_enablement",
                    "domain_id": domain_id,
                    "message": (
                        f"domain '{domain_id}' must not be enabled by default "
                        f"({', '.join(reasons)})"
                    ),
                }
            )

    domain_rows = [
        {
            "domain_id": pack.domain_id,
            "title": pack.title,
            "risk_tier": pack.risk_tier,
            "requires_approval": pack.requires_approval,
            "allows_external_effects": pack.allows_external_effects,
            "k1_gated": requires_k1_gate(pack),
            "enabled_by_default": pack.domain_id in default_enabled_set,
        }
        for pack in sorted(validated_packs, key=lambda p: p.domain_id)
    ]

    passed = not any(finding["severity"] == "error" for finding in findings)
    return {
        "schema_version": SCHEMA_VERSION,
        "total": len(validated_packs),
        "by_risk_tier": by_risk_tier,
        "k1_gated_count": k1_gated_count,
        "low_risk_count": by_risk_tier["low"],
        "external_effects_count": external_effects_count,
        "passed": passed,
        "findings": findings,
        "domains": domain_rows,
        **locked_domain_authority_fields(),
    }


def audit_domain_manifest(path: Path) -> dict[str, Any]:
    """Load a domain manifest safely and audit it including ``enabled_by_default`` entries.

    Still rejects symlink violations, credential-like keys, malformed JSON,
    duplicate IDs, and forbidden authority flags before producing a report.
    """
    packs, default_enabled_ids = _load_domain_manifest_raw(path)
    return audit_domain_packs(packs, enabled_by_default=default_enabled_ids)


def _esc_md(value: Any) -> str:
    text = str(value if value is not None else "")
    text = (
        text.replace("\r", " ")
        .replace("\n", " ")
        .replace("\u2028", " ")
        .replace("\u2029", " ")
    )
    return (
        html.escape(text, quote=True)
        .replace("[", "&#91;")
        .replace("]", "&#93;")
        .replace("(", "&#40;")
        .replace(")", "&#41;")
        .replace("|", "&#124;")
        .replace("*", "&#42;")
        .replace("_", "&#95;")
        .replace("`", "&#96;")
    )


def render_domain_audit_markdown(report: dict[str, Any]) -> str:
    """Render a domain policy audit report as escaped Markdown."""
    by_tier = report.get("by_risk_tier") or {}
    domains = report.get("domains") or []
    findings = report.get("findings") or []
    locks = locked_domain_authority_fields()
    passed_label = "PASSED" if bool(report.get("passed", False)) else "FAILED"

    tier_summary = " · ".join(
        f"{_esc_md(tier)}={int(by_tier.get(tier, 0))}" for tier in RISK_TIERS
    )
    lock_summary = ", ".join(
        f"`{_esc_md(key)}={str(bool(report.get(key, default))).lower()}`"
        for key, default in locks.items()
    )

    lines = [
        "# Domain Manifest Policy Audit",
        "",
        f"- Schema: `{_esc_md(report.get('schema_version'))}`",
        f"- Result: **{passed_label}**",
        f"- Authority locks: {lock_summary}",
        "",
        "## Summary",
        "",
        (
            f"total={int(report.get('total', 0))} · "
            f"k1_gated={int(report.get('k1_gated_count', 0))} · "
            f"low_risk={int(report.get('low_risk_count', 0))} · "
            f"external_effects={int(report.get('external_effects_count', 0))} · "
            f"{tier_summary}"
        ),
        "",
        "## Domains",
        "",
    ]

    if domains:
        lines.extend(
            [
                "| Domain ID | Title | Risk Tier | Approval | External Effects | K1 Gated | Default Enabled |",
                "| --- | --- | --- | --- | --- | --- | --- |",
            ]
        )
        for row in domains:
            lines.append(
                f"| {_esc_md(row.get('domain_id'))} "
                f"| {_esc_md(row.get('title'))} "
                f"| {_esc_md(row.get('risk_tier'))} "
                f"| {_esc_md(bool(row.get('requires_approval', False))).lower()} "
                f"| {_esc_md(bool(row.get('allows_external_effects', False))).lower()} "
                f"| {_esc_md(bool(row.get('k1_gated', False))).lower()} "
                f"| {_esc_md(bool(row.get('enabled_by_default', False))).lower()} |"
            )
    else:
        lines.append("No domains declared.")

    lines.extend(["", "## Findings", ""])
    if findings:
        lines.extend(
            [
                "| Severity | Code | Domain ID | Message |",
                "| --- | --- | --- | --- |",
            ]
        )
        for finding in findings:
            lines.append(
                f"| {_esc_md(finding.get('severity'))} "
                f"| {_esc_md(finding.get('code'))} "
                f"| {_esc_md(finding.get('domain_id'))} "
                f"| {_esc_md(finding.get('message'))} |"
            )
    else:
        lines.append("No policy findings.")

    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="python3 -m orchestrator.domain_sdk.manifest",
        description="Read-only domain manifest loader and policy audit.",
    )
    parser.add_argument(
        "--manifest",
        required=True,
        help="Path to domain manifest JSON",
    )
    parser.add_argument(
        "--format",
        choices=("markdown", "json"),
        default="markdown",
        help="Output format (default: markdown)",
    )

    args = parser.parse_args(argv)
    try:
        report = audit_domain_manifest(Path(args.manifest))
    except DomainError as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(2)

    if args.format == "json":
        print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
    else:
        print(render_domain_audit_markdown(report), end="")

    if not report["passed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
