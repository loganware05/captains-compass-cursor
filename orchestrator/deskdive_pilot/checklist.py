"""Prepare instructions only. Never contact or launch DeskDive."""

import os
import unicodedata
from pathlib import Path

from orchestrator.integrations.deskdive import TARGETS, VERSION, build_policy
from orchestrator.integrations.deskdive.manifest import DEFAULT_TARGET

from . import locked_pilot_fields


def checked_path(value):
    raw = os.fspath(value)
    if (
        not isinstance(raw, str)
        or not raw.strip()
        or any(unicodedata.category(c).startswith("C") for c in raw)
    ):
        raise ValueError("invalid path")
    path = Path(raw)
    if ".." in path.parts or any(
        p.is_symlink() for p in (*reversed(path.parents), path)
    ):
        raise ValueError("unsafe path")
    return path


def build_pilot_plan(sandbox_path, *, target=DEFAULT_TARGET, task_kind="guide"):
    path = checked_path(sandbox_path)
    if path.exists() and not path.is_dir():
        raise ValueError("expected sandbox directory")
    if task_kind not in ("guide", "plan") or target not in TARGETS:
        raise ValueError("unsupported pilot mode or target")
    policy = build_policy(task_kind=task_kind)
    if (
        VERSION != "v0.5.2"
        or policy["max_session_micro_usd"] != 0
        or policy["protect_password_managers"] is not True
    ):
        raise ValueError("pilot defaults changed")
    steps = [
        (
            "download",
            f"Manually download the {VERSION} archive for {target} and SHA256SUMS.",
        ),
        (
            "verify",
            "Match the archive SHA-256 to SHA256SUMS and the pin before extracting privately.",
        ),
    ]
    if target.endswith("-apple-darwin"):
        steps.extend(
            [
                (
                    "quarantine",
                    "Only if blocked and approved after verification, use xattr -d com.apple.quarantine on the deskdive binary alone.",
                ),
                (
                    "permissions",
                    "Grant Screen Recording and Accessibility to deskdive only. Never grant them to Terminal or Cursor.",
                ),
            ]
        )
    steps.extend(
        [
            (
                "diagnostics",
                "Run deskdive self-check and deskdive doctor --json locally.",
            ),
            (
                "guide",
                "Use guide with synthetic data. Verify Confirm cannot be bypassed, double-Esc stops, and password managers are excluded.",
            ),
            (
                "review",
                "Check zero spend, no telemetry and all locks. Require a ready guide score and Captain approval before plan dry run.",
            ),
        ]
    )
    return dict(
        sandbox_path=str(path),
        version=VERSION,
        target=target,
        expected_sha256=TARGETS[target],
        task_kind=task_kind,
        policy=policy,
        steps=[dict(id=name, instruction=text) for name, text in steps],
        **locked_pilot_fields(),
    )
