"""Captain Briefing & Socratic learning loop (read-only + opt-in dictation).

Everything produced by this package is non-authoritative reference material:
it never approves execution and never mutates authority.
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

_SECRET_WORDS = r"(?:api[_-]?key|secret|passwd|password|token|authorization|cookie)"
_SECRET_PATTERNS = (
    re.compile(
        r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)",
        re.DOTALL,
    ),
    re.compile(rf"(?i)\b{_SECRET_WORDS}[\"'`*]*\s*[:=]\s*\S[^\r\n]*"),
    re.compile(r"(?i)\bbearer\s+\S+"),
    re.compile(r"\b(?:gh[pousr]_|github_pat_)[A-Za-z0-9_]{8,}"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{8,}"),
    re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]*"),
    re.compile(r"://[^/\s:@]+:[^/\s@]+@"),
)
REDACTED = "[REDACTED]"


class BriefingError(ValueError):
    """Error with a sanitized, operator-safe message."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def locked_briefing_fields() -> dict[str, bool]:
    """Return a fresh dict of non-authoritative briefing lock fields."""
    return {
        "approved_for_execution": False,
        "authority_mutation": False,
        "non_authoritative_reference": True,
    }


def contains_secret(text: str) -> bool:
    """Return True if text matches a secret-like pattern."""
    return any(pattern.search(text or "") for pattern in _SECRET_PATTERNS)


def redact_text(text: str) -> str:
    """Replace secret-like spans in text with a static redaction marker."""
    out = text or ""
    for pattern in _SECRET_PATTERNS:
        out = pattern.sub(REDACTED, out)
    return out


def _is_allowed_system_symlink(component: Path) -> bool:
    return sys.platform == "darwin" and str(component) in _MACOS_SYSTEM_SYMLINKS


def _lstat_is_symlink(path: Path) -> bool:
    try:
        return stat.S_ISLNK(os.lstat(path).st_mode)
    except FileNotFoundError:
        return False


def safe_absolute_path(raw: Path | str, *, label: str) -> Path:
    """Return an absolute path, refusing NUL bytes, '..' traversal, and symlinks."""
    text = os.fspath(raw)
    if not text or "\x00" in text:
        raise BriefingError("unsafe_path", f"{label} must be a non-empty path")
    if ".." in Path(text).parts:
        raise BriefingError("unsafe_path", f"{label} must not contain '..'")
    path = Path(os.path.abspath(text))
    for component in [*reversed(path.parents), path]:
        if _lstat_is_symlink(component) and not _is_allowed_system_symlink(component):
            raise BriefingError("unsafe_path", f"{label} must not contain a symlink")
    return path


def safe_repo_root(raw: Path | str) -> Path:
    """Validate and return a symlink-free existing repository directory."""
    root = safe_absolute_path(raw, label="repo_root")
    try:
        st = os.lstat(root)
    except OSError as exc:
        raise BriefingError("unsafe_path", "repo_root is not accessible") from exc
    if not stat.S_ISDIR(st.st_mode):
        raise BriefingError("unsafe_path", "repo_root is not a directory")
    return root


def path_has_symlink(repo_root: Path, *parts: str) -> bool:
    """Return True if any component under repo_root is a symlink."""
    current = repo_root
    for part in parts:
        current = current / part
        if _lstat_is_symlink(current):
            return True
    return False


def read_regular_text_nofollow(path: Path, *, max_bytes: int, label: str) -> str:
    """Open and read a UTF-8 regular file without following symlinks."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError as exc:
        raise BriefingError("missing_file", f"{label} does not exist") from exc
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise BriefingError("unsafe_path", f"{label} must not be a symlink") from exc
        raise BriefingError("unreadable_file", f"{label} could not be read") from exc
    with os.fdopen(fd, "rb") as handle:
        st = os.fstat(handle.fileno())
        if not stat.S_ISREG(st.st_mode):
            raise BriefingError("unsafe_path", f"{label} must be a regular file")
        data = handle.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise BriefingError("file_too_large", f"{label} exceeds {max_bytes} byte limit")
    if b"\x00" in data:
        raise BriefingError("invalid_content", f"{label} must be plain UTF-8 text")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise BriefingError("invalid_content", f"{label} is not valid UTF-8") from exc


from orchestrator.briefing.builder import build_captain_briefing  # noqa: E402
from orchestrator.briefing.dictation import import_dictation_note  # noqa: E402
from orchestrator.briefing.render import render_json, render_markdown  # noqa: E402

__all__: list[str] = [
    "BriefingError",
    "build_captain_briefing",
    "contains_secret",
    "import_dictation_note",
    "locked_briefing_fields",
    "redact_text",
    "render_json",
    "render_markdown",
]
