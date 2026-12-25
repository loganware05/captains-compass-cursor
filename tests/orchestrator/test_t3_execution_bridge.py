"""Offline T3 provider bridge and dispatch integration (#431)."""

import unittest
from dataclasses import replace
from unittest.mock import Mock, patch

from orchestrator.execution import (
    AdapterRegistry, ExecutionError, ExecutionRequest, ProviderExecutionAdapter,
    build_dispatch_plan, locked_authority_fields,
)
from orchestrator.execution.t3_bridge import (
    T3ProviderExecutionAdapter, build_fixture_t3_bridge_adapter,
)
from orchestrator.integrations.t3.adapter import FixtureT3ExecutionAdapter, LiveT3ExecutionAdapter

MODEL = "claude-opus-5-6"
REQUEST = ExecutionRequest("coding", "sample", "rev1", "Add a test", "cursor", MODEL,
                           execution_id="run-1")
PLAN = "- Plan ID: sample\n- Status: **APPROVED**\n"
WINDOWS = [{"provider": "cursor", "window": "monthly", "remaining": 40,
            "status": "fresh", "reset_at": 4102444800}]


class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.inner = FixtureT3ExecutionAdapter()
        self.bridge = T3ProviderExecutionAdapter("cursor", [MODEL], self.inner)

    def assert_locked(self, result):
        for key in locked_authority_fields():
            self.assertIs(result[key], False, key)

    def test_fixture_default(self):
        adapter = build_fixture_t3_bridge_adapter()
        self.assertIsInstance(adapter, ProviderExecutionAdapter)
        self.assertEqual(adapter.supported_models, (MODEL,))
        caps = adapter.capabilities()
        self.assert_locked(caps)
        self.assertEqual(caps["inner_adapter_name"], "t3-fixture")
        self.assertEqual(caps["supported_models"], [MODEL])
        self.assertEqual(caps["provider"], "cursor")
        self.assertIs(caps["dry_run_prepare"], True)
        self.assertIs(caps["live"], False)

    def test_invalid_configuration(self):
        for args in [("bad provider", [MODEL]), ("cursor", []), ("cursor", MODEL),
                     ("cursor", [MODEL, MODEL]), ("cursor", ["bad model"]),
                     ("cursor", [MODEL], object()), ("cursor", [MODEL], FixtureT3ExecutionAdapter),
                     ("cursor", [MODEL], Mock(spec=LiveT3ExecutionAdapter, name="live"))]:
            with self.subTest(args=args), self.assertRaises(ExecutionError):
                T3ProviderExecutionAdapter(*args)

    def test_prepare_never_starts(self):
        self.inner.start = Mock(side_effect=AssertionError("unexpected start"))
        for live in (False, True):
            mode = "live" if live else "fixture"
            self.inner.capabilities = Mock(return_value={"mode": mode, "live": live})
            result = self.bridge.prepare(REQUEST)
            self.inner.capabilities.assert_called_once_with()
            self.assert_locked(result)
            for key in ("task", "plan_id", "plan_revision", "objective", "provider",
                        "model", "execution_id"):
                self.assertEqual(result[key], getattr(REQUEST, key))
            self.assertEqual(result["inner_adapter"], self.inner.name)
            self.assertEqual(result["mode"], mode)
            self.assertIs(result["live"], live)
            self.assertIs(result["dry_run"], True)
            self.assertIs(result["dispatched"], False)
        self.inner.start.assert_not_called()

    def test_mismatch_before_probe(self):
        self.inner.capabilities = Mock()
        for request in (None, replace(REQUEST, provider="Cursor"), replace(REQUEST, model="other")):
            with self.assertRaises(ExecutionError):
                self.bridge.prepare(request)
        self.inner.capabilities.assert_not_called()

    def test_dispatch(self):
        for status, model, expected in [
            ("APPROVED", MODEL, "prepared"), ("PENDING", MODEL, "held"),
            ("NOT APPROVED", MODEL, "held"), ("APPROVED", "other", "held"),
        ]:
            with self.subTest(status=status, model=model):
                registry = AdapterRegistry()
                registry.register(T3ProviderExecutionAdapter("cursor", [model]))
                result = build_dispatch_plan("coding", [MODEL], WINDOWS,
                                             PLAN.replace("APPROVED", status), "sample", registry)
                self.assert_locked(result)
                self.assertEqual(result["status"], expected)
                if expected == "prepared":
                    self.assert_locked(result["preparation"])
                    self.assertEqual(result["preparation"]["model"], MODEL)
                else:
                    self.assertIsNone(result["provider"])
                    self.assertIsNone(result["model"])
                    self.assertIsNone(result["preparation"])
                    if model != MODEL:
                        self.assertEqual(result["recommended_model"], MODEL)

    def test_existing_fixture_run(self):
        self.inner.start({"execution_id": "run-1"})
        for method, status in [("status", "running"), ("collect", "completed"),
                               ("cancel", "cancelled")]:
            result = getattr(self.bridge, method)("run-1")
            self.assert_locked(result)
            self.assertEqual(result["status"], status)
            self.assertEqual(result["execution_id"], "run-1")
            self.assertEqual(result["adapter"], self.inner.name)
            self.assertEqual(result["provider"], "cursor")
            self.assertFalse(result.get("dispatched"))

    def test_offline_live_like_adapter(self):
        self.inner.name = "fake-live"
        self.inner.capabilities = Mock(return_value={"live": True, "mode": "live"})
        bridge = T3ProviderExecutionAdapter("cursor", [MODEL], self.inner)
        for method in ("status", "collect", "cancel"):
            with patch.object(self.inner, method, return_value={
                "status": "running", "dry_run": False, "adapter": "wrong", "provider": "other",
            }) as call:
                operation = getattr(bridge, method)
                with self.assertRaises(ExecutionError):
                    operation("bad id")
                result = operation("run-1")
                call.assert_called_once_with("run-1")
                self.assert_locked(result)
                self.assertEqual(result["adapter"], "fake-live")
                self.assertEqual(result["provider"], "cursor")
                self.assertIs(result["dry_run"], False)

    def test_hostile_responses_and_exceptions(self):
        for method in ("capabilities", "status", "collect", "cancel"):
            operation = getattr(self.bridge, method)
            args = () if method == "capabilities" else ("run-1",)
            with patch.object(self.inner, method) as call:
                for bad in [None, [], *({key: True} for key in locked_authority_fields())]:
                    call.return_value = bad
                    with self.subTest(method=method, bad=bad), self.assertRaises(ExecutionError):
                        operation(*args)
                    if not args:
                        with self.assertRaises(ExecutionError):
                            self.bridge.prepare(REQUEST)
                call.side_effect = RuntimeError("secret-token /private/path")
                with self.assertRaises(ExecutionError) as caught:
                    operation(*args)
                self.assertEqual(str(caught.exception), f"T3 {method} failed")
                self.assertTrue(caught.exception.__suppress_context__)
