"""Subprocess tests for Batch 1+2 read-only northstar CLI wiring (#437)."""

from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NORTHSTAR = ROOT / "scripts" / "northstar"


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


class TestNorthStarBatch2CLI(unittest.TestCase):
    def test_bridge_snapshot_still_works(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            before = _snapshot_tree(repo)
            proc = _run_cli("bridge", "snapshot", "--repo", str(repo), "--format", "json")
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            data = json.loads(proc.stdout)
            self.assertEqual(data.get("schema_version"), "northstar.captains_bridge.v1")
            self.assertTrue(data.get("read_only"))
            self.assertEqual(_snapshot_tree(repo), before)

    def test_bridge_watch_json_read_only_no_writes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            before = _snapshot_tree(repo)
            proc = _run_cli("bridge", "watch", "--repo", str(repo), "--format", "json")
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            data = json.loads(proc.stdout)
            self.assertEqual(data.get("schema_version"), "northstar.captains_bridge_watch.v1")
            self.assertTrue(data.get("read_only"))
            self.assertFalse(data.get("authority_mutation"))
            self.assertFalse(data.get("auto_resumed"))
            self.assertFalse(data.get("auto_cancelled"))
            self.assertEqual(_snapshot_tree(repo), before)

    def test_portfolio_status_json_read_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / "alpha"
            repo.mkdir()
            manifest = tmp_path / "manifest.json"
            manifest.write_text(
                json.dumps(
                    {
                        "repos": [
                            {
                                "id": "alpha",
                                "path": str(repo),
                                "priority": 10,
                                "requests_codex": False,
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            before = _snapshot_tree(tmp_path)
            proc = _run_cli("portfolio", "status", "--manifest", str(manifest), "--format", "json")
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            data = json.loads(proc.stdout)
            self.assertEqual(data.get("schema_version"), "northstar.portfolio_coordination.v1")
            self.assertTrue(data.get("read_only"))
            self.assertFalse(data.get("cross_repo_writes"))
            self.assertEqual(data["summary"]["total"], 1)
            self.assertEqual(_snapshot_tree(tmp_path), before)

    def test_calibrate_report_json_proposal_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            ledger = tmp_path / "ledger.json"
            ledger.write_text(
                json.dumps(
                    {
                        "records": [
                            {
                                "record_id": "rec-1",
                                "provider": "antigravity",
                                "model": "gemini-helium",
                                "task": "impl",
                                "merged": True,
                                "conflict_free": True,
                                "first_pass_ci": True,
                                "quota_pts_delta": 0.5,
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            before = _snapshot_tree(tmp_path)
            proc = _run_cli("calibrate", "report", "--ledger", str(ledger), "--format", "json")
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            data = json.loads(proc.stdout)
            self.assertEqual(data.get("schema_version"), "northstar.outcome_calibration.v1")
            self.assertTrue(data.get("proposal_only"))
            self.assertFalse(data.get("auto_applied"))
            self.assertFalse(data.get("routing_mutated"))
            self.assertEqual(data["summary"]["total_records"], 1)
            self.assertEqual(_snapshot_tree(tmp_path), before)

    def test_domain_list_json_and_text_disabled_by_default(self) -> None:
        proc_json = _run_cli("domain", "list", "--json")
        self.assertEqual(proc_json.returncode, 0, msg=proc_json.stderr)
        data = json.loads(proc_json.stdout)
        self.assertEqual(data.get("schema_version"), "northstar.domain_registry_list.v1")
        self.assertTrue(data.get("fixture_only"))
        self.assertTrue(data.get("read_only"))
        self.assertTrue(data.get("disabled_by_default"))
        domains = data.get("domains", {})
        self.assertIn("research-brief", domains)
        self.assertIn("ops-runbook", domains)
        for domain_id, entry in domains.items():
            self.assertFalse(entry.get("enabled"), msg=f"{domain_id} should be disabled by default")

        proc_text = _run_cli("domain", "list")
        self.assertEqual(proc_text.returncode, 0, msg=proc_text.stderr)
        self.assertIn("disabled_by_default", proc_text.stdout)
        self.assertIn("research-brief", proc_text.stdout)
        self.assertIn("ops-runbook", proc_text.stdout)
        self.assertIn("disabled", proc_text.stdout)

    def test_unknown_subcommands_and_unexpected_flags_fail_closed(self) -> None:
        for args in (
            ("portfolio", "bogus"),
            ("portfolio",),
            ("calibrate", "bogus"),
            ("calibrate",),
            ("domain", "bogus"),
            ("domain",),
            ("domain", "list", "--enable-all"),
        ):
            with self.subTest(args=args):
                proc = _run_cli(*args)
                self.assertEqual(proc.returncode, 2, msg=f"args={args} stdout={proc.stdout!r}")
                self.assertIn("error:", proc.stderr)


if __name__ == "__main__":
    unittest.main()
