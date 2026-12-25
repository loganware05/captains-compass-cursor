"""Captain's Bridge PR 2 — snapshot diff, dry-run action checklist, and watch CLI."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

from orchestrator.bridge.snapshot import build_bridge_snapshot
from orchestrator.bridge.watch import (
    DIFF_SCHEMA_VERSION,
    build_action_checklist,
    diff_snapshots,
    render_diff_markdown,
)
from orchestrator.integrations.t3.store import executions_root, write_execution
from orchestrator.runtime.reconcile import mark_execution_failed

ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 12, 25, 5, 30, 0, tzinfo=timezone.utc)
FORBIDDEN_TOKENS = ("--apply", "--force", "COMPASS_CAPTAIN_APPROVE=1")


def _make_run(
    exec_id: str,
    *,
    plan_id: str = "bridge-plan",
    status: str = "running",
    updated_at: str,
) -> dict:
    return {
        "schema_version": "1",
        "execution_id": exec_id,
        "plan_id": plan_id,
        "mode": "fixture",
        "provider": "fixture",
        "model": "",
        "objective": "demo",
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


def _repo_tree_snapshot(root: Path) -> dict[str, bytes]:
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


def _seed_bridge_repo(repo: Path) -> None:
    (repo / "VERSION").write_text("1.102.0\n", encoding="utf-8")
    (repo / "IMPLEMENTATION_PLAN.md").write_text(
        "# Bridge Demo\n\n- Plan ID: bridge-plan\n- Status: **APPROVED**\n",
        encoding="utf-8",
    )
    (repo / ".cursor" / "agents").mkdir(parents=True)
    (repo / ".cursor" / "agents" / "impl.md").write_text("# impl\n", encoding="utf-8")


def _base_snapshot(*, checked_at: str = "2026-12-25T05:00:00Z") -> dict:
    return {
        "schema_version": "northstar.captains_bridge.v1",
        "checked_at": checked_at,
        "read_only": True,
        "authority_mutation": False,
        "auto_resumed": False,
        "auto_cancelled": False,
        "attention_required": False,
        "alerts": [],
        "plan": {
            "plan_id": "bridge-plan",
            "title": "Bridge Demo",
            "state": "APPROVED",
            "revision": "rev-1",
            "t3_start": {"eligible": True, "reason": "eligible"},
            "wave_init": {"eligible": True, "reason": "eligible"},
        },
        "runtime": {
            "summary": {"active": 1, "stale": 0, "terminal": 0, "corrupt": 0},
            "executions": [
                {
                    "execution_id": "t3-exec-1",
                    "classification": "active",
                    "status": "running",
                    "recommended_action": "inspect",
                }
            ],
            "wave_ledger_errors": [],
        },
        "audit": {"count": 1, "recent": [], "error": None},
        "inventory": {"version": "1.102.0", "agents": 1, "skills": 0, "hooks": 0},
    }


def _run_watch_cli(*args: str) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT)
    return subprocess.run(
        [sys.executable, "-B", "-m", "orchestrator.bridge.watch", *args],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


class DiffSnapshotsTests(unittest.TestCase):
    def test_no_change_ignores_timestamp_and_locks_authority(self) -> None:
        prev = _base_snapshot(checked_at="2026-12-25T05:00:00Z")
        curr = _base_snapshot(checked_at="2026-12-25T05:10:00Z")
        diff = diff_snapshots(prev, curr)
        self.assertEqual(diff["schema_version"], DIFF_SCHEMA_VERSION)
        self.assertEqual(diff["previous_checked_at"], "2026-12-25T05:00:00Z")
        self.assertEqual(diff["current_checked_at"], "2026-12-25T05:10:00Z")
        self.assertFalse(diff["changed"])
        self.assertEqual(diff["alerts_added"], [])
        self.assertEqual(diff["alerts_resolved"], [])
        self.assertFalse(diff["plan_changed"]["changed"])
        self.assertEqual(diff["audit_count_delta"], 0)
        self.assertTrue(diff["read_only"])
        self.assertFalse(diff["authority_mutation"])
        self.assertFalse(diff["auto_resumed"])
        self.assertFalse(diff["auto_cancelled"])

    def test_alerts_plan_executions_wave_errors_and_audit_delta(self) -> None:
        prev = _base_snapshot()
        prev["alerts"] = ["audit_log_error", "stale_executions"]
        prev["runtime"]["executions"].append(
            {
                "execution_id": "t3-exec-removed",
                "classification": "stale",
                "status": "running",
                "recommended_action": "collect_or_cancel",
            }
        )
        prev["runtime"]["summary"]["stale"] = 1
        prev["runtime"]["wave_ledger_errors"] = [
            {"plan_id": "wave-old", "reason": "invalid_json"}
        ]

        curr = deepcopy(_base_snapshot(checked_at="2026-12-25T05:30:00Z"))
        curr["alerts"] = ["corrupt_executions", "stale_executions"]
        curr["plan"]["state"] = "PAUSED"
        curr["plan"]["revision"] = "rev-2"
        curr["plan"]["t3_start"] = {"eligible": False, "reason": "not_approved"}
        curr["runtime"]["summary"] = {"active": 0, "stale": 1, "terminal": 1, "corrupt": 1}
        curr["runtime"]["executions"] = [
            {
                "execution_id": "t3-exec-1",
                "classification": "terminal",
                "status": "failed",
                "recommended_action": "none",
            },
            {
                "execution_id": "t3-exec-new.json",
                "classification": "corrupt",
                "status": "corrupt",
                "recommended_action": "quarantine_corrupt",
            },
        ]
        curr["runtime"]["wave_ledger_errors"] = [
            {"plan_id": "wave-new", "reason": "plan_id_mismatch"}
        ]
        curr["audit"]["count"] = 4

        diff = diff_snapshots(prev, curr)
        self.assertTrue(diff["changed"])
        self.assertEqual(diff["alerts_added"], ["corrupt_executions"])
        self.assertEqual(diff["alerts_resolved"], ["audit_log_error"])
        self.assertTrue(diff["plan_changed"]["changed"])
        self.assertEqual(diff["plan_changed"]["previous_state"], "APPROVED")
        self.assertEqual(diff["plan_changed"]["current_state"], "PAUSED")
        self.assertEqual(diff["plan_changed"]["previous_revision"], "rev-1")
        self.assertEqual(diff["plan_changed"]["current_revision"], "rev-2")
        self.assertTrue(diff["plan_changed"]["t3_start_eligible_changed"])
        self.assertEqual(
            diff["execution_changes"]["summary_deltas"],
            {"active": -1, "stale": 0, "corrupt": 1, "terminal": 1},
        )
        self.assertEqual(
            [item["id"] for item in diff["execution_changes"]["added"]],
            ["t3-exec-new.json"],
        )
        self.assertEqual(
            [item["id"] for item in diff["execution_changes"]["removed"]],
            ["t3-exec-removed"],
        )
        self.assertEqual(len(diff["execution_changes"]["transitions"]), 1)
        self.assertEqual(diff["execution_changes"]["transitions"][0]["id"], "t3-exec-1")
        self.assertEqual(diff["execution_changes"]["transitions"][0]["previous_status"], "running")
        self.assertEqual(diff["execution_changes"]["transitions"][0]["current_status"], "failed")
        self.assertEqual(
            diff["wave_ledger_errors_added"],
            [{"plan_id": "wave-new", "reason": "plan_id_mismatch"}],
        )
        self.assertEqual(
            diff["wave_ledger_errors_resolved"],
            [{"plan_id": "wave-old", "reason": "invalid_json"}],
        )
        self.assertEqual(diff["audit_count_delta"], 3)

    def test_partial_and_empty_snapshots_do_not_crash(self) -> None:
        diff = diff_snapshots({}, {"runtime": {"executions": "bad"}, "alerts": None})
        self.assertFalse(diff["changed"])
        self.assertTrue(diff["read_only"])
        self.assertFalse(diff["authority_mutation"])
        self.assertEqual(diff["execution_changes"]["transitions"], [])


class ActionChecklistTests(unittest.TestCase):
    def test_checklist_covers_all_alerts_and_never_emits_mutating_flags(self) -> None:
        snap = _base_snapshot()
        snap["alerts"] = [
            "plan_unsafe_or_conflicting",
            "stale_executions",
            "corrupt_executions",
            "wave_ledger_errors",
            "audit_log_error",
        ]
        snap["plan"]["t3_start"] = {"eligible": True, "reason": "eligible"}
        snap["runtime"]["summary"] = {"active": 1, "stale": 1, "terminal": 0, "corrupt": 1}
        snap["runtime"]["executions"] = [
            {
                "execution_id": "t3-exec-stale",
                "classification": "stale",
                "status": "running",
                "recommended_action": "collect_or_cancel",
            },
            {
                "execution_id": "t3-exec-bad.json",
                "classification": "corrupt",
                "status": "corrupt",
                "recommended_action": "quarantine_corrupt",
            },
            {
                "execution_id": "t3-exec-reconcile",
                "classification": "active",
                "status": "running",
                "recommended_action": "reconcile_plan",
            },
        ]
        snap["runtime"]["wave_ledger_errors"] = [
            {"plan_id": "wave-alpha", "reason": "invalid_json"}
        ]
        snap["audit"]["error"] = "audit_log_unavailable_or_unsafe"

        checklist = build_action_checklist(snap)
        self.assertTrue(checklist["read_only"])
        self.assertFalse(checklist["authority_mutation"])
        self.assertFalse(checklist["emits_mutating_flags"])

        codes = [item["code"] for item in checklist["items"]]
        self.assertIn("plan_reconcile_required", codes)
        self.assertIn("inspect_audit_log", codes)
        self.assertIn("quarantine_corrupt_execution", codes)
        self.assertIn("reconcile_active_execution_plan", codes)
        self.assertIn("review_stale_execution", codes)
        self.assertIn("inspect_wave_ledger", codes)
        self.assertIn("plan_eligible", codes)

        priorities = [item["priority"] for item in checklist["items"]]
        order = {"high": 0, "medium": 1, "low": 2}
        self.assertEqual(priorities, sorted(priorities, key=order.__getitem__))

        for item in checklist["items"]:
            self.assertFalse(item["mutating"])
            for forbidden in FORBIDDEN_TOKENS:
                self.assertNotIn(forbidden, item["command"])

        # Deterministic ordering on repeated calls.
        self.assertEqual(checklist, build_action_checklist(snap))

    def test_hostile_inputs_escaped_and_shell_injection_rejected(self) -> None:
        hostile_exec = "t3-exec-1; rm -rf /"
        hostile_file = "bad.json; echo pwned"
        hostile_plan = "<script>alert(1)</script> | [x](javascript:alert(1))"
        prev = _base_snapshot()
        curr = _base_snapshot(checked_at="2026-12-25T05:30:00Z")
        curr["plan"]["plan_id"] = hostile_plan
        curr["plan"]["state"] = "*APPROVED* _now_"
        curr["plan"]["t3_start"] = {"eligible": True, "reason": "eligible"}
        curr["runtime"]["executions"] = [
            {
                "execution_id": hostile_exec,
                "classification": "stale",
                "status": "running",
                "recommended_action": "collect_or_cancel",
            },
            {
                "execution_id": hostile_file,
                "classification": "corrupt",
                "status": "corrupt",
                "recommended_action": "quarantine_corrupt",
            },
        ]
        curr["runtime"]["wave_ledger_errors"] = [
            {"plan_id": hostile_plan, "reason": "<img src=x onerror=alert(1)> | bad"}
        ]
        curr["alerts"] = ["[evil](javascript:alert(1)) | *bang*"]

        checklist = build_action_checklist(curr)
        for item in checklist["items"]:
            self.assertNotIn("rm -rf", item["command"])
            self.assertNotIn("echo pwned", item["command"])
            self.assertNotIn("javascript:", item["command"])
            self.assertNotIn("<script>", item["command"])
            for forbidden in FORBIDDEN_TOKENS:
                self.assertNotIn(forbidden, item["command"])

        diff = diff_snapshots(prev, curr)
        md = render_diff_markdown(diff, checklist)
        self.assertNotIn("<script>alert(1)</script>", md)
        self.assertNotIn("<img src=x onerror=alert(1)>", md)
        self.assertNotIn("[x](javascript:alert(1))", md)
        self.assertNotIn("[evil](javascript:alert(1))", md)
        self.assertIn("&lt;img src=x onerror=alert&#40;1&#41;&gt;", md)
        self.assertIn("&lt;script&gt;alert&#40;1&#41;&lt;/script&gt;", md)
        self.assertIn("&#124;", md)
        self.assertIn("&#91;evil&#93;&#40;javascript:alert&#40;1&#41;&#41;", md)
        self.assertIn("&#42;APPROVED&#42; &#95;now&#95;", md)


class WatchCliTests(unittest.TestCase):
    def test_cli_read_only_without_out_in_markdown_and_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _seed_bridge_repo(repo)
            write_execution(repo, _make_run("t3-exec-1", updated_at="2026-12-25T05:25:00Z"))
            before = _repo_tree_snapshot(repo)

            for fmt in ("markdown", "json"):
                with self.subTest(fmt=fmt):
                    proc = _run_watch_cli("--repo", str(repo), "--format", fmt)
                    self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)
                    if fmt == "json":
                        payload = json.loads(proc.stdout)
                        self.assertTrue(payload["read_only"])
                        self.assertFalse(payload["authority_mutation"])
                        self.assertFalse(payload["emits_mutating_flags"])
                        self.assertFalse(payload["has_previous"])
                        self.assertEqual(payload["diff"]["schema_version"], DIFF_SCHEMA_VERSION)
                    else:
                        self.assertIn("# Captain's Bridge Diff & Action Checklist", proc.stdout)

            self.assertEqual(_repo_tree_snapshot(repo), before)

    def test_cli_diff_against_previous_and_atomic_out_write(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "repo"
            repo.mkdir()
            _seed_bridge_repo(repo)
            write_execution(repo, _make_run("t3-exec-1", updated_at="2026-12-25T05:20:00Z"))
            prev_snap = build_bridge_snapshot(repo, stale_minutes=30, now=NOW)
            prev_path = base / "prev.json"
            prev_path.write_text(json.dumps(prev_snap), encoding="utf-8")

            mark_execution_failed(repo, "t3-exec-1", "operator check", apply=True, now=NOW)
            (executions_root(repo) / "t3-corrupt.json").write_text("{bad", encoding="utf-8")

            out_path = base / "reports" / "watch.json"
            proc = _run_watch_cli(
                "--repo",
                str(repo),
                "--previous",
                str(prev_path),
                "--format",
                "json",
                "--out",
                str(out_path),
            )
            self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)
            self.assertEqual(proc.stdout, "")
            self.assertTrue(out_path.is_file())
            # No leftover temp files.
            self.assertEqual([p.name for p in out_path.parent.iterdir()], ["watch.json"])

            payload = json.loads(out_path.read_text(encoding="utf-8"))
            self.assertTrue(payload["has_previous"])
            self.assertTrue(payload["diff"]["changed"])
            self.assertIn("corrupt_executions", payload["diff"]["alerts_added"])
            self.assertEqual(payload["diff"]["audit_count_delta"], 1)
            for item in payload["checklist"]["items"]:
                for forbidden in FORBIDDEN_TOKENS:
                    self.assertNotIn(forbidden, item["command"])

    def test_cli_refuses_symlinks_without_leaking_target_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "repo"
            repo.mkdir()
            _seed_bridge_repo(repo)
            secret = base / "top-secret-target.json"
            secret.write_text(json.dumps(_base_snapshot()), encoding="utf-8")

            prev_link = base / "prev-link.json"
            prev_link.symlink_to(secret)
            proc_prev = _run_watch_cli("--repo", str(repo), "--previous", str(prev_link))
            self.assertNotEqual(proc_prev.returncode, 0)
            self.assertIn("symlink", proc_prev.stderr.lower())
            self.assertNotIn("top-secret-target.json", proc_prev.stderr)
            self.assertNotIn(str(secret), proc_prev.stderr)

            out_link = base / "out-link.md"
            out_link.symlink_to(secret)
            proc_out = _run_watch_cli("--repo", str(repo), "--out", str(out_link))
            self.assertNotEqual(proc_out.returncode, 0)
            self.assertIn("symlink", proc_out.stderr.lower())
            self.assertNotIn("top-secret-target.json", proc_out.stderr)
            self.assertNotIn(str(secret), proc_out.stderr)
            # Target file was not overwritten.
            self.assertEqual(json.loads(secret.read_text(encoding="utf-8"))["plan"]["plan_id"], "bridge-plan")

            # Symlinked parent directory is refused without leaking target path.
            real_dir = base / "real-secret-dir"
            real_dir.mkdir()
            (real_dir / "snap.json").write_text(json.dumps(_base_snapshot()), encoding="utf-8")
            link_dir = base / "link-dir"
            link_dir.symlink_to(real_dir)
            proc_dir = _run_watch_cli("--repo", str(repo), "--previous", str(link_dir / "snap.json"))
            self.assertNotEqual(proc_dir.returncode, 0)
            self.assertIn("symlink", proc_dir.stderr.lower())
            self.assertNotIn("real-secret-dir", proc_dir.stderr)

            # Invalid JSON previous snapshot fails cleanly.
            bad_prev = base / "bad.json"
            bad_prev.write_text("{not-json", encoding="utf-8")
            proc_bad = _run_watch_cli("--repo", str(repo), "--previous", str(bad_prev))
            self.assertNotEqual(proc_bad.returncode, 0)
            self.assertIn("invalid json", proc_bad.stderr.lower())

            # Invalid args fail cleanly.
            proc_stale = _run_watch_cli("--repo", str(repo), "--stale-minutes", "0")
            self.assertNotEqual(proc_stale.returncode, 0)
            proc_log = _run_watch_cli("--repo", str(repo), "--log-limit", "-1")
            self.assertNotEqual(proc_log.returncode, 0)


if __name__ == "__main__":
    unittest.main()
