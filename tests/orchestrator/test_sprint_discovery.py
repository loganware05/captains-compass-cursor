"""Frozen PR 2 examples using synthetic Git state and offline issue metadata."""
import json
import subprocess
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from orchestrator import sprint_discovery as sd

NOW = datetime(2026, 12, 20, 18, tzinfo=timezone.utc)
REPO = "sample/north"
CLI = Path(__file__).resolve().parents[2] / "scripts/northstar"


def record(number, **extra):
    return dict({"id": f"issue-{number}", "priority": 2, "objective": "ship",
                 "risk": "low", "effort": "small", "acceptance": "Run tests",
                 "outcome": "Ship fix", "dependencies": [], "evidence": ["facts.md"],
                 "status": "open"}, **extra)


def issue(n, state="open"):
    return {"number": n, "state": state, "updated_at": "2026-12-20T12:00:00Z"}


class Discovery(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.git("init", "-q")
        self.git("remote", "add", "origin", f"https://github.com/{REPO}.git")
        (self.root / "facts.md").write_text("private text")
        self.commit()

    def git(self, *args):
        return subprocess.check_output(["git", "-c", "core.hooksPath=/dev/null", *args],
                                       cwd=self.root, text=True).strip()

    def commit(self, *rows):
        (self.root / "PROGRESS.md").write_text("".join("Sprint: " + json.dumps(r) + "\n" for r in rows))
        self.git("add", ".")
        self.git("-c", "user.name=Example", "-c", "user.email=x@example.invalid", "commit", "-qm", "test")
        self.sha = self.git("rev-parse", "HEAD")

    def discover(self, *issues, notes=None, **changes):
        snapshot = dict({"version": "1", "repository": REPO, "revision": self.sha,
                         "observed_at": NOW.isoformat(), "complete": True, "issues": issues}, **changes)
        (self.root / "snapshot.json").write_text(json.dumps(snapshot))
        if notes:
            (self.root / "notes.json").write_text(json.dumps(
                {"version": "1", "repository": REPO, "revision": self.sha, "items": notes}))
        with patch.object(sd, "fetch", side_effect=AssertionError("unexpected network")):
            return sd.discover(self.root, "ship", 3, snapshot="snapshot.json",
                               annotations="notes.json" if notes else None, now=NOW)

    def test_december_holds(self):
        notes = {"issue-392": {"status": "paused"}, "issue-393": {"status": "paused"},
                 "issue-237": {"status": "deferred"}}
        r = self.discover(*map(issue, [392, 393, 237, 7]), notes=notes)
        self.assertFalse(r["proposal"]["ready"])
        for key, value in notes.items():
            self.assertIn(value["status"], r["findings"][key]["reason"])
        self.assertIn("objective", r["findings"]["issue-7"]["reason"])

    def test_evidence_changes_and_export(self):
        self.commit(record(2, dependencies=["issue-1"]), record(1, status="completed"))
        r = self.discover(issue(2), issue(1, "closed"))
        self.assertEqual(r["proposal"]["ready"], ["issue-2"])
        self.assertEqual(len(r["export"]["candidates"]), 2)
        self.assertEqual(r, self.discover(issue(1, "closed"), issue(2)))
        self.assertFalse(self.discover(issue(2, "closed"), issue(1, "closed"))["proposal"]["ready"])
        (self.root / "facts.md").write_text("modified")
        self.assertFalse(self.discover(issue(2), issue(1, "closed"))["proposal"]["ready"])

    def test_held_branch_and_dedup(self):
        self.commit(record(1, status="paused"), record(2, dependencies=["issue-1"]))
        r = self.discover(issue(1), issue(2), dict(issue(3), pull_request={}))
        self.assertEqual(sorted(r["findings"]), ["issue-1", "issue-2"])
        self.assertFalse(r["export"]["candidates"])
        self.assertIn("issue-1", r["findings"]["issue-2"]["reason"])

    def test_age_and_scope(self):
        self.commit(record(1))
        for changes in [{"revision": "a"*40}, {"observed_at": "2026-12-18T18:00:00Z"},
                        {"observed_at": "2026-12-22T18:00:00Z"}, {"observed_at": None}]:
            self.assertFalse(self.discover(issue(1), **changes)["proposal"]["ready"])
        for changes in [{"complete": False}, {"repository": "other/north"}]:
            with self.assertRaises(ValueError):
                self.discover(issue(1), **changes)

    def test_local_cli(self):
        self.commit(record(1, outcome="<script>"))
        def run(fmt):
            return subprocess.check_output([CLI, "sprint", "discover", "--objective", "ship",
                                            "--format", fmt], cwd=self.root, text=True, timeout=20)
        before = self.git("status", "--porcelain")
        report = json.loads(run("json"))
        self.assertEqual(report["proposal"]["ready"], ["issue-1"])
        md = run("markdown")
        self.assertIn(report["proposal"]["decision"], md)
        self.assertNotIn("<script>", md)
        self.assertNotIn("private text", md)
        self.assertEqual(before, self.git("status", "--porcelain"))
