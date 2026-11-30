"""SIM attempt memory — hermetic tests."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]

from orchestrator.attempts.enabled import (
    attempts_append_enabled,
    require_attempts_append_enabled,
)
from orchestrator.attempts.service import (
    AttemptServiceError,
    append_attempt,
    compare_attempts,
    list_attempts,
    show_attempt,
)
from orchestrator.attempts.store import write_attempt
from orchestrator.schemas.validate import ValidationError, validate_document
from orchestrator.status.snapshot import build_snapshot


class EnabledGateTests(unittest.TestCase):
    def test_default_disabled(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("COMPASS_ATTEMPTS_ENABLED", None)
            self.assertFalse(attempts_append_enabled())
            with self.assertRaises(PermissionError):
                require_attempts_append_enabled()

    def test_enabled_truthy(self) -> None:
        with mock.patch.dict(os.environ, {"COMPASS_ATTEMPTS_ENABLED": "1"}):
            self.assertTrue(attempts_append_enabled())


class SchemaTests(unittest.TestCase):
    def _valid(self) -> dict:
        return {
            "attempt_id": "attempt-test",
            "schema_version": "1",
            "created_at": "2026-11-29T00:00:00Z",
            "problem_id": "prob-1",
            "problem_hypothesis": "hypothesis",
            "candidate_change": "change",
            "rationale": "why",
            "prediction": "will fix X",
            "observed_outcome": "did not fix X",
            "disposition": "reject",
            "evidence_refs": ["a.md"],
            "predicted_metric": None,
            "observed_metric": None,
            "auto_apply": False,
            "approved_for_execution": False,
            "authority_mutation": False,
        }

    def test_schema_locks(self) -> None:
        validate_document(self._valid(), "sim-attempt.schema.json")
        bad = dict(self._valid())
        bad["auto_apply"] = True
        with self.assertRaises(ValidationError):
            validate_document(bad, "sim-attempt.schema.json")
        bad2 = dict(self._valid())
        bad2["approved_for_execution"] = True
        with self.assertRaises(ValidationError):
            validate_document(bad2, "sim-attempt.schema.json")


class ServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="sim-attempt-"))
        (self.tmp / "VERSION").write_text("1.99.0\n", encoding="utf-8")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_append_requires_gate(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("COMPASS_ATTEMPTS_ENABLED", None)
            with self.assertRaises(PermissionError):
                append_attempt(
                    self.tmp,
                    {
                        "problem_id": "p",
                        "problem_hypothesis": "h",
                        "candidate_change": "c",
                        "rationale": "r",
                        "prediction": "pred",
                        "observed_outcome": "obs",
                        "disposition": "reject",
                    },
                )

    def test_append_list_show_compare(self) -> None:
        with mock.patch.dict(os.environ, {"COMPASS_ATTEMPTS_ENABLED": "1"}):
            a = append_attempt(
                self.tmp,
                {
                    "problem_id": "intake-soft-label",
                    "problem_hypothesis": "soft label",
                    "candidate_change": "card v1",
                    "rationale": "force verified/not verified",
                    "prediction": "corrects omission",
                    "observed_outcome": "no omission corrected",
                    "disposition": "reject",
                    "evidence_refs": ["scores.md"],
                },
            )
            b = append_attempt(
                self.tmp,
                {
                    "problem_id": "intake-soft-label",
                    "problem_hypothesis": "soft label",
                    "candidate_change": "card v2",
                    "rationale": "retry",
                    "prediction": "still unclear",
                    "observed_outcome": "pending",
                    "disposition": "pending",
                },
            )
        listed = list_attempts(self.tmp, problem_id="intake-soft-label")
        self.assertEqual(listed["count"], 2)
        left_id = a["attempt"]["attempt_id"]
        right_id = b["attempt"]["attempt_id"]
        shown = show_attempt(self.tmp, left_id)
        self.assertEqual(shown["attempt"]["disposition"], "reject")
        cmp = compare_attempts(self.tmp, left_id, right_id)
        self.assertTrue(cmp["comparison"]["same_problem"])
        self.assertIsNone(cmp["comparison"]["metrics"]["left"]["predicted"])
        self.assertIsNone(cmp["comparison"]["metrics"]["left"]["observed"])

    def test_missing_required_fields(self) -> None:
        with mock.patch.dict(os.environ, {"COMPASS_ATTEMPTS_ENABLED": "1"}):
            with self.assertRaises(AttemptServiceError):
                append_attempt(self.tmp, {"problem_id": "only"})

    def test_write_forces_locks(self) -> None:
        doc = {
            "problem_id": "p",
            "problem_hypothesis": "h",
            "candidate_change": "c",
            "rationale": "r",
            "prediction": "pred",
            "observed_outcome": "obs",
            "disposition": "retain",
            "evidence_refs": [],
            "auto_apply": True,
            "approved_for_execution": True,
            "authority_mutation": True,
        }
        path = write_attempt(self.tmp, doc)
        loaded = json.loads(path.read_text(encoding="utf-8"))
        self.assertFalse(loaded["auto_apply"])
        self.assertFalse(loaded["approved_for_execution"])
        self.assertFalse(loaded["authority_mutation"])


class CliTests(unittest.TestCase):
    def test_imported_id_is_discoverable(self) -> None:
        fixture = ROOT / ".agent/attempts/attempt-bitcoin-phase1-intake-card.json"
        record = json.loads(fixture.read_text())
        record["attempt_id"] = "pilot-review-01"
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            source = repo / "import.json"
            source.write_text(json.dumps(record))

            def run(*args: str) -> dict:
                output = subprocess.check_output(
                    [str(ROOT / "scripts/northstar"), "attempts", *args, "--repo", tmp],
                    env={**os.environ, "COMPASS_ATTEMPTS_ENABLED": "1"},
                )
                return json.loads(output)

            imported = run("append", "--from-file", str(source))
            stored = Path(imported["path"])
            original = stored.read_bytes()
            directory = stored.parent
            (directory / "duplicate.json").write_bytes(original)
            (directory / "bad.json").write_bytes(b"\xff")
            link_target = repo / "external.json"
            link_target.write_text(json.dumps({**record, "attempt_id": "link"}))
            (directory / "link.json").symlink_to(link_target)
            (directory / "notes.json").write_text("{}")
            self.assertEqual(run("show", "--attempt-id", record["attempt_id"])["attempt"], record)
            with self.subTest("list"):
                self.assertEqual(run("list")["attempts"], [record])
                self.assertEqual(run("list", "--problem-id", record["problem_id"])["attempts"], [record])
                self.assertEqual(run("list", "--problem-id", "other")["count"], 0)
            with self.subTest("snapshot"):
                refs = build_snapshot(repo)["attempt_refs"]
                self.assertEqual([ref["attempt_id"] for ref in refs], [record["attempt_id"]])
                self.assertEqual(refs[0]["disposition"], "reject")
                self.assertFalse(refs[0]["auto_apply"])
            self.assertEqual(stored.read_bytes(), original)

    def test_append_fail_closed_cli(self) -> None:
        env = os.environ.copy()
        env.pop("COMPASS_ATTEMPTS_ENABLED", None)
        env["PYTHONPATH"] = str(ROOT)
        proc = subprocess.run(
            [
                str(ROOT / "scripts" / "run-attempts.sh"),
                "append",
                "--problem-id",
                "p",
                "--problem-hypothesis",
                "h",
                "--candidate-change",
                "c",
                "--rationale",
                "r",
                "--prediction",
                "pred",
                "--observed-outcome",
                "obs",
                "--disposition",
                "reject",
                "--repo-root",
                str(ROOT),
            ],
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("COMPASS_ATTEMPTS_ENABLED", proc.stderr)

    def test_list_ungated_cli(self) -> None:
        env = os.environ.copy()
        env.pop("COMPASS_ATTEMPTS_ENABLED", None)
        env["PYTHONPATH"] = str(ROOT)
        proc = subprocess.run(
            [str(ROOT / "scripts" / "run-attempts.sh"), "list", "--repo-root", str(ROOT)],
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )
        self.assertEqual(proc.returncode, 0)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["status"], "ok")
        self.assertGreaterEqual(payload["count"], 1)


if __name__ == "__main__":
    unittest.main()
