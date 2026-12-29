"""Schema and strict validation for NorthStar's model experiment registry (#466).

This module defines read-only, immutable registry structures and fail-closed
validators. It enforces a write-only credential posture (environment variable
names only, never values) and never authorizes automatic promotion or provider
substitution.
"""

from __future__ import annotations

import datetime as _dt
import math
import re
from dataclasses import dataclass
from typing import Any

SCHEMA_VERSION = "northstar.model_registry.v1"

ALLOWED_ROLES: tuple[str, ...] = ("primary", "challenger", "shadow", "retired")
ALLOWED_PROVIDERS: tuple[str, ...] = ("cursor", "antigravity", "codex", "local")
ALLOWED_TASK_CLASSES: tuple[str, ...] = (
    "coding",
    "review",
    "execution",
    "decision",
    "helper",
)

_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$")
_ENV_KEY_NAME_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")
_CONTROL_CHAR_RE = re.compile(r"[\x00-\x1f\x7f]")

_SECRET_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{4,}"),
    re.compile(r"(?<![A-Za-z0-9])gh[pousr]_[A-Za-z0-9_]{4,}"),
    re.compile(r"(?<![A-Za-z0-9])github_pat_[A-Za-z0-9_]{8,}"),
    re.compile(r"(?<![A-Za-z0-9])AIza[0-9A-Za-z_-]{16,}"),
    re.compile(r"(?<![A-Za-z0-9])AKIA[0-9A-Z]{16}"),
    re.compile(r"(?<![A-Za-z0-9])xox[baprs]-[A-Za-z0-9-]{6,}"),
    re.compile(
        r"(?i)\b(?:api[_-]?key|access[_-]?token|refresh[_-]?token|auth[_-]?token"
        r"|secret[_-]?key|client[_-]?secret|private[_-]?key|password|passwd|token)"
        r"\s*[:=]\s*\S+"
    ),
    re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{4,}"),
    re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----"),
)

_ALLOWED_ENTRY_KEYS = frozenset(
    {
        "model_id",
        "provider",
        "role",
        "task_classes",
        "effort_tiers",
        "max_quota_pct",
        "env_key_names",
        "notes",
        "added_at",
    }
)
_ALLOWED_CATALOG_KEYS = frozenset({"schema_version", "entries", "notes"})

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


class ModelRegistryError(ValueError):
    """Raised when a model registry entry, catalog, or comparison input is invalid."""


def locked_registry_fields() -> dict[str, bool]:
    """Return locked governance invariants for all registry operations."""
    return {
        "auto_promote": False,
        "authority_mutation": False,
        "auto_substituted_provider": False,
    }


def _is_credential_key(key: str) -> bool:
    normalized = re.sub(r"[\s-]+", "_", key.strip().lower())
    if normalized == "env_key_names":
        return False
    if normalized in {"auth", "pwd"}:
        return True
    return any(tok in normalized for tok in _CREDENTIAL_KEY_TOKENS)


def reject_credential_keys(value: Any, *, context: str) -> None:
    """Reject credential-like object keys anywhere in a JSON structure."""
    if isinstance(value, dict):
        for key, nested in value.items():
            if not isinstance(key, str):
                raise ModelRegistryError(f"{context}: keys must be strings")
            if _is_credential_key(key):
                raise ModelRegistryError(
                    f"{context}: credential-like key is forbidden"
                )
            reject_credential_keys(nested, context=f"{context}.field")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            reject_credential_keys(item, context=f"{context}[{index}]")


def _reject_control_chars(value: str, *, context: str) -> None:
    if _CONTROL_CHAR_RE.search(value):
        raise ModelRegistryError(f"{context} must not contain control characters")


def _reject_secret_text(value: str, *, context: str) -> None:
    for pattern in _SECRET_PATTERNS:
        if pattern.search(value):
            raise ModelRegistryError(
                f"{context} must not contain secret-like values"
            )


def _validate_safe_id(value: Any, *, context: str) -> str:
    if not isinstance(value, str) or not value:
        raise ModelRegistryError(f"{context} must be a non-empty string")
    _reject_control_chars(value, context=context)
    _reject_secret_text(value, context=context)
    if not _SAFE_ID_RE.fullmatch(value):
        raise ModelRegistryError(
            f"{context} must match ^[A-Za-z0-9][A-Za-z0-9._:/-]{{0,127}}$"
        )
    return value


def _validate_text(value: Any, *, context: str, max_len: int = 500) -> str:
    if not isinstance(value, str):
        raise ModelRegistryError(f"{context} must be a string")
    _reject_control_chars(value, context=context)
    _reject_secret_text(value, context=context)
    if len(value) > max_len:
        raise ModelRegistryError(f"{context} exceeds maximum length of {max_len}")
    return value


def _validate_provider(value: Any, *, context: str) -> str:
    if not isinstance(value, str) or not value:
        raise ModelRegistryError(f"{context} must be a non-empty string")
    _reject_control_chars(value, context=context)
    _reject_secret_text(value, context=context)
    if value not in ALLOWED_PROVIDERS:
        raise ModelRegistryError(
            f"{context} must be one of: {', '.join(ALLOWED_PROVIDERS)}"
        )
    return value


def _validate_role(value: Any, *, context: str) -> str:
    if not isinstance(value, str) or not value:
        raise ModelRegistryError(f"{context} must be a non-empty string")
    _reject_control_chars(value, context=context)
    _reject_secret_text(value, context=context)
    if value not in ALLOWED_ROLES:
        raise ModelRegistryError(
            f"{context} must be one of: {', '.join(ALLOWED_ROLES)}"
        )
    return value


def _validate_task_class_name(value: Any, *, context: str) -> str:
    if not isinstance(value, str) or not value:
        raise ModelRegistryError(f"{context} must be a non-empty string")
    _reject_control_chars(value, context=context)
    _reject_secret_text(value, context=context)
    if value not in ALLOWED_TASK_CLASSES:
        raise ModelRegistryError(
            f"{context} must be one of: {', '.join(ALLOWED_TASK_CLASSES)}"
        )
    return value


def _validate_added_at(value: Any, *, context: str) -> str:
    text = _validate_text(value, context=context, max_len=64)
    if not text:
        return text
    try:
        if "T" in text or "t" in text or " " in text:
            _dt.datetime.fromisoformat(text)
        else:
            _dt.date.fromisoformat(text)
    except ValueError:
        raise ModelRegistryError(
            f"{context} must be empty or a valid ISO-8601 date/datetime"
        ) from None
    return text


def _validate_max_quota_pct(
    value: Any, *, provider: str, context: str
) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ModelRegistryError(
            f"{context} must be a finite number in (0, 100] or null"
            + (" for local" if provider == "local" else "")
        )
    number = float(value)
    if not math.isfinite(number) or not (0.0 < number <= 100.0):
        raise ModelRegistryError(
            f"{context} must be a finite number in (0, 100]"
        )
    return number


def _validate_env_key_names(value: Any, *, context: str) -> tuple[str, ...]:
    if not isinstance(value, tuple):
        raise ModelRegistryError(f"{context} must be a tuple of env var names")
    seen: set[str] = set()
    for idx, name in enumerate(value):
        item_ctx = f"{context}[{idx}]"
        if not isinstance(name, str) or not name:
            raise ModelRegistryError(f"{item_ctx} must be a non-empty string")
        _reject_control_chars(name, context=item_ctx)
        _reject_secret_text(name, context=item_ctx)
        if not _ENV_KEY_NAME_RE.fullmatch(name):
            raise ModelRegistryError(
                f"{item_ctx} must match ^[A-Z][A-Z0-9_]*$ (env var name only)"
            )
        if name in seen:
            raise ModelRegistryError(f"{context} contains duplicate name: {name}")
        seen.add(name)
    return value


@dataclass(frozen=True)
class ModelEntry:
    """Immutable model registry entry. Never holds credential values."""

    model_id: str
    provider: str
    role: str
    task_classes: tuple[str, ...]
    effort_tiers: tuple[str, ...] = ()
    max_quota_pct: float | None = None
    env_key_names: tuple[str, ...] = ()
    notes: str = ""
    added_at: str = ""

    def __post_init__(self) -> None:
        validate_entry(self)


@dataclass(frozen=True)
class ModelCatalog:
    """Immutable validated collection of model registry entries."""

    schema_version: str = SCHEMA_VERSION
    entries: tuple[ModelEntry, ...] = ()
    notes: str = ""

    def __post_init__(self) -> None:
        validate_catalog(self)


def validate_entry(entry: ModelEntry, *, context: str = "entry") -> ModelEntry:
    """Validate a single :class:`ModelEntry` and return it."""
    if not isinstance(entry, ModelEntry):
        raise ModelRegistryError(f"{context} must be a ModelEntry")

    _validate_safe_id(entry.model_id, context=f"{context}.model_id")
    provider = _validate_provider(entry.provider, context=f"{context}.provider")
    _validate_role(entry.role, context=f"{context}.role")

    if not isinstance(entry.task_classes, tuple) or not entry.task_classes:
        raise ModelRegistryError(
            f"{context}.task_classes must be a non-empty tuple"
        )
    seen_tasks: set[str] = set()
    for idx, task_class in enumerate(entry.task_classes):
        tc = _validate_task_class_name(
            task_class, context=f"{context}.task_classes[{idx}]"
        )
        if tc in seen_tasks:
            raise ModelRegistryError(
                f"{context}.task_classes contains duplicate value: {tc}"
            )
        seen_tasks.add(tc)

    if not isinstance(entry.effort_tiers, tuple):
        raise ModelRegistryError(f"{context}.effort_tiers must be a tuple")
    seen_efforts: set[str] = set()
    for idx, tier in enumerate(entry.effort_tiers):
        validated_tier = _validate_safe_id(
            tier, context=f"{context}.effort_tiers[{idx}]"
        )
        if validated_tier in seen_efforts:
            raise ModelRegistryError(
                f"{context}.effort_tiers contains duplicate value: {validated_tier}"
            )
        seen_efforts.add(validated_tier)

    _validate_max_quota_pct(
        entry.max_quota_pct, provider=provider, context=f"{context}.max_quota_pct"
    )
    _validate_env_key_names(
        entry.env_key_names, context=f"{context}.env_key_names"
    )
    _validate_text(entry.notes, context=f"{context}.notes")
    _validate_added_at(entry.added_at, context=f"{context}.added_at")
    return entry


def validate_catalog(catalog: ModelCatalog) -> ModelCatalog:
    """Validate a :class:`ModelCatalog` including uniqueness constraints."""
    if not isinstance(catalog, ModelCatalog):
        raise ModelRegistryError("catalog must be a ModelCatalog")

    _validate_safe_id(catalog.schema_version, context="catalog.schema_version")
    if catalog.schema_version != SCHEMA_VERSION:
        raise ModelRegistryError(
            f"catalog.schema_version must be {SCHEMA_VERSION!r}"
        )
    _validate_text(catalog.notes, context="catalog.notes")

    if not isinstance(catalog.entries, tuple):
        raise ModelRegistryError("catalog.entries must be a tuple")

    seen_models: set[tuple[str, str]] = set()
    seen_primaries: set[tuple[str, str]] = set()

    for idx, entry in enumerate(catalog.entries):
        validate_entry(entry, context=f"entries[{idx}]")
        model_key = (entry.provider, entry.model_id)
        if model_key in seen_models:
            raise ModelRegistryError(
                f"duplicate model entry for ({entry.provider}, {entry.model_id})"
            )
        seen_models.add(model_key)

        if entry.role == "primary":
            for task_class in entry.task_classes:
                primary_key = (entry.provider, task_class)
                if primary_key in seen_primaries:
                    raise ModelRegistryError(
                        "duplicate active primary entry for "
                        f"({entry.provider}, {task_class})"
                    )
                seen_primaries.add(primary_key)

    return catalog


def _as_string_tuple(value: Any, *, context: str) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise ModelRegistryError(f"{context} must be a JSON array")
    for idx, item in enumerate(value):
        if not isinstance(item, str):
            raise ModelRegistryError(f"{context}[{idx}] must be a string")
    return tuple(value)


def entry_from_dict(data: Any, *, context: str = "entry") -> ModelEntry:
    """Build and validate a :class:`ModelEntry` from a JSON-decoded dict."""
    if not isinstance(data, dict):
        raise ModelRegistryError(f"{context} must be a JSON object")
    unknown = sorted(set(data) - _ALLOWED_ENTRY_KEYS)
    if unknown:
        raise ModelRegistryError(
            f"{context} contains unsupported fields: {', '.join(unknown)}"
        )

    for required in ("model_id", "provider", "role", "task_classes"):
        if required not in data:
            raise ModelRegistryError(f"{context}.{required} is required")

    task_classes = _as_string_tuple(
        data["task_classes"], context=f"{context}.task_classes"
    )
    effort_tiers = (
        _as_string_tuple(data["effort_tiers"], context=f"{context}.effort_tiers")
        if "effort_tiers" in data
        else ()
    )
    env_key_names = (
        _as_string_tuple(data["env_key_names"], context=f"{context}.env_key_names")
        if "env_key_names" in data
        else ()
    )
    max_quota_pct = data.get("max_quota_pct")
    if isinstance(max_quota_pct, bool):
        raise ModelRegistryError(f"{context}.max_quota_pct must not be a boolean")
    if isinstance(max_quota_pct, int):
        max_quota_pct = float(max_quota_pct)

    return ModelEntry(
        model_id=data["model_id"],
        provider=data["provider"],
        role=data["role"],
        task_classes=task_classes,
        effort_tiers=effort_tiers,
        max_quota_pct=max_quota_pct,
        env_key_names=env_key_names,
        notes=data.get("notes", ""),
        added_at=data.get("added_at", ""),
    )


def entry_to_dict(entry: ModelEntry) -> dict[str, Any]:
    """Serialize a validated :class:`ModelEntry` to a JSON-safe dict."""
    validate_entry(entry)
    return {
        "model_id": entry.model_id,
        "provider": entry.provider,
        "role": entry.role,
        "task_classes": list(entry.task_classes),
        "effort_tiers": list(entry.effort_tiers),
        "max_quota_pct": entry.max_quota_pct,
        "env_key_names": list(entry.env_key_names),
        "notes": entry.notes,
        "added_at": entry.added_at,
    }


def catalog_from_dict(data: Any) -> ModelCatalog:
    """Build and validate a :class:`ModelCatalog` from a JSON-decoded dict."""
    if not isinstance(data, dict):
        raise ModelRegistryError("catalog root must be a JSON object")
    reject_credential_keys(data, context="catalog")

    unknown = sorted(set(data) - _ALLOWED_CATALOG_KEYS)
    if unknown:
        raise ModelRegistryError(
            f"catalog contains unsupported fields: {', '.join(unknown)}"
        )

    entries_raw = data.get("entries")
    if not isinstance(entries_raw, list):
        raise ModelRegistryError("catalog must contain an 'entries' list")

    entries = tuple(
        entry_from_dict(item, context=f"entries[{idx}]")
        for idx, item in enumerate(entries_raw)
    )
    schema_version = data.get("schema_version", SCHEMA_VERSION)
    notes = data.get("notes", "")
    return ModelCatalog(
        schema_version=schema_version,
        entries=entries,
        notes=notes,
    )


def catalog_to_dict(catalog: ModelCatalog) -> dict[str, Any]:
    """Serialize a validated :class:`ModelCatalog` to a JSON-safe dict."""
    validate_catalog(catalog)
    return {
        "schema_version": catalog.schema_version,
        "notes": catalog.notes,
        "entries": [entry_to_dict(entry) for entry in catalog.entries],
    }
