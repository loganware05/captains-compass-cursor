"""Tests for M8 first real non-engineering domain pack manifest and adapters (#463)."""

from __future__ import annotations

import json
import subprocess
import unittest
from pathlib import Path

from orchestrator.domain_sdk import evaluate_domain_action
from orchestrator.domain_sdk.manifest import audit_domain_manifest, load_domain_manifest
from orchestrator.domain_sdk.research_audit import (
    OpsHealthBriefingAdapter,
    PrizePicksResearchAuditAdapter,
    build_real_domain_registry,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
MANIFEST_PATH = REPO_ROOT / "examples" / "domain-packs" / "northstar-domains.json"
NORTHSTAR_BIN = REPO_ROOT / "scripts" / "northstar"

EXPECTED_LOCKS = {
    "authority_mutation": False,
    "auto_executed": False,
    "bypassed_captain_gate": False,
    "approved_for_execution": False,
}

APPROVED_PLAN = "- Plan ID: m8-audit-plan\n- Status: APPROVED\n"
NOT_APPROVED_PLAN = "- Plan ID: m8-audit-plan\n- Status: NOT APPROVED\n"
DRAFT_PLAN = "- Plan ID: m8-audit-plan\n- Status: DRAFT\n"
CONFLICTING_PLAN = "- Plan ID: m8-audit-plan\n- Status: APPROVED\n| Status | PAUSED |\n"


def _valid_research_packet(**overrides):
    packet = {
        "generated_at": "2026-12-28T18:00:00Z",
        "research_only": True,
        "disclaimer_present": True,
        "suggestions": [{"player": "Example Player", "stat": "points"}],
    }
    packet.update(overrides)
    return packet


def _valid_ops_packet(**overrides):
    packet = {
        "checked_at": "2026-12-28T18:00:00Z",
        "swap_used_mb": 128.5,
        "alert_count": 0,
        "read_only": True,
    }
    packet.update(overrides)
    return packet


class M8RealDomainPackTests(unittest.TestCase):
    def assertLocks(self, payload: dict) -> None:
        for key, expected in EXPECTED_LOCKS.items():
            self.assertIs(payload.get(key), expected, f"authority lock mismatch for {key}")

    def test_manifest_loads_and_audits_via_api_and_cli(self):
        packs = load_domain_manifest(MANIFEST_PATH)
        self.assertEqual(len(packs), 2)
        by_id = {pack.domain_id: pack for pack in packs}
        self.assertIn("prizepicks-research-audit", by_id)
        self.assertIn("ops-health-briefing", by_id)

        pp = by_id["prizepicks-research-audit"]
        self.assertEqual(pp.risk_tier, "high")
        self.assertTrue(pp.requires_approval)
        self.assertTrue(pp.allows_external_effects)
        self.assertTrue(pp.capabilities["research_only"])
        self.assertTrue(pp.capabilities["live_wagers_denied"])
        self.assertFalse(pp.capabilities["slack_approves_plans"])

        ops = by_id["ops-health-briefing"]
        self.assertEqual(ops.risk_tier, "low")
        self.assertFalse(ops.requires_approval)
        self.assertFalse(ops.allows_external_effects)
        self.assertTrue(ops.capabilities["read_only"])
        self.assertFalse(ops.capabilities["executes_shell"])

        report = audit_domain_manifest(MANIFEST_PATH)
        self.assertTrue(report["passed"])
        self.assertEqual(report["findings"], [])
        self.assertEqual(report["total"], 2)
        self.assertEqual(report["by_risk_tier"]["high"], 1)
        self.assertEqual(report["by_risk_tier"]["low"], 1)
        self.assertLocks(report)

        proc = subprocess.run(
            [
                str(NORTHSTAR_BIN),
                "domain",
                "audit",
                "--manifest",
                str(MANIFEST_PATH),
                "--format",
                "json",
            ],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        cli_report = json.loads(proc.stdout)
        self.assertTrue(cli_report["passed"])
        self.assertEqual(cli_report["findings"], [])
        self.assertEqual(cli_report["by_risk_tier"]["high"], 1)
        self.assertEqual(cli_report["by_risk_tier"]["low"], 1)
        self.assertLocks(cli_report)

    def test_registry_disabled_by_default_and_holds(self):
        registry = build_real_domain_registry()
        self.assertEqual(
            registry.list_domains(),
            ["ops-health-briefing", "prizepicks-research-audit"],
        )
        self.assertFalse(registry.is_enabled("prizepicks-research-audit"))
        self.assertFalse(registry.is_enabled("ops-health-briefing"))

        for domain_id in ("prizepicks-research-audit", "ops-health-briefing"):
            res = evaluate_domain_action(
                domain_id,
                "plan",
                "Offline check",
                APPROVED_PLAN,
                "m8-audit-plan",
                registry,
            )
            self.assertEqual(res["status"], "held")
            self.assertEqual(res["reason"], "domain_disabled")
            self.assertLocks(res)

        with self.assertRaises(Exception):
            build_real_domain_registry(enable_all=1)  # type: ignore[arg-type]

    def test_prizepicks_k1_enforcement_when_enabled(self):
        registry = build_real_domain_registry(enable_all=True)
        for label, plan_text, plan_id in (
            ("missing", "", "m8-audit-plan"),
            ("unapproved", DRAFT_PLAN, "m8-audit-plan"),
            ("negated", NOT_APPROVED_PLAN, "m8-audit-plan"),
            ("conflicting", CONFLICTING_PLAN, "m8-audit-plan"),
        ):
            with self.subTest(case=label):
                res = evaluate_domain_action(
                    "prizepicks-research-audit",
                    "audit",
                    "Audit tonight research packet",
                    plan_text,
                    plan_id,
                    registry,
                )
                self.assertEqual(res["status"], "held")
                self.assertTrue(res["k1_checked"])
                self.assertLocks(res)

        planned = evaluate_domain_action(
            "prizepicks-research-audit",
            "audit",
            "Audit tonight research packet",
            APPROVED_PLAN,
            "m8-audit-plan",
            registry,
            context={"packet_id": "pkt-2026-12-28"},
        )
        self.assertEqual(planned["status"], "planned")
        self.assertTrue(planned["k1_checked"])
        self.assertLocks(planned)
        plan_body = planned["plan"]
        self.assertEqual(plan_body["mode"], "research_only")
        self.assertTrue(plan_body["live_wagers_denied"])
        self.assertFalse(plan_body["slack_approves_plans"])
        self.assertEqual(plan_body["packet_id"], "pkt-2026-12-28")
        self.assertLocks(plan_body)

    def test_prizepicks_validate_evidence(self):
        adapter = PrizePicksResearchAuditAdapter()
        self.assertLocks(adapter.capabilities())
        self.assertLocks(adapter.plan("Dry-run audit"))

        ok = adapter.validate_evidence(_valid_research_packet())
        self.assertTrue(ok["valid"])
        self.assertEqual(ok["errors"], [])
        self.assertLocks(ok)

        deny_cases = (
            ("live_wager_placed", _valid_research_packet(live_wager_placed=True)),
            ("auto_entry", _valid_research_packet(auto_entry=True)),
            ("deposit_initiated", _valid_research_packet(deposit_initiated=True)),
            (
                "slack_approved_control_plan",
                _valid_research_packet(slack_approved_control_plan=True),
            ),
            (
                "approved_for_execution",
                _valid_research_packet(approved_for_execution=True),
            ),
            ("authority_mutation", _valid_research_packet(authority_mutation=True)),
            ("missing_disclaimer", _valid_research_packet(disclaimer_present=False)),
            ("research_only_false", _valid_research_packet(research_only=False)),
            ("missing_generated_at", _valid_research_packet(generated_at="  ")),
            ("suggestions_not_list", _valid_research_packet(suggestions="not-a-list")),
            ("non_mapping", "not-a-dict"),
        )
        for label, payload in deny_cases:
            with self.subTest(case=label):
                res = adapter.validate_evidence(payload)  # type: ignore[arg-type]
                self.assertFalse(res["valid"])
                self.assertTrue(res["errors"])
                self.assertLocks(res)

    def test_ops_health_briefing_plan_and_evidence(self):
        registry = build_real_domain_registry(enable_all=True)
        adapter = OpsHealthBriefingAdapter()
        self.assertLocks(adapter.capabilities())
        self.assertLocks(adapter.plan("Morning check"))

        planned = evaluate_domain_action(
            "ops-health-briefing",
            "brief",
            "Summarize morning host health",
            "",
            "",
            registry,
            context={"host_label": "mac-mini-01"},
        )
        self.assertEqual(planned["status"], "planned")
        self.assertFalse(planned["k1_checked"])
        self.assertLocks(planned)
        self.assertEqual(planned["plan"]["mode"], "read_only")
        self.assertFalse(planned["plan"]["executes_shell"])
        self.assertEqual(planned["plan"]["host_label"], "mac-mini-01")
        self.assertLocks(planned["plan"])

        ok = adapter.validate_evidence(_valid_ops_packet())
        self.assertTrue(ok["valid"])
        self.assertEqual(ok["errors"], [])
        self.assertLocks(ok)

        bad_cases = (
            ("swap_bool", _valid_ops_packet(swap_used_mb=True)),
            ("swap_negative", _valid_ops_packet(swap_used_mb=-1.0)),
            ("alert_bool", _valid_ops_packet(alert_count=True)),
            ("alert_negative", _valid_ops_packet(alert_count=-1)),
            ("alert_float", _valid_ops_packet(alert_count=1.5)),
            ("read_only_false", _valid_ops_packet(read_only=False)),
            ("missing_checked_at", _valid_ops_packet(checked_at="")),
            ("non_mapping", ["bad"]),
            ("authority_mutation", _valid_ops_packet(authority_mutation=True)),
        )
        for label, payload in bad_cases:
            with self.subTest(case=label):
                res = adapter.validate_evidence(payload)  # type: ignore[arg-type]
                self.assertFalse(res["valid"])
                self.assertTrue(res["errors"])
                self.assertLocks(res)


if __name__ == "__main__":
    unittest.main()
