"""Offline contract tests for supervised dispatch."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from orchestrator.execution import AdapterRegistry, ExecutionError, locked_authority_fields
from orchestrator.execution import live_dispatch as live
from orchestrator.execution.fixtures import FixtureExecutionAdapter, build_fixture_registry
from orchestrator.execution.receipts import verify_receipt
from orchestrator.integrations.t3.adapter import FixtureT3ExecutionAdapter
from orchestrator.kernel.attestation import create_approval_attestation

PLAN = "- Plan ID: sample\n- Status: **APPROVED**\n"
KEY = b"offline fixture only"
ENV = {"COMPASS_T3_EXEC_LIVE": "1", "COMPASS_M5_LIVE_DISPATCH_ENABLED": "1"}
MODEL = "gpt-6.3-astra"


def windows(**weekly):
    rows = [dict(provider="codex", window=name, remaining=80, status="fresh",
                 reset_at=4102444800) for name in ("weekly", "short")]
    rows[0].update(weekly)
    return rows


class Spy(FixtureT3ExecutionAdapter):
    def __init__(self):
        super().__init__()
        self.calls = []
        self.path = None
        self.response = {"status": "started", "token": "private"}

    def start(self, task):
        self.calls.append(task)
        if self.path:
            self.on_start = json.loads(self.path.read_text())
            self.verified = verify_receipt(self.on_start)["valid"]
        if isinstance(self.response, Exception):
            raise self.response
        return self.response


class SupervisedTests(unittest.TestCase):
    def setUp(self):
        self.spy = Spy()
        self.args = dict(task="decision", available=[MODEL], windows=windows(),
                         plan_text=PLAN, plan_id="sample", registry=build_fixture_registry(),
                         live_adapter=self.spy, env=ENV, cost=1, confirm_live=True)
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def dispatch(self, expected="held", **changes):
        result = live.dispatch_supervised(**{**self.args, **changes})
        self.assertEqual(result["status"], expected, result)
        self.assertIs(result["dispatched"], expected == "dispatched")
        self.assertEqual(len(self.spy.calls), int(expected == "dispatched"))
        for key in locked_authority_fields():
            self.assertIs(result[key], False)
        if result["receipt_valid"]:
            self.assertTrue(verify_receipt(result["receipt"])["valid"])
        return result

    def test_default_and_exact_boolean(self):
        del self.args["confirm_live"]
        self.assertTrue(self.dispatch("dry_run")["receipt_valid"])
        for value in (1, "true", False):
            self.dispatch("dry_run", confirm_live=value)

    def test_env_is_conjunctive_and_injected(self):
        with patch.dict("os.environ", ENV, clear=True):
            for env in ({}, *({key: "1"} for key in ENV),
                        *({**ENV, key: "true"} for key in ENV)):
                result = self.dispatch(env=env)
                self.assertEqual(result["reason"], "live_dispatch_gate_closed")
                self.assertTrue(result["receipt_valid"])

    def test_authority(self):
        for text in ("", None, PLAN.replace("APPROVED", "DRAFT"),
                     PLAN.replace("APPROVED", "NOT APPROVED"), PLAN + "- Status: DRAFT\n"):
            with self.subTest(text=text):
                result = self.dispatch(plan_text=text)
                self.assertEqual(result["receipt"]["payload"]["status"], "held")

    def test_quota(self):
        for status in ("stale", "expired", "conflict"):
            self.dispatch(windows=windows(status=status))
        self.dispatch(windows=windows(reset_at=1))
        for remaining in (22, 20, 0):
            self.dispatch(windows=windows(remaining=remaining), cost=0)
        self.dispatch(concurrent=True)

    def test_registry(self):
        registry = AdapterRegistry()
        self.dispatch(registry=registry)
        registry.register(FixtureExecutionAdapter("codex", ("other",)))
        self.dispatch(registry=registry)

    def test_invalid_attestation(self):
        signed = create_approval_attestation(PLAN, "sample", "Captain", KEY)
        for attestation, key in ((signed, None), (signed, "invalid"), (signed, b"x"),
                                 (signed, b"wrong key material"), ({}, KEY),
                                 ({**signed, "approved_by": "Other"}, KEY)):
            result = self.dispatch(attestation=attestation, secret_key=key)
            self.assertEqual(result["reason"], "invalid_attestation")
            self.assertNotIn(KEY.decode(), str(result))

    def test_pre_dispatch_receipt(self):
        self.spy.path = self.root / "audit"
        self.spy.path.write_text("old")
        signed = create_approval_attestation(PLAN, "sample", "Captain", KEY)
        result = self.dispatch("dispatched", attestation=signed, secret_key=KEY,
                               receipt_path=self.spy.path, objective="Review changes")
        self.assertTrue(self.spy.verified)
        self.assertEqual(self.spy.on_start, result["receipt"])
        task, = self.spy.calls
        self.assertEqual(task["receipt_digest"], result["receipt"]["receipt_digest"])
        for key in ("task", "objective", "plan_id", "plan_revision", "provider", "model"):
            self.assertEqual(task[key], self.spy.on_start["payload"][key])
        self.assertEqual(result["start_result"],
                         {"status": "started", "execution_id": task["execution_id"]})
        self.assertNotIn("private", str(result))

    def test_optional_attestation(self):
        self.dispatch("dispatched")

    def test_symlinks(self):
        target = self.root / "hidden-target"
        target.mkdir()
        link = self.root / "link"
        link.symlink_to(target)
        for path in (link, link / "receipt", link / ".." / "sibling"):
            result = self.dispatch(receipt_path=path)
            self.assertEqual(result["reason"], "receipt_write_failed")
            self.assertNotIn(target.name, str(result))
        self.assertFalse((self.root / "sibling").exists())
        self.assertEqual(list(target.iterdir()), [])

    def test_failed_receipt(self):
        with patch.object(live, "verify_receipt", return_value={"valid": False}):
            self.assertFalse(self.dispatch()["receipt_valid"])
        self.assertFalse(self.dispatch(created_at="\n")["receipt_valid"])
        with patch.object(live.os, "fsync", side_effect=OSError("private")):
            result = self.dispatch(receipt_path=self.root / "audit")
            self.assertNotIn("private", str(result))
        self.assertEqual(list(self.root.iterdir()), [])

    def test_protocol(self):
        for adapter in (Spy, object(), None):
            self.assertEqual(self.dispatch(live_adapter=adapter)["reason"], "invalid_live_adapter")

    def test_start_exception(self):
        self.spy.response = RuntimeError("https://user:private@example.invalid/token")
        with self.assertRaisesRegex(ExecutionError, "^live adapter start failed$") as caught:
            self.dispatch()
        self.assertIsNone(caught.exception.__context__)
        self.assertEqual(len(self.spy.calls), 1)

    def test_hostile_responses(self):
        for response in (None, [], "started", *({k: True} for k in locked_authority_fields())):
            self.spy.response = response
            with self.assertRaisesRegex(ExecutionError, "response rejected"):
                self.dispatch()
