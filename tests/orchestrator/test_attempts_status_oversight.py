"""Attempts status/oversight bridge — snapshot attempt_refs + install layout."""

from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from oversight_fixture import oversight_repo

ROOT = Path(__file__).resolve().parents[2]

from orchestrator.attempts.store import write_attempt
from orchestrator.oversight.service import run_oversight
from orchestrator.schemas.validate import validate_document
from orchestrator.status.attempt_refs import collect_attempt_refs
from orchestrator.status.compare import compare_since
from orchestrator.status.memory import render_system_map
from orchestrator.status.snapshot import build_snapshot, take_snapshot
from orchestrator.status.store import load_snapshot


class StatusAttemptRefsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="aso-status-"))
        (self.tmp / "VERSION").write_text("1.101.0\n", encoding="utf-8")
        (self.tmp / "PROJECT_CONTEXT.md").write_text("# ctx\n", encoding="utf-8")
        (self.tmp / "PROGRESS.md").write_text("# progress\n", encoding="utf-8")
        (self.tmp / "IMPLEMENTATION_PLAN.md").write_text(
            "# plan\n- Status: **APPROVED**\n", encoding="utf-8"
        )

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_empty_store(self) -> None:
        self.assertEqual(collect_attempt_refs(self.tmp), [])
        snap = take_snapshot(self.tmp, persist=True, write_memory=True)
        self.assertEqual(snap.get("attempt_refs"), [])
        self.assertFalse(snap["approved_for_execution"])
        self.assertFalse(snap["authority_mutation"])
        loaded = load_snapshot(self.tmp, str(snap["snapshot_id"]))
        validate_document(loaded, "project-status-snapshot.schema.json")
        text = render_system_map(loaded)
        self.assertIn("Attempt refs (observed): `0`", text)

    def test_refs_after_write(self) -> None:
        write_attempt(
            self.tmp,
            {
                "problem_id": "status-bridge",
                "problem_hypothesis": "h",
                "candidate_change": "c",
                "rationale": "r",
                "prediction": "will appear on snapshot",
                "observed_outcome": "appeared",
                "disposition": "retain",
                "evidence_refs": ["x.md"],
            },
        )
        refs = collect_attempt_refs(self.tmp)
        self.assertEqual(len(refs), 1)
        self.assertEqual(refs[0]["problem_id"], "status-bridge")
        self.assertFalse(refs[0]["auto_apply"])
        snap = take_snapshot(self.tmp, persist=True, write_memory=False)
        self.assertEqual(len(snap.get("attempt_refs") or []), 1)
        self.assertFalse(snap["attempt_refs"][0]["auto_apply"])
        loaded = load_snapshot(self.tmp, str(snap["snapshot_id"]))
        validate_document(loaded, "project-status-snapshot.schema.json")

    def test_control_bitcoin_fixture(self) -> None:
        snap = build_snapshot(ROOT)
        ids = {r["attempt_id"] for r in (snap.get("attempt_refs") or [])}
        self.assertIn("attempt-bitcoin-phase1-intake-card", ids)
        for ref in snap.get("attempt_refs") or []:
            self.assertFalse(ref.get("auto_apply"))


class OversightAttemptCountTests(unittest.TestCase):
    def test_snapshot_step_includes_count(self) -> None:
        with oversight_repo() as repo:
            with mock.patch.dict(
                os.environ,
                {
                    "COMPASS_STATUS_ENABLED": "1",
                    "COMPASS_BRAIN_ENABLED": "1",
                },
                clear=False,
            ):
                report = run_oversight(
                    repo,
                    include_brain=False,
                    evidence_dir=repo / "reports",
                    write_evidence=True,
                )
            snap_step = next(
                s for s in report["steps"] if s["id"] == "status-snapshot"
            )
            self.assertIn("attempt_ref_count", snap_step.get("details") or {})
            count = int((snap_step.get("details") or {})["attempt_ref_count"])
            self.assertGreaterEqual(count, 1)
            self.assertIn("attempt_refs=", snap_step["summary"])
            self.assertFalse(report["approved_for_execution"])
            self.assertFalse(report["authority_mutation"])
            self.assertTrue((repo / "reports" / f'{report["run_id"]}.json').is_file())


class CompareAttemptCountTests(unittest.TestCase):
    def test_compare_includes_attempt_ref_count(self) -> None:
        # Compare HEAD vs itself via prior archive — may lack .agent/attempts
        sha = (
            Path(ROOT / ".git").exists()
            and __import__("subprocess")
            .run(
                ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
                capture_output=True,
                text=True,
                check=False,
            )
            .stdout.strip()
        )
        if not sha:
            self.skipTest("no git sha")
        result = compare_since(ROOT, sha)
        self.assertIn("attempt_ref_count", result["current"])
        self.assertIn("attempt_refs", result)
        self.assertFalse(result["approved_for_execution"])


if __name__ == "__main__":
    unittest.main()
