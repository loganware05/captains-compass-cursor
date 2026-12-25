"""Finite contract tables and mutation controls for issue #447."""

from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from orchestrator.domain_sdk import contract
from orchestrator.formal import contracts
from orchestrator.kernel import authority
from orchestrator.runtime import state

ROOT = Path(__file__).resolve().parents[2]


class FormalContractsTest(unittest.TestCase):
    def test_tables(self):
        report = contracts.run_all_contract_checks()
        self.assertEqual(report["schema_version"], "northstar.formal_contracts.v1")
        self.assertIs(report["all_passed"], True)
        self.assertIs(report["lean_proved"], False)
        self.assertIs(report["authority_mutation"], False)
        counts = {"runtime_transitions": 36, "kernel_authority": 132, "domain_pack_invariants": 80}
        self.assertEqual(report["total_rows_checked"], sum(counts.values()))
        for name, count in counts.items():
            self.assertEqual(report["checks"][name], {
                "name": name, "passed": True, "rows_checked": count, "violations": [],
            })

    def assert_detected(self, result):
        self.assertIs(result["passed"], False)
        self.assertTrue(result["violations"])
        return result["violations"][0]

    def test_terminal_escape_and_cli_failure(self):
        with patch.dict(state.ALLOWED_TRANSITIONS, failed=frozenset({"failed", "running"})):
            row = self.assert_detected(contracts.check_runtime_transitions())
            self.assertEqual((row["current"], row["target"]), ("failed", "running"))
            output = StringIO()
            with redirect_stdout(output):
                self.assertEqual(contracts.main(["--json"]), 1)
            self.assertIs(json.loads(output.getvalue())["all_passed"], False)

    def test_validator_disagrees_with_table(self):
        with patch.object(state, "validate_transition", return_value=None):
            rows = contracts.check_runtime_transitions()["violations"]
            self.assertTrue(any(row["current"] == "<unknown>" for row in rows))
            self.assertTrue(any(row["current"] == "running" and row["target"] == "started"
                                for row in rows))

    def test_negated_approval(self):
        original = authority.allows
        with patch.object(authority, "allows", lambda a, s: s == "NOT APPROVED" or original(a, s)):
            row = self.assert_detected(contracts.check_kernel_authority())
            self.assertEqual(row["variant"], "negated")

    def test_missing_high_risk_gate(self):
        with patch.object(contract, "_HIGH_RISK_TIERS", frozenset({"critical"})):
            row = self.assert_detected(contracts.check_domain_pack_invariants())
            self.assertEqual(row["tier"], "high")
            self.assertFalse(row["approval"])

    def test_forbidden_claim(self):
        flags = contract.FORBIDDEN_AUTHORITY_KEYS - {"authority_mutation"}
        with patch.object(contract, "FORBIDDEN_AUTHORITY_KEYS", flags):
            row = self.assert_detected(contracts.check_domain_pack_invariants())
            self.assertEqual(row["flag"], "authority_mutation")

    def test_cli(self):
        command = [sys.executable, "-B", "-m", "orchestrator.formal.contracts"]
        for args in ([], ["--json"]):
            result = subprocess.run(command + args, cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            if args:
                self.assertEqual(json.loads(result.stdout), contracts.run_all_contract_checks())
            else:
                self.assertEqual(result.stdout.count("PASS"), 3)

    def test_skill_metadata(self):
        skill = ROOT / ".cursor/skills/bend-formal-verification/SKILL.md"
        lines = skill.read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines[:2], ["---", "name: bend-formal-verification"])
        self.assertRegex(lines[2], r"^description: \S")
        self.assertEqual(lines[3], "---")
