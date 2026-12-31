"""One explicit, revision-bound Captain action on a trusted product checkout."""

from datetime import date
import os

from orchestrator.kernel.authority import parse_plan_document, revision_hash, valid_id
from orchestrator.openui.approval import (
    _atomic_write_text,
    _replace_active_fields,
    _verify_post_state,
    captain_approve_enabled,
)
from orchestrator.openui.enabled import openui_enabled
from orchestrator.product_checkout import checkout, git, regular, require

PLAN = "IMPLEMENTATION_PLAN.md"
PROTECTED = {"main", "master", "develop", "production", "release"}


def _state(root):
    branch = git(root, "symbolic-ref", "--quiet", "--short", "HEAD").decode().strip()
    require(branch.lower() not in PROTECTED, "protected branch")
    for name in (
        "MERGE_HEAD",
        "REBASE_HEAD",
        "CHERRY_PICK_HEAD",
        "REVERT_HEAD",
        "rebase-apply",
        "rebase-merge",
        "sequencer",
        "BISECT_START",
        "index.lock",
    ):
        path = git(root, "rev-parse", "--git-path", name)
        require(
            not os.path.lexists(root / os.fsdecode(path).removesuffix("\n")),
            "Git operation in progress",
        )
    require(
        not git(root, "status", "--porcelain", "--untracked-files=normal"),
        "clean checkout required",
    )
    return branch, git(root, "rev-parse", "HEAD").decode().strip()


def commit_approval(target, expected):
    require(
        openui_enabled() and captain_approve_enabled(),
        "Open UI and Captain attestation required",
    )
    root = checkout(target)
    plan = root / PLAN
    regular(plan)
    branch, head = _state(root)
    require(
        git(root, "ls-tree", head, "--", PLAN).startswith(b"100644 blob "),
        "expected tracked normal plan",
    )
    original = git(root, "show", head + ":" + PLAN)
    require(original == plan.read_bytes(), "plan differs from HEAD")
    text = original.decode("utf-8")
    require(revision_hash(text) == expected, "stale plan revision")
    plan_id, state = parse_plan_document(text)
    require(
        valid_id(plan_id) and state in {"DRAFT", "AWAITING APPROVAL"},
        "expected one pending plan",
    )
    approved, updated = _replace_active_fields(
        text,
        {
            "status": ("APPROVED", True),
            "approved by": ("Captain", False),
            "approval date": (date.today().isoformat(), False),
        },
        unique=True,
    )
    require(
        updated == {"status", "approved by", "approval date"}, "missing approval fields"
    )
    _verify_post_state(approved, expected_id=plan_id, expected_state="APPROVED")
    require(
        _state(root) == (branch, head) and plan.read_bytes() == original,
        "checkout changed",
    )
    _atomic_write_text(plan, approved)
    try:
        git(
            root,
            "commit",
            "--only",
            "-m",
            f"Record Captain approval for {plan_id}",
            "--",
            PLAN,
        )
        new_branch, commit = _state(root)
        require(
            new_branch == branch
            and git(root, "show", "-s", "--format=%P", commit).decode().strip() == head,
            "unexpected commit ancestry",
        )
        require(
            git(root, "diff", "--name-only", "-z", head, commit)
            == PLAN.encode() + b"\0",
            "unexpected committed paths",
        )
        require(
            git(root, "show", commit + ":" + PLAN)
            == approved.encode()
            == plan.read_bytes(),
            "committed plan differs",
        )
    except (ValueError, OSError) as exc:
        current = git(root, "rev-parse", "HEAD").decode().strip()
        disposition = "inspect plan and Git status before retrying"
        if (
            current == head
            and not plan.is_symlink()
            and plan.is_file()
            and plan.read_bytes() == approved.encode()
            and git(root, "symbolic-ref", "--short", "HEAD").decode().strip() == branch
        ):
            _atomic_write_text(plan, text)
            disposition = "pending plan restored, check Git configuration and hooks before retrying"
        raise ValueError(
            f"{exc}. HEAD {current}, previous {head}. {disposition}"
        ) from exc
    return dict(
        status="APPROVED",
        committed=True,
        commit=commit,
        branch=branch,
        plan_id=plan_id,
        previous_revision=expected,
        revision=revision_hash(approved),
    )
