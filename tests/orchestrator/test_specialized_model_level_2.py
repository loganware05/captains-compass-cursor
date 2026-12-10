"""Specialized Model Level 2 rented GPU QLoRA harness tests."""

from __future__ import annotations

import json
import os
import subprocess
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]

if __package__:
    from .specialized_model_fixture import SpecializedModelTestCase
else:
    from specialized_model_fixture import SpecializedModelTestCase

from orchestrator.schemas.validate import ValidationError, validate_document
from orchestrator.specialized.enabled import require_specialized_model_gate
from orchestrator.specialized.gpu import (
    evaluate_gpu,
    prepare_gpu_job,
    run_gpu_pipeline,
    submit_gpu_job,
)
from orchestrator.specialized.service import SpecializedModelServiceError

GATES = {"COMPASS_SPECIALIZED_MODEL_ENABLED": "1"}


class GateTests(unittest.TestCase):
    def test_fail_closed(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("COMPASS_SPECIALIZED_MODEL_ENABLED", None)
            with self.assertRaises(PermissionError):
                require_specialized_model_gate()


class SchemaTests(unittest.TestCase):
    def test_gpu_run_locks(self) -> None:
        doc = {
            "schema_version": "1",
            "run_id": "sm2-test",
            "plan_id": "specialized-model-level-2",
            "level": 2,
            "phase": "evaluate",
            "repository_sha": "abc",
            "northstar_version": "1.71.0",
            "job_id": "smgpu-test",
            "job_path": None,
            "dataset_id": "smds-test",
            "dry_run": True,
            "cost_acknowledged": True,
            "adapter_root": "tests/fixtures/specialized-model-gpu/fixture-adapter",
            "train_metrics": None,
            "baseline_scores": {"retrieval_rate": 1.0},
            "level1_scores": {"retrieval_rate": 1.0},
            "adapter_scores": {"retrieval_rate": 1.0},
            "comparison": {"retrieval_delta_vs_l0": 0.0},
            "checklist": {
                "license_reviewed": True,
                "secrets_redacted_ack": True,
                "pii_reviewed": True,
                "provenance_recorded": True,
                "weights_outside_control_repo_ack": True,
                "holdout_retained": True,
                "cost_acknowledged": True,
            },
            "warnings": [],
            "overall_status": "pass",
            "go_no_go": "hold",
            "evidence_path": None,
            "notes": "test",
            "weights_committed": False,
            "auto_promoted": False,
            "approved_for_execution": False,
            "authority_mutation": False,
            "generated_at": "2026-10-21T00:00:00Z",
        }
        validate_document(doc, "specialized-model-gpu-run.schema.json")
        for key in ("weights_committed", "auto_promoted", "approved_for_execution"):
            bad = dict(doc)
            bad[key] = True
            with self.assertRaises(ValidationError):
                validate_document(bad, "specialized-model-gpu-run.schema.json")


class PipelineTests(SpecializedModelTestCase):
    def test_prepare_submit_evaluate_dry_run(self) -> None:
        with mock.patch.dict(os.environ, GATES):
            job = prepare_gpu_job(self.repo, dataset_path=self.sample_dataset)
            self.assertEqual(job["level"], 2)
            self.assertTrue(job["qlora"])
            path = Path(job["_path"])
            self.assertTrue(path.is_file())
            validate_document(
                {k: v for k, v in job.items() if k != "_path"},
                "specialized-model-gpu-job.schema.json",
            )

            submit = submit_gpu_job(
                self.repo, job_path=path, dry_run=True, cost_ack=False
            )
            self.assertTrue(submit["dry_run"])
            adapter = Path(submit["adapter_root"])
            self.assertTrue(adapter.is_relative_to(self.repo))
            self.assertTrue((adapter / "adapter-manifest.json").is_file())
            self.assertTrue((adapter / "train-metrics.json").is_file())
            self.assertFalse(submit["weights_committed"])
            self.assertFalse(submit["auto_promoted"])

            report = evaluate_gpu(
                self.repo,
                job_path=path,
                dataset_path=self.sample_dataset,
                adapter_root=Path(submit["adapter_root"]),
                dry_run=True,
                evidence_dir=self.evidence,
                write_evidence=True,
                train_metrics=submit.get("train_metrics"),
            )
        self.assertIn(report["overall_status"], {"pass", "warn"})
        self.assertEqual(report["level"], 2)
        self.assertFalse(report["weights_committed"])
        self.assertFalse(report["auto_promoted"])
        self.assertEqual(report["go_no_go"], "hold")
        validate_document(report, "specialized-model-gpu-run.schema.json")
        self.assertTrue((self.evidence / "SUMMARY.md").is_file())

    def test_cost_ack_required_for_live_submit(self) -> None:
        with mock.patch.dict(os.environ, GATES, clear=False):
            os.environ.pop("COMPASS_SPECIALIZED_GPU_RUNNER", None)
            os.environ.pop("COMPASS_SPECIALIZED_ADAPTER_ROOT", None)
            job = prepare_gpu_job(self.repo, dataset_path=self.sample_dataset)
            with self.assertRaises(SpecializedModelServiceError) as ctx:
                submit_gpu_job(
                    self.repo,
                    job_path=Path(job["_path"]),
                    dry_run=False,
                    cost_ack=False,
                    adapter_root=self.repo.parent / "adapter",
                )
            self.assertIn("cost-ack", str(ctx.exception))

    def test_pipeline_convenience(self) -> None:
        with mock.patch.dict(os.environ, GATES):
            report = run_gpu_pipeline(
                self.repo,
                dataset_path=self.sample_dataset,
                dry_run=True,
                evidence_dir=self.evidence,
                write_evidence=True,
            )
        self.assertFalse(report["weights_committed"])
        self.assertFalse(report["auto_promoted"])
        self.assertTrue(report["job_id"])

    def test_cli_gpu_fail_closed(self) -> None:
        env = os.environ.copy()
        env.pop("COMPASS_SPECIALIZED_MODEL_ENABLED", None)
        proc = subprocess.run(
            [
                str(ROOT / "scripts" / "run-specialized-model.sh"),
                "gpu",
                "prepare",
                "--repo-root",
                str(self.repo),
                "--dataset",
                str(self.sample_dataset),
            ],
            cwd=self.repo,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("COMPASS_SPECIALIZED_MODEL_ENABLED", proc.stderr)

    def test_cli_pipeline_dry_run(self) -> None:
        env = os.environ.copy()
        env.pop("COMPASS_SPECIALIZED_MODEL_ENABLED", None)
        proc = subprocess.run(
            [
                str(ROOT / "scripts" / "run-specialized-model.sh"),
                "gpu",
                "pipeline",
                "--repo-root",
                str(self.repo),
                "--enable-gates",
                "--dataset",
                str(self.sample_dataset),
                "--dry-run",
                "--evidence-dir",
                str(self.evidence),
            ],
            cwd=self.repo,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr + proc.stdout[-2000:])
        report = json.loads(proc.stdout)
        self.assertFalse(report["weights_committed"])
        self.assertFalse(report["auto_promoted"])
        self.assertTrue(report["cost_acknowledged"])

    def test_northstar_gpu_help(self) -> None:
        help_out = subprocess.run(
            [str(ROOT / "scripts" / "northstar"), "help"],
            cwd=self.repo,
            capture_output=True,
            text=True,
            check=False,
        ).stdout
        self.assertIn("specialized gpu", help_out)


if __name__ == "__main__":
    unittest.main()
