"""E2E Cognitive Core evaluation harness tests."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

from oversight_fixture import oversight_repo

from orchestrator.e2e.enabled import missing_gates, require_e2e_gates
from orchestrator.e2e.service import run_cognitive_core_e2e
from orchestrator.schemas.validate import ValidationError, validate_document

ROOT = Path(__file__).resolve().parents[2]

GATES = {
    "COMPASS_BRAIN_ENABLED": "1",
    "COMPASS_ASSESS_ENABLED": "1",
    "COMPASS_CYCLE_ENABLED": "1",
    "COMPASS_ROUTE_ENABLED": "1",
    "COMPASS_REA_ENABLED": "1",
    "COMPASS_TRAIN_BRIDGE_ENABLED": "1",
    "COMPASS_TRAIN_BRIDGE_FIXTURE": "1",
}


@contextmanager
def cognitive_repo():
    with oversight_repo() as repo:
        for name in ("AGENTS.md", "DECISIONS.md", "TESTING.md"):
            shutil.copyfile(ROOT / name, repo / name)
        for relative in (
            ".cursor/skills",
            "orchestrator/reference-profiles",
            "tests/fixtures/experience",
            "tests/fixtures/rea-evidence",
        ):
            shutil.copytree(ROOT / relative, repo / relative)
        yield repo


class GateTests(unittest.TestCase):
    def test_fail_closed(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=False):
            for key in GATES:
                os.environ.pop(key, None)
            self.assertTrue(missing_gates())
            with self.assertRaises(PermissionError):
                require_e2e_gates()

    def test_all_gates(self) -> None:
        with mock.patch.dict(os.environ, GATES):
            self.assertEqual(missing_gates(), [])
            require_e2e_gates()


class SchemaTests(unittest.TestCase):
    def test_authority_locked(self) -> None:
        doc = {
            "schema_version": "1",
            "report_id": "e2e-cc-test",
            "mode": "hermetic",
            "repository_sha": "abc",
            "northstar_version": "1.67.0",
            "plan_id": "e2e-cognitive-core-evaluation",
            "stages": [
                {
                    "id": "c1-brain-sync",
                    "milestone": "C1",
                    "status": "pass",
                    "summary": "ok",
                    "details": {},
                }
            ],
            "baselines": {
                "brain_goldset_rate": 0.5,
                "brain_goldset_target": 0.9,
                "assess_backtest_pass_rate": 1.0,
                "route_eval_case_count": 3,
                "cycle_authority_locked": True,
                "rea_claim_kinds_ok": True,
                "train_auto_uploaded": False,
            },
            "warnings": [],
            "overall_status": "warn",
            "evidence_path": None,
            "notes": "test",
            "approved_for_execution": False,
            "authority_mutation": False,
            "auto_uploaded": False,
            "generated_at": "2026-10-20T00:00:00Z",
        }
        validate_document(doc, "e2e-cognitive-core-report.schema.json")
        bad = dict(doc)
        bad["approved_for_execution"] = True
        with self.assertRaises(ValidationError):
            validate_document(bad, "e2e-cognitive-core-report.schema.json")


class RunnerTests(unittest.TestCase):
    def assert_completed_report(self, repo: Path, report: dict) -> None:
        validate_document(report, "e2e-cognitive-core-report.schema.json")
        self.assertIn(report["overall_status"], {"pass", "warn"})
        self.assertFalse(report["approved_for_execution"])
        self.assertFalse(report["authority_mutation"])
        self.assertFalse(report["auto_uploaded"])
        self.assertTrue(report["baselines"]["cycle_authority_locked"])
        self.assertFalse(report["baselines"]["train_auto_uploaded"])

        stages = report["stages"]
        self.assertEqual([s["milestone"] for s in stages], ["C1", "C2", "C3", "C4", "C5", "C6", "C7"])
        for stage in stages:
            self.assertEqual(stage["status"], "pass", stage["summary"])
        brain, context, assess, cycle, route, rea, train = [s["details"] for s in stages]
        snapshot = repo / ".agent/project-state/snapshots" / f'{brain["snapshot_id"]}.json'
        self.assertTrue(snapshot.is_file())
        self.assertGreater(context["goldset"]["linked"], 0)
        self.assertGreater(assess["backtest"]["passed"], 0)
        self.assertGreater(cycle["checkpoint_count"], 0)
        self.assertGreater(route["eval_case_count"], 0)
        self.assertIn("observed", rea["claim_kinds"])
        self.assertGreater(train["trajectory_count"], 0)
        export = repo / ".agent/training-exports" / f'{train["export_id"]}.json'
        self.assertTrue(export.is_file())

        evidence = repo / "reports"
        self.assertTrue((evidence / "SUMMARY.md").is_file())
        saved = evidence / f'{report["report_id"]}.json'
        self.assertEqual(json.loads(saved.read_text(encoding="utf-8")), report)

    def test_hermetic_run(self) -> None:
        with cognitive_repo() as repo, mock.patch.dict(os.environ, GATES):
            report = run_cognitive_core_e2e(
                repo, mode="hermetic", evidence_dir=repo / "reports", write_evidence=True
            )
            self.assert_completed_report(repo, report)

    def test_cli_fail_closed(self) -> None:
        env = os.environ.copy()
        for key in GATES:
            env.pop(key, None)
        with tempfile.TemporaryDirectory(prefix="e2e-gate-") as directory:
            proc = subprocess.run(
                [str(ROOT / "scripts/run-cognitive-core-e2e.sh"), "--repo-root", directory],
                cwd=directory, env=env, capture_output=True, text=True, check=False,
            )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("COMPASS_", proc.stderr)

    def test_cli_enable_gates_smoke(self) -> None:
        env = os.environ.copy()
        for key in GATES:
            env.pop(key, None)
        with cognitive_repo() as repo:
            proc = subprocess.run(
                [
                    str(ROOT / "scripts/run-cognitive-core-e2e.sh"),
                    "--repo-root", str(repo),
                    "--enable-gates",
                    "--evidence-dir", str(repo / "reports"),
                ],
                cwd=repo, env=env, capture_output=True, text=True, check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr + proc.stdout[-2000:])
            self.assert_completed_report(repo, json.loads(proc.stdout))


if __name__ == "__main__":
    unittest.main()
