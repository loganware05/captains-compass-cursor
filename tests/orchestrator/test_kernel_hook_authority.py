"""Kernel K2 — hook plan-authority alignment, K1 parity, and standalone tests."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from orchestrator.kernel.authority import parse_plan_document

ROOT = Path(__file__).resolve().parents[2]
PLAN_HOOK = ROOT / ".cursor" / "hooks" / "plan-approval-check.sh"
PR_HOOK = ROOT / ".cursor" / "hooks" / "pr-evidence-validation.sh"
INSTALL_SCRIPT = ROOT / "scripts" / "install.sh"

HOOK_ALLOWED_STATES = {"APPROVED", "IN PROGRESS", "VALIDATING", "COMPLETE"}


def _run_hook(
    script: Path,
    payload: dict,
    *,
    env: dict | None = None,
    cwd: Path | None = None,
) -> dict:
    merged = os.environ.copy()
    merged.pop("COMPASS_CAPTAIN_APPROVE", None)
    merged.pop("COMPASS_SKIP_PR_EVIDENCE", None)
    if env:
        merged.update(env)
    proc = subprocess.run(
        [str(script)],
        input=json.dumps(payload),
        cwd=str(cwd or ROOT),
        capture_output=True,
        text=True,
        check=False,
        env=merged,
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout
    return json.loads(proc.stdout)


def _git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", *args],
        cwd=str(repo),
        check=True,
        capture_output=True,
    )


def _init_repo(repo: Path, branch: str = "feature/k2-test") -> None:
    _git(repo, "init")
    _git(repo, "branch", "-M", "main")
    (repo / "README.md").write_text("# test\n", encoding="utf-8")
    _git(repo, "add", "README.md")
    subprocess.run(
        ["git", "-c", "user.email=t@t.com", "-c", "user.name=t", "commit", "-q", "-m", "init"],
        cwd=str(repo),
        check=True,
        capture_output=True,
    )
    if branch != "main":
        _git(repo, "checkout", "-b", branch)


def _commit_plan(repo: Path, text: str) -> None:
    (repo / "IMPLEMENTATION_PLAN.md").write_text(text, encoding="utf-8")
    _git(repo, "add", "IMPLEMENTATION_PLAN.md")
    subprocess.run(
        ["git", "-c", "user.email=t@t.com", "-c", "user.name=t", "commit", "-q", "-m", "plan"],
        cwd=str(repo),
        check=True,
        capture_output=True,
    )


def _with_evidence(repo: Path) -> None:
    ev = repo / ".agent" / "evidence"
    ev.mkdir(parents=True, exist_ok=True)
    (ev / "note.txt").write_text("ok\n", encoding="utf-8")


def _record(by: str = "Captain", approval_date: str = "2026-12-24") -> str:
    return (
        f"| Approved by | {by} |\n"
        f"| Approval date | {approval_date} |\n"
        "\n## Approval Record\n\nRecorded.\n"
    )


PARITY_CASES: list[tuple[str, str, bool]] = [
    (
        "table_approved",
        "| Field | Value |\n|---|---|\n| Plan ID | k2 |\n| Status | APPROVED |\n",
        True,
    ),
    (
        "bullet_approved",
        "- Plan ID: k2\n- Status: APPROVED\n",
        True,
    ),
    (
        "bare_status_bold",
        "Plan ID: k2\nStatus: **in   progress**\n",
        True,
    ),
    (
        "single_asterisk_validating",
        "- Plan ID: k2\n- Status: *validating*\n",
        True,
    ),
    (
        "backtick_complete",
        "| Plan ID | k2 |\n| Status | `COMPLETE` |\n",
        True,
    ),
    (
        "equivalent_duplicate",
        "- Plan ID: k2\n- Status: APPROVED\n| Status | **approved** |\n",
        True,
    ),
    (
        "fenced_ignored_real_approved",
        "```markdown\n| Status | PAUSED |\n```\n- Plan ID: k2\n- Status: APPROVED\n",
        True,
    ),
    (
        "tilde_fenced_only",
        "~~~\n| Status | APPROVED |\n~~~\n- Plan ID: k2\n",
        False,
    ),
    (
        "indented_code_only",
        "    | Status | APPROVED |\n\t- Status: APPROVED\n- Plan ID: k2\n",
        False,
    ),
    (
        "html_comment_only",
        "<!--\n| Status | APPROVED |\n-->\n- Plan ID: k2\n",
        False,
    ),
    (
        "negated_bullet",
        "- Plan ID: k2\n- Status: NOT APPROVED\n",
        False,
    ),
    (
        "negated_table",
        "| Plan ID | k2 |\n| Status | NOT APPROVED |\n",
        False,
    ),
    (
        "revoked_suffix",
        "| Plan ID | k2 |\n| Status | APPROVED (revoked) |\n",
        False,
    ),
    (
        "dash_suffix",
        "- Plan ID: k2\n- Status: APPROVED — paused\n",
        False,
    ),
    (
        "conflicting_table_and_bullet",
        "| Plan ID | k2 |\n| Status | APPROVED |\n- Status: PAUSED\n",
        False,
    ),
    (
        "inline_comment_hides_conflict",
        "- Plan ID: k2\n- Status: APPROVED <!-- note -->\n- Status: PAUSED\n",
        False,
    ),
    (
        "inline_comment_same_line_unrecognized",
        "- Plan ID: k2\n- Status: APPROVED <!-- note -->\n",
        False,
    ),
    (
        "non_ascii_spoof",
        "- Plan ID: k2\n- Status: \u0410PPROVED\n",
        False,
    ),
    (
        "draft",
        "| Plan ID | k2 |\n| Status | DRAFT |\n",
        False,
    ),
    (
        "awaiting_approval",
        "| Plan ID | k2 |\n| Status | AWAITING APPROVAL |\n",
        False,
    ),
    (
        "paused",
        "| Plan ID | k2 |\n| Status | PAUSED |\n",
        False,
    ),
    (
        "stopped",
        "| Plan ID | k2 |\n| Status | STOPPED |\n",
        False,
    ),
    (
        "rejected",
        "| Plan ID | k2 |\n| Status | REJECTED |\n",
        False,
    ),
    (
        "missing_status",
        "# Plan\n\nNo status declaration here.\n",
        False,
    ),
    (
        "extra_pipe_cell",
        "| Plan ID | k2 |\n| Status | APPROVED | extra |\n",
        False,
    ),
    (
        "multiline_fenced_with_nested_backticks",
        "````markdown\n```\n| Status | APPROVED |\n```\n````\n- Plan ID: k2\n",
        False,
    ),
]


class KernelHookAuthorityTests(unittest.TestCase):
    def test_parity_with_k1_parser_across_both_hooks(self) -> None:
        for name, body, expected_allow in PARITY_CASES:
            with self.subTest(case=name):
                _, k1_state = parse_plan_document(body)
                self.assertEqual(k1_state in HOOK_ALLOWED_STATES, expected_allow)

                with tempfile.TemporaryDirectory() as tmp:
                    repo = Path(tmp)
                    _init_repo(repo)
                    _with_evidence(repo)
                    _commit_plan(repo, f"# Plan\n\n{body}\n{_record()}")

                    edit_out = _run_hook(PLAN_HOOK, {"path": "src/app.py"}, cwd=repo)
                    pr_out = _run_hook(
                        PR_HOOK,
                        {"command": "gh pr create", "cwd": str(repo)},
                        cwd=repo,
                    )
                    want = "allow" if expected_allow else "deny"
                    self.assertEqual(edit_out["permission"], want, f"plan hook {name}: {edit_out}")
                    self.assertEqual(pr_out["permission"], want, f"pr hook {name}: {pr_out}")

    def test_approval_record_hygiene(self) -> None:
        cases = [
            ("valid_table", "| Status | APPROVED |\n| Approved by | Captain |\n| Approval date | 2026-12-24 |\n", "allow"),
            ("valid_bullet", "- Status: APPROVED\n- Approved by: Captain\n- Approval date: 2026-12-24\n", "allow"),
            ("placeholder_by", "| Status | APPROVED |\n| Approved by | TBD |\n| Approval date | 2026-12-24 |\n", "deny"),
            ("placeholder_date", "| Status | APPROVED |\n| Approved by | Captain |\n| Approval date | YYYY-MM-DD |\n", "deny"),
            ("conflicting_by", "| Status | APPROVED |\n| Approved by | Captain |\n- Approved by: Other\n| Approval date | 2026-12-24 |\n", "deny"),
            ("conflicting_date", "| Status | APPROVED |\n| Approved by | Captain |\n| Approval date | 2026-12-24 |\n- Approval date: 2026-12-25\n", "deny"),
            ("fenced_record_only", "| Status | APPROVED |\n```\n| Approved by | Captain |\n| Approval date | 2026-12-24 |\n```\n", "deny"),
            ("commented_record_only", "| Status | APPROVED |\n<!--\n| Approved by | Captain |\n| Approval date | 2026-12-24 |\n-->\n", "deny"),
            ("equivalent_duplicate_record", "| Status | APPROVED |\n| Approved by | Captain |\n- Approved by: Captain\n| Approval date | 2026-12-24 |\n", "allow"),
        ]
        for name, plan, want in cases:
            with self.subTest(case=name):
                with tempfile.TemporaryDirectory() as tmp:
                    repo = Path(tmp)
                    _init_repo(repo)
                    _commit_plan(repo, plan)
                    out = _run_hook(PLAN_HOOK, {"path": "src/app.py"}, cwd=repo)
                    self.assertEqual(out["permission"], want, f"{name}: {out}")

    def test_self_serve_write_exact_promotion_detection(self) -> None:
        # Real promotions denied without Captain env
        for body in (
            "| Status | APPROVED |\n",
            "- Status: **IN PROGRESS**\n",
            "Status: `VALIDATING`\n",
            "| Status | complete |\n",
        ):
            with self.subTest(promote=body):
                out = _run_hook(
                    PLAN_HOOK,
                    {"path": "IMPLEMENTATION_PLAN.md", "contents": body},
                )
                self.assertEqual(out["permission"], "deny")

        # Non-promoting edits (including negated text) are allowed without Captain env
        for body in (
            "- Status: NOT APPROVED\n",
            "| Status | DRAFT |\n",
            "| Status | AWAITING APPROVAL |\n",
            "| Status | APPROVED (revoked) |\n",
            "```\n| Status | APPROVED |\n```\n- Status: DRAFT\n",
        ):
            with self.subTest(non_promote=body):
                out = _run_hook(
                    PLAN_HOOK,
                    {"path": "IMPLEMENTATION_PLAN.md", "contents": body},
                )
                self.assertEqual(out["permission"], "allow", f"unexpected deny for {body!r}: {out}")

    def test_shell_negated_write_denied_as_opaque_not_promotion(self) -> None:
        out = _run_hook(
            PLAN_HOOK,
            {"command": 'echo "- Status: NOT APPROVED" > IMPLEMENTATION_PLAN.md'},
        )
        self.assertEqual(out["permission"], "deny")
        self.assertIn("opaque", out["agent_message"].lower())

        out_promote = _run_hook(
            PLAN_HOOK,
            {"command": 'echo "| Status | APPROVED |" > IMPLEMENTATION_PLAN.md'},
        )
        self.assertEqual(out_promote["permission"], "deny")
        self.assertIn("shell forge", out_promote["agent_message"].lower())

    def test_pr_evidence_accepts_template_table_and_denies_symlink(self) -> None:
        template = (ROOT / "templates" / "docs" / "IMPLEMENTATION_PLAN.md").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_repo(repo)
            _with_evidence(repo)
            # Shipped template is DRAFT -> deny
            _commit_plan(repo, template)
            out_draft = _run_hook(PR_HOOK, {"command": "gh pr create", "cwd": str(repo)}, cwd=repo)
            self.assertEqual(out_draft["permission"], "deny")

            # Template promoted to APPROVED -> allow
            approved = template.replace("| Status | DRAFT |", "| Status | APPROVED |", 1)
            _commit_plan(repo, approved)
            out_ok = _run_hook(PR_HOOK, {"command": "gh pr create", "cwd": str(repo)}, cwd=repo)
            self.assertEqual(out_ok["permission"], "allow")

            # Symlinked plan -> deny
            target = repo / "real-plan.md"
            target.write_text(approved, encoding="utf-8")
            (repo / "IMPLEMENTATION_PLAN.md").unlink()
            (repo / "IMPLEMENTATION_PLAN.md").symlink_to(target)
            out_sym = _run_hook(PR_HOOK, {"command": "gh pr create", "cwd": str(repo)}, cwd=repo)
            self.assertEqual(out_sym["permission"], "deny")

            # Soft skip still honored
            out_skip = _run_hook(
                PR_HOOK,
                {"command": "gh pr create", "cwd": str(repo)},
                cwd=repo,
                env={"COMPASS_SKIP_PR_EVIDENCE": "1"},
            )
            self.assertEqual(out_skip["permission"], "allow")

    def test_standalone_installed_product_repo_has_no_orchestrator_dep(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_repo(repo, branch="main")
            subprocess.run(
                [str(INSTALL_SCRIPT), str(repo)],
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertFalse((repo / "orchestrator").exists())
            _git(repo, "checkout", "-b", "feature/standalone")
            _with_evidence(repo)
            installed_plan_hook = repo / ".cursor" / "hooks" / "plan-approval-check.sh"
            installed_pr_hook = repo / ".cursor" / "hooks" / "pr-evidence-validation.sh"

            # Negated status must deny in standalone product repo
            _commit_plan(repo, f"- Status: NOT APPROVED\n{_record()}")
            env_clean = {"PYTHONPATH": ""}
            self.assertEqual(
                _run_hook(installed_plan_hook, {"path": "src/index.ts"}, cwd=repo, env=env_clean)["permission"],
                "deny",
            )
            self.assertEqual(
                _run_hook(installed_pr_hook, {"command": "gh pr create", "cwd": str(repo)}, cwd=repo, env=env_clean)["permission"],
                "deny",
            )

            # Valid table APPROVED must allow in standalone product repo
            _commit_plan(repo, f"| Status | **APPROVED** |\n{_record()}")
            self.assertEqual(
                _run_hook(installed_plan_hook, {"path": "src/index.ts"}, cwd=repo, env=env_clean)["permission"],
                "allow",
            )
            self.assertEqual(
                _run_hook(installed_pr_hook, {"command": "gh pr create", "cwd": str(repo)}, cwd=repo, env=env_clean)["permission"],
                "allow",
            )


if __name__ == "__main__":
    unittest.main()
