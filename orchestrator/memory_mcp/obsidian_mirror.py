"""One-way, dry-run-first export of NorthStar memory to Obsidian Markdown."""

from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import stat
from pathlib import Path
from typing import Any

from orchestrator.attempts import list_attempts
from orchestrator.cognitive.enabled import brain_enabled, session_memory_enabled
from orchestrator.cognitive.session_memory import list_observations
from orchestrator.kernel.authority import parse_plan_document, revision_hash
from orchestrator.memory_mcp import (
    MemoryMcpError,
    locked_memory_fields,
    read_repo_text,
    redact_text,
    refuse_symlinks,
    safe_absolute_path,
    safe_repo_root,
)

GENERATOR = "northstar-memory-mirror"
_MARKER = f'---\ngenerated_by: "{GENERATOR}"\n'
_NOTICE = (
    "> Generated one-way mirror. Edits here are overwritten and never read back. "
    "It is reference only and never grants approval."
)
_ADR = re.compile(r"^##[ \t]+ADR-(\d+)[ \t]*[:·—–-][ \t]*(\S.*)$", re.MULTILINE)
_SPECIAL = re.compile(r"([\\`*_\[\]#|~$%])")


class _Note:
    """Builds one note, redacting and escaping every value taken from the repo."""

    def __init__(self, filename: str, title: str, source: str) -> None:
        self.filename = filename
        self.title = title
        self.source = source
        self.lines: list[str] = []
        self.redactions = 0

    def text(self, value: Any, limit: int = 500) -> str:
        clean, count = redact_text(str(value or ""))
        self.redactions += count
        clean = " ".join("".join(c if c.isprintable() else " " for c in clean).split())
        if len(clean) > limit:
            clean = clean[: limit - 1].rstrip() + "…"
        # Escaped so repo text cannot add links, embeds, tags or HTML to the vault.
        clean = clean.replace("&", "&amp;").replace("<", "&lt;")
        return _SPECIAL.sub(r"\\\1", clean)

    def add(self, *lines: str) -> None:
        self.lines.extend(lines)

    def render(self) -> str:
        fields = {
            "title": self.title,
            "source": self.source,
            "tags": ["northstar/mirror"],
            **locked_memory_fields(),
        }
        frontmatter = "".join(f"{key}: {json.dumps(value)}\n" for key, value in fields.items())
        body = "\n".join([f"# {self.title}", "", _NOTICE, "", *self.lines])
        return f"{_MARKER}{frontmatter}---\n\n{body}\n"


def _adr_note(root: Path) -> _Note:
    note = _Note("ADR-Index.md", "ADR Index", "DECISIONS.md")
    headings = _ADR.findall(read_repo_text(root, "DECISIONS.md") or "")
    for number, title in sorted(headings, key=lambda item: int(item[0]), reverse=True):
        note.add(f"- **ADR-{number}**: {note.text(title)}")
    if not headings:
        note.add("No ADRs found.")
    note.add("", "Back to [[Index]].")
    return note


def _plan_note(root: Path) -> _Note:
    note = _Note("Active-Plan.md", "Active Plan", "IMPLEMENTATION_PLAN.md")
    text = read_repo_text(root, "IMPLEMENTATION_PLAN.md")
    if text is None:
        note.add("No implementation plan found.")
    else:
        plan_id, state = parse_plan_document(text)
        title = re.search(r"^# +(\S.*)$", text, re.MULTILINE)
        note.add(
            f"- Title: {note.text(title[1] if title else 'Implementation Plan')}",
            f"- Plan ID: {note.text(plan_id) or 'missing or conflicting'}",
            f"- Recorded status: {note.text(state) or 'missing or conflicting'}",
            f"- Revision: {revision_hash(text)}",
        )
    note.add("", "See [[ADR-Index]] and [[Attempts]]. Back to [[Index]].")
    return note


def _attempts_note(root: Path) -> _Note:
    note = _Note("Attempts.md", "Attempts", ".agent/attempts/")
    refuse_symlinks(root, ".agent/attempts")
    attempts = list_attempts(root)["attempts"]
    for doc in sorted(attempts, key=lambda item: item["created_at"], reverse=True):
        note.add(
            f"## {note.text(doc['attempt_id'])}",
            "",
            f"- Created: {note.text(doc['created_at'])}",
            f"- Problem: {note.text(doc['problem_id'])}",
            f"- Disposition: {note.text(doc['disposition'])}",
            f"- Change: {note.text(doc['candidate_change'])}",
            f"- Prediction: {note.text(doc['prediction'])}",
            f"- Observed: {note.text(doc['observed_outcome'])}",
            "",
        )
    if not attempts:
        note.add("No attempts recorded.", "")
    note.add("See [[Active-Plan]]. Back to [[Index]].")
    return note


def _session_note(root: Path) -> _Note:
    source = ".agent/session-memory/observations"
    note = _Note("Session-Memory.md", "Session Memory", f"{source}/")
    refuse_symlinks(root, source, recurse=True)
    observations = list_observations(root)
    for doc in observations:
        note.add(
            f"## {note.text(doc.get('title'), 200) or 'Untitled'}",
            "",
            f"- ID: {note.text(doc['observation_id'])}",
            f"- Created: {note.text(doc.get('created_at'))}",
            f"- Summary: {note.text(doc.get('summary'))}",
            "",
        )
    if not observations:
        note.add("No session observations recorded.", "")
    note.add("Back to [[Index]].")
    return note


def _build_notes(root: Path, include_session_memory: bool) -> list[_Note]:
    notes = [_adr_note(root), _plan_note(root), _attempts_note(root)]
    if include_session_memory:
        notes.append(_session_note(root))
    index = _Note("Index.md", "NorthStar Memory", "NorthStar repository")
    index.add(*(f"- [[{note.filename[:-3]}|{note.title}]]" for note in notes))
    return [index, *notes]


def _checked_output_dir(root: Path, output_dir: Path | str) -> Path:
    output = safe_absolute_path(output_dir, label="output_dir")
    # samefile also catches case variants on case-insensitive filesystems.
    for path in [output, *output.parents]:
        if path.exists():
            if not path.is_dir():
                raise MemoryMcpError("unsafe_path", "output_dir is not a directory")
            if path.samefile(root):
                raise MemoryMcpError("unsafe_path", "output_dir must be outside repo_root")
    return output


def _check_target(filename: str, dir_fd: int) -> None:
    """Allow only an absent target or a note this exporter generated earlier."""
    try:
        fd = os.open(filename, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=dir_fd)
    except FileNotFoundError:
        return
    except OSError:
        raise MemoryMcpError("unsafe_path", f"refusing unsafe target {filename}") from None
    with os.fdopen(fd, "rb") as handle:
        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
            raise MemoryMcpError("unsafe_path", f"refusing unsafe target {filename}")
        marker = _MARKER.encode()
        if handle.read(len(marker)) != marker:
            raise MemoryMcpError(
                "target_exists", f"refusing to overwrite {filename}, which this tool did not create"
            )


def _open_dir(path: Path) -> int:
    return os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)


def _write_atomic(filename: str, content: bytes, dir_fd: int) -> None:
    temporary = f".{filename}.{secrets.token_hex(8)}.tmp"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    fd = os.open(temporary, flags, 0o600, dir_fd=dir_fd)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        _check_target(filename, dir_fd)
        os.replace(temporary, filename, src_dir_fd=dir_fd, dst_dir_fd=dir_fd)
    except BaseException:
        os.unlink(temporary, dir_fd=dir_fd)
        raise


def export_obsidian_mirror(
    repo_root: Path | str,
    output_dir: Path | str,
    *,
    apply: bool = False,
    include_session_memory: bool = False,
) -> dict[str, Any]:
    """Plan the mirror, and write it only when apply is True."""
    root = safe_repo_root(repo_root)
    output = _checked_output_dir(root, output_dir)
    session_status = "not_requested"
    if include_session_memory:
        enabled = brain_enabled() and session_memory_enabled()
        session_status = "included" if enabled else "skipped_gate_disabled"
    notes = _build_notes(root, session_status == "included")
    rendered = [
        (note, note.render().encode("utf-8", errors="replace")) for note in notes
    ]

    try:
        if apply:
            output.mkdir(parents=True, exist_ok=True)
            safe_absolute_path(output, label="output_dir")
        if output.is_dir():
            dir_fd = _open_dir(output)
            try:
                for note, _ in rendered:
                    _check_target(note.filename, dir_fd)
                if apply:
                    for note, content in rendered:
                        _write_atomic(note.filename, content, dir_fd)
                    os.fsync(dir_fd)
            finally:
                os.close(dir_fd)
    except OSError:
        raise MemoryMcpError("write_failed", "cannot access or write output_dir") from None

    return {
        "status": "ok",
        "dry_run": not apply,
        "written": apply,
        "session_memory": session_status,
        "files": [
            {
                "path": note.filename,
                "bytes": len(content),
                "sha256": hashlib.sha256(content).hexdigest(),
                "redactions": note.redactions,
            }
            for note, content in rendered
        ],
        **locked_memory_fields(),
    }
