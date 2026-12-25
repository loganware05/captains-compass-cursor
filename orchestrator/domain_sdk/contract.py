"""Offline contract for non-engineering domain adapters (issue #433).

Nothing in this package performs network calls, filesystem writes, or live
execution. High-risk domains and domains that declare external effects are
gated on Kernel K1 approval before planning.
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Protocol, runtime_checkable

RISK_TIERS: tuple[str, ...] = ("low", "medium", "high", "critical")
_HIGH_RISK_TIERS = frozenset({"high", "critical"})

_DOMAIN_ID_RE = re.compile(r"[a-z0-9][a-z0-9-]{0,63}", re.ASCII)
_ACTION_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,63}", re.ASCII)
# Control, format (including bidi overrides), surrogate, line and paragraph separators.
_UNSAFE_CATEGORIES = frozenset({"Cc", "Cf", "Cs", "Zl", "Zp"})

# Authority flags that may never claim truth in packs, capabilities, or outputs.
FORBIDDEN_AUTHORITY_KEYS: frozenset[str] = frozenset(
    {
        "auto_execute_live",
        "bypass_captain_gate",
        "authority_mutation",
        "approved_for_execution",
        "auto_executed",
        "bypassed_captain_gate",
    }
)

_MAX_NESTING_DEPTH = 8


class DomainError(ValueError):
    """Invalid domain pack, adapter contract violation, or unsafe capability."""


def locked_domain_authority_fields() -> dict[str, bool]:
    """Return a fresh copy of the authority claims this package may never make."""
    return {
        "authority_mutation": False,
        "auto_executed": False,
        "bypassed_captain_gate": False,
        "approved_for_execution": False,
    }


def validate_domain_id(value: Any) -> str:
    """Return a valid lowercase ASCII domain ID unchanged, or raise ``DomainError``."""
    if not isinstance(value, str) or not _DOMAIN_ID_RE.fullmatch(value):
        raise DomainError(
            "domain_id must match ^[a-z0-9][a-z0-9-]{0,63}$ without spaces or control characters"
        )
    return value


def validate_action(value: Any) -> str:
    """Return a valid action identifier unchanged, or raise ``DomainError``."""
    if not isinstance(value, str) or not _ACTION_RE.fullmatch(value):
        raise DomainError(
            "action must be a safe ASCII identifier without spaces, slashes, or control characters"
        )
    return value


def validate_single_line_text(name: str, value: Any) -> str:
    """Return non-empty single-line text without control/bidi characters, or raise."""
    if not isinstance(value, str) or not value.strip():
        raise DomainError(f"{name} must be non-empty text")
    if any(unicodedata.category(char) in _UNSAFE_CATEGORIES for char in value):
        raise DomainError(f"{name} must be a single line without control characters")
    return value


def assert_no_forbidden_authority_flags(
    mapping: Any,
    *,
    where: str = "mapping",
    _depth: int = 0,
    _seen: set[int] | None = None,
) -> None:
    """Reject mappings that set any forbidden authority key to anything other than ``False``."""
    if not isinstance(mapping, Mapping):
        raise DomainError(f"{where} must be a mapping")
    if _depth > _MAX_NESTING_DEPTH:
        raise DomainError(f"{where} exceeds maximum nesting depth")
    seen = set() if _seen is None else _seen
    obj_id = id(mapping)
    if obj_id in seen:
        raise DomainError(f"{where} must not contain cyclic references")
    seen.add(obj_id)
    try:
        for key, value in mapping.items():
            if isinstance(key, str) and key in FORBIDDEN_AUTHORITY_KEYS and value is not False:
                raise DomainError(f"{where} may not set forbidden authority flag: {key}")
            if isinstance(value, Mapping):
                assert_no_forbidden_authority_flags(
                    value, where=where, _depth=_depth + 1, _seen=seen
                )
            elif isinstance(value, (list, tuple)):
                _scan_sequence_flags(value, where=where, _depth=_depth + 1, _seen=seen)
    finally:
        seen.discard(obj_id)


def _scan_sequence_flags(
    seq: list[Any] | tuple[Any, ...],
    *,
    where: str,
    _depth: int,
    _seen: set[int],
) -> None:
    if _depth > _MAX_NESTING_DEPTH:
        raise DomainError(f"{where} exceeds maximum nesting depth")
    obj_id = id(seq)
    if obj_id in _seen:
        raise DomainError(f"{where} must not contain cyclic references")
    _seen.add(obj_id)
    try:
        for item in seq:
            if isinstance(item, Mapping):
                assert_no_forbidden_authority_flags(
                    item, where=where, _depth=_depth + 1, _seen=_seen
                )
            elif isinstance(item, (list, tuple)):
                _scan_sequence_flags(item, where=where, _depth=_depth + 1, _seen=_seen)
    finally:
        _seen.discard(obj_id)


def _freeze_value(value: Any, *, where: str, _depth: int = 0, _seen: set[int] | None = None) -> Any:
    """Validate and convert a JSON-like value into an immutable structure."""
    if _depth > _MAX_NESTING_DEPTH:
        raise DomainError(f"{where} exceeds maximum nesting depth")
    if value is None or isinstance(value, bool) or isinstance(value, int):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise DomainError(f"{where} must not contain non-finite floats")
        return value
    if isinstance(value, str):
        if any(unicodedata.category(char) in _UNSAFE_CATEGORIES for char in value):
            raise DomainError(f"{where} strings must not contain control characters")
        return value
    seen = set() if _seen is None else _seen
    obj_id = id(value)
    if obj_id in seen:
        raise DomainError(f"{where} must not contain cyclic references")
    seen.add(obj_id)
    try:
        if isinstance(value, Mapping):
            frozen: dict[str, Any] = {}
            for key, item in value.items():
                validate_single_line_text(f"{where} key", key)
                if key in FORBIDDEN_AUTHORITY_KEYS and item is not False:
                    raise DomainError(f"{where} may not set forbidden authority flag: {key}")
                frozen[key] = _freeze_value(item, where=where, _depth=_depth + 1, _seen=seen)
            return MappingProxyType(frozen)
        if isinstance(value, (list, tuple)):
            return tuple(
                _freeze_value(item, where=where, _depth=_depth + 1, _seen=seen)
                for item in value
            )
    finally:
        seen.discard(obj_id)
    raise DomainError(f"{where} contains unsupported value type: {type(value).__name__}")


def thaw_mapping(mapping: Mapping[str, Any]) -> dict[str, Any]:
    """Return a plain nested dict/list copy of a frozen capability mapping."""
    result: dict[str, Any] = {}
    for key, value in mapping.items():
        if isinstance(value, Mapping):
            result[key] = thaw_mapping(value)
        elif isinstance(value, (list, tuple)):
            result[key] = [_thaw_item(item) for item in value]
        else:
            result[key] = value
    return result


def _thaw_item(value: Any) -> Any:
    if isinstance(value, Mapping):
        return thaw_mapping(value)
    if isinstance(value, (list, tuple)):
        return [_thaw_item(item) for item in value]
    return value


def validate_capabilities(capabilities: Any, *, where: str = "capabilities") -> MappingProxyType[str, Any]:
    """Validate and freeze a domain capabilities mapping."""
    if not isinstance(capabilities, Mapping):
        raise DomainError(f"{where} must be a mapping")
    frozen = _freeze_value(capabilities, where=where)
    assert_no_forbidden_authority_flags(frozen, where=where)
    return frozen


def requires_k1_gate(pack: DomainPack) -> bool:
    """Return True when the domain pack must pass Kernel K1 approval before planning."""
    return (
        pack.requires_approval
        or pack.allows_external_effects
        or pack.risk_tier in _HIGH_RISK_TIERS
    )


@dataclass(frozen=True)
class DomainPack:
    """Immutable metadata and safety invariants for a non-engineering domain."""

    domain_id: str
    title: str
    risk_tier: str
    description: str
    requires_approval: bool
    allows_external_effects: bool
    capabilities: dict[str, Any]

    def __post_init__(self) -> None:
        validate_domain_id(self.domain_id)
        validate_single_line_text("title", self.title)
        validate_single_line_text("description", self.description)
        if not isinstance(self.risk_tier, str) or self.risk_tier not in RISK_TIERS:
            raise DomainError(f"risk_tier must be one of: {', '.join(RISK_TIERS)}")
        for field_name in ("requires_approval", "allows_external_effects"):
            if type(getattr(self, field_name)) is not bool:
                raise DomainError(f"{field_name} must be a boolean")
        if (
            self.risk_tier in _HIGH_RISK_TIERS or self.allows_external_effects
        ) and not self.requires_approval:
            raise DomainError(
                "high/critical risk tiers and external-effect domains must set requires_approval=True"
            )
        frozen_caps = validate_capabilities(self.capabilities, where="capabilities")
        object.__setattr__(self, "capabilities", frozen_caps)


def validate_domain_pack(pack: Any) -> DomainPack:
    """Re-validate an existing ``DomainPack`` instance into a fresh immutable pack."""
    if not isinstance(pack, DomainPack):
        raise DomainError("adapter.pack must be a DomainPack")
    return DomainPack(
        domain_id=pack.domain_id,
        title=pack.title,
        risk_tier=pack.risk_tier,
        description=pack.description,
        requires_approval=pack.requires_approval,
        allows_external_effects=pack.allows_external_effects,
        capabilities=thaw_mapping(pack.capabilities)
        if isinstance(pack.capabilities, Mapping)
        else pack.capabilities,
    )


@runtime_checkable
class DomainAdapter(Protocol):
    """Offline planning and evidence-validation surface for one domain."""

    pack: DomainPack

    def capabilities(self) -> dict[str, Any]:
        ...

    def plan(self, objective: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        ...

    def validate_evidence(self, artifact: dict[str, Any]) -> dict[str, Any]:
        ...
