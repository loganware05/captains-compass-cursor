"""Public quality report contract using a self-contained Git history."""
import copy
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[2]


class QualityTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name) / "repo"
        self.repo.mkdir()
        self.file = self.repo.parent / "manifest.json"
        self.git("init", "-q")
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        (self.repo / "plan.md").write_text("Approved.\nKeep the source.\n")
        self.git("add", "plan.md")
        self.git("commit", "-qm", "baseline")
        head = self.git("rev-parse", "HEAD")
        self.base = "https://github.com/example/product"
        self.data = dict(repository="example/product", issue=2, pr=3, head=head, merge=head,
                         pr_url=self.base + "/pull/3", approval=dict(path="plan.md", quote="Approved."),
                         criteria=[dict(requirement=dict(path="plan.md", quote="Keep the source."), evidence=[])])

    def git(self, *args):
        return subprocess.check_output(["git", "-C", self.repo, *args], text=True).strip()

    def cli(self, data):
        self.file.write_text(json.dumps(data))
        return subprocess.run([ROOT / "scripts/northstar", "review", "quality", "--repo", self.repo,
                               "--manifest", self.file], capture_output=True, text=True)

    def test_history_unknowns_and_reproducibility(self):
        first = self.cli(self.data)
        self.assertEqual(first.returncode, 0, first.stderr)
        report = json.loads(first.stdout)
        self.assertIsNone(report["reviews"])
        self.assertIsNone(report["checks"])
        self.assertTrue(all(v is None for v in report["observations"].values()))
        self.assertEqual(report["criteria"][0]["evidence"], [])
        self.assertTrue(report["criteria"][0]["requirement"]["url"].endswith("/plan.md#L2"))
        (self.repo / "plan.md").write_text("New baseline")
        self.git("commit", "-qam", "new plan")
        (self.repo / "plan.md").write_text("Uncommitted edits")
        before = self.git("status", "--porcelain")
        self.assertEqual(self.cli(self.data).stdout, first.stdout)
        self.assertEqual(self.git("status", "--porcelain"), before)

    def test_hosted_outcomes(self):
        self.data.update(reviews=[], checks=[
            dict(head=self.data["head"], name=result, conclusion=result, url=self.base+"/runs/1")
            for result in ("neutral", "failure")])
        proc = self.cli(self.data)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(report["reviews"], [])
        self.assertEqual(report["checks"], self.data["checks"])
        self.assertIsNone(report["observations"]["defects"])
        self.data["checks"][0]["head"] = "0" * 40
        self.assertIn("PR head", self.cli(self.data).stderr)

    def test_reject_inconsistent_evidence(self):
        for field, value in (("path", "../plan.md"), ("path", "/plan.md"), ("quote", "Missing")):
            data = copy.deepcopy(self.data)
            data["approval"][field] = value
            self.assertNotEqual(self.cli(data).returncode, 0)
        self.git("remote", "add", "origin", self.base + "-other.git")
        self.assertIn("remotes", self.cli(self.data).stderr)
