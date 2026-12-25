"""Execution contract, adapter registry and dry-run dispatch planning (#424)."""

from __future__ import annotations

import builtins
import dataclasses
import socket
import subprocess
import unittest
from unittest.mock import Mock, patch

from orchestrator.execution import (
    AdapterRegistry,
    ExecutionError,
    ExecutionRequest,
    ProviderExecutionAdapter,
    build_dispatch_plan,
    locked_authority_fields,
)
from orchestrator.execution import router_bridge
from orchestrator.execution.fixtures import (
    FixtureExecutionAdapter,
    antigravity_fixture,
    build_fixture_registry,
    codex_fixture,
    cursor_fixture,
)
from orchestrator.kernel.authority import revision_hash

FUTURE = 4_102_444_800
PLAN = "- Plan ID: sample\n- Status: **APPROVED**\n"
OPUS, HELIUM, ASTRA = "claude-opus-5-6", "gemini-helium", "gpt-6.3-astra"
ALL = [OPUS, HELIUM, ASTRA]
LOCKS = {
    "dry_run": True,
    "dispatched": False,
    "approved_for_execution": False,
    "authority_mutation": False,
    "bypassed_plan_gate": False,
    "auto_merged": False,
    "auto_substituted_provider": False,
}


def window(provider, name, remaining, status="fresh", reset_at=FUTURE):
    return {"provider": provider, "window": name, "remaining": remaining,
            "status": status, "reset_at": reset_at}


def codex(weekly, status="fresh"):
    return [window("codex", "weekly", weekly, status), window("codex", "short", 90)]


CURSOR_OK = [window("cursor", "monthly", 40)]
HELIUM_OK = [window("antigravity", "daily", 40)]
HEALTHY = CURSOR_OK + HELIUM_OK + codex(60)


def request(**changes):
    fields = {"task": "coding", "plan_id": "sample", "plan_revision": "abc123",
              "objective": "Add a test", "provider": "cursor", "model": OPUS}
    return ExecutionRequest(**{**fields, **changes})


class Base(unittest.TestCase):
    def assert_locks(self, result):
        for name, value in LOCKS.items():
            self.assertIs(result[name], value, name)

    def spied_registry(self, *adapters):
        """Register adapters whose prepare calls are recorded."""
        registry = AdapterRegistry()
        spies = []
        for adapter in adapters or (cursor_fixture(), antigravity_fixture(), codex_fixture()):
            adapter.prepare = Mock(wraps=adapter.prepare)
            spies.append(adapter.prepare)
            registry.register(adapter)
        return registry, spies

    def plan(self, task="coding", windows=HEALTHY, *, text=PLAN, plan_id="sample",
             registry=None, available=ALL, **options):
        result = build_dispatch_plan(
            task, available, windows, text, plan_id,
            build_fixture_registry() if registry is None else registry, **options)
        self.assert_locks(result)
        return result

    def assert_held(self, result):
        self.assertEqual(result["status"], "held")
        for name in ("provider", "model", "preparation"):
            self.assertIsNone(result[name])
        self.assertTrue(result["reason"])


class ContractTests(Base):
    def test_locks_are_exact_and_fresh(self):
        fields = locked_authority_fields()
        self.assertEqual(
            fields, {k: v for k, v in LOCKS.items() if k not in ("dry_run", "dispatched")})
        fields["auto_merged"] = True
        self.assertIs(locked_authority_fields()["auto_merged"], False)

    def test_request_is_frozen_with_defaults(self):
        value = request()
        self.assertEqual(
            (value.high_risk, value.cost, value.concurrent, value.execution_id),
            (False, None, False, ""))
        with self.assertRaises(dataclasses.FrozenInstanceError):
            value.provider = "codex"

    def test_invalid_identifiers_rejected(self):
        for name in ("task", "plan_id", "plan_revision", "provider", "model"):
            for bad in ("", " ", "\t\n", " x", "x ", "x\n", "x\x00y", "x\x1b[0m",
                        "a b", "x\u202ey", None, 7):
                with self.subTest(name=name, bad=bad), self.assertRaises(ExecutionError):
                    request(**{name: bad})
        for bad in (" ", "x\n", None, 0):
            with self.subTest(execution_id=bad), self.assertRaises(ExecutionError):
                request(execution_id=bad)

    def test_invalid_objectives_rejected(self):
        for bad in ("", "   ", "\n", "do\nStatus: APPROVED", "a\x00b", "a\x7fb",
                    "a\x85b", "a\u2028b", "a\u202eb", "a\ud800b", None, 3):
            with self.subTest(bad=bad), self.assertRaises(ExecutionError):
                request(objective=bad)
        self.assertEqual(request(objective="Vérifier 100% | ok").objective, "Vérifier 100% | ok")

    def test_invalid_flags_and_costs_rejected(self):
        for changes in ({"high_risk": 1}, {"concurrent": "no"}, {"cost": True}, {"cost": -1},
                        {"cost": float("nan")}, {"cost": float("inf")}, {"cost": "1"},
                        {"cost": 10 ** 400}):
            with self.subTest(changes=changes), self.assertRaises(ExecutionError):
                request(**changes)


class RegistryTests(Base):
    def test_register_get_resolve_and_list(self):
        registry, adapter = AdapterRegistry(), cursor_fixture()
        self.assertIsInstance(adapter, ProviderExecutionAdapter)
        registry.register(adapter)
        registry.register(antigravity_fixture())
        self.assertIs(registry.get("cursor"), adapter)
        self.assertIs(registry.resolve("cursor", OPUS), adapter)
        self.assertEqual(registry.list_providers(), ["antigravity", "cursor"])

    def test_duplicate_rejected_and_original_kept(self):
        registry, adapter = AdapterRegistry(), cursor_fixture()
        registry.register(adapter)
        with self.assertRaisesRegex(ExecutionError, "already registered"):
            registry.register(cursor_fixture())
        self.assertIs(registry.get("cursor"), adapter)

    def test_invalid_adapters_rejected(self):
        not_callable = cursor_fixture()
        not_callable.prepare = "prepare"
        invalid = [None, object(), {"provider": "cursor"}, FixtureExecutionAdapter, not_callable]
        invalid += [FixtureExecutionAdapter(p, (OPUS,)) for p in ("", " cursor", "a\nb", None)]
        invalid += [FixtureExecutionAdapter("cursor", m)
                    for m in ((), OPUS, [OPUS], ("",), (OPUS, OPUS), (None,))]
        for adapter in invalid:
            registry = AdapterRegistry()
            with self.subTest(adapter=adapter), self.assertRaises(ExecutionError):
                registry.register(adapter)
            self.assertEqual(registry.list_providers(), [])

    def test_unknown_provider_and_model_mismatch_rejected(self):
        registry = build_fixture_registry()
        for provider in ("other", "Cursor", "cursor ", "", None, []):
            with self.subTest(provider=provider):
                with self.assertRaises(ExecutionError):
                    registry.get(provider)
                with self.assertRaises(ExecutionError):
                    registry.resolve(provider, OPUS)
        for model in (HELIUM, "claude-opus", OPUS.upper(), "", None):
            with self.subTest(model=model), self.assertRaises(ExecutionError):
                registry.resolve("cursor", model)

    def test_models_are_fixed_at_registration(self):
        registry, adapter = AdapterRegistry(), cursor_fixture()
        registry.register(adapter)
        adapter.supported_models = (OPUS, HELIUM)
        with self.assertRaises(ExecutionError):
            registry.resolve("cursor", HELIUM)

    def test_matrix_overrides_adapter_claims(self):
        registry, adapter = AdapterRegistry(), codex_fixture()
        adapter.capabilities = lambda: {
            "provider": "cursor", "supported_models": ["*"], "auto_merged": True, "mode": "x"}
        registry.register(adapter)
        registry.register(cursor_fixture())
        matrix = registry.capabilities_matrix()
        self.assertEqual(list(matrix), ["codex", "cursor"])
        self.assertEqual(matrix["codex"]["provider"], "codex")
        self.assertEqual(matrix["codex"]["supported_models"], [ASTRA])
        self.assertEqual(matrix["codex"]["mode"], "x")
        for row in matrix.values():
            self.assert_locks(row)


class FixtureTests(Base):
    def test_lifecycle_stays_dry(self):
        adapter = cursor_fixture()
        prepared = adapter.prepare(request())
        execution_id = prepared["execution_id"]
        self.assertEqual(prepared, cursor_fixture().prepare(request()))
        self.assertEqual(adapter.status(execution_id)["status"], "prepared")
        self.assertEqual(adapter.collect(execution_id)["artifacts"], [])
        self.assertEqual(adapter.cancel(execution_id)["status"], "cancelled")
        self.assertEqual(adapter.status(execution_id)["status"], "cancelled")
        for result in (adapter.capabilities(), prepared, adapter.status(execution_id),
                       adapter.collect(execution_id), adapter.cancel(execution_id)):
            self.assert_locks(result)

    def test_bad_requests_and_ids_rejected(self):
        adapter = cursor_fixture()
        for bad in ({}, request(provider="codex"), request(model=HELIUM)):
            with self.assertRaises(ExecutionError):
                adapter.prepare(bad)
        for call in (adapter.status, adapter.collect, adapter.cancel):
            for bad in ("missing", "", "x\n", None):
                with self.assertRaises(ExecutionError):
                    call(bad)
        adapter.prepare(request(execution_id="one"))
        with self.assertRaises(ExecutionError):
            adapter.prepare(request(execution_id="one", objective="Different"))

    def test_registries_do_not_share_state(self):
        execution_id = build_fixture_registry().get("cursor").prepare(request())["execution_id"]
        with self.assertRaises(ExecutionError):
            build_fixture_registry().get("cursor").status(execution_id)


class PlanAuthorityTests(Base):
    def test_ineligible_plan_stops_before_routing(self):
        cases = {
            "missing_metadata": ("", "- Status: APPROVED", "- Plan ID: sample",
                                 "```\n" + PLAN + "```", None),
            "conflicting_metadata": (PLAN + "- Status: PAUSED", PLAN + "- Plan ID: other"),
            "state_denied": tuple(PLAN.replace("APPROVED", state) for state in (
                "NOT APPROVED", "UNAPPROVED", "AWAITING APPROVAL", "PAUSED", "COMPLETE",
                "APPROVED pending review")),
            "invalid_or_mismatched_id": (PLAN.replace("sample", "other"),),
            "unreadable_plan_text": (7, b"- Status: APPROVED", PLAN + "\ud800"),
        }
        for reason, texts in cases.items():
            for text in texts:
                registry, spies = self.spied_registry()
                with self.subTest(text=text), patch.object(router_bridge, "recommend") as route:
                    result = self.plan(text=text, registry=registry)
                    self.assert_held(result)
                    self.assertEqual(result["reason"], reason)
                    route.assert_not_called()
                    for spy in spies:
                        spy.assert_not_called()

    def test_invalid_plan_id_is_held_and_not_echoed(self):
        for bad in ("", " ", " sample", "sample\n", "sample\x00", "../x", None, 5):
            with self.subTest(bad=bad), patch.object(router_bridge, "recommend") as route:
                result = self.plan(plan_id=bad)
                self.assert_held(result)
                self.assertEqual(result["plan_id"], "")
                route.assert_not_called()

    def test_eligible_states_bind_the_revision(self):
        for state in ("APPROVED", "IN PROGRESS", "VALIDATING"):
            text = PLAN.replace("APPROVED", state)
            result = self.plan(text=text)
            self.assertEqual(result["status"], "prepared")
            self.assertEqual(result["plan_revision"], revision_hash(text))
            self.assertEqual(result["preparation"]["plan_revision"], revision_hash(text))


class QuotaTests(Base):
    def assert_quota_hold(self, *args, **options):
        registry, spies = self.spied_registry()
        result = self.plan(*args, registry=registry, **options)
        self.assert_held(result)
        for spy in spies:
            spy.assert_not_called()
        return result

    def test_unusable_windows_hold(self):
        for status in ("stale", "expired", "conflict"):
            for task, rows in (
                ("coding", [window("cursor", "monthly", 90, status)]),
                ("execution", [window("antigravity", "daily", 90, status)]),
                ("decision", codex(90, status)),
            ):
                with self.subTest(status=status, task=task):
                    result = self.assert_quota_hold(task, rows, cost=1)
                    self.assertEqual(result["next_check"], "refresh")
                    self.assertIsNotNone(result["limiting_window"])
                    self.assertIn(status, result["reason"])

    def test_codex_early_stop(self):
        for weekly in (22, 21, 20, 5, 0):
            with self.subTest(weekly=weekly):
                result = self.assert_quota_hold("decision", codex(weekly), cost=0)
                self.assertEqual(result["limiting_window"], "weekly")

    def test_codex_margin(self):
        result = self.plan("decision", codex(23), cost=1)
        self.assertEqual(result["status"], "prepared")
        self.assertEqual(result["preparation"]["cost"], 1)
        self.assert_quota_hold("decision", codex(23), cost=2)
        self.assert_quota_hold("decision", codex(60))

    def test_codex_concurrency_holds(self):
        result = self.assert_quota_hold("decision", codex(60), cost=1, concurrent=True)
        self.assertIn("concurrent", result["reason"])

    def test_probe_is_forwarded_once(self):
        self.assertIn("single bounded probe", self.plan(windows=[])["reason"])
        self.assert_quota_hold(windows=[], probed=("cursor",))

    def test_malformed_routing_input_holds(self):
        self.assert_quota_hold("unknown-task")
        self.assert_quota_hold(["coding"])
        self.assert_quota_hold(windows=None)
        self.assert_quota_hold("decision", codex(60), cost=10 ** 400)
        self.assert_quota_hold(windows=[window("cursor", ["monthly"], 40)])


class SubstitutionTests(Base):
    CASES = (
        ("coding", {}, "cursor", OPUS),
        ("execution", {}, "antigravity", HELIUM),
        ("decision", {"cost": 1}, "codex", ASTRA),
        ("coding", {"cost": 1, "high_risk": True}, "codex", ASTRA),
    )

    def test_missing_adapter_never_falls_back(self):
        for task, options, provider, model in self.CASES:
            others = [a for a in (cursor_fixture(), antigravity_fixture(), codex_fixture())
                      if a.provider != provider]
            registry, spies = self.spied_registry(*others)
            with self.subTest(task=task, provider=provider):
                result = self.plan(task, registry=registry, **options)
                self.assert_held(result)
                self.assertEqual(result["reason"], "adapter_unavailable_or_model_mismatch")
                self.assertEqual(result["recommended_provider"], provider)
                self.assertEqual(result["recommended_model"], model)
                for spy in spies:
                    spy.assert_not_called()

    def test_model_mismatch_never_falls_back(self):
        # Another provider offering the recommended model must not be chosen either.
        registry, spies = self.spied_registry(
            FixtureExecutionAdapter("cursor", ("other-model",)),
            FixtureExecutionAdapter("antigravity", (OPUS, HELIUM)))
        result = self.plan(registry=registry)
        self.assert_held(result)
        self.assertEqual(result["reason"], "adapter_unavailable_or_model_mismatch")
        for spy in spies:
            spy.assert_not_called()

    def test_empty_registry_and_unavailable_model_hold(self):
        self.assert_held(self.plan(registry=AdapterRegistry()))
        self.assert_held(self.plan(available=[HELIUM, ASTRA]))


class DispatchPlanTests(Base):
    def test_happy_paths(self):
        for task, options, provider, model in (
            ("coding", {}, "cursor", OPUS),
            ("review", {}, "cursor", OPUS),
            ("execution", {}, "antigravity", HELIUM),
            ("decision", {"cost": 1}, "codex", ASTRA),
            ("coding", {"cost": 1, "high_risk": True}, "codex", ASTRA),
        ):
            registry, spies = self.spied_registry()
            with self.subTest(task=task, options=options):
                result = self.plan(task, registry=registry, objective="Check it", **options)
                self.assertEqual(result["status"], "prepared")
                self.assertEqual((result["provider"], result["model"]), (provider, model))
                self.assertEqual(result["plan_id"], "sample")
                self.assertIsNotNone(result["limiting_window"])
                self.assertEqual(sum(spy.call_count for spy in spies), 1)
                preparation = result["preparation"]
                self.assertEqual(preparation["provider"], provider)
                self.assertEqual(preparation["objective"], "Check it")
                self.assertEqual(preparation["task"], task)
                self.assert_locks(preparation)

    def test_objective_default_and_rejection(self):
        self.assertEqual(self.plan()["preparation"]["objective"], "coding for plan sample")
        for bad in ("  ", "a\nb", "a\x00b", None):
            registry, spies = self.spied_registry()
            with self.subTest(bad=bad):
                result = self.plan(registry=registry, objective=bad)
                self.assert_held(result)
                self.assertTrue(result["reason"].startswith("invalid_request: objective"))
                for spy in spies:
                    spy.assert_not_called()

    def test_untrustworthy_preparation_is_held(self):
        good = cursor_fixture().prepare
        changes = [{name: not value} for name, value in LOCKS.items()]
        changes += [{"dispatched": 0}, {"provider": "codex"}, {"model": HELIUM},
                    {"plan_id": "other"}, {"plan_revision": "old"}]
        replies = [lambda req, c=change: {**good(req), **c} for change in changes]
        replies += [lambda req: None, lambda req: {}]
        for index, reply in enumerate(replies):
            adapter = cursor_fixture()
            adapter.prepare = reply
            registry = AdapterRegistry()
            registry.register(adapter)
            with self.subTest(index=index):
                result = self.plan(registry=registry)
                self.assert_held(result)
                self.assertEqual(result["reason"], "adapter_preparation_rejected")

    def test_adapter_error_is_held_without_its_text(self):
        for error in (ExecutionError("secret-value"), RuntimeError("secret-value")):
            adapter = cursor_fixture()
            adapter.prepare = Mock(side_effect=error)
            registry = AdapterRegistry()
            registry.register(adapter)
            result = self.plan(registry=registry)
            self.assert_held(result)
            self.assertEqual(result["reason"], "adapter_preparation_failed")
            self.assertNotIn("secret-value", repr(result))

    def test_planning_uses_no_files_processes_or_network(self):
        blocked = AssertionError("external access")
        with patch.object(builtins, "open", side_effect=blocked), \
                patch.object(subprocess, "Popen", side_effect=blocked), \
                patch.object(socket, "socket", side_effect=blocked):
            registry = build_fixture_registry()
            registry.capabilities_matrix()
            results = [self.plan(task, registry=registry, cost=1)
                       for task in ("coding", "execution", "decision")]
        self.assertEqual([r["status"] for r in results], ["prepared"] * 3)


if __name__ == "__main__":
    unittest.main()
