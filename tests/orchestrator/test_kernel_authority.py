"""K1 authority matrix frozen before adapter changes."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from orchestrator.kernel.authority import Action, decide
from orchestrator.integrations.t3 import service as t3
from orchestrator.plan_waves import service as waves
from orchestrator.plan_waves.errors import PlanWavesError

PLAN = "- Plan ID: sample\n- Status: **APPROVED**\n### Wave A — Test\n"
PR = "https://github.com/example/repo/pull/42"


class AuthorityTests(unittest.TestCase):
    def test_matrix(self):
        self.assertEqual(len(Action), 4)
        for action in Action:
            for state in ("APPROVED", "in   progress", "VALIDATING", "PAUSED",
                          "STOPPED", "COMPLETE", "REJECTED", "NOT APPROVED",
                          "UNAPPROVED", "APPROVED pending review", "INVALIDATING",
                          "NOT IN PROGRESS", "DRAFT", ""):
                with self.subTest(action=action, state=state):
                    result = decide(action, "sample", PLAN.replace("APPROVED", state))
                    expected = state in ("APPROVED", "in   progress") or (
                        action == Action.T3_START and state == "VALIDATING")
                    self.assertEqual(result.eligible, expected)
                    self.assertEqual(result.action, action)
                    self.assertEqual(len(result.revision), 16)

    def test_formats(self):
        for text in (PLAN, "| Plan ID | `sample` |\n| Status | APPROVED |",
                     "- Status: *approved*\n| Plan ID | sample |",
                     PLAN + "| Status | Approved |\n| Plan ID | sample |"):
            for action in Action:
                self.assertTrue(decide(action, "sample", text).eligible)

    def test_ambiguous_or_absent(self):
        for text in ("", "- Status: APPROVED", "- Plan ID: sample",
                     PLAN + "| Status | PAUSED |", PLAN + "- Plan ID: other",
                     PLAN + "- Status:", PLAN.replace("sample", "Sample"),
                     "~~~md\n" + PLAN + "~~~", "```\n" + PLAN + "```",
                     PLAN.replace("- Status", "Example status"),
                     PLAN.replace("**APPROVED**", "**APPROVED*")):
            for action in Action:
                self.assertFalse(decide(action, "sample", text).eligible)


class BoundaryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.doc = self.root / "IMPLEMENTATION_PLAN.md"
        self.doc.write_text(PLAN)
        self.view = Mock()
        self.args = dict(plan_id="sample", pr_url=PR, gh_pr_view=self.view)

    def test_stale_and_revoked(self):
        path = Path(waves.init_wave_ledger(self.root, plan_id="sample")["path"])
        original = path.read_bytes()
        for changed in (PLAN + "edit", PLAN.replace("APPROVED", "NOT APPROVED")):
            self.doc.write_text(changed)
            for force in (True, False):
                with self.assertRaises(PlanWavesError):
                    waves.init_wave_ledger(self.root, plan_id="sample", force=force)
            for fn in (waves.advance_wave, waves.continue_after_merge):
                with self.assertRaises(PlanWavesError):
                    fn(self.root, **self.args)
            self.view.assert_not_called()
            self.assertEqual(original, path.read_bytes())
            self.assertTrue(waves.wave_ledger_status(self.root, "sample")["ok"])

    def test_live_fixture_escape(self):
        self.doc.unlink()
        with patch.dict(os.environ, COMPASS_T3_EXEC_ENABLED="1", COMPASS_T3_EXEC_LIVE="1"), \
                patch.object(t3, "_live_adapter") as adapter:
            for force in (True, False):
                with self.assertRaises(t3.T3ServiceError):
                    t3.start_execution(self.root, plan_id="sample", objective="test",
                                       force_live=force, allow_fixture_plan=True)
            adapter.assert_not_called()
            self.assertFalse((self.root / ".agent").exists())

    def test_no_initial_write_for_unmerged(self):
        self.view.return_value = {"state": "OPEN"}
        with self.assertRaises(PlanWavesError):
            waves.continue_after_merge(self.root, **self.args)
        self.assertFalse((self.root / ".agent").exists())
