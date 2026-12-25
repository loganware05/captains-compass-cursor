"""Persistent Runtime PR 2 — dry-run-first reconcile actions, audit log, and safe refs."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from orchestrator.integrations.t3.store import executions_root, load_execution, write_execution
from orchestrator.status.development_refs import collect_execution_refs

ROOT = Path(__file__).resolve().parents[2]
NORTHSTAR = ROOT / "scripts" / "northstar"
NOW = datetime(2026, 12, 25, 5, 0, 0, tzinfo=timezone.utc)


def _make_run(
    exec_id: str,
    *,
    status: str = "running",
    updated_at: str = "2026-12-25T03:00:00Z",
) -> dict:
    return {
        "schema_version": "1",
        "execution_id": exec_id,
        "plan_id": "sample-plan",
        "mode": "fixture",
        "provider": "fixture",
        "model": "",
        "objective": "test",
        "status": status,
        "thread_ref": f"fixture-thread-{exec_id}",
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


class ReconcileActionTests(unittest.TestCase):
    def test_mark_failed_dry_run_then_apply_and_refuse_terminal(self) -> None:
        from orchestrator.runtime.reconcile import ReconcileError, mark_execution_failed, read_recovery_log

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            write_execution(repo, _make_run("t3-exec-run", status="running"))
            write_execution(repo, _make_run("t3-exec-done", status="completed"))

            before = _snapshot(repo)
            dry = mark_execution_failed(repo, "t3-exec-run", "host restarted", apply=False, now=NOW)
            self.assertFalse(dry["applied"])
            self.assertEqual(dry["previous_status"], "running")
            self.assertEqual(dry["new_status"], "failed")
            self.assertEqual(_snapshot(repo), before)
            self.assertFalse((repo / ".agent" / "runtime").exists())

            applied = mark_execution_failed(repo, "t3-exec-run", "host restarted", apply=True, now=NOW)
            self.assertTrue(applied["applied"])
            self.assertFalse(applied["authority_mutation"])
            self.assertFalse(applied["auto_resumed"])
            self.assertFalse(applied["auto_cancelled"])

            doc = load_execution(repo, "t3-exec-run")
            self.assertEqual(doc["status"], "failed")
            self.assertIn("recovery: host restarted", doc["timeline"][-1]["note"])

            log = read_recovery_log(repo)
            self.assertEqual(len(log), 1)
            self.assertEqual(log[0]["action"], "mark_failed")
            self.assertEqual(log[0]["target"], "t3-exec-run")
            self.assertFalse(log[0]["authority_mutation"])

            with self.assertRaises(ReconcileError):
                mark_execution_failed(repo, "t3-exec-done", "nope", apply=True, now=NOW)
            self.assertEqual(load_execution(repo, "t3-exec-done")["status"], "completed")

    def test_reason_validation(self) -> None:
        from orchestrator.runtime.reconcile import ReconcileError, mark_execution_failed

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            write_execution(repo, _make_run("t3-exec-run", status="started"))
            for bad in ("", "   ", "line1\nline2", "bad\x00reason", "x" * 241):
                with self.subTest(reason=bad[:20]):
                    with self.assertRaises(ReconcileError):
                        mark_execution_failed(repo, "t3-exec-run", bad, apply=False, now=NOW)

    def test_quarantine_corrupt_and_symlink_and_refuse_valid_or_traversal(self) -> None:
        from orchestrator.runtime.reconcile import (
            ReconcileError,
            quarantine_corrupt_record,
            read_recovery_log,
        )

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "repo"
            repo.mkdir()
            outside = base / "outside.json"
            outside.write_text("external secret\n", encoding="utf-8")

            write_execution(repo, _make_run("t3-exec-valid", status="running"))
            exec_dir = executions_root(repo)
            corrupt = exec_dir / "t3-exec-bad.json"
            corrupt.write_text("{broken json", encoding="utf-8")
            link = exec_dir / "t3-exec-link.json"
            link.symlink_to(outside)

            # Reject traversal names and valid records
            for bad_name in ("../outside.json", "a/b.json", ".hidden.json", "notes.txt"):
                with self.subTest(name=bad_name):
                    with self.assertRaises(ReconcileError):
                        quarantine_corrupt_record(repo, bad_name, "cleanup", apply=True, now=NOW)
            with self.assertRaises(ReconcileError):
                quarantine_corrupt_record(repo, "t3-exec-valid.json", "wrong", apply=True, now=NOW)

            # Dry run makes zero writes
            before = _snapshot(repo)
            dry = quarantine_corrupt_record(repo, "t3-exec-bad.json", "parse error", apply=False, now=NOW)
            self.assertFalse(dry["applied"])
            self.assertEqual(_snapshot(repo), before)

            # Apply corrupt regular file -> moved preserving exact bytes
            res_bad = quarantine_corrupt_record(repo, "t3-exec-bad.json", "parse error", apply=True, now=NOW)
            self.assertTrue(res_bad["applied"])
            self.assertFalse(corrupt.exists())
            dest_bad = Path(res_bad["quarantined_path"])
            self.assertEqual(dest_bad.read_text(encoding="utf-8"), "{broken json")

            # Apply symlink -> metadata written, only symlink unlinked, outside untouched
            res_link = quarantine_corrupt_record(repo, "t3-exec-link.json", "unsafe symlink", apply=True, now=NOW)
            self.assertTrue(res_link["applied"])
            self.assertFalse(link.is_symlink())
            self.assertTrue(outside.exists())
            self.assertEqual(outside.read_text(encoding="utf-8"), "external secret\n")
            meta = json.loads(Path(res_link["quarantined_path"]).read_text(encoding="utf-8"))
            self.assertEqual(meta["target"], str(outside))
            self.assertEqual(meta["reason"], "symlink_refused")

            log = read_recovery_log(repo)
            self.assertEqual(len(log), 2)
            self.assertEqual([e["action"] for e in log], ["quarantine", "quarantine_symlink"])

    def test_refuses_symlinked_audit_log_and_quarantine_dir(self) -> None:
        from orchestrator.runtime.reconcile import (
            ReconcileError,
            mark_execution_failed,
            quarantine_corrupt_record,
            read_recovery_log,
        )

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "repo"
            repo.mkdir()
            outside = base / "outside.txt"
            outside.write_text("keep\n", encoding="utf-8")

            write_execution(repo, _make_run("t3-exec-run", status="running"))
            (executions_root(repo) / "t3-exec-bad.json").write_text("{bad", encoding="utf-8")

            rt_dir = repo / ".agent" / "runtime"
            rt_dir.mkdir(parents=True)
            (rt_dir / "recovery-log.jsonl").symlink_to(outside)

            with self.assertRaises(ReconcileError):
                read_recovery_log(repo)
            with self.assertRaises(ReconcileError):
                mark_execution_failed(repo, "t3-exec-run", "host died", apply=True, now=NOW)
            self.assertEqual(outside.read_text(encoding="utf-8"), "keep\n")
            self.assertEqual(load_execution(repo, "t3-exec-run")["status"], "running")

            # Also symlinked quarantine dir
            (rt_dir / "recovery-log.jsonl").unlink()
            outside_dir = base / "out_q"
            outside_dir.mkdir()
            (repo / ".agent" / "executions" / "t3-quarantine").symlink_to(outside_dir)
            with self.assertRaises(ReconcileError):
                quarantine_corrupt_record(repo, "t3-exec-bad.json", "bad", apply=True, now=NOW)
            self.assertTrue((executions_root(repo) / "t3-exec-bad.json").exists())


class SafeExecutionRefsAndCliTests(unittest.TestCase):
    def test_collect_execution_refs_skips_symlink_and_invalid_schema(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "repo"
            repo.mkdir()
            outside = base / "outside.json"
            outside.write_text(json.dumps(_make_run("t3-exec-secret")), encoding="utf-8")

            write_execution(repo, _make_run("t3-exec-ok"))
            exec_dir = executions_root(repo)
            (exec_dir / "t3-exec-secret.json").symlink_to(outside)
            bad = _make_run("t3-exec-bad")
            bad["bypassed_plan_gate"] = True
            (exec_dir / "t3-exec-bad.json").write_text(json.dumps(bad), encoding="utf-8")

            refs = collect_execution_refs(repo)
            self.assertEqual([r["execution_id"] for r in refs], ["t3-exec-ok"])

    def test_cli_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            write_execution(repo, _make_run("t3-exec-stale", status="running"))
            (executions_root(repo) / "t3-exec-corrupt.json").write_text("{x", encoding="utf-8")

            # Dry-run mark-failed
            p1 = subprocess.run(
                [str(NORTHSTAR), "runtime", "mark-failed", "--repo", str(repo), "--execution-id", "t3-exec-stale", "--reason", "crashed", "--json"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(p1.returncode, 0, p1.stderr or p1.stdout)
            self.assertFalse(json.loads(p1.stdout)["applied"])
            self.assertEqual(load_execution(repo, "t3-exec-stale")["status"], "running")

            # Apply mark-failed & quarantine
            p2 = subprocess.run(
                [str(NORTHSTAR), "runtime", "mark-failed", "--repo", str(repo), "--execution-id", "t3-exec-stale", "--reason", "crashed", "--apply", "--json"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(p2.returncode, 0, p2.stderr or p2.stdout)
            self.assertTrue(json.loads(p2.stdout)["applied"])

            p3 = subprocess.run(
                [str(NORTHSTAR), "runtime", "quarantine", "--repo", str(repo), "--file", "t3-exec-corrupt.json", "--reason", "corrupt", "--apply", "--json"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(p3.returncode, 0, p3.stderr or p3.stdout)
            self.assertTrue(json.loads(p3.stdout)["applied"])

            # Status now clean (0 active, 0 stale, 1 terminal, 0 corrupt)
            p4 = subprocess.run(
                [str(NORTHSTAR), "runtime", "status", "--repo", str(repo), "--json"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(p4.returncode, 0, p4.stderr or p4.stdout)
            summary = json.loads(p4.stdout)["summary"]
            self.assertEqual(summary, {"active": 0, "stale": 0, "terminal": 1, "corrupt": 0})

            # Log shows both entries
            p5 = subprocess.run(
                [str(NORTHSTAR), "runtime", "log", "--repo", str(repo), "--json"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(p5.returncode, 0, p5.stderr or p5.stdout)
            entries = json.loads(p5.stdout)["entries"]
            self.assertEqual(len(entries), 2)


if __name__ == "__main__":
    unittest.main()
