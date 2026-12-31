"""Gated plan approve/reject writers for Open UI actions.

UI buttons emit intent only. Promoting IMPLEMENTATION_PLAN.md to APPROVED
requires COMPASS_CAPTAIN_APPROVE=1 (same as plan-approval-check.sh).
Aligned with Kernel K1/K2 exact-value plan rules (issue #415).
"""

from __future__ import annotations

import os
import re
import tempfile
from datetime import date
from pathlib import Path
from typing import Any

from orchestrator.kernel.authority import parse_plan_document, revision_hash

_PLACEHOLDER_BY = re.compile(
    r"(?i)^(tbd|todo|n/?a|none|unknown|<\s*captain\s*>|your name|changeme|\s*)$"
)
_FENCE = re.compile(r"(`{3,}|~{3,})")
_FIELD = re.compile(
    r"((?:-\s+)?)(status|approved\s+by|approval\s+date|notes)(\s*:)(.*)",
    re.I | re.ASCII,
)
_ROW = re.compile(
    r"(\|\s*)(status|approved\s+by|approval\s+date|notes)(\s*\|)(.*)",
    re.I | re.ASCII,
)
_FEEDBACK_HEADING = "## Open UI rejection feedback"


class ApprovalError(PermissionError):
    """Captain attestation missing or plan write refused."""


def captain_approve_enabled() -> bool:
    raw = (os.environ.get("COMPASS_CAPTAIN_APPROVE") or "").strip().lower()
    return raw in {"1", "true", "yes", "on"}


def _validate_approved_by(value: str) -> str:
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        raise ApprovalError("approved_by must not contain newlines or control characters")
    cleaned = value.strip()
    if not cleaned or _PLACEHOLDER_BY.match(cleaned):
        raise ApprovalError("approved_by must be a real, non-placeholder approver name")
    if "|" in cleaned:
        raise ApprovalError("approved_by must not contain '|'")
    return cleaned


def _atomic_write_text(path: Path, text: str) -> None:
    if path.is_symlink():
        raise ApprovalError(f"refusing to write through symlink: {path}")
    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=str(path.parent),
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, path)
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def _check_reject_targets(repo_root: Path) -> Path:
    agent_dir = repo_root / ".agent"
    sessions_dir = agent_dir / "sessions"
    feedback_path = sessions_dir / "openui-plan-reject.md"
    for candidate in (agent_dir, sessions_dir, feedback_path):
        if candidate.is_symlink():
            raise ApprovalError(f"refusing symlinked rejection path: {candidate}")
    return feedback_path


def _replace_active_fields(
    text: str,
    replacements: dict[str, tuple[str, bool]],
    *, unique: bool = False,
) -> tuple[str, set[str]]:
    """Replace active (non-fenced, non-indented, non-commented) metadata declarations.

    Each entry maps normalized key -> (value, bold_wrap).
    """
    out_lines: list[str] = []
    updated: set[str] = set()
    comment = False
    fence = ""
    ends_with_newline = text.endswith("\n")

    for line in text.splitlines():
        stripped = line.strip()
        if fence:
            out_lines.append(line)
            if stripped.startswith(fence) and not stripped.strip(fence[0]):
                fence = ""
            continue
        if comment:
            out_lines.append(line)
            if "-->" in line:
                comment = line.rfind("<!--") > line.rfind("-->")
            continue
        opening = _FENCE.match(stripped)
        if opening:
            fence = opening[1]
            out_lines.append(line)
            continue
        if line.startswith("    ") or line.lstrip(" ").startswith("\t"):
            out_lines.append(line)
            continue

        # Match K1 comment tracking so a trailing comment cannot hide later declarations.
        comment = line.rfind("<!--") > line.rfind("-->")
        leading = line[: len(line) - len(line.lstrip())]
        match = _FIELD.fullmatch(stripped)
        if match:
            prefix, key, colon, _ = match.groups()
            norm_key = " ".join(key.lower().split())
            if norm_key in replacements:
                value, bold = replacements[norm_key]
                rendered = f"**{value}**" if bold else value
                out_lines.append(f"{leading}{prefix}{key}{colon} {rendered}")
                if unique and norm_key in updated:
                    raise ApprovalError(f'duplicate approval field: {norm_key}')
                updated.add(norm_key)
                continue
        else:
            row = _ROW.fullmatch(stripped)
            if row:
                left, key, mid, cell = row.groups()
                norm_key = " ".join(key.lower().split())
                if norm_key in replacements and cell.endswith("|") and cell.count("|") == 1:
                    value, bold = replacements[norm_key]
                    rendered = f"**{value}**" if bold else value
                    out_lines.append(f"{leading}{left}{key}{mid} {rendered} |")
                    if unique and norm_key in updated:
                        raise ApprovalError(f'duplicate approval field: {norm_key}')
                    updated.add(norm_key)
                    continue
        out_lines.append(line)

    result = "\n".join(out_lines)
    if ends_with_newline:
        result += "\n"
    return result, updated


def _fenced_feedback_block(note: str) -> str:
    runs = [len(m.group(0)) for m in re.finditer(r"`+", note)]
    fence = "`" * max(4, (max(runs) + 1) if runs else 4)
    return f"{_FEEDBACK_HEADING}\n\n{fence}text\n{note}\n{fence}\n"


def _append_feedback(text: str, note: str) -> str:
    block = _fenced_feedback_block(note)
    lines = text.splitlines()
    comment = False
    fence = ""
    heading_idx: int | None = None

    for idx, line in enumerate(lines):
        stripped = line.strip()
        if fence:
            if stripped.startswith(fence) and not stripped.strip(fence[0]):
                fence = ""
            continue
        if comment:
            if "-->" in line:
                comment = line.rfind("<!--") > line.rfind("-->")
            continue
        opening = _FENCE.match(stripped)
        if opening:
            fence = opening[1]
            continue
        if line.startswith("    ") or line.lstrip(" ").startswith("\t"):
            continue
        comment = line.rfind("<!--") > line.rfind("-->")
        if stripped == _FEEDBACK_HEADING:
            heading_idx = idx
            break

    if heading_idx is not None:
        prefix = "\n".join(lines[:heading_idx]).rstrip()
        return f"{prefix}\n\n{block}" if prefix else block
    return text.rstrip() + "\n\n" + block


def _verify_post_state(
    new_text: str,
    *,
    expected_id: str,
    expected_state: str,
) -> None:
    post_id, post_state = parse_plan_document(new_text)
    if post_state != expected_state:
        raise ApprovalError(
            f"post-write verification failed: expected Status {expected_state!r}, "
            f"parsed {post_state or 'missing/conflicting'!r}"
        )
    if post_id != expected_id:
        raise ApprovalError(
            f"post-write verification failed: Plan ID changed from {expected_id!r} to {post_id!r}"
        )


def apply_plan_decision(
    repo_root: Path,
    *,
    decision: str,
    feedback: str = "",
    approved_by: str = "Captain",
) -> dict[str, Any]:
    """Apply approve or reject to IMPLEMENTATION_PLAN.md.

    - approve: requires COMPASS_CAPTAIN_APPROVE=1; sets Status APPROVED + approval record
    - reject: always allowed when Open UI gate is on; sets Status AWAITING APPROVAL
      with fenced feedback note (does not unlock product edits or inject Status)
    """
    repo_root = Path(repo_root)
    decision_n = decision.strip().lower()
    if decision_n not in {"approve", "approved", "reject", "rejected", "reject_with_feedback"}:
        raise ApprovalError(f"unknown decision: {decision}")

    plan_path = repo_root / "IMPLEMENTATION_PLAN.md"
    if plan_path.is_symlink():
        raise ApprovalError(f"refusing symlinked plan path: {plan_path}")
    if not plan_path.is_file():
        raise ApprovalError(f"missing {plan_path}")

    text = plan_path.read_text(encoding="utf-8")
    previous_revision = revision_hash(text)
    pre_id, pre_state = parse_plan_document(text)
    if not pre_state:
        raise ApprovalError(
            "IMPLEMENTATION_PLAN.md has missing or conflicting Status — refusing to mutate"
        )

    if decision_n in {"approve", "approved"}:
        if not captain_approve_enabled():
            raise ApprovalError(
                "UI APPROVE denied — set COMPASS_CAPTAIN_APPROVE=1 "
                "(Captain attestation required; Open UI never auto-approves)"
            )
        approver = _validate_approved_by(approved_by)
        new_text, updated = _replace_active_fields(
            text,
            {
                "status": ("APPROVED", True),
                "approved by": (approver, False),
                "approval date": (date.today().isoformat(), False),
                "notes": ("Approved via Open UI PlanApprovalCard (Captain attestation).", False),
            },
        )
        if "status" not in updated:
            raise ApprovalError("failed to update any active Status declaration")
        _verify_post_state(new_text, expected_id=pre_id, expected_state="APPROVED")
        _atomic_write_text(plan_path, new_text)
        return {
            "ok": True,
            "decision": "approve",
            "plan_path": str(plan_path),
            "status": "APPROVED",
            "previous_revision": previous_revision,
            "revision": revision_hash(new_text),
            "committed_required": True,
            "message": (
                "Plan marked APPROVED in working tree. Commit IMPLEMENTATION_PLAN.md "
                "before product-source edits (plan-approval-check requires committed status)."
            ),
        }

    feedback_path = _check_reject_targets(repo_root)
    note = (feedback or "Rejected via Open UI.").strip()
    new_text, updated = _replace_active_fields(
        text,
        {"status": ("AWAITING APPROVAL", True)},
    )
    if "status" not in updated:
        raise ApprovalError("failed to update any active Status declaration")
    new_text = _append_feedback(new_text, note)
    _verify_post_state(new_text, expected_id=pre_id, expected_state="AWAITING APPROVAL")
    _atomic_write_text(plan_path, new_text)

    feedback_path.parent.mkdir(parents=True, exist_ok=True)
    _atomic_write_text(
        feedback_path,
        f"# Open UI plan rejection\n\nDate: {date.today().isoformat()}\n\n{note}\n",
    )
    return {
        "ok": True,
        "decision": "reject",
        "plan_path": str(plan_path),
        "status": "AWAITING APPROVAL",
        "previous_revision": previous_revision,
        "revision": revision_hash(new_text),
        "feedback_path": str(feedback_path),
        "message": "Plan returned to AWAITING APPROVAL; product edits remain locked.",
    }
