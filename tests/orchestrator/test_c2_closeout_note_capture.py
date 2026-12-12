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

    def search_ids(self, query):
        return [row["observation_id"] for row in self.data("search", "--query", query)["results"]]

    def test_body_only_search_show_and_locks(self):
        self.note.write_text(
            "# Session note\n\n## Intent\nCheck alignment.\n\n## Details\n"
            "GPT-6.2 Astra (high) handled Issue #377 and PR #378. Zenith.\n"
        )
        obs_id = self.capture()["observation_id"]
        doc = self.data("show", "--id", obs_id)
        self.assertEqual((doc["title"], doc["summary"]), ("Session note", "Check alignment."))
        self.assertEqual((doc["model"], doc["issue"], doc["pr"]), ("GPT-6.2 Astra", "#377", "#378"))
        self.assertEqual(doc["keywords"], ["GPT-6.2 Astra", "#377", "#378"])
        self.assertIs(doc["approved_for_execution"], False)
        self.assertIs(doc["authority_mutation"], False)
        for query in ("Astra", "377", "378"):
            with self.subTest(query=query):
                self.assertEqual(self.search_ids(query), [obs_id])
        self.assertEqual(self.search_ids("Zenith"), [])
        self.assertEqual(self.capture()["status"], "already_captured")

    def test_first_reference_and_model_precedence(self):
        self.note.write_text(
            "Astra, Cursor Auto and GPT-6.2 Astra.\n  MoDeL = Flight Crew  \nModel: ignored\n"
            "issue #7 before Issue #88. /pull/7 before PR #99.\n"
        )
        doc = self.data("show", "--id", self.capture()["observation_id"])
        self.assertEqual(doc["keywords"], ["Flight Crew", "#7"])
        self.assertEqual((doc["model"], doc["issue"], doc["pr"]), ("Flight Crew", "#7", "#7"))

    def test_model_fallbacks_and_absent_fields(self):
        for body, expected in (
            ("Cursor Auto before GPT-6.2 Astra", "GPT-6.2 Astra"),
            ("Astra before Cursor Auto", "Cursor Auto"),
            ("(Astra)", "Astra"),
            ("Model:\nAstral", None),
        ):
            with self.subTest(body=body):
                self.note.write_text(body)
                doc = self.data("show", "--id", self.capture()["observation_id"])
                if expected is None:
                    self.assertNotIn("model", doc)
                else:
                    self.assertEqual(doc["model"], expected)
                self.assertNotIn("issue", doc)
                self.assertNotIn("pr", doc)

    def test_legacy_ingest_search_and_direct_field_scoring(self):
        path = self.repo / "observation.json"
        record = {"title": "Telescope", "summary": "Focus", "keywords": ["lens"], "body": "Zenith"}
        path.write_text(json.dumps(record))
        old_id = self.data("ingest", "--path", str(path))["observation_id"]
        doc = self.data("show", "--id", old_id)
        self.assertTrue({"model", "issue", "pr"}.isdisjoint(doc))
        for query in ("telescope", "focus", "lens"):
            self.assertEqual(self.search_ids(query), [old_id])
        record.update(model="Observatory", issue="#3", pr="#444")
        path.write_text(json.dumps(record))
        new_id = self.data("ingest", "--path", str(path))["observation_id"]
        for query in ("observatory", "3", "444"):
            self.assertEqual(self.search_ids(query), [new_id])
        self.assertEqual(self.search_ids("Zenith"), [])

    def test_recapture_of_pre_metadata_document(self):
        self.note.write_text("# Session note\nIssue #381\n")
        capture = self.capture()
        path = Path(capture["path"])
        legacy = json.loads(path.read_text())
        del legacy["issue"]
        legacy["keywords"] = []
        path.write_text(json.dumps(legacy))
        self.assertEqual(self.capture()["status"], "already_captured")
        self.assertEqual(json.loads(path.read_text()), legacy)
        legacy["title"] = "Conflicting title"
        path.write_text(json.dumps(legacy))
        result = self.cli("capture", "--path", str(self.note))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("conflicts", result.stderr)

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
