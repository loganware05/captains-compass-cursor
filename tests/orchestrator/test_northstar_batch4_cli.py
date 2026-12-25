"""Subprocess tests for Batch 4 northstar CLI wiring (#453)."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from orchestrator.kernel.attestation import create_approval_attestation

ROOT = Path(__file__).resolve().parents[2]
NORTHSTAR = ROOT / "scripts" / "northstar"
BATCH_LEDGER = ROOT / "tests" / "fixtures" / "calibration" / "northstar-2027-batches.json"

_SAMPLE_PLAN_ID = "northstar-2027-batch-4"
_SAMPLE_PLAN_TEXT = (
    "# Sample Plan\n\n"
    f"- Plan ID: `{_SAMPLE_PLAN_ID}`\n"
    "- Status: **APPROVED**\n"
    "  Approved for CLI verification test.\n"
)
_SAMPLE_KEY_ENV = "NORTHSTAR_TEST_ATTESTATION_KEY"
_SAMPLE_SECRET = "test-only-hmac-key-material-32-bytes"
_WRONG_SECRET = "wrong-only-hmac-key-material-32-bytes"


def _run_cli(*args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    run_env = os.environ.copy()
    if env is not None:
        run_env.update(env)
    return subprocess.run(
        [str(NORTHSTAR), *args],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        env=run_env,
        timeout=30,
    )


def _sample_record(record_id: str = "cli-test-record-1") -> dict:
    return {
        "record_id": record_id,
        "provider": "antigravity",
        "model": "gemini-helium",
        "task": "batch4-cli-test",
        "merged": True,
        "conflict_free": True,
        "first_pass_ci": True,
        "quota_pts_delta": None,
        "duration_minutes": None,
        "human_edits": 0,
        "tests_added": 1,
    }


class TestNorthStarBatch4CLI(unittest.TestCase):
    def test_formal_contracts_json(self) -> None:
        proc = _run_cli("formal", "contracts", "--json")
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data.get("schema_version"), "northstar.formal_contracts.v1")
        self.assertTrue(data.get("all_passed"))
        self.assertFalse(data.get("lean_proved"))
        self.assertFalse(data.get("authority_mutation"))

    def test_calibrate_append_dry_run_default_and_apply(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            ledger_path = tmp_path / "ledger.json"
            record_path = tmp_path / "record.json"
            record_path.write_text(json.dumps(_sample_record()), encoding="utf-8")

            proc_dry = _run_cli(
                "calibrate",
                "append",
                "--ledger",
                str(ledger_path),
                "--record-json",
                str(record_path),
            )
            self.assertEqual(proc_dry.returncode, 0, msg=proc_dry.stderr)
            dry_data = json.loads(proc_dry.stdout)
            self.assertTrue(dry_data.get("dry_run"))
            self.assertFalse(dry_data.get("written"))
            self.assertFalse(ledger_path.exists())

            proc_apply = _run_cli(
                "calibrate",
                "append",
                "--ledger",
                str(ledger_path),
                "--record-json",
                str(record_path),
                "--apply",
            )
            self.assertEqual(proc_apply.returncode, 0, msg=proc_apply.stderr)
            apply_data = json.loads(proc_apply.stdout)
            self.assertFalse(apply_data.get("dry_run"))
            self.assertTrue(apply_data.get("written"))
            self.assertTrue(ledger_path.is_file())
            written = json.loads(ledger_path.read_text(encoding="utf-8"))
            self.assertEqual(len(written["records"]), 1)
            self.assertEqual(written["records"][0]["record_id"], "cli-test-record-1")

    def test_kernel_verify_attestation_valid_tampered_and_wrong_key(self) -> None:
        attestation = create_approval_attestation(
            _SAMPLE_PLAN_TEXT,
            _SAMPLE_PLAN_ID,
            "captain",
            _SAMPLE_SECRET.encode("utf-8"),
            approved_at="2026-12-25T07:20:33Z",
        )
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            plan_path = tmp_path / "IMPLEMENTATION_PLAN.md"
            att_path = tmp_path / "attestation.json"
            tampered_path = tmp_path / "tampered.json"
            plan_path.write_text(_SAMPLE_PLAN_TEXT, encoding="utf-8")
            att_path.write_text(json.dumps(attestation), encoding="utf-8")
            tampered = dict(attestation)
            tampered["approved_by"] = "someone-else"
            tampered_path.write_text(json.dumps(tampered), encoding="utf-8")

            proc_ok = _run_cli(
                "kernel",
                "verify-attestation",
                "--plan",
                str(plan_path),
                "--attestation",
                str(att_path),
                "--plan-id",
                _SAMPLE_PLAN_ID,
                "--key-env",
                _SAMPLE_KEY_ENV,
                "--json",
                env={_SAMPLE_KEY_ENV: _SAMPLE_SECRET},
            )
            self.assertEqual(proc_ok.returncode, 0, msg=proc_ok.stderr)
            ok_data = json.loads(proc_ok.stdout)
            self.assertTrue(ok_data.get("valid"))
            self.assertFalse(ok_data.get("replaces_git_signing"))
            self.assertNotIn(_SAMPLE_SECRET, proc_ok.stdout)
            self.assertNotIn(_SAMPLE_SECRET, proc_ok.stderr)

            proc_tampered = _run_cli(
                "kernel",
                "verify-attestation",
                "--plan",
                str(plan_path),
                "--attestation",
                str(tampered_path),
                "--plan-id",
                _SAMPLE_PLAN_ID,
                "--key-env",
                _SAMPLE_KEY_ENV,
                "--json",
                env={_SAMPLE_KEY_ENV: _SAMPLE_SECRET},
            )
            self.assertNotEqual(proc_tampered.returncode, 0)
            tampered_data = json.loads(proc_tampered.stdout)
            self.assertFalse(tampered_data.get("valid"))
            self.assertNotIn(_SAMPLE_SECRET, proc_tampered.stdout)
            self.assertNotIn(_SAMPLE_SECRET, proc_tampered.stderr)

            proc_wrong_key = _run_cli(
                "kernel",
                "verify-attestation",
                "--plan",
                str(plan_path),
                "--attestation",
                str(att_path),
                "--plan-id",
                _SAMPLE_PLAN_ID,
                "--key-env",
                _SAMPLE_KEY_ENV,
                "--json",
                env={_SAMPLE_KEY_ENV: _WRONG_SECRET},
            )
            self.assertNotEqual(proc_wrong_key.returncode, 0)
            wrong_data = json.loads(proc_wrong_key.stdout)
            self.assertFalse(wrong_data.get("valid"))
            self.assertNotIn(_WRONG_SECRET, proc_wrong_key.stdout)
            self.assertNotIn(_WRONG_SECRET, proc_wrong_key.stderr)

    def test_regressions_formal_gate_and_calibrate_report(self) -> None:
        env = os.environ.copy()
        env.pop("COMPASS_BEND_PROOF_ENABLED", None)
        proc_formal = subprocess.run(
            [str(NORTHSTAR), "formal", "check", "policy-lifecycle"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            env=env,
            timeout=30,
        )
        self.assertEqual(proc_formal.returncode, 2)

        proc_report = _run_cli(
            "calibrate",
            "report",
            "--ledger",
            str(BATCH_LEDGER),
            "--format",
            "json",
        )
        self.assertEqual(proc_report.returncode, 0, msg=proc_report.stderr)
        data = json.loads(proc_report.stdout)
        self.assertEqual(data.get("schema_version"), "northstar.outcome_calibration.v1")
        self.assertEqual(data["summary"]["total_records"], 9)

    def test_fail_closed_unknown_subcommands(self) -> None:
        for argv in (("kernel", "bogus"), ("calibrate", "bogus")):
            proc = _run_cli(*argv)
            self.assertEqual(proc.returncode, 2, msg=f"expected exit 2 for {argv}")
            self.assertIn("usage:", proc.stderr.lower())


if __name__ == "__main__":
    unittest.main()
