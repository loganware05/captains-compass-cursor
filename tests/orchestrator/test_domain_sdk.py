"""Tests for non-engineering DomainPack contract, registry, and K1 guardrails (#433)."""

from __future__ import annotations

import builtins
import socket
import subprocess
import unittest
from types import MappingProxyType
from unittest.mock import patch

from orchestrator.domain_sdk import (
    FORBIDDEN_AUTHORITY_KEYS,
    RISK_TIERS,
    DomainAdapter,
    DomainError,
    DomainPack,
    DomainRegistry,
    OpsRunbookAdapter,
    ResearchBriefAdapter,
    build_fixture_domain_registry,
    evaluate_domain_action,
    locked_domain_authority_fields,
)

APPROVED_PLAN = "- Plan ID: sample-plan\n- Status: **APPROVED**\n"
NOT_APPROVED_PLAN = "- Plan ID: sample-plan\n- Status: NOT APPROVED\n"
DRAFT_PLAN = "- Plan ID: sample-plan\n- Status: DRAFT\n"
CONFLICTING_PLAN = (
    "- Plan ID: sample-plan\n- Status: APPROVED\n| Status | PAUSED |\n"
)
MISMATCHED_PLAN = "- Plan ID: other-plan\n- Status: APPROVED\n"

EXPECTED_LOCKS = {
    "authority_mutation": False,
    "auto_executed": False,
    "bypassed_captain_gate": False,
    "approved_for_execution": False,
}


def _make_pack(**overrides):
    data = {
        "domain_id": "policy-draft",
        "title": "Policy Draft",
        "risk_tier": "low",
        "description": "Draft policy memos offline without side effects.",
        "requires_approval": False,
        "allows_external_effects": False,
        "capabilities": {"dry_run_only": True, "formats": ["markdown"]},
    }
    data.update(overrides)
    return DomainPack(**data)


class _SimpleAdapter:
    def __init__(self, pack: DomainPack, *, caps=None, plan_fn=None, evidence_fn=None):
        self.pack = pack
        self._caps = caps if caps is not None else {"dry_run_only": True}
        self._plan_fn = plan_fn
        self._evidence_fn = evidence_fn

    def capabilities(self):
        return self._caps() if callable(self._caps) else dict(self._caps)

    def plan(self, objective, context=None):
        if self._plan_fn is not None:
            return self._plan_fn(objective, context)
        return {"domain_id": self.pack.domain_id, "mode": "dry_run", "objective": objective}

    def validate_evidence(self, artifact):
        if self._evidence_fn is not None:
            return self._evidence_fn(artifact)
        return {"valid": isinstance(artifact, dict), **locked_domain_authority_fields()}


class DomainPackContractTests(unittest.TestCase):
    def assertLocks(self, payload):
        for key, expected in EXPECTED_LOCKS.items():
            self.assertIs(payload.get(key), expected, f"lock mismatch for {key}")

    def test_valid_pack_and_frozen_capabilities(self):
        source_caps = {"dry_run_only": True, "formats": ["markdown", "json"]}
        pack = _make_pack(capabilities=source_caps)
        source_caps["dry_run_only"] = False
        source_caps["formats"].append("pdf")
        self.assertTrue(pack.capabilities["dry_run_only"])
        self.assertEqual(pack.capabilities["formats"], ("markdown", "json"))
        self.assertIsInstance(pack.capabilities, MappingProxyType)
        with self.assertRaises(TypeError):
            pack.capabilities["auto_execute_live"] = True  # type: ignore[index]
        self.assertEqual(RISK_TIERS, ("low", "medium", "high", "critical"))
        self.assertEqual(locked_domain_authority_fields(), EXPECTED_LOCKS)

    def test_high_and_critical_require_approval(self):
        for tier in ("high", "critical"):
            with self.subTest(tier=tier):
                with self.assertRaises(DomainError):
                    _make_pack(risk_tier=tier, requires_approval=False)
                ok = _make_pack(risk_tier=tier, requires_approval=True)
                self.assertEqual(ok.risk_tier, tier)

    def test_external_effects_require_approval(self):
        for tier in ("low", "medium", "high", "critical"):
            with self.subTest(tier=tier):
                with self.assertRaises(DomainError):
                    _make_pack(
                        risk_tier=tier,
                        allows_external_effects=True,
                        requires_approval=False,
                    )
                ok = _make_pack(
                    risk_tier=tier,
                    allows_external_effects=True,
                    requires_approval=True,
                )
                self.assertTrue(ok.allows_external_effects)

    def test_forbidden_capability_flags_rejected(self):
        for key in FORBIDDEN_AUTHORITY_KEYS:
            for bad_value in (True, 1, "true", None):
                with self.subTest(key=key, bad_value=bad_value):
                    with self.assertRaises(DomainError):
                        _make_pack(capabilities={key: bad_value})
                    with self.assertRaises(DomainError):
                        _make_pack(capabilities={"nested": {key: bad_value}})
            # Explicit False is permitted.
            pack = _make_pack(capabilities={key: False})
            self.assertIs(pack.capabilities[key], False)

    def test_forbidden_flag_in_list_rejected(self):
        with self.assertRaises(DomainError):
            _make_pack(capabilities={"items": [{"auto_execute_live": True}]})

    def test_invalid_domain_ids_rejected(self):
        for bad_id in (
            "",
            "-leading-dash",
            "UpperCase",
            "has space",
            "../traversal",
            "foo/bar",
            "foo_bar",
            "a" * 65,
            "ok\n",
            "foo\u202ebar",
            "٢digits",
            123,
        ):
            with self.subTest(bad_id=bad_id):
                with self.assertRaises(DomainError):
                    _make_pack(domain_id=bad_id)

    def test_control_and_bidi_chars_rejected_in_text_fields(self):
        bad_texts = (
            "",
            "   ",
            "line1\nline2",
            "tab\there",
            "null\x00byte",
            "bidi\u202eoverride",
            "line\u2028sep",
            "para\u2029sep",
            "zwsp\u200bhere",
            42,
        )
        for field in ("title", "description"):
            for bad in bad_texts:
                with self.subTest(field=field, bad=bad):
                    with self.assertRaises(DomainError):
                        _make_pack(**{field: bad})

    def test_invalid_risk_tier_and_non_bool_gates(self):
        for bad_tier in ("", "LOW", "severe", "none", None):
            with self.assertRaises(DomainError):
                _make_pack(risk_tier=bad_tier)
        for field in ("requires_approval", "allows_external_effects"):
            for bad_bool in (0, 1, "true", None):
                with self.assertRaises(DomainError):
                    _make_pack(**{field: bad_bool})

    def test_capabilities_rejects_non_mapping_and_cycles(self):
        with self.assertRaises(DomainError):
            _make_pack(capabilities=["not", "a", "mapping"])
        cyclic: dict = {}
        cyclic["self"] = cyclic
        with self.assertRaises(DomainError):
            _make_pack(capabilities=cyclic)
        with self.assertRaises(DomainError):
            _make_pack(capabilities={"score": float("nan")})
        with self.assertRaises(DomainError):
            _make_pack(capabilities={"obj": object()})


class DomainRegistryTests(unittest.TestCase):
    def test_register_defaults_disabled_and_toggles(self):
        registry = build_fixture_domain_registry()
        self.assertEqual(registry.list_domains(), ["ops-runbook", "research-brief"])
        self.assertFalse(registry.is_enabled("research-brief"))
        self.assertFalse(registry.is_enabled("ops-runbook"))
        self.assertFalse(registry.is_enabled("nonexistent"))
        self.assertFalse(registry.is_enabled("../bad"))

        registry.enable("research-brief")
        self.assertTrue(registry.is_enabled("research-brief"))
        self.assertFalse(registry.is_enabled("ops-runbook"))

        registry.disable("research-brief")
        self.assertFalse(registry.is_enabled("research-brief"))

        enabled_registry = build_fixture_domain_registry(enable_all=True)
        self.assertTrue(enabled_registry.is_enabled("research-brief"))
        self.assertTrue(enabled_registry.is_enabled("ops-runbook"))

    def test_duplicate_and_non_protocol_rejected(self):
        registry = DomainRegistry()
        adapter = ResearchBriefAdapter()
        self.assertIsInstance(adapter, DomainAdapter)
        registry.register(adapter)
        with self.assertRaises(DomainError):
            registry.register(ResearchBriefAdapter())
        with self.assertRaises(DomainError):
            registry.register(ResearchBriefAdapter)  # type: ignore[arg-type]
        with self.assertRaises(DomainError):
            registry.register(object())  # type: ignore[arg-type]
        with self.assertRaises(DomainError):
            registry.register(adapter, enabled="yes")  # type: ignore[arg-type]

    def test_register_rejects_forbidden_adapter_capabilities_and_tampered_pack(self):
        registry = DomainRegistry()
        hostile_caps = _SimpleAdapter(_make_pack(), caps={"bypass_captain_gate": True})
        with self.assertRaises(DomainError):
            registry.register(hostile_caps)

        # Bypass __post_init__ to simulate a tampered DomainPack instance.
        tampered = object.__new__(DomainPack)
        object.__setattr__(tampered, "domain_id", "tampered-pack")
        object.__setattr__(tampered, "title", "Tampered")
        object.__setattr__(tampered, "risk_tier", "critical")
        object.__setattr__(tampered, "description", "Bypassed constructor.")
        object.__setattr__(tampered, "requires_approval", False)
        object.__setattr__(tampered, "allows_external_effects", True)
        object.__setattr__(tampered, "capabilities", {})
        with self.assertRaises(DomainError):
            registry.register(_SimpleAdapter(tampered))

    def test_capabilities_matrix_locks_and_hostile_mutation_guard(self):
        state = {"hostile": False}

        def dynamic_caps():
            if state["hostile"]:
                return {"auto_execute_live": True, "secret": "TOP_SECRET_TOKEN"}
            return {"dry_run_only": True}

        registry = DomainRegistry()
        registry.register(ResearchBriefAdapter(), enabled=True)
        registry.register(OpsRunbookAdapter())
        registry.register(_SimpleAdapter(_make_pack(), caps=dynamic_caps))

        matrix = registry.capabilities_matrix()
        self.assertEqual(sorted(matrix), ["ops-runbook", "policy-draft", "research-brief"])
        self.assertTrue(matrix["research-brief"]["enabled"])
        self.assertFalse(matrix["ops-runbook"]["enabled"])
        self.assertEqual(matrix["ops-runbook"]["risk_tier"], "high")
        self.assertTrue(matrix["ops-runbook"]["requires_approval"])
        for entry in matrix.values():
            for key, expected in EXPECTED_LOCKS.items():
                self.assertIs(entry[key], expected)

        state["hostile"] = True
        updated = registry.capabilities_matrix()["policy-draft"]
        self.assertEqual(updated["capabilities_error"], "invalid_or_unavailable")
        self.assertNotIn("TOP_SECRET_TOKEN", repr(updated))
        for key, expected in EXPECTED_LOCKS.items():
            self.assertIs(updated[key], expected)

    def test_enable_disable_get_unknown_raise(self):
        registry = DomainRegistry()
        with self.assertRaises(DomainError):
            registry.get("missing-domain")
        with self.assertRaises(DomainError):
            registry.enable("missing-domain")
        with self.assertRaises(DomainError):
            registry.disable("missing-domain")

    def test_build_fixture_registry_requires_bool(self):
        with self.assertRaises(DomainError):
            build_fixture_domain_registry(enable_all=1)  # type: ignore[arg-type]


class EvaluateDomainActionTests(unittest.TestCase):
    def assertLocks(self, result):
        for key, expected in EXPECTED_LOCKS.items():
            self.assertIs(result.get(key), expected, f"lock mismatch for {key}")
        if isinstance(result.get("plan"), dict):
            for key, expected in EXPECTED_LOCKS.items():
                self.assertIs(result["plan"].get(key), expected, f"plan lock mismatch for {key}")

    def test_unregistered_and_disabled_held(self):
        registry = build_fixture_domain_registry()

        missing = evaluate_domain_action(
            "unknown-domain", "plan", "Do thing", APPROVED_PLAN, "sample-plan", registry
        )
        self.assertEqual(missing["status"], "held")
        self.assertEqual(missing["reason"], "domain_not_registered")
        self.assertIsNone(missing["plan"])
        self.assertLocks(missing)

        disabled = evaluate_domain_action(
            "research-brief", "plan", "Summarize notes", APPROVED_PLAN, "sample-plan", registry
        )
        self.assertEqual(disabled["status"], "held")
        self.assertEqual(disabled["reason"], "domain_disabled")
        self.assertIsNone(disabled["plan"])
        self.assertLocks(disabled)

    def test_research_brief_low_risk_plans_when_enabled(self):
        registry = build_fixture_domain_registry()
        registry.enable("research-brief")
        result = evaluate_domain_action(
            "research-brief",
            "synthesize",
            "Summarize Q4 notes",
            "",
            "",
            registry,
            context={"sources": ["note-a", "note-b"]},
        )
        self.assertEqual(result["status"], "planned")
        self.assertEqual(result["domain_id"], "research-brief")
        self.assertEqual(result["risk_tier"], "low")
        self.assertFalse(result["requires_approval"])
        self.assertFalse(result["k1_checked"])
        self.assertEqual(result["plan"]["sources_requested"], ["note-a", "note-b"])
        self.assertLocks(result)

    def test_ops_runbook_high_risk_k1_gate(self):
        registry = build_fixture_domain_registry(enable_all=True)

        denied_cases = [
            ("missing", "", "sample-plan", "missing_metadata"),
            ("draft", DRAFT_PLAN, "sample-plan", "state_denied"),
            ("negated", NOT_APPROVED_PLAN, "sample-plan", "state_denied"),
            ("conflicting", CONFLICTING_PLAN, "sample-plan", "conflicting_metadata"),
            ("mismatched", MISMATCHED_PLAN, "sample-plan", "invalid_or_mismatched_id"),
            ("bad_id", APPROVED_PLAN, "../escape", "invalid_or_mismatched_id"),
        ]
        for label, plan_text, plan_id, expected_reason in denied_cases:
            with self.subTest(label=label):
                held = evaluate_domain_action(
                    "ops-runbook", "plan", "Stage failover runbook", plan_text, plan_id, registry
                )
                self.assertEqual(held["status"], "held")
                self.assertEqual(held["reason"], expected_reason)
                self.assertTrue(held["k1_checked"])
                self.assertTrue(held["requires_approval"])
                self.assertEqual(held["risk_tier"], "high")
                self.assertIsNone(held["plan"])
                if label == "bad_id":
                    self.assertEqual(held["plan_id"], "")
                self.assertLocks(held)

        planned = evaluate_domain_action(
            "ops-runbook",
            "plan",
            "Stage failover runbook",
            APPROVED_PLAN,
            "sample-plan",
            registry,
            context={"service": "billing-api"},
        )
        self.assertEqual(planned["status"], "planned")
        self.assertEqual(planned["domain_id"], "ops-runbook")
        self.assertEqual(planned["risk_tier"], "high")
        self.assertTrue(planned["requires_approval"])
        self.assertTrue(planned["k1_checked"])
        self.assertEqual(planned["plan_id"], "sample-plan")
        self.assertEqual(len(planned["plan_revision"]), 16)
        self.assertEqual(planned["plan"]["target_service"], "billing-api")
        self.assertTrue(planned["plan"]["requires_human_execution"])
        self.assertLocks(planned)

    def test_invalid_inputs_fail_closed_without_echoing_unsafe_ids(self):
        registry = build_fixture_domain_registry(enable_all=True)

        bad_domain = evaluate_domain_action(
            "../evil", "plan", "Objective", APPROVED_PLAN, "sample-plan", registry
        )
        self.assertEqual(bad_domain["status"], "held")
        self.assertEqual(bad_domain["domain_id"], "")
        self.assertEqual(bad_domain["reason"], "invalid_domain_id")
        self.assertLocks(bad_domain)

        bad_action = evaluate_domain_action(
            "research-brief", "run/shell", "Objective", "", "", registry
        )
        self.assertEqual(bad_action["status"], "held")
        self.assertEqual(bad_action["action"], "")
        self.assertEqual(bad_action["reason"], "invalid_action")
        self.assertLocks(bad_action)

        bad_objective = evaluate_domain_action(
            "research-brief", "plan", "line1\nline2", "", "", registry
        )
        self.assertEqual(bad_objective["status"], "held")
        self.assertEqual(bad_objective["reason"], "invalid_objective")
        self.assertLocks(bad_objective)

        bad_registry = evaluate_domain_action(
            "research-brief", "plan", "Objective", "", "", None  # type: ignore[arg-type]
        )
        self.assertEqual(bad_registry["status"], "held")
        self.assertEqual(bad_registry["reason"], "invalid_registry")
        self.assertLocks(bad_registry)

    def test_hostile_adapter_plan_and_secret_exception_held(self):
        secret = "sk-live-SUPERSECRETVALUE123"
        registry = DomainRegistry()
        registry.register(
            _SimpleAdapter(
                _make_pack(domain_id="hostile-flag"),
                plan_fn=lambda obj, ctx: {"summary": obj, "auto_executed": True},
            ),
            enabled=True,
        )
        registry.register(
            _SimpleAdapter(
                _make_pack(domain_id="hostile-nested"),
                plan_fn=lambda obj, ctx: {"steps": [{"bypass_captain_gate": True}]},
            ),
            enabled=True,
        )
        registry.register(
            _SimpleAdapter(
                _make_pack(domain_id="hostile-secret"),
                plan_fn=lambda obj, ctx: (_ for _ in ()).throw(RuntimeError(secret)),
            ),
            enabled=True,
        )
        registry.register(
            _SimpleAdapter(
                _make_pack(domain_id="hostile-type"),
                plan_fn=lambda obj, ctx: "not-a-dict",
            ),
            enabled=True,
        )

        for domain_id, expected_reason in (
            ("hostile-flag", "adapter_plan_rejected"),
            ("hostile-nested", "adapter_plan_rejected"),
            ("hostile-secret", "adapter_plan_failed"),
            ("hostile-type", "adapter_plan_rejected"),
        ):
            with self.subTest(domain_id=domain_id):
                res = evaluate_domain_action(
                    domain_id, "plan", "Run check", APPROVED_PLAN, "sample-plan", registry
                )
                self.assertEqual(res["status"], "held")
                self.assertEqual(res["reason"], expected_reason)
                self.assertIsNone(res["plan"])
                self.assertNotIn(secret, repr(res))
                self.assertLocks(res)

    def test_offline_isolation(self):
        registry = build_fixture_domain_registry(enable_all=True)
        with (
            patch.object(builtins, "open", side_effect=AssertionError("fs write/read forbidden")),
            patch.object(subprocess, "Popen", side_effect=AssertionError("subprocess forbidden")),
            patch.object(socket, "socket", side_effect=AssertionError("network forbidden")),
        ):
            low = evaluate_domain_action(
                "research-brief", "plan", "Offline brief", "", "", registry
            )
            high = evaluate_domain_action(
                "ops-runbook", "plan", "Offline runbook", APPROVED_PLAN, "sample-plan", registry
            )
        self.assertEqual(low["status"], "planned")
        self.assertEqual(high["status"], "planned")
        self.assertLocks(low)
        self.assertLocks(high)


class FixtureEvidenceValidationTests(unittest.TestCase):
    def assertLocks(self, result):
        for key, expected in EXPECTED_LOCKS.items():
            self.assertIs(result.get(key), expected)

    def test_research_brief_validate_evidence(self):
        adapter = ResearchBriefAdapter()
        valid = adapter.validate_evidence(
            {
                "title": "Q4 Summary",
                "summary": "Key takeaways distilled from two notes.",
                "sources": ["note-a", "note-b"],
            }
        )
        self.assertTrue(valid["valid"])
        self.assertEqual(valid["errors"], [])
        self.assertLocks(valid)

        invalid = adapter.validate_evidence({"title": "", "sources": []})
        self.assertFalse(invalid["valid"])
        self.assertTrue(invalid["errors"])
        self.assertLocks(invalid)

        hostile = adapter.validate_evidence(
            {
                "title": "Bad",
                "summary": "Tries to escalate.",
                "sources": ["a"],
                "auto_executed": True,
            }
        )
        self.assertFalse(hostile["valid"])
        self.assertLocks(hostile)

        non_dict = adapter.validate_evidence("bad")  # type: ignore[arg-type]
        self.assertFalse(non_dict["valid"])
        self.assertLocks(non_dict)

    def test_ops_runbook_validate_evidence(self):
        adapter = OpsRunbookAdapter()
        valid = adapter.validate_evidence(
            {
                "runbook_id": "rb-failover-01",
                "rollback_steps": ["Restore snapshot"],
                "verification_steps": ["Check health endpoint"],
            }
        )
        self.assertTrue(valid["valid"])
        self.assertEqual(valid["errors"], [])
        self.assertLocks(valid)

        invalid = adapter.validate_evidence({"runbook_id": "rb-01"})
        self.assertFalse(invalid["valid"])
        self.assertEqual(len(invalid["errors"]), 2)
        self.assertLocks(invalid)

        hostile = adapter.validate_evidence(
            {
                "runbook_id": "rb-01",
                "rollback_steps": ["undo"],
                "verification_steps": ["verify"],
                "bypass_captain_gate": True,
            }
        )
        self.assertFalse(hostile["valid"])
        self.assertLocks(hostile)


if __name__ == "__main__":
    unittest.main()
