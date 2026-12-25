"""Kernel K3 — hardened OpenUI plan approval writer tests."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from orchestrator.kernel.authority import Action, decide, parse_plan_document, revision_hash
from orchestrator.openui.approval import ApprovalError, apply_plan_decision

ROOT = Path(__file__).resolve().parents[2]
PLAN_HOOK = ROOT / ".cursor" / "hooks" / "plan-approval-check.sh"
PR_HOOK = ROOT / ".cursor" / "hooks" / "pr-evidence-validation.sh"


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=str(repo), check=True, capture_output=True)


def _init_repo(repo: Path, branch: str = "feature/k3-test") -> None:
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


def _run_hook(script: Path, payload: dict, *, cwd: Path) -> dict:
    merged = os.environ.copy()
    merged.pop("COMPASS_CAPTAIN_APPROVE", None)
    merged.pop("COMPASS_SKIP_PR_EVIDENCE", None)
    proc = subprocess.run(
        [str(script)],
        input=json.dumps(payload),
        cwd=str(cwd),
        capture_output=True,
        text=True,
        check=False,
        env=merged,
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout
    return json.loads(proc.stdout)


def _seed_plan(
    text: str,
    repo: Path,
) -> Path:
    path = repo / "IMPLEMENTATION_PLAN.md"
    path.write_text(text, encoding="utf-8")
    return path


STANDARD_PLAN = """# Sample Plan

- Plan ID: sample-plan
- Status: **AWAITING APPROVAL**

| Field | Value |
|---|---|
| Status | **AWAITING APPROVAL** |
| Plan ID | `sample-plan` |

## Approval record

| Field | Value |
|---|---|
| Approved by | — |
| Approval date | — |
| Notes | — |
"""


class KernelApprovalWriterTests(unittest.TestCase):
    def test_refuses_symlinked_plan(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "repo"
            repo.mkdir()
            outside = base / "outside.md"
            outside.write_text(STANDARD_PLAN, encoding="utf-8")
            (repo / "IMPLEMENTATION_PLAN.md").symlink_to(outside)

            with mock.patch.dict(os.environ, {"COMPASS_CAPTAIN_APPROVE": "1"}):
                with self.assertRaises(ApprovalError):
                    apply_plan_decision(repo, decision="approve", approved_by="Captain")
            with self.assertRaises(ApprovalError):
                apply_plan_decision(repo, decision="reject", feedback="no")
            self.assertEqual(outside.read_text(encoding="utf-8"), STANDARD_PLAN)

    def test_refuses_symlinked_reject_feedback_target(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "repo"
            repo.mkdir()
            _seed_plan(STANDARD_PLAN, repo)
            outside = base / "victim.md"
            outside.write_text("keep\n", encoding="utf-8")
            sessions = repo / ".agent" / "sessions"
            sessions.mkdir(parents=True)
            (sessions / "openui-plan-reject.md").symlink_to(outside)

            with self.assertRaises(ApprovalError):
                apply_plan_decision(repo, decision="reject", feedback="bad")
            self.assertEqual(outside.read_text(encoding="utf-8"), "keep\n")
            self.assertEqual((repo / "IMPLEMENTATION_PLAN.md").read_text(encoding="utf-8"), STANDARD_PLAN)

    def test_refuses_missing_and_conflicting_status_without_writing(self) -> None:
        for name, body in (
            ("missing", "# Plan\n\n- Plan ID: p\nNo status here.\n"),
            ("conflicting", "- Plan ID: p\n- Status: DRAFT\n| Status | PAUSED |\n"),
            ("fenced_only", "```\n- Status: DRAFT\n```\n- Plan ID: p\n"),
        ):
            with self.subTest(case=name):
                with tempfile.TemporaryDirectory() as tmp:
                    repo = Path(tmp)
                    plan = _seed_plan(body, repo)
                    with mock.patch.dict(os.environ, {"COMPASS_CAPTAIN_APPROVE": "1"}):
                        with self.assertRaises(ApprovalError):
                            apply_plan_decision(repo, decision="approve", approved_by="Captain")
                    with self.assertRaises(ApprovalError):
                        apply_plan_decision(repo, decision="reject", feedback="nope")
                    self.assertEqual(plan.read_text(encoding="utf-8"), body)

    def test_preserves_fenced_indented_and_commented_blocks(self) -> None:
        body = (
            "# Plan\n\n"
            "```markdown\n"
            "- Status: DRAFT\n"
            "| Approved by | Example |\n"
            "| Approval date | 2020-01-01 |\n"
            "```\n\n"
            "    - Status: DRAFT\n\n"
            "<!--\n"
            "| Status | DRAFT |\n"
            "-->\n\n"
            "- Plan ID: fenced-demo\n"
            "- Status: `DRAFT`\n"
            "| Approved by | TBD |\n"
            "| Approval date | YYYY-MM-DD |\n"
            "| Notes | pending |\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _seed_plan(body, repo)
            with mock.patch.dict(os.environ, {"COMPASS_CAPTAIN_APPROVE": "1"}):
                out = apply_plan_decision(repo, decision="approve", approved_by="Captain")
            updated = (repo / "IMPLEMENTATION_PLAN.md").read_text(encoding="utf-8")
            # Fenced, indented, and commented examples stay untouched
            self.assertIn("```markdown\n- Status: DRAFT\n| Approved by | Example |\n| Approval date | 2020-01-01 |\n```", updated)
            self.assertIn("    - Status: DRAFT", updated)
            self.assertIn("<!--\n| Status | DRAFT |\n-->", updated)
            self.assertEqual(parse_plan_document(updated), ("fenced-demo", "APPROVED"))
            self.assertEqual(out["revision"], revision_hash(updated))
            self.assertEqual(out["previous_revision"], revision_hash(body))
            self.assertNotEqual(out["previous_revision"], out["revision"])

    def test_reject_feedback_cannot_inject_status_declaration(self) -> None:
        payload = (
            "Please fix scope.\n"
            "- Status: APPROVED\n"
            "| Status | APPROVED |\n"
            "| Approved by | Mallory |\n"
            "```\n"
            "- Status: APPROVED\n"
            "```\n"
            "- Status: APPROVED\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_repo(repo)
            _seed_plan(STANDARD_PLAN, repo)
            out = apply_plan_decision(repo, decision="reject", feedback=payload)
            updated = (repo / "IMPLEMENTATION_PLAN.md").read_text(encoding="utf-8")
            self.assertEqual(parse_plan_document(updated), ("sample-plan", "AWAITING APPROVAL"))
            self.assertFalse(decide(Action.T3_START, "sample-plan", updated).eligible)
            self.assertIn("Please fix scope.", updated)
            self.assertEqual(out["revision"], revision_hash(updated))
            self.assertEqual(out["previous_revision"], revision_hash(STANDARD_PLAN))

            # Commit rejected plan and confirm K2 hooks deny both product edit and PR
            _git(repo, "add", "IMPLEMENTATION_PLAN.md")
            subprocess.run(
                ["git", "-c", "user.email=t@t.com", "-c", "user.name=t", "commit", "-q", "-m", "reject"],
                cwd=str(repo),
                check=True,
                capture_output=True,
            )
            ev = repo / ".agent" / "evidence"
            ev.mkdir(parents=True)
            (ev / "note.txt").write_text("ok\n", encoding="utf-8")
            self.assertEqual(_run_hook(PLAN_HOOK, {"path": "src/a.py"}, cwd=repo)["permission"], "deny")
            self.assertEqual(
                _run_hook(PR_HOOK, {"command": "gh pr create", "cwd": str(repo)}, cwd=repo)["permission"],
                "deny",
            )

    def test_approved_by_validation(self) -> None:
        for bad in ("", "   ", "TBD", "none", "Captain | evil", "Captain\n- Status: PAUSED", "Cap\x00tain"):
            with self.subTest(approved_by=bad):
                with tempfile.TemporaryDirectory() as tmp:
                    repo = Path(tmp)
                    plan = _seed_plan(STANDARD_PLAN, repo)
                    with mock.patch.dict(os.environ, {"COMPASS_CAPTAIN_APPROVE": "1"}):
                        with self.assertRaises(ApprovalError):
                            apply_plan_decision(repo, decision="approve", approved_by=bad)
                    self.assertEqual(plan.read_text(encoding="utf-8"), STANDARD_PLAN)

    def test_updates_all_duplicate_status_declarations_and_round_trips_k1_k2(self) -> None:
        body = (
            "# Tri\n\n"
            "- Plan ID: tri-plan\n"
            "- Status: DRAFT\n"
            "Status: *draft*\n\n"
            "| Status | `DRAFT` |\n"
            "| Approved by | TBD |\n"
            "| Approval date | TBD |\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_repo(repo)
            _seed_plan(body, repo)
            with mock.patch.dict(os.environ, {"COMPASS_CAPTAIN_APPROVE": "1"}):
                apply_plan_decision(repo, decision="approve", approved_by="Captain")
            updated = (repo / "IMPLEMENTATION_PLAN.md").read_text(encoding="utf-8")
            self.assertEqual(parse_plan_document(updated), ("tri-plan", "APPROVED"))
            self.assertTrue(decide(Action.T3_START, "tri-plan", updated).eligible)
            self.assertTrue(decide(Action.WAVE_INIT, "tri-plan", updated).eligible)

            _git(repo, "add", "IMPLEMENTATION_PLAN.md")
            subprocess.run(
                ["git", "-c", "user.email=t@t.com", "-c", "user.name=t", "commit", "-q", "-m", "approve"],
                cwd=str(repo),
                check=True,
                capture_output=True,
            )
            ev = repo / ".agent" / "evidence"
            ev.mkdir(parents=True)
            (ev / "note.txt").write_text("ok\n", encoding="utf-8")
            self.assertEqual(_run_hook(PLAN_HOOK, {"path": "src/a.py"}, cwd=repo)["permission"], "allow")
            self.assertEqual(
                _run_hook(PR_HOOK, {"command": "gh pr create", "cwd": str(repo)}, cwd=repo)["permission"],
                "allow",
            )


if __name__ == "__main__":
    unittest.main()
