"""Frozen synthetic sprint scenarios. All repository operations use a disposable checkout."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

CLI = Path(__file__).resolve().parents[2] / "scripts/northstar"
LEDGER = ".agent/evidence/n1-operational-reconciliation/CLOSEOUT_LEDGER.json"


def item(key, **changes):
    return dict({
        "id": key, "objective": "ship", "outcome": "Deliver " + key,
        "acceptance": "Check " + key, "dependencies": [], "status": "open",
        "priority": 2, "risk": "low", "effort": "small", "evidence": ["facts.md"],
    }, **changes)


class Sprint(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.git("init", "-q")
        (self.root / "facts.md").write_text("private contents")
        (self.root / "other.md").write_text("other")
        self.sha = self.commit()

    def git(self, *args):
        return subprocess.check_output(["git", "-c", "core.hooksPath=/dev/null", *args],
                                       cwd=self.root, text=True).strip()

    def commit(self):
        self.git("add", ".")
        self.git("-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                 "commit", "-qm", "fixture")
        return self.git("rev-parse", "HEAD")

    def invoke(self, rows, size=3, fmt="json", error=False):
        path = self.root / "input.json"
        path.write_text(json.dumps({"version": "1", "revision": self.sha, "candidates": rows}))
        def snapshot():
            return {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*")
                    if p.is_file() and not p.is_symlink()}
        before = snapshot()
        run = subprocess.run([CLI, "sprint", "propose", "--repo", self.root,
                              "--objective", "ship", "--candidates", "input.json",
                              "--size", str(size), "--format", fmt], cwd=self.root,
                             capture_output=True, text=True, timeout=15,
                             env={**os.environ, "COMPASS_PROFILE": "invalid", "PYTHONPATH": "."})
        self.assertEqual(snapshot(), before)
        self.assertNotIn("private contents", run.stdout + run.stderr)
        if error:
            self.assertEqual(run.returncode, 2)
            self.assertFalse(run.stdout)
            self.assertNotIn("Traceback", run.stderr)
            return
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout) if fmt == "json" else run.stdout

    def test_priority_dependencies_and_ties(self):
        rows = [item("z"), item("b"), item("a"), item("c", dependencies=["z"]),
                item("d", priority=1, dependencies=["c"]), item("top", priority=1)]
        result = self.invoke(rows)
        self.assertEqual(result, self.invoke(rows[::-1]))
        self.assertEqual(result["ready"], ["top", "z", "a"])
        self.assertEqual(result["conditional"], ["c", "d"])
        self.assertEqual(result["alternative"], "b")
        rows[1]["priority"] = 1
        self.assertEqual(self.invoke(rows, 1)["ready"], ["b"])

    def test_completion_and_holds(self):
        rows = [item("done", status="completed"), item("a", dependencies=["done"]),
                item("b", status="paused", priority=1), item("c", dependencies=["b"]),
                item("d", status="unauthorized"), item("e", status="deferred")]
        self.assertEqual(self.invoke(rows)["ready"], ["a"])
        result = self.invoke(rows[2:])
        self.assertFalse(result["ready"] or result["conditional"])
        self.assertIn("paused", result["items"]["b"]["reason"])
        self.assertIn("b", result["items"]["c"]["reason"])
        self.assertTrue(result["decision"])

    def test_quality_and_objective(self):
        rows = [item("a", risk="high"), item("b", effort="large"), item("c"),
                item("d", objective="unrelated", priority=1)]
        self.assertEqual(self.invoke(rows)["ready"], ["c", "b", "a"])

    def test_evidence(self):
        (self.root / "facts.md").write_text("new")
        rows = [item("a"), item("b", evidence=["other.md"]), item("c", evidence=["absent"])]
        result = self.invoke(rows)
        self.assertTrue(result["dirty"])
        self.assertEqual(result["ready"], ["b"])
        self.assertIn("dirty", result["items"]["a"]["reason"])
        self.sha = "0" * 40
        self.assertFalse(self.invoke(rows)["ready"])

    def test_closeout_conflict(self):
        ledger = self.root / LEDGER
        ledger.parent.mkdir(parents=True)
        ledger.write_text(json.dumps({"items": [{"item_id": "a", "status": "completed"}]}))
        self.sha = self.commit()
        self.assertEqual(self.invoke([item("a"), item("b")])["ready"], ["b"])

    def test_invalid_inputs(self):
        (self.root / "link").symlink_to("/etc/passwd")
        for rows in ([item("a"), item("a")], [item("a", dependencies=["b"])],
                     [item("a", dependencies=["b"]), item("b", dependencies=["a"])],
                     [item("a", approved=True)], [item("a", priority=True)],
                     [item("a", evidence=["../escape"])], [item("a", evidence=["link"])],
                     [item("a", evidence=["/etc/passwd"])], [item("a", evidence=[".git/config"])]):
            with self.subTest(rows=rows):
                self.invoke(rows, error=True)

    def test_markdown_and_hostile_text(self):
        rows = [item("a", outcome="$(touch injected) <script>"), item("b", status="paused")]
        result = self.invoke(rows)
        md = self.invoke(rows, fmt="markdown")
        self.assertNotIn("<script>", md)
        self.assertIn(self.sha, md)
        for key, record in result["items"].items():
            self.assertIn(record["reason"], md)
        self.assertNotIn("approved_for_execution", result)
