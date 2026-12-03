"""Attempts learning bridge — C4 review + C2 context include."""

from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from oversight_fixture import oversight_repo

from orchestrator.attempts.store import write_attempt
from orchestrator.cognitive.context import build_context
from orchestrator.cognitive.service import sync
from orchestrator.cycle.service import learning_review
from orchestrator.schemas.validate import validate_document


class LearningReviewAttemptTests(unittest.TestCase):
    def test_empty_attempts_dir(self) -> None:
        tmp = Path(tempfile.mkdtemp(prefix="alb-empty-"))
        (tmp / "VERSION").write_text("1.100.0\n", encoding="utf-8")
        (tmp / ".agent" / "attempts").mkdir(parents=True)
        (tmp / ".agent" / "cycles").mkdir(parents=True)
        try:
            with mock.patch.dict(os.environ, {"COMPASS_CYCLE_ENABLED": "1"}):
                review = learning_review(tmp)
            self.assertEqual(review["attempt_refs"], [])
            self.assertFalse(review["approved_for_execution"])
            validate_document(review, "learning-review.schema.json")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_includes_written_attempt(self) -> None:
        tmp = Path(tempfile.mkdtemp(prefix="alb-att-"))
        (tmp / "VERSION").write_text("1.100.0\n", encoding="utf-8")
        (tmp / ".agent" / "cycles").mkdir(parents=True)
        try:
            write_attempt(
                tmp,
                {
                    "problem_id": "bridge-test",
                    "problem_hypothesis": "h",
                    "candidate_change": "c",
                    "rationale": "r",
                    "prediction": "will appear in review",
                    "observed_outcome": "appeared",
                    "disposition": "retain",
                    "evidence_refs": ["x.md"],
                },
            )
            with mock.patch.dict(os.environ, {"COMPASS_CYCLE_ENABLED": "1"}):
                review = learning_review(tmp)
            self.assertEqual(len(review["attempt_refs"]), 1)
            self.assertEqual(review["attempt_refs"][0]["problem_id"], "bridge-test")
            self.assertFalse(review["attempt_refs"][0]["auto_apply"])
            self.assertTrue(
                any(c["kind"] == "attempt" for c in review["citations"])
            )
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class BrainContextAttemptTests(unittest.TestCase):
    def test_include_attempts_flag(self) -> None:
        with oversight_repo() as repo, mock.patch.dict(os.environ, {"COMPASS_BRAIN_ENABLED": "1"}):
            result = sync(repo)
            snapshot_id = result["snapshot"]["snapshot_id"]
            self.assertTrue((repo / ".agent/project-state/snapshots" / f"{snapshot_id}.json").is_file())
            without = build_context(
                repo,
                "intake soft label merge verified bitcoin",
                include_attempts=False,
            )
            with_flag = build_context(
                repo,
                "intake soft label merge verified bitcoin",
                include_attempts=True,
            )
        without_kinds = {h.get("kind") for h in without["hits"]}
        with_kinds = {h.get("kind") for h in with_flag["hits"]}
        self.assertNotIn("attempt", without_kinds)
        self.assertIn("attempt", with_kinds)
        self.assertTrue(
            any(c["kind"] == "attempt" for c in with_flag["citations"])
        )
        self.assertFalse(with_flag["approved_for_execution"])
        validate_document(with_flag, "brain-context-response.schema.json")


if __name__ == "__main__":
    unittest.main()
