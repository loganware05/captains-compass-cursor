"""Catalog defaults, symlink-safe loader, filtering, and env presence checks (#466)."""

from __future__ import annotations

import errno
import json
import os
import stat
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from orchestrator.model_registry.schema import (
    ALLOWED_PROVIDERS,
    ALLOWED_ROLES,
    ALLOWED_TASK_CLASSES,
    SCHEMA_VERSION,
    ModelCatalog,
    ModelEntry,
    ModelRegistryError,
    catalog_from_dict,
    validate_catalog,
    validate_entry,
)
from orchestrator.route.providers import (
    ANTIGRAVITY,
    CODEX,
    CURSOR,
    MODEL_ASTRA,
    MODEL_HELIUM,
    MODEL_OPUS,
)

_MACOS_SYSTEM_SYMLINKS = frozenset({"/var", "/tmp", "/etc"})


def default_catalog() -> ModelCatalog:
    """Return the ADR-126 seed catalog without modifying routing defaults."""
    return ModelCatalog(
        schema_version=SCHEMA_VERSION,
        notes=(
            "ADR-126 seed catalog (claude-opus-5-6, gemini-helium, gpt-6.3-astra). "
            "Read-only reference; auto_promote is locked false."
        ),
        entries=(
            ModelEntry(
                model_id=MODEL_OPUS,
                provider=CURSOR,
                role="primary",
                task_classes=("coding", "review"),
                effort_tiers=("medium", "high"),
                max_quota_pct=100.0,
                env_key_names=(),
                notes="ADR-126 default primary model for bounded coding and review.",
                added_at="2026-12-24",
            ),
            ModelEntry(
                model_id=MODEL_HELIUM,
                provider=ANTIGRAVITY,
                role="primary",
                task_classes=("execution",),
                effort_tiers=("low", "medium", "high"),
                max_quota_pct=100.0,
                env_key_names=(),
                notes="ADR-126 default primary model for scripted validation and execution.",
                added_at="2026-12-24",
            ),
            ModelEntry(
                model_id=MODEL_ASTRA,
                provider=CODEX,
                role="primary",
                task_classes=("decision",),
                effort_tiers=("medium", "high"),
                max_quota_pct=78.0,
                env_key_names=(),
                notes=(
                    "ADR-126 default primary model for decisions; "
                    "78% cap preserves 20% reserve plus 2% early stop."
                ),
                added_at="2026-12-24",
            ),
        ),
    )


def _is_allowed_system_symlink(path: Path) -> bool:
    return sys.platform == "darwin" and str(path) in _MACOS_SYSTEM_SYMLINKS


def _reject_symlink_path(path: Path) -> None:
    if "\x00" in str(path):
        raise ModelRegistryError("catalog path must not contain null bytes")
    if path.is_symlink():
        raise ModelRegistryError("catalog path must not be a symlink")

    raw_parts = path.parts
    if not raw_parts:
        raise ModelRegistryError("catalog path must not be empty")

    if path.is_absolute():
        acc = Path(raw_parts[0])
        rest = raw_parts[1:]
    else:
        cwd_parts = Path(os.path.abspath(os.getcwd())).parts
        acc = Path(cwd_parts[0])
        for part in cwd_parts[1:]:
            acc = acc / part
            if acc.is_symlink() and not _is_allowed_system_symlink(acc):
                raise ModelRegistryError(
                    "catalog parent directory must not be a symlink"
                )
        rest = raw_parts

    for part in rest[:-1]:
        if part in ("", "."):
            continue
        acc = acc / part
        if acc.is_symlink() and not _is_allowed_system_symlink(acc):
            raise ModelRegistryError(
                "catalog parent directory must not be a symlink"
            )


def _reject_non_finite_json(value: str) -> Any:
    raise ModelRegistryError(
        f"catalog contains non-finite numeric constant: {value}"
    )


def _reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for key, value in pairs:
        if key in obj:
            raise ModelRegistryError(f"catalog JSON contains duplicate key: {key}")
        obj[key] = value
    return obj


def load_catalog(path: str | Path) -> ModelCatalog:
    """Load and strictly validate a model registry JSON catalog.

    Refuses symlinks (target and parent directory components), non-regular
    files, duplicate JSON keys, non-finite numbers, and credential-like data
    without leaking symlink target paths.
    """
    raw = os.fspath(path)
    if not isinstance(raw, str) or not raw or "\x00" in raw:
        raise ModelRegistryError(
            "catalog path must be non-empty and free of null bytes"
        )
    catalog_path = Path(raw)
    _reject_symlink_path(catalog_path)

    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(str(catalog_path), flags)
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise ModelRegistryError("catalog path must not be a symlink") from None
        if exc.errno == errno.ENOENT:
            raise ModelRegistryError("catalog file not found") from None
        raise ModelRegistryError("catalog file could not be opened") from None

    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise ModelRegistryError("catalog path must be a regular file")
        with os.fdopen(fd, "r", encoding="utf-8") as handle:
            fd = -1
            raw_text = handle.read()
    except ModelRegistryError:
        raise
    except (OSError, UnicodeDecodeError):
        raise ModelRegistryError(
            "catalog file could not be read as UTF-8"
        ) from None
    finally:
        if fd >= 0:
            os.close(fd)

    try:
        data = json.loads(
            raw_text,
            parse_constant=_reject_non_finite_json,
            object_pairs_hook=_reject_duplicate_json_keys,
        )
    except ModelRegistryError:
        raise
    except json.JSONDecodeError:
        raise ModelRegistryError("catalog is not valid JSON") from None

    return catalog_from_dict(data)


def filter_models(
    catalog: ModelCatalog,
    *,
    provider: str | None = None,
    role: str | None = None,
    task_class: str | None = None,
) -> tuple[ModelEntry, ...]:
    """Filter validated catalog entries by provider, role, and/or task class."""
    validate_catalog(catalog)

    if provider is not None and provider not in ALLOWED_PROVIDERS:
        raise ModelRegistryError(
            f"provider must be one of: {', '.join(ALLOWED_PROVIDERS)}"
        )
    if role is not None and role not in ALLOWED_ROLES:
        raise ModelRegistryError(
            f"role must be one of: {', '.join(ALLOWED_ROLES)}"
        )
    if task_class is not None and task_class not in ALLOWED_TASK_CLASSES:
        raise ModelRegistryError(
            f"task_class must be one of: {', '.join(ALLOWED_TASK_CLASSES)}"
        )

    matches: list[ModelEntry] = []
    for entry in catalog.entries:
        if provider is not None and entry.provider != provider:
            continue
        if role is not None and entry.role != role:
            continue
        if task_class is not None and task_class not in entry.task_classes:
            continue
        matches.append(entry)
    return tuple(matches)


def credential_presence(
    entry: ModelEntry,
    env: Mapping[str, str] | None = None,
) -> dict[str, bool]:
    """Return boolean presence checks for ``entry.env_key_names`` only.

    Never reads or returns secret values, lengths, prefixes, or hashes.
    """
    validate_entry(entry)
    source: Mapping[str, str] = os.environ if env is None else env
    result: dict[str, bool] = {}
    for key_name in entry.env_key_names:
        raw_val = source.get(key_name)
        result[key_name] = isinstance(raw_val, str) and bool(raw_val.strip())
    return result
