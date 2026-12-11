"""Public CLI acceptance for opt-in closeout note capture."""

import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parents[2]


class CloseoutCaptureTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.repo = Path(workspace.name) / "product"
        self.sessions = self.repo / ".agent/sessions"
        self.sessions.mkdir(parents=True)
        self.note = self.sessions / "review.md"
        self.env = dict(os.environ, COMPASS_BRAIN_ENABLED="1", COMPASS_SESSION_MEMORY_ENABLED="1")

    def cli(self, *args):
        return subprocess.run(
            [str(ROOT / "scripts/northstar"), "brain", "memory", *args, "--repo", str(self.repo)],
            cwd=self.repo.parent, env=self.env, capture_output=True, text=True,
        )

    def data(self, *args):
        result = self.cli(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def capture(self):
        return self.data("capture", "--path", ".agent/sessions/review.md")

    def test_template_note_and_repeated_capture(self):
        template = (ROOT / "templates/agent/SESSION_NOTE.md").read_text()
        body = template.replace("## Intent\n", "## Intent\n\nVerify telescope alignment.\n")
        self.note.write_text(body)
        with ThreadPoolExecutor(max_workers=3) as pool:
            captures = list(pool.map(lambda _: self.capture(), range(3)))
        self.assertCountEqual([c["status"] for c in captures], ["ingested", "already_captured", "already_captured"])
        obs_id = captures[0]["observation_id"]
        self.assertEqual({c["observation_id"] for c in captures}, {obs_id})
        doc = self.data("show", "--id", obs_id)
        self.assertEqual(doc["body"], body)
        self.assertEqual(doc["source"]["path"], ".agent/sessions/review.md")
        self.assertEqual(doc["title"], "Session note")
        self.assertEqual(doc["summary"], "Verify telescope alignment.")
        self.assertFalse(doc["approved_for_execution"])
        self.assertFalse(doc["authority_mutation"])
        self.assertEqual(self.data("search", "--query", "telescope")["results"][0]["observation_id"], obs_id)
        self.assertEqual(len(self.data("timeline")["results"]), 1)
        self.assertEqual(self.note.read_text(), body)
        self.note.write_text("Alignment rechecked.\n")
        updated = self.capture()
        self.assertNotEqual(obs_id, updated["observation_id"])
        self.assertEqual(self.data("show", "--id", updated["observation_id"])["title"], "review")
        self.assertEqual(len(self.data("timeline")["results"]), 2)

    def test_gate_and_rejection_paths(self):
        self.note.write_text("Completed.\n")
        for gate in ("COMPASS_BRAIN_ENABLED", "COMPASS_SESSION_MEMORY_ENABLED"):
            self.env[gate] = "0"
            result = self.cli("capture", "--path", str(self.note))
            self.assertEqual(result.returncode, 2)
            self.assertIn(gate, result.stderr)
            self.env[gate] = "1"
        outside = self.repo / "outside.md"
        outside.write_text("outside")
        (self.sessions / "link.md").symlink_to(outside)
        for path in (outside, self.sessions / "link.md", self.sessions / "missing.md", self.sessions):
            self.assertNotEqual(self.cli("capture", "--path", str(path)).returncode, 0)
        for value in (b"  \n", b"api_key=synthetic-private-value", b"\xff", b"a\x00b"):
            self.note.write_bytes(value)
            result = self.cli("capture", "--path", str(self.note))
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("synthetic-private-value", result.stderr)
        self.assertFalse((self.repo / ".agent/session-memory").exists())

    def test_reject_redirected_observation_store(self):
        self.note.write_text("Completed.\n")
        target = self.repo.parent / "external-store"
        target.mkdir()
        (self.repo / ".agent/session-memory").symlink_to(target, target_is_directory=True)
        result = self.cli("capture", "--path", str(self.note))
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(list(target.iterdir()), [])
