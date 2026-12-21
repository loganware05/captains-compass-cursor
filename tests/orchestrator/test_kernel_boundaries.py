"""Additional adversarial checks for the two K1 adapters."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from orchestrator.integrations.t3 import service as t3
from orchestrator.plan_waves import service as waves
from orchestrator.plan_waves.errors import PlanWavesError


class AdapterTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.doc = self.root / "IMPLEMENTATION_PLAN.md"
        self.text = "- Plan ID: sample\n- Status: APPROVED\n### Wave A — Test\n"
        self.doc.write_text(self.text)

    def test_pause_cannot_be_forced(self):
        result = waves.init_wave_ledger(self.root, plan_id="sample", pause_between_waves=True)
        path = Path(result["path"])
        original = path.read_bytes()
        view = Mock()
        with self.assertRaises(PlanWavesError):
            waves.init_wave_ledger(self.root, plan_id="sample", force=True)
        with self.assertRaises(PlanWavesError):
            waves.advance_wave(self.root, plan_id="sample", pr_url="unused", gh_pr_view=view)
        view.assert_not_called()
        self.assertEqual(original, path.read_bytes())

    def test_changed_during_verification(self):
        def view(*args):
            self.doc.write_text(self.text + "edited")
            return {"state": "MERGED", "mergedAt": "now", "mergeCommit": {"oid": "abc"}}

        with self.assertRaisesRegex(PlanWavesError, "stale_revision"):
            waves.continue_after_merge(self.root, plan_id="sample",
                                       pr_url="https://github.com/example/repo/pull/42",
                                       gh_pr_view=view)
        self.assertFalse((self.root / ".agent").exists())

    def test_alias_and_traversal(self):
        other = self.root / "example.md"
        other.write_text(self.text)
        with self.assertRaises(PlanWavesError):
            waves.init_wave_ledger(self.root, plan_id="sample", from_path=other)
        with self.assertRaises(PlanWavesError):
            waves.ledger_path(self.root, "../sample")
        (self.root / ".agent").symlink_to(self.root)
        with self.assertRaises(PlanWavesError):
            waves.init_wave_ledger(self.root, plan_id="sample")
        self.assertFalse((self.root / "plans").exists())

    def test_fixture_cannot_replace_missing_checkout_plan(self):
        self.doc.unlink()
        (self.root / ".git").touch()
        with patch.dict(os.environ, COMPASS_T3_EXEC_ENABLED="1", COMPASS_T3_EXEC_LIVE="0"), \
                patch.object(t3, "_FIXTURE") as adapter:
            with self.assertRaises(t3.T3ServiceError):
                t3.start_execution(self.root, plan_id="sample", objective="test",
                                   allow_fixture_plan=True)
            adapter.start.assert_not_called()

    def test_fixture_never_overrides_active_document(self):
        with patch.dict(os.environ, COMPASS_T3_EXEC_ENABLED="1", COMPASS_T3_EXEC_LIVE="0"), \
                patch.object(t3, "_FIXTURE") as adapter:
            for text in ("<!--\n" + self.text + "-->", self.text + "| Status | DRAFT |",
                         self.text + "- Status: PAUSED <!-- hold -->",
                         self.text.replace("APPROVED", "NOT APPROVED private-example")):
                self.doc.write_text(text)
                with self.assertRaises(t3.T3ServiceError) as error:
                    t3.start_execution(self.root, plan_id="sample", objective="test",
                                       allow_fixture_plan=True)
                self.assertNotIn("private-example", str(error.exception))
            adapter.start.assert_not_called()
            self.assertFalse((self.root / ".agent").exists())
