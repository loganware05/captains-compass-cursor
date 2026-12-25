"""Subprocess tests for Batch 3 read-only northstar CLI wiring (#445)."""

from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from orchestrator.calibration.ledger import load_outcome_ledger
from orchestrator.calibration.scorer import score_outcomes
from orchestrator.execution.contract import locked_authority_fields
from orchestrator.execution.receipts import create_receipt

ROOT = Path(__file__).resolve().parents[2]
NORTHSTAR = ROOT / "scripts" / "northstar"
BATCH_LEDGER = ROOT / "tests" / "fixtures" / "calibration" / "northstar-2027-batches.json"


def _run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(NORTHSTAR), *args],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=30,
    )


def _snapshot_tree(root: Path) -> dict[str, bytes]:
    entries: dict[str, bytes] = {}
    for path in sorted(root.rglob("*")):
        rel = str(path.relative_to(root))
        if path.is_file():
            entries[rel] = path.read_bytes()
        elif path.is_dir():
            entries[rel + "/"] = b""
    return entries


def _make_sample_receipt() -> dict:
    plan = {
        "status": "prepared",
        "plan_id": "northstar-2027-batch-3",
        "plan_revision": "rev-1",
        "provider": "antigravity",
        "model": "gemini-helium",
        "task": "execution-receipts",
        "objective": "Verify read-only CLI receipt wiring",
        "reason": "eligible",
        "limiting_window": None,
        "next_check": None,
        "dry_run": True,
        "dispatched": False,
        **locked_authority_fields(),
    }
    return create_receipt(plan, created_at="2026-12-25T06:46:11Z")


class TestNorthStarBatch3CLI(unittest.TestCase):
    def test_bridge_mission_control_json_read_only_no_writes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            before = _snapshot_tree(repo)
            proc = _run_cli(
                "bridge", "mission-control", "--repo", str(repo), "--format", "json"
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            data = json.loads(proc.stdout)
            self.assertEqual(data.get("schema_version"), "northstar.mission_control.v1")
            self.assertTrue(data.get("read_only"))
            self.assertFalse(data.get("authority_mutation"))
            self.assertFalse(data.get("auto_dispatched"))
            self.assertFalse(data.get("auto_applied"))
            self.assertFalse(data.get("emits_mutating_flags"))
            self.assertEqual(_snapshot_tree(repo), before)

    def test_exec_verify_receipt_valid_and_tampered(self) -> None:
        receipt = _make_sample_receipt()
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            valid_file = tmp_path / "valid.jsonl"
            valid_file.write_text(json.dumps(receipt) + "\n", encoding="utf-8")
            proc_ok = _run_cli("exec", "verify-receipt", "--path", str(valid_file), "--json")
            self.assertEqual(proc_ok.returncode, 0, msg=proc_ok.stderr)
            data_ok = json.loads(proc_ok.stdout)
            self.assertTrue(data_ok.get("valid"))
            self.assertEqual(data_ok.get("count"), 1)

            tampered = dict(receipt)
            tampered_payload = dict(receipt["payload"])
            tampered_payload["objective"] = "Tampered objective"
            tampered["payload"] = tampered_payload
            tampered_file = tmp_path / "tampered.jsonl"
            tampered_file.write_text(json.dumps(tampered) + "\n", encoding="utf-8")
            proc_bad = _run_cli(
                "exec", "verify-receipt", "--path", str(tampered_file), "--json"
            )
            self.assertNotEqual(proc_bad.returncode, 0)
            data_bad = json.loads(proc_bad.stdout)
            self.assertFalse(data_bad.get("valid"))

    def test_domain_audit_clean_and_unsafe_default_enablement(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            clean_manifest = tmp_path / "clean.json"
            clean_manifest.write_text(
                json.dumps(
                    {
                        "schema_version": "northstar.domain_manifest.v1",
                        "domains": [
                            {
                                "domain_id": "research-brief",
                                "title": "Research Brief",
                                "risk_tier": "low",
                                "description": "Offline research summarization.",
                                "requires_approval": False,
                                "allows_external_effects": False,
                                "enabled_by_default": False,
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            proc_ok = _run_cli(
                "domain", "audit", "--manifest", str(clean_manifest), "--format", "json"
            )
            self.assertEqual(proc_ok.returncode, 0, msg=proc_ok.stderr)
            data_ok = json.loads(proc_ok.stdout)
            self.assertEqual(data_ok.get("schema_version"), "northstar.domain_audit.v1")
            self.assertTrue(data_ok.get("passed"))

            unsafe_manifest = tmp_path / "unsafe.json"
            unsafe_manifest.write_text(
                json.dumps(
                    {
                        "schema_version": "northstar.domain_manifest.v1",
                        "domains": [
                            {
                                "domain_id": "live-ops",
                                "title": "Live Ops",
                                "risk_tier": "high",
                                "description": "High-risk external domain.",
                                "requires_approval": True,
                                "allows_external_effects": True,
                                "enabled_by_default": True,
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            proc_bad = _run_cli(
                "domain", "audit", "--manifest", str(unsafe_manifest), "--format", "json"
            )
            self.assertNotEqual(proc_bad.returncode, 0)
            data_bad = json.loads(proc_bad.stdout)
            self.assertFalse(data_bad.get("passed"))

    def test_calibrate_report_with_factual_batch1_to_3_fixture(self) -> None:
        records = load_outcome_ledger(BATCH_LEDGER)
        self.assertEqual(len(records), 9)
        scored = score_outcomes(records)
        self.assertTrue(scored["proposal_only"])
        self.assertFalse(scored["scores_invented"])

        proc = _run_cli(
            "calibrate", "report", "--ledger", str(BATCH_LEDGER), "--format", "json"
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data.get("schema_version"), "northstar.outcome_calibration.v1")
        self.assertTrue(data.get("proposal_only"))
        self.assertFalse(data.get("scores_invented"))
        self.assertFalse(data.get("auto_applied"))
        self.assertFalse(data.get("routing_mutated"))
        self.assertEqual(data["summary"]["total_records"], 9)

    def test_batch1_and_batch2_cli_regressions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()

            snap = _run_cli("bridge", "snapshot", "--repo", str(repo), "--format", "json")
            self.assertEqual(snap.returncode, 0, msg=snap.stderr)
            self.assertEqual(
                json.loads(snap.stdout).get("schema_version"),
                "northstar.captains_bridge.v1",
            )

            watch = _run_cli("bridge", "watch", "--repo", str(repo), "--format", "json")
            self.assertEqual(watch.returncode, 0, msg=watch.stderr)
            self.assertEqual(
                json.loads(watch.stdout).get("schema_version"),
                "northstar.captains_bridge_watch.v1",
            )

        dom = _run_cli("domain", "list", "--json")
        self.assertEqual(dom.returncode, 0, msg=dom.stderr)
        self.assertEqual(
            json.loads(dom.stdout).get("schema_version"),
            "northstar.domain_registry_list.v1",
        )

    def test_unknown_subcommands_fail_closed_exit_2(self) -> None:
        for args in (
            ("exec", "bogus"),
            ("exec",),
            ("domain", "bogus"),
            ("domain",),
        ):
            with self.subTest(args=args):
                proc = _run_cli(*args)
                self.assertEqual(proc.returncode, 2, msg=f"args={args} stdout={proc.stdout!r}")
                self.assertIn("error:", proc.stderr)


if __name__ == "__main__":
    unittest.main()
