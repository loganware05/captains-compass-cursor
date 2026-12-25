"""Strict offline manifest loader for cross-repo portfolio coordination."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_SAFE_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")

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
)


class PortfolioManifestError(ValueError):
    """Raised when a portfolio manifest fails schema, safety, or path validation."""


@dataclass(frozen=True)
class RepoEntry:
    """Validated read-only repository entry declared in a portfolio manifest."""

    id: str
    path: Path
    priority: int = 100
    tags: tuple[str, ...] = ()
    requests_codex: bool = False


def _is_credential_key(key: str) -> bool:
    normalized = key.strip().lower().replace("-", "_")
    if normalized in {"auth"}:
        return True
    return any(tok in normalized for tok in _CREDENTIAL_KEY_TOKENS)


def _reject_credential_keys(obj: dict[str, Any], *, context: str) -> None:
    for key in obj:
        if not isinstance(key, str):
            raise PortfolioManifestError(f"{context}: keys must be strings")
        if _is_credential_key(key):
            raise PortfolioManifestError(f"{context}: credential-like key is forbidden")


def _reject_non_finite_json(value: str) -> Any:
    raise PortfolioManifestError(f"manifest contains non-finite numeric constant: {value}")


def load_portfolio_manifest(
    path: Path,
    *,
    allowed_root: Path | None = None,
) -> list[RepoEntry]:
    """Load and strictly validate a read-only JSON portfolio manifest.

    Rejects symlinked manifest paths and symlinked repository paths without
    leaking symlink targets in error messages. When ``allowed_root`` is given,
    every repository path must resolve within that root directory.
    """
    manifest_path = Path(path)
    if manifest_path.is_symlink():
        raise PortfolioManifestError("manifest path must not be a symlink")
    if not manifest_path.is_file():
        raise PortfolioManifestError("manifest path must be an existing regular file")

    try:
        raw_text = manifest_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise PortfolioManifestError("manifest file could not be read as UTF-8") from exc

    try:
        data = json.loads(raw_text, parse_constant=_reject_non_finite_json)
    except PortfolioManifestError:
        raise
    except json.JSONDecodeError as exc:
        raise PortfolioManifestError("manifest is not valid JSON") from exc

    if not isinstance(data, dict):
        raise PortfolioManifestError("manifest root must be a JSON object")

    _reject_credential_keys(data, context="manifest")

    repos_raw = data.get("repos")
    if not isinstance(repos_raw, list):
        raise PortfolioManifestError("manifest must contain a 'repos' list")

    resolved_allowed_root = Path(allowed_root).resolve() if allowed_root is not None else None
    manifest_dir = manifest_path.parent
    seen_ids: set[str] = set()
    entries: list[RepoEntry] = []

    for index, item in enumerate(repos_raw):
        ctx = f"repos[{index}]"
        if not isinstance(item, dict):
            raise PortfolioManifestError(f"{ctx} must be a JSON object")

        _reject_credential_keys(item, context=ctx)

        repo_id = item.get("id")
        if not isinstance(repo_id, str) or not _SAFE_ID_RE.fullmatch(repo_id):
            raise PortfolioManifestError(
                f"{ctx}.id must match ^[A-Za-z0-9][A-Za-z0-9._-]{{0,63}}$"
            )
        if repo_id in seen_ids:
            raise PortfolioManifestError(f"duplicate repo id: {repo_id}")
        seen_ids.add(repo_id)

        raw_path = item.get("path")
        if not isinstance(raw_path, str) or not raw_path or "\x00" in raw_path:
            raise PortfolioManifestError(f"repo '{repo_id}' path must be a non-empty string")

        candidate = Path(raw_path)
        repo_path = candidate if candidate.is_absolute() else (manifest_dir / candidate)

        if repo_path.is_symlink():
            raise PortfolioManifestError(f"repo '{repo_id}' path must not be a symlink")

        resolved_repo = repo_path.resolve()
        if resolved_allowed_root is not None:
            try:
                resolved_repo.relative_to(resolved_allowed_root)
            except ValueError as exc:
                raise PortfolioManifestError(
                    f"repo '{repo_id}' path escapes allowed_root"
                ) from exc

        if not repo_path.is_dir() or not resolved_repo.is_dir():
            raise PortfolioManifestError(f"repo '{repo_id}' path must be an existing directory")

        priority = item.get("priority", 100)
        if isinstance(priority, bool) or not isinstance(priority, int) or priority < 0:
            raise PortfolioManifestError(f"repo '{repo_id}' priority must be a non-negative integer")

        tags_raw = item.get("tags", [])
        if not isinstance(tags_raw, list) or not all(isinstance(tag, str) for tag in tags_raw):
            raise PortfolioManifestError(f"repo '{repo_id}' tags must be a list of strings")

        requests_codex = item.get("requests_codex", False)
        if not isinstance(requests_codex, bool):
            raise PortfolioManifestError(f"repo '{repo_id}' requests_codex must be a boolean")

        entries.append(
            RepoEntry(
                id=repo_id,
                path=resolved_repo,
                priority=priority,
                tags=tuple(tags_raw),
                requests_codex=requests_codex,
            )
        )

    return entries
