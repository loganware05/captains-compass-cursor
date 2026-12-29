"""Shared NorthStar memory: stdio MCP server and one-way Obsidian mirror.

Everything returned from this package is reference material (OWASP ASI06): memory
never grants approval and never mutates authority.
"""

from __future__ import annotations

import errno
import os
import re
import stat
import sys
from pathlib import Path
from typing import Any

_MACOS_SYSTEM_SYMLINKS = frozenset({"/var", "/tmp", "/etc"})
_SAFE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,120}")

_SECRET_WORDS = r"(?:api[_-]?key|secret|passwd|password|token|authorization|cookie)"
# The assignment pattern takes the rest of the line, so that redaction also
# covers values containing spaces ("Authorization: Bearer <value>").
_SECRET_PATTERNS = (
    re.compile(
        r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)",
        re.DOTALL,
    ),
    re.compile(rf"(?i){_SECRET_WORDS}[\"'`*]*\s*[:=]\s*\S[^\r\n]*"),
    re.compile(r"(?i)\bbearer\s+[a-z0-9\-._~+/]{8,}=*"),
    re.compile(r"\b(?:gh[pousr]_|github_pat_)[A-Za-z0-9_]{20,}"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{20,}"),
    re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]*"),
    re.compile(r"://[^/\s:@]+:[^/\s@]+@"),
)
_SECRET_KEY = re.compile(rf"(?i)(?:^|[_-]){_SECRET_WORDS}$")
REDACTED = "[REDACTED]"


class MemoryMcpError(ValueError):
    """Error whose message is safe to show to a client."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def locked_memory_fields() -> dict[str, bool]:
    """Return a fresh copy of the non-authoritative framing fields."""
    return {
        "approved_for_execution": False,
        "authority_mutation": False,
        "non_authoritative_reference": True,
    }


def contains_secret(text: str) -> bool:
    return any(pattern.search(text) for pattern in _SECRET_PATTERNS)


def redact_text(text: str) -> tuple[str, int]:
    """Return text with secret-like content replaced, and the replacement count."""
    total = 0
    for pattern in _SECRET_PATTERNS:
        text, count = pattern.subn(REDACTED, text)
        total += count
    return text, total


def redact_value(value: Any) -> Any:
    """Redact secret-like content throughout a JSON-compatible value."""
    if isinstance(value, str):
        return redact_text(value)[0]
    if isinstance(value, list):
        return [redact_value(item) for item in value]
    if isinstance(value, dict):
        return {
            key: REDACTED
            if isinstance(item, str) and item and _SECRET_KEY.search(str(key))
            else redact_value(item)
            for key, item in value.items()
        }
    return value


def safe_id(value: Any, *, label: str) -> str:
    if not isinstance(value, str) or ".." in value or not _SAFE_ID.fullmatch(value):
        raise MemoryMcpError("invalid_arguments", f"{label} is not a valid id")
    return value


def safe_absolute_path(raw: Path | str, *, label: str) -> Path:
    """Return an absolute path, refusing traversal and symlinked components."""
    text = os.fspath(raw)
    if not text or "\x00" in text:
        raise MemoryMcpError("unsafe_path", f"{label} must be a non-empty path")
    if ".." in Path(text).parts:
        raise MemoryMcpError("unsafe_path", f"{label} must not contain '..'")
    path = Path(os.path.abspath(text))
    for component in [*reversed(path.parents), path]:
        if component.is_symlink() and not (
            sys.platform == "darwin" and str(component) in _MACOS_SYSTEM_SYMLINKS
        ):
            raise MemoryMcpError("unsafe_path", f"{label} must not contain a symlink")
    return path


def safe_repo_root(raw: Path | str) -> Path:
    root = safe_absolute_path(raw, label="repo_root")
    if not root.is_dir():
        raise MemoryMcpError("unsafe_path", "repo_root is not a directory")
    return root


def refuse_symlinks(repo_root: Path, *relative_paths: str, recurse: bool = False) -> None:
    """Refuse symlinks at, above or (with recurse) below repo-relative paths."""
    for relative in relative_paths:
        path = repo_root
        for part in Path(relative).parts:
            path = path / part
            if path.is_symlink():
                raise MemoryMcpError("unsafe_path", f"refusing symlink under {relative}")
        if not recurse:
            continue
        for directory, dirnames, filenames in os.walk(path):
            if any((Path(directory) / name).is_symlink() for name in dirnames + filenames):
                raise MemoryMcpError("unsafe_path", f"refusing symlink under {relative}")


def read_repo_text(repo_root: Path, relative: str) -> str | None:
    """Read a repo file without following symlinks; None when it is absent."""
    refuse_symlinks(repo_root, relative)
    try:
        fd = os.open(repo_root / relative, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return None
    except OSError as exc:
        code = "unsafe_path" if exc.errno == errno.ELOOP else "unreadable"
        raise MemoryMcpError(code, f"cannot read {relative}") from None
    with os.fdopen(fd, "rb") as handle:
        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
            raise MemoryMcpError("unsafe_path", f"{relative} is not a regular file")
        return handle.read().decode("utf-8", errors="replace")


# Imported last because both modules use the helpers above.
from orchestrator.memory_mcp.obsidian_mirror import export_obsidian_mirror  # noqa: E402
from orchestrator.memory_mcp.server import call_tool, handle_message, list_tools, serve  # noqa: E402

__all__ = [
    "MemoryMcpError",
    "call_tool",
    "export_obsidian_mirror",
    "handle_message",
    "list_tools",
    "locked_memory_fields",
    "serve",
]
