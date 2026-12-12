"""Frozen #381 acceptance: searchable C2 capture model/issue/PR fields."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class CaptureSearchFieldTests(unittest.TestCase):
    def setUp(self) -> None:
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.repo = Path(workspace.name) / "product"
        self.sessions = self.repo / ".agent/sessions"
        self.sessions.mkdir(parents=True)
        self.note = self.sessions / "review.md"
        self.env = dict(
            os.environ,
            COMPASS_BRAIN_ENABLED="1",
            COMPASS_SESSION_MEMORY_ENABLED="1",
        )

    def cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [str(ROOT / "scripts/northstar"), "brain", "memory", *args, "--repo", str(self.repo)],
            cwd=self.repo.parent,
            env=self.env,
            capture_output=True,
            text=True,
        )

    def data(self, *args: str):
        result = self.cli(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def capture(self):
        return self.data("capture", "--path", ".agent/sessions/review.md")

    def test_body_only_model_is_searchable(self) -> None:
        self.note.write_text(
            "# Session note\n\n## Intent\n\nPreserve closeout context.\n\n"
            "Implemented with GPT-6.2 Astra (high).\n",
            encoding="utf-8",
        )
        captured = self.capture()
        hits = self.data("search", "--query", "Astra")["results"]
        self.assertTrue(hits)
        self.assertEqual(hits[0]["observation_id"], captured["observation_id"])
        shown = self.data("show", "--id", captured["observation_id"])
        self.assertEqual(shown["model"], "GPT-6.2 Astra")
        self.assertFalse(shown["approved_for_execution"])
        self.assertFalse(shown["authority_mutation"])

    def test_issue_and_pr_are_searchable(self) -> None:
        self.note.write_text(
            "# Session note\n\n## Intent\n\nRecord identifiers.\n\n"
            "Issue #377 landed as PR #378.\n",
            encoding="utf-8",
        )
        captured = self.capture()
        obs = captured["observation_id"]
        self.assertEqual(self.data("search", "--query", "377")["results"][0]["observation_id"], obs)
        self.assertEqual(self.data("search", "--query", "378")["results"][0]["observation_id"], obs)
        shown = self.data("show", "--id", obs)
        self.assertEqual(shown["issue"], "#377")
        self.assertEqual(shown["pr"], "#378")

    def test_legacy_observation_without_new_fields_still_searches(self) -> None:
        fixture = {
            "schema_version": "1",
            "observation_id": "obs-legacy-search",
            "title": "Legacy telescope note",
            "summary": "alignment check",
            "body": "body text is not indexed",
            "keywords": ["telescope"],
            "created_at": "2026-12-01T00:00:00Z",
            "approved_for_execution": False,
            "authority_mutation": False,
        }
        path = self.repo / "legacy.json"
        path.write_text(json.dumps(fixture), encoding="utf-8")
        ingested = self.data("ingest", "--path", str(path))
        self.assertEqual(ingested["observation_id"], "obs-legacy-search")
        hits = self.data("search", "--query", "telescope")["results"]
        self.assertEqual(hits[0]["observation_id"], "obs-legacy-search")
        shown = self.data("show", "--id", "obs-legacy-search")
        self.assertNotIn("model", shown)
        self.assertNotIn("issue", shown)
        self.assertNotIn("pr", shown)


if __name__ == "__main__":
    unittest.main()
