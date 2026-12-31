"""Use only isolated, local repositories and synthetic Captain fixtures."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

CONTROL = Path(__file__).resolve().parents[2]
LAUNCH = CONTROL / "scripts/northstar"
PLAN = "IMPLEMENTATION_PLAN.md"
DRAFT = """Status: AWAITING APPROVAL
Plan ID: trial
Approved by: TBD
Approval date: TBD

## Acceptance criteria

- Exercise local setup with optional guidance.
"""


class ProductLoop(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.root = self.base / "trial product"
        self.root.mkdir()
        self.git("init", "-q", "-b", "feature/trial")
        self.git("config", "user.name", "Trial")
        self.git("config", "user.email", "trial@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        self.git("config", "core.hooksPath", str(self.base / "hooks"))
        (self.root / PLAN).write_text(DRAFT)
        (self.root / "PROJECT_CONTEXT.md").write_text("Python")
        (self.root / ".agent").mkdir()
        (self.root / ".agent/COMPASS_VERSION").write_text("1.103.0\n")
        self.save("pending")

    def call(self, *cmd, ok=True, env=None, data=None):
        result = subprocess.run(
            cmd,
            cwd=CONTROL,
            input=data,
            text=True,
            capture_output=True,
            env=env,
            timeout=35,
        )
        self.assertEqual(
            result.returncode == 0, ok, (cmd, result.stderr, result.stdout[:200])
        )
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout if ok else result.stderr

    def git(self, *args):
        return self.call("git", "-C", self.root, *args).strip()

    def save(self, message):
        self.git("add", ".")
        self.git("commit", "-qm", message)

    def linked(self):
        linked = self.base / "linked product"
        self.git("worktree", "add", "-qb", "feature/linked", linked, "HEAD")
        self.root = linked

    def approve(self, rev=None, captain=True, enabled=True, ok=True):
        # Confined to the fixture root and one child process.
        self.assertTrue(self.root.is_relative_to(self.base))
        env = dict(
            os.environ,
            COMPASS_OPENUI_ENABLED=str(int(enabled)),
            COMPASS_CAPTAIN_APPROVE=str(int(captain)),
        )
        return self.call(
            LAUNCH,
            "ui",
            "approve",
            "--repo",
            self.root,
            "--commit",
            "--expected-revision",
            rev or hashlib.sha256(DRAFT.encode()).hexdigest()[:16],
            env=env,
            ok=ok,
        )

    def plan(self, slug, ok=True):
        return self.call(
            CONTROL / "scripts/capability-plan.sh",
            "--repo",
            self.root,
            "--plan-id",
            slug,
            "--json",
            "test feature",
            ok=ok,
        )

    def test_context_and_linked_checkout(self):
        def domains():
            self.plan("alpha")
            return json.loads(
                (self.root / ".agent/plans/alpha/resolve.json").read_text()
            )["domains_detected"]

        self.assertIn("python", domains())
        self.linked()
        (self.root / "PROJECT_CONTEXT.md").write_text("React dashboard")
        self.assertIn("react", domains())
        self.assertFalse((self.root / ".agent/capabilities").exists())
        self.plan("alpha", False)
        self.plan("../escape", False)
        self.plan("x/y", False)
        self.assertFalse((self.root / ".agent/escape").exists())

    def test_unsafe_planning(self):
        (self.root / ".agent/plans").symlink_to(self.base)
        self.plan("escape", False)
        self.assertFalse((self.base / "escape").exists())
        (self.root / ".agent/plans").unlink()
        (self.root / ".agent/COMPASS_VERSION").unlink()
        self.plan("missing", False)

    def test_denials(self):
        before = self.git("rev-parse", "HEAD")
        self.approve(captain=False, ok=False)
        self.approve(enabled=False, ok=False)
        self.approve("0" * 16, ok=False)
        self.git("switch", "-qc", "main")
        self.approve(ok=False)
        self.git("switch", "-q", "--detach")
        self.approve(ok=False)
        self.git("switch", "-q", "feature/trial")
        (self.root / ".git/MERGE_HEAD").write_text(before + "\n")
        self.approve(ok=False)
        (self.root / ".git/MERGE_HEAD").unlink()
        (self.root / "other").write_text("preserve")
        self.approve(ok=False)
        self.git("add", "other")
        self.approve(ok=False)
        self.assertEqual(self.git("rev-parse", "HEAD"), before)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "other")
        self.assertEqual((self.root / PLAN).read_text(), DRAFT)

    def test_hook_failure_and_retry(self):
        self.linked()
        hook = self.base / "hooks/pre-commit"
        hook.parent.mkdir()
        hook.write_text("#!/bin/sh\nexit 1\n")
        hook.chmod(0o700)
        self.assertIn("restored", self.approve(ok=False))
        self.assertEqual(self.git("status", "--porcelain"), "")
        hook.unlink()
        outcome = json.loads(self.approve())
        self.assertEqual(outcome["commit"], self.git("rev-parse", "HEAD"))
        self.assertEqual(self.git("diff", "--name-only", "HEAD^", "HEAD"), PLAN)
        self.approve(ok=False)

    def review(self, base, *extra, ok=True):
        output = self.call(
            LAUNCH, "review", "--repo", self.root, "--base", base, *extra, ok=ok
        )
        return json.loads(output)["boundary"] if ok else output

    def test_snapshot_detects_defect_and_repair(self):
        shutil.copytree(CONTROL / "tests/fixtures/context/src", self.root / "src")
        self.save("base")
        base = self.git("rev-parse", "HEAD")
        client = self.root / "src/api/client.ts"
        original = client.read_text()
        client.write_text(original.replace("buildForm(title, [])", "buildForm(title)"))
        self.save("wrong arity")
        bad = self.git("rev-parse", "HEAD")
        self.assertGreater(self.review(base)["candidates"], 0)
        client.write_text(original + "\n")
        (self.root / "src/api/new.ts").write_text("export const value = 1;\n")
        self.save("repair")
        cache = self.root / ".agent/inodes"
        cache.mkdir()
        stale = cache / "index.json"
        stale.write_text("invalid")
        fixed = self.review(base)
        self.assertEqual(fixed["coverage"], "checked")
        self.assertEqual(fixed["candidates"], 0)
        self.assertIn("src/api/new.ts", fixed["checked_paths"])
        self.assertGreater(self.review(base, "--head", bad)["candidates"], 0)
        self.assertEqual(stale.read_text(), "invalid")
        self.assertFalse(self.review(base, "--no-boundary-check")["enabled"])
        self.assertIn(
            "cannot resolve", self.review(base, "--head", "invalid", ok=False)
        )

    def test_active_record_and_symlink_denials(self):
        for record in [
            DRAFT + "Status: COMPLETE\n",
            DRAFT + "Approved by: Another\n",
            DRAFT.replace("Approved by: TBD", ""),
        ]:
            (self.root / PLAN).write_text(record)
            self.save("invalid")
            self.approve(hashlib.sha256(record.encode()).hexdigest()[:16], ok=False)
        target = self.base / "outside"
        target.write_text(DRAFT)
        (self.root / PLAN).unlink()
        (self.root / PLAN).symlink_to(target)
        self.save("link")
        self.approve(ok=False)
        self.assertEqual(target.read_text(), DRAFT)

    def test_review_failure_and_unverified_diff(self):
        base = self.git("rev-parse", "HEAD")
        (self.root / "link.py").symlink_to(self.base / "outside")
        self.save("unsafe")
        self.assertIn("preparation failed", self.review(base, ok=False))
        output = self.call(
            LAUNCH,
            "review",
            "--repo",
            self.root,
            "--diff-file",
            CONTROL / "tests/fixtures/code-review/boundary/clean-change.diff",
        )
        self.assertEqual(json.loads(output)["boundary"]["coverage"], "incomplete")

    def test_installed_loop(self):
        self.call(CONTROL / "scripts/install.sh", "--force", self.root)
        self.call(CONTROL / "scripts/install.sh", "--cooperative-only", self.root)
        self.plan("trial")
        self.save("installed")
        self.linked()

        def probe(name, payload):
            output = subprocess.check_output(
                [self.root / ".cursor/hooks" / (name + ".sh")],
                input=json.dumps(payload),
                text=True,
                cwd=self.root,
            )
            return json.loads(output)["permission"]

        edit = {"path": "assistant.py", "contents": "# trial"}
        self.assertEqual(probe("plan-approval-check", edit), "deny")
        approved = json.loads(self.approve())
        self.assertEqual(probe("plan-approval-check", edit), "allow")
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.git(
            "apply",
            "--include=assistant.py",
            "--include=check_replay.py",
            "--include=tests/*.py",
            "--include=.agent/cooperative/workflows/setup.json",
            CONTROL / ".agent/evidence/cooperative-product-loop/setup.patch",
        )
        self.save("feature")
        self.call(CONTROL / "scripts/doctor.sh", "--cooperative", self.root)
        checked = self.review(approved["commit"])
        self.assertEqual(checked["coverage"], "checked")
        self.assertEqual(len(checked["checked_paths"]), 4)
        self.assertFalse((self.root / ".agent/inodes").exists())
        self.assertEqual(
            probe("pr-evidence-validation", {"command": "gh pr create --draft"}),
            "allow",
        )
        packet = self.base / "packet.json"
        self.call(
            LAUNCH,
            "handoff",
            "create",
            "--from-provider",
            "codex",
            "--from-model",
            "fixture",
            "--to-provider",
            "codex",
            "--to-model",
            "fixture",
            "--task-class",
            "review",
            "--objective",
            "Check setup",
            "--next-action",
            "Review trial",
            "--plan",
            self.root / PLAN,
            "--plan-id",
            "trial",
            "--output",
            packet,
            "--apply",
            "--json",
        )
        verified = self.call(
            LAUNCH,
            "handoff",
            "verify",
            "--path",
            packet,
            "--expected-plan-id",
            "trial",
            "--expected-revision",
            approved["revision"],
            "--json",
        )
        self.assertTrue(json.loads(verified)["valid"])
        briefing = json.loads(
            self.call(
                LAUNCH, "briefing", "show", "--repo", self.root, "--format", "json"
            )
        )
        self.assertIn('"state": "APPROVED"', json.dumps(briefing["bridge"]))
        branch = self.git("branch", "--show-current")
        self.root = self.base / "trial product"
        self.git("switch", "-qc", "chore/integration", approved["commit"])
        self.git("merge", "--no-ff", "-qm", "integrate", branch)
        self.assertEqual(self.git("status", "--porcelain"), "")
        import sys

        for command in [
            ["-m", "unittest", "discover", "-s", "tests", "-p", "test_setup.py"],
            ["check_replay.py", LAUNCH],
        ]:
            subprocess.run(
                [sys.executable, "-B", *command],
                cwd=self.root,
                check=True,
                capture_output=True,
                timeout=30,
            )
        self.git("revert", "--no-edit", "-m", "1", "HEAD")
        self.assertEqual(
            self.git("rev-parse", "HEAD^{tree}"),
            self.git("rev-parse", approved["commit"] + "^{tree}"),
        )
