"""Persistent Runtime PR 1 — state machine, atomic/symlink-safe stores, and recovery tests."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from orchestrator.integrations.t3.service import (
    T3ServiceError,
    cancel_execution,
    collect_execution,
    configure_live_adapter_for_tests,
    reset_live_adapter_for_tests,
    start_execution,
    status_execution,
)
from orchestrator.integrations.t3.store import (
    T3StoreError,
    executions_root,
    load_execution,
    scan_executions,
    write_execution,
)
from orchestrator.integrations.transport import HttpResponse, RecordingTransport
from orchestrator.plan_waves.service import ledger_path, _write_ledger

ROOT = Path(__file__).resolve().parents[2]
NORTHSTAR = ROOT / "scripts" / "northstar"

LIVE_ENV = {
    "COMPASS_T3_EXEC_ENABLED": "1",
    "COMPASS_T3_EXEC_LIVE": "1",
    "COMPASS_T3_API_BASE": "https://t3.example.test",
    "COMPASS_T3_AUTH_TOKEN": "test-token-not-real",
}


def _make_run(
    exec_id: str = "t3-exec-001",
    *,
    plan_id: str = "sample-plan",
    status: str = "running",
    updated_at: str = "2026-12-25T03:00:00Z",
    mode: str = "fixture",
) -> dict:
    return {
        "schema_version": "1",
        "execution_id": exec_id,
        "plan_id": plan_id,
        "mode": mode,
        "provider": "fixture",
        "model": "",
        "objective": "test objective",
        "status": status,
        "thread_ref": "fixture-thread-001",
        "timeline": [{"at": updated_at, "status": status}],
        "artifacts": [],
        "collected_summary": "",
        "created_at": updated_at,
        "updated_at": updated_at,
        "approved_for_execution": False,
        "authority_mutation": False,
        "auto_promoted": False,
        "bypassed_plan_gate": False,
    }


def _write_plan(repo: Path, plan_id: str = "sample-plan", status: str = "APPROVED") -> None:
    (repo / "IMPLEMENTATION_PLAN.md").write_text(
        f"- Plan ID: {plan_id}\n- Status: **{status}**\n",
        encoding="utf-8",
    )


def _snapshot(root: Path) -> dict[str, bytes]:
    out: dict[str, bytes] = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        for name in sorted(filenames):
            path = Path(dirpath) / name
            if path.is_symlink():
                out[str(path.relative_to(root))] = f"SYMLINK:{os.readlink(path)}".encode("utf-8")
            else:
                out[str(path.relative_to(root))] = path.read_bytes()
    return out


class StateMachineTests(unittest.TestCase):
    def test_legal_and_illegal_transitions(self) -> None:
        from orchestrator.runtime.state import TransitionError, validate_transition

        legal = [
            ("started", "started"),
            ("started", "running"),
            ("started", "completed"),
            ("started", "cancelled"),
            ("started", "failed"),
            ("running", "running"),
            ("running", "completed"),
            ("running", "cancelled"),
            ("running", "failed"),
            ("completed", "completed"),
            ("cancelled", "cancelled"),
            ("failed", "failed"),
        ]
        for cur, nxt in legal:
            with self.subTest(cur=cur, nxt=nxt):
                validate_transition(cur, nxt)

        illegal = [
            ("completed", "running"),
            ("completed", "started"),
            ("completed", "cancelled"),
            ("completed", "failed"),
            ("cancelled", "running"),
            ("cancelled", "completed"),
            ("cancelled", "failed"),
            ("failed", "running"),
            ("failed", "completed"),
            ("failed", "cancelled"),
            ("running", "started"),
            ("unknown", "running"),
        ]
        for cur, nxt in illegal:
            with self.subTest(cur=cur, nxt=nxt):
                with self.assertRaises(TransitionError):
                    validate_transition(cur, nxt)

    def test_staleness_boundary(self) -> None:
        from orchestrator.runtime.state import is_stale

        now = datetime(2026, 12, 25, 4, 0, 0, tzinfo=timezone.utc)
        self.assertEqual(is_stale("2026-12-25T03:31:00Z", now=now, stale_minutes=30), (False, "ok"))
        self.assertEqual(is_stale("2026-12-25T03:30:00Z", now=now, stale_minutes=30), (True, "stale_heartbeat"))
        self.assertEqual(is_stale("", now=now, stale_minutes=30), (True, "missing_timestamp"))
        self.assertEqual(is_stale("not-a-date", now=now, stale_minutes=30), (True, "invalid_timestamp"))


class StoreSafetyTests(unittest.TestCase):
    def test_t3_store_refuses_symlinks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "repo"
            repo.mkdir()
            outside = base / "outside.json"
            outside.write_text("keep\n", encoding="utf-8")

            exec_dir = executions_root(repo)
            exec_dir.mkdir(parents=True)
            (exec_dir / "t3-exec-001.json").symlink_to(outside)

            with self.assertRaises(T3StoreError):
                write_execution(repo, _make_run("t3-exec-001"))
            with self.assertRaises(T3StoreError):
                load_execution(repo, "t3-exec-001")
            self.assertEqual(outside.read_text(encoding="utf-8"), "keep\n")

            runs, errors = scan_executions(repo)
            self.assertEqual(runs, [])
            self.assertEqual(len(errors), 1)
            self.assertEqual(errors[0]["reason"], "symlink_refused")

    def test_scan_executions_surfaces_corrupt_and_schema_invalid_without_mkdir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            runs, errors = scan_executions(repo)
            self.assertEqual(runs, [])
            self.assertEqual(errors, [])
            self.assertFalse((repo / ".agent").exists())

            exec_dir = executions_root(repo)
            exec_dir.mkdir(parents=True)
            write_execution(repo, _make_run("t3-exec-valid"))
            (exec_dir / "t3-exec-badjson.json").write_text("{broken", encoding="utf-8")
            bad_schema = _make_run("t3-exec-badschema")
            bad_schema["bypassed_plan_gate"] = True
            (exec_dir / "t3-exec-badschema.json").write_text(json.dumps(bad_schema), encoding="utf-8")

            runs, errors = scan_executions(repo)
            self.assertEqual([r["execution_id"] for r in runs], ["t3-exec-valid"])
            self.assertEqual(len(errors), 2)
            reasons = {e["file"]: e["reason"] for e in errors}
            self.assertEqual(reasons["t3-exec-badjson.json"], "invalid_json")
            self.assertEqual(reasons["t3-exec-badschema.json"], "schema_invalid")

    def test_wave_ledger_atomic_write_leaves_no_tmp_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            ledger = {
                "schema_version": "1.0.0",
                "plan_id": "sample-plan",
                "approved_revision": "0123456789abcdef",
                "plan_status": "IN_PROGRESS",
                "pause_between_waves": False,
                "active_wave_id": "wave-a",
                "next_action": "implement_wave",
                "waves": [
                    {
                        "wave_id": "wave-a",
                        "title": "A",
                        "status": "pending",
                    }
                ],
                "created_at": "2026-12-25T03:00:00Z",
                "updated_at": "2026-12-25T03:00:00Z",
                "approved_for_execution": False,
                "authority_mutation": False,
                "auto_merge": False,
            }
            path = _write_ledger(repo, "sample-plan", ledger)
            self.assertEqual(path, ledger_path(repo, "sample-plan"))
            self.assertEqual(list(path.parent.glob("*.tmp")), [])
            self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["plan_id"], "sample-plan")


class ServiceTransitionTests(unittest.TestCase):
    def tearDown(self) -> None:
        reset_live_adapter_for_tests()

    def test_terminal_runs_reject_regression_without_adapter_calls(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            write_execution(repo, _make_run("t3-exec-done", status="completed", mode="live"))
            write_execution(repo, _make_run("t3-exec-canc", status="cancelled", mode="live"))
            transport = RecordingTransport(
                {
                    ("GET", "https://t3.example.test/v1/threads/fixture-thread-001?view=activity"): HttpResponse(
                        status=200,
                        headers={"content-type": "application/json"},
                        body=b'{"threadId":"fixture-thread-001","status":"running","runStatus":"working"}',
                    )
                }
            )
            configure_live_adapter_for_tests(
                transport=transport,
                api_base="https://t3.example.test",
                token="test-token-not-real",
            )
            with mock.patch.dict(os.environ, LIVE_ENV):
                with self.assertRaises(T3ServiceError):
                    cancel_execution(repo, "t3-exec-done")
                with self.assertRaises(T3ServiceError):
                    collect_execution(repo, "t3-exec-canc")
                with self.assertRaises(T3ServiceError):
                    status_execution(repo, "t3-exec-done")
            # Live adapter returned 'running' on completed run -> refused before write
            self.assertEqual(load_execution(repo, "t3-exec-done")["status"], "completed")
            self.assertEqual(load_execution(repo, "t3-exec-canc")["status"], "cancelled")
            # cancel and collect refused BEFORE any HTTP call (only status called once)
            self.assertEqual(len(transport.calls), 1)

    def test_fixture_cancel_after_complete_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            with mock.patch.dict(os.environ, {"COMPASS_T3_EXEC_ENABLED": "1"}):
                started = start_execution(
                    repo,
                    plan_id="sample-plan",
                    objective="run once",
                    allow_fixture_plan=True,
                )
                eid = started["execution"]["execution_id"]
                self.assertEqual(collect_execution(repo, eid)["execution"]["status"], "completed")
                with self.assertRaises(T3ServiceError):
                    cancel_execution(repo, eid)
                self.assertEqual(load_execution(repo, eid)["status"], "completed")


class RecoveryReportAndCliTests(unittest.TestCase):
    def test_recovery_classification_k1_crosscheck_and_read_only_cli(self) -> None:
        from orchestrator.runtime.recovery import inspect_runtime

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _write_plan(repo, plan_id="sample-plan", status="PAUSED")
            write_execution(
                repo,
                _make_run("t3-exec-active-paused", plan_id="sample-plan", status="running", updated_at="2026-12-25T03:50:00Z"),
            )
            write_execution(
                repo,
                _make_run("t3-exec-stale-other", plan_id="other-plan", status="started", updated_at="2026-12-25T02:00:00Z"),
            )
            write_execution(
                repo,
                _make_run("t3-exec-done", plan_id="sample-plan", status="completed", updated_at="2026-12-25T01:00:00Z"),
            )
            (executions_root(repo) / "t3-exec-corrupt.json").write_text("{bad", encoding="utf-8")

            now = datetime(2026, 12, 25, 4, 0, 0, tzinfo=timezone.utc)
            report = inspect_runtime(repo, stale_minutes=30, now=now)
            self.assertFalse(report["authority_mutation"])
            self.assertFalse(report["auto_resumed"])
            self.assertFalse(report["auto_cancelled"])
            self.assertEqual(report["summary"]["active"], 1)
            self.assertEqual(report["summary"]["stale"], 1)
            self.assertEqual(report["summary"]["terminal"], 1)
            self.assertEqual(report["summary"]["corrupt"], 1)

            by_id = {item["execution_id"]: item for item in report["executions"]}
            self.assertEqual(by_id["t3-exec-active-paused"]["recommended_action"], "reconcile_plan")
            self.assertEqual(by_id["t3-exec-active-paused"]["plan_authority"]["reason"], "state_denied")
            self.assertEqual(by_id["t3-exec-stale-other"]["classification"], "stale")
            self.assertEqual(by_id["t3-exec-stale-other"]["recommended_action"], "reconcile_plan")
            self.assertEqual(by_id["t3-exec-done"]["recommended_action"], "none")

            # Change plan to APPROVED for sample-plan -> stale active run shows inspect / collect_or_cancel
            _write_plan(repo, plan_id="sample-plan", status="APPROVED")
            report2 = inspect_runtime(repo, stale_minutes=30, now=now)
            by_id2 = {item["execution_id"]: item for item in report2["executions"]}
            self.assertEqual(by_id2["t3-exec-active-paused"]["recommended_action"], "inspect")
            self.assertTrue(by_id2["t3-exec-active-paused"]["plan_authority"]["eligible"])

            # Verify CLI is strictly read-only
            before = _snapshot(repo)
            env = os.environ.copy()
            env.pop("COMPASS_T3_EXEC_ENABLED", None)
            proc = subprocess.run(
                [str(NORTHSTAR), "runtime", "status", "--repo", str(repo), "--stale-minutes", "30", "--json"],
                capture_output=True,
                text=True,
                check=False,
                env=env,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)
            cli_payload = json.loads(proc.stdout)
            self.assertEqual(cli_payload["summary"]["corrupt"], 1)
            self.assertFalse(cli_payload["auto_resumed"])
            self.assertEqual(_snapshot(repo), before)


if __name__ == "__main__":
    unittest.main()
