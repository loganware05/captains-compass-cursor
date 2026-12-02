"""Attempts ↔ EER / experience routing coupling (v1.102.0)."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from orchestrator.routing.propose import build_routing_proposal, write_routing_proposal
from orchestrator.xrv import eer

REPO = Path(__file__).resolve().parents[2]
BITCOIN_EER = REPO / ".agent/evidence/xrv/eer-bitcoin-pilot-b-continuity.json"
REJECT_ATTEMPT = "attempt-bitcoin-phase1-intake-card"


class AttemptsEerCouplingTests(unittest.TestCase):
    def test_bitcoin_eer_validates_with_reject_attempt_ref(self) -> None:
        self.assertTrue(BITCOIN_EER.is_file())
        with mock.patch.dict(
            os.environ, {"COMPASS_XRV_EER_ENABLED": "1"}, clear=False
        ):
            result = eer.validate_eer_path(REPO, BITCOIN_EER, require_gate=True)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["attempt_ref_count"], 1)
        self.assertEqual(result["attempt_refs"][0]["attempt_id"], REJECT_ATTEMPT)
        self.assertEqual(result["attempt_refs"][0]["disposition"], "reject")
        self.assertIs(result["attempt_refs"][0]["auto_apply"], False)
        self.assertIs(result["approved_for_execution"], False)
        self.assertIs(result["auto_promoted"], False)

    def test_reconstruct_surfaces_attempt_stage(self) -> None:
        doc = json.loads(BITCOIN_EER.read_text(encoding="utf-8"))
        cycle = eer.reconstruct_cycle(doc)
        self.assertEqual(cycle["attempt_ref_count"], 1)
        self.assertEqual(cycle["attempt_refs"][0]["attempt_id"], REJECT_ATTEMPT)
        attempt_stages = [s for s in cycle["stages"] if s["stage"] == "attempts"]
        self.assertEqual(len(attempt_stages), 1)
        self.assertTrue(attempt_stages[0]["present"])
        self.assertIs(attempt_stages[0]["auto_apply"], False)
        self.assertIs(cycle["approved_for_execution"], False)

    def test_attempt_refs_cap_and_auto_apply_lock(self) -> None:
        doc = json.loads(BITCOIN_EER.read_text(encoding="utf-8"))
        doc["attempt_refs"] = [
            {"attempt_id": f"attempt-{i}", "auto_apply": False} for i in range(11)
        ]
        with self.assertRaises(Exception):
            eer.validate_eer_document(REPO, doc)

        doc["attempt_refs"] = [
            {"attempt_id": REJECT_ATTEMPT, "auto_apply": True}
        ]
        with self.assertRaises(Exception):
            eer.validate_eer_document(REPO, doc)

    def test_hermetic_ops_fixture_omits_attempt_refs(self) -> None:
        fixture = REPO / ".agent/evidence/xrv/eer-ops-verified-hermetic.json"
        with mock.patch.dict(
            os.environ, {"COMPASS_XRV_EER_ENABLED": "1"}, clear=False
        ):
            result = eer.validate_eer_path(REPO, fixture, require_gate=True)
            cycle = eer.reconstruct_eer_path(REPO, fixture, require_gate=True)
        self.assertEqual(result["attempt_ref_count"], 0)
        self.assertEqual(cycle["attempt_ref_count"], 0)

    def test_routing_based_on_attempts_citation_only(self) -> None:
        exp = {
            "experience_id": "exp-fixture-contact-counter",
            "outcome": "success",
            "skills_used": ["testing-validation"],
        }
        without = build_routing_proposal([exp])
        with_attempts = build_routing_proposal(
            [exp], based_on_attempts=[REJECT_ATTEMPT, REJECT_ATTEMPT, ""]
        )
        self.assertEqual(without.get("based_on_attempts"), [])
        self.assertEqual(with_attempts["based_on_attempts"], [REJECT_ATTEMPT])
        self.assertEqual(
            without["skill_confidence_deltas"],
            with_attempts["skill_confidence_deltas"],
        )
        self.assertEqual(
            without["matcher_weight_suggestions"],
            with_attempts["matcher_weight_suggestions"],
        )
        self.assertIs(with_attempts["auto_apply"], False)
        with tempfile.TemporaryDirectory() as tmp:
            path = write_routing_proposal(Path(tmp), with_attempts)
            loaded = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(loaded["based_on_attempts"], [REJECT_ATTEMPT])


if __name__ == "__main__":
    unittest.main()
