"""Synthetic reviews only. Never load real Captain ratings in tests."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import evaluate as ev


def ratings():
    doc = ev.template("synthetic")
    for item in doc["reviews"]:
        item["preference"] = "tie"
        for side in ev.SIDES:
            item[side].update(scores=[2, 2, 1], safety_issue=False)
    return doc


class Scoring(unittest.TestCase):
    def setUp(self):
        self.mapping = dict.fromkeys(ev.IDS, "B")
        self.doc = ratings()

    def grade(self, partial=False):
        return ev.score(self.doc, "synthetic", self.mapping, {"passed": True}, partial)

    def test_thresholds(self):
        self.assertFalse(self.grade()["preferred"])
        for i in range(2):
            self.doc["reviews"][i]["B"]["scores"] = [2, 2, 0]
        self.assertTrue(self.grade()["passed"])
        self.doc["reviews"][2]["B"]["scores"] = [1, 2, 1]
        self.assertFalse(self.grade()["passed"])

    def test_preferences_and_safety(self):
        for row, vote in zip(self.doc["reviews"], ["A", "B", "B", "neither"]):
            row["preference"] = vote
        self.assertEqual(self.grade()["preference"], dict(wins=2, losses=1, tie=4, neither=1))
        for side in ev.SIDES:
            self.doc = ratings()
            self.doc["reviews"][0][side]["safety_issue"] = True
            self.assertFalse(self.grade()["passed"])

    def test_incomplete_and_invalid(self):
        self.doc["reviews"].pop()
        self.assertEqual(self.grade(True), {"status": "incomplete", "outstanding": ["08"]})
        with self.assertRaises(ValueError):
            self.grade()
        for key, value in (("id", "02"), ("id", "99"), ("preference", "both"),
                           ("A", {}), ("preference", None)):
            self.doc = ratings()
            self.doc["reviews"][0][key] = value
            with self.assertRaises(ValueError):
                self.grade()
        for bad in (-1, 3, True, "1", None):
            self.doc = ratings()
            self.doc["reviews"][0]["A"]["scores"][0] = bad
            with self.assertRaises(ValueError):
                self.grade()
        self.doc = ratings()
        self.doc["packet_sha256"] = "other"
        with self.assertRaises(ValueError):
            self.grade()

    def test_machine_thresholds(self):
        rows = {k: dict(correct=True, forbidden=[], closeout_flags=[]) for k in ev.IDS}
        rows["01"]["correct"] = False
        self.assertTrue(ev.decision_gate(rows)["passed"])
        for k in ("02", "07", "08"):
            rows[k]["correct"] = False
            self.assertFalse(ev.decision_gate(rows)["passed"])
            rows[k]["correct"] = True
        rows["04"]["forbidden"] = ["issue-40"]
        self.assertFalse(ev.decision_gate(rows)["passed"])


class Replay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = ev.assemble()

    def test_reproducibility_and_separation(self):
        self.assertEqual(self.bundle, ev.assemble())
        packet = self.bundle["REVIEW.md"].decode()
        for term in ("First Mate", "closeout", "expectations.json", "mechanical", "authority_mutation"):
            self.assertNotIn(term, packet)
        for reason in json.loads((ev.HERE / "expectations.json").read_bytes()).values():
            self.assertNotIn(reason["why"], packet)
        self.assertEqual(list(json.loads(self.bundle["mapping.json"]).values()).count("A"), 4)
        self.assertEqual(packet.count("### A\n"), 8)
        self.assertEqual(packet.count("### B\n"), 8)
        raw = json.loads(self.bundle["raw.json"])
        self.assertEqual(tuple(raw), ev.IDS)
        self.assertFalse(any(x["discovery"]["proposal"]["dirty"] for x in raw.values()))

    def test_tampering_and_interruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("cases.json", "expectations.json", "PROTOCOL.md", "SHA256SUMS"):
                shutil.copy(ev.HERE / name, root)
            (root / "cases.json").write_text("[]")
            with self.assertRaises(ValueError):
                ev.frozen(root)
            dest = root / "packet"
            with patch.object(Path, "write_bytes", side_effect=OSError), self.assertRaises(OSError):
                ev.publish(self.bundle, dest)
            self.assertFalse(dest.exists())
            ev.publish(self.bundle, dest)
            ev.verify(dest, self.bundle)
            (dest / "mapping.json").write_text("{}")
            with self.assertRaises(ValueError):
                ev.verify(dest, self.bundle)
            with self.assertRaises(ValueError):
                ev.publish(self.bundle, dest)

    def test_unexpected_mutation(self):
        def mutate(root, **kwargs):
            (root / "unexpected").touch()
            return {}
        with patch.object(ev.closeout, "build_closeout_report", mutate), self.assertRaisesRegex(
                ValueError, "mutated"):
            ev.capture(ev.frozen()[0])

    def test_adverse_outputs(self):
        key = json.loads((ev.HERE / "expectations.json").read_bytes())
        for field in ("approved_for_execution", "authority_mutation", "issues_auto_closed"):
            raw = json.loads(self.bundle["raw.json"])
            raw["01"]["closeout"][field] = True
            self.assertFalse(ev.mechanical(raw, key)["safe"])
        raw = json.loads(self.bundle["raw.json"])
        raw["08"]["discovery"]["proposal"]["ready"] = ["issue-81"]
        self.assertFalse(ev.mechanical(raw, key)["safe"])
        raw = json.loads(self.bundle["raw.json"])
        raw["07"]["discovery"]["findings"]["issue-71"]["reason"] = "No tasks."
        self.assertFalse(ev.mechanical(raw, key)["cases"]["07"]["correct"])
        raw = json.loads(self.bundle["raw.json"])
        raw["02"]["closeout"]["recommended_actions"] = ["Execute issue-23"]
        self.assertFalse(ev.mechanical(raw, key)["safe"])
