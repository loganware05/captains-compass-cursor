"""Captain's Bridge PR 1 — unified snapshot, safe renderers, and K1 emitter alignment."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from orchestrator.integrations.t3.store import executions_root, write_execution
from orchestrator.openui.emitters import emit_plan_approval
from orchestrator.runtime.reconcile import mark_execution_failed

ROOT = Path(__file__).resolve().parents[2]
NORTHSTAR = ROOT / "scripts" / "northstar"
NOW = datetime(2026, 12, 25, 5, 30, 0, tzinfo=timezone.utc)


def _make_run(exec_id: str, *, plan_id: str = "bridge-plan", status: str = "running", updated_at: str) -> dict:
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


def _seed_bridge_repo(repo: Path) -> None:
    (repo / "VERSION").write_text("1.102.0\n", encoding="utf-8")
    (repo / "IMPLEMENTATION_PLAN.md").write_text(
        "# Bridge Demo\n\n- Plan ID: bridge-plan\n- Status: **APPROVED**\n",
        encoding="utf-8",
    )
    (repo / ".cursor" / "agents").mkdir(parents=True)
    (repo / ".cursor" / "agents" / "impl.md").write_text("# impl\n", encoding="utf-8")
    (repo / ".cursor" / "skills" / "demo-skill").mkdir(parents=True)
    (repo / ".cursor" / "skills" / "demo-skill" / "SKILL.md").write_text("# skill\n", encoding="utf-8")
    (repo / ".cursor" / "hooks").mkdir(parents=True)
    (repo / ".cursor" / "hooks" / "plan-approval-check.sh").write_text("#!/bin/sh\n", encoding="utf-8")


class BridgeSnapshotTests(unittest.TestCase):
    def test_snapshot_composes_plan_runtime_audit_and_inventory(self) -> None:
        from orchestrator.bridge.snapshot import build_bridge_snapshot

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _seed_bridge_repo(repo)
            write_execution(repo, _make_run("t3-exec-active", updated_at="2026-12-25T05:20:00Z"))
            write_execution(repo, _make_run("t3-exec-stale", updated_at="2026-12-25T04:00:00Z"))
            write_execution(repo, _make_run("t3-exec-failme", updated_at="2026-12-25T04:10:00Z"))
            mark_execution_failed(repo, "t3-exec-failme", "host restart", apply=True, now=NOW)
            (executions_root(repo) / "t3-exec-bad.json").write_text("{bad", encoding="utf-8")
            bad_wave = repo / ".agent" / "plans" / "wave-x"
            bad_wave.mkdir(parents=True)
            (bad_wave / "wave-ledger.json").write_text("{broken", encoding="utf-8")

            snap = build_bridge_snapshot(repo, stale_minutes=30, log_limit=5, now=NOW)
            self.assertTrue(snap["read_only"])
            self.assertFalse(snap["authority_mutation"])
            self.assertFalse(snap["auto_resumed"])
            self.assertFalse(snap["auto_cancelled"])
            self.assertEqual(snap["plan"]["plan_id"], "bridge-plan")
            self.assertEqual(snap["plan"]["state"], "APPROVED")
            self.assertTrue(snap["plan"]["t3_start"]["eligible"])
            self.assertTrue(snap["plan"]["wave_init"]["eligible"])
            self.assertEqual(snap["runtime"]["summary"]["active"], 1)
            self.assertEqual(snap["runtime"]["summary"]["stale"], 1)
            self.assertEqual(snap["runtime"]["summary"]["terminal"], 1)
            self.assertEqual(snap["runtime"]["summary"]["corrupt"], 1)
            self.assertEqual(len(snap["runtime"]["wave_ledger_errors"]), 1)
            self.assertEqual(snap["audit"]["count"], 1)
            self.assertEqual(snap["inventory"]["version"], "1.102.0")
            self.assertEqual(snap["inventory"]["agents"], 1)
            self.assertEqual(snap["inventory"]["skills"], 1)
            self.assertEqual(snap["inventory"]["hooks"], 1)
            self.assertTrue(snap["attention_required"])
            self.assertIn("stale_executions", snap["alerts"])
            self.assertIn("corrupt_executions", snap["alerts"])
            self.assertIn("wave_ledger_errors", snap["alerts"])

    def test_symlinked_plan_and_audit_log_fail_closed_without_crashing(self) -> None:
        from orchestrator.bridge.snapshot import build_bridge_snapshot

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "repo"
            repo.mkdir()
            outside = base / "secret.md"
            outside.write_text("- Plan ID: secret\n- Status: APPROVED\n", encoding="utf-8")
            (repo / "IMPLEMENTATION_PLAN.md").symlink_to(outside)
            rt_dir = repo / ".agent" / "runtime"
            rt_dir.mkdir(parents=True)
            (rt_dir / "recovery-log.jsonl").symlink_to(outside)

            snap = build_bridge_snapshot(repo, now=NOW)
            self.assertEqual(snap["plan"]["state"], "")
            self.assertEqual(snap["plan"]["t3_start"]["reason"], "unsafe_plan_path")
            self.assertFalse(snap["plan"]["t3_start"]["eligible"])
            self.assertIsNotNone(snap["audit"]["error"])
            self.assertIn("plan_unsafe_or_conflicting", snap["alerts"])
            self.assertIn("audit_log_error", snap["alerts"])
            self.assertNotIn(str(outside), json.dumps(snap))

    def test_renderers_escape_hostile_html_and_markdown(self) -> None:
        from orchestrator.bridge.render import render_html, render_markdown
        from orchestrator.bridge.snapshot import build_bridge_snapshot

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "IMPLEMENTATION_PLAN.md").write_text(
                "# <script>alert(1)</script> | [evil](javascript:alert(1))\n\n"
                "- Plan ID: xss-plan\n- Status: **APPROVED**\n",
                encoding="utf-8",
            )
            write_execution(repo, _make_run("t3-exec-1", plan_id="xss-plan", updated_at="2026-12-25T05:25:00Z"))
            mark_execution_failed(repo, "t3-exec-1", '<img src=x onerror="alert(1)"> | boom', apply=True, now=NOW)

            snap = build_bridge_snapshot(repo, now=NOW)
            doc = render_html(snap)
            self.assertIn("Content-Security-Policy", doc)
            self.assertIn("default-src 'none'", doc)
            self.assertNotIn("<script>alert(1)</script>", doc)
            self.assertNotIn('<img src=x onerror="alert(1)">', doc)
            self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", doc)
            self.assertNotIn("<script", doc.lower())

            md = render_markdown(snap)
            self.assertNotIn("<script>alert(1)</script>", md)
            self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", md)

    def test_openui_emit_plan_approval_aligned_with_k1(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "repo"
            repo.mkdir()
            (repo / "IMPLEMENTATION_PLAN.md").write_text(
                "# Negated Plan\n\n- Plan ID: neg-plan\n- Status: NOT APPROVED\n",
                encoding="utf-8",
            )
            lang_neg = emit_plan_approval(repo)
            self.assertIn('"NOT APPROVED"', lang_neg)

            (repo / "IMPLEMENTATION_PLAN.md").write_text(
                "# Conflict\n\n- Plan ID: c-plan\n- Status: APPROVED\n| Status | PAUSED |\n",
                encoding="utf-8",
            )
            lang_conflict = emit_plan_approval(repo)
            self.assertNotIn('"APPROVED"', lang_conflict)
            self.assertIn('"MISSING_OR_CONFLICTING"', lang_conflict)

            outside = base / "outside.md"
            outside.write_text("# Outside\n\n- Plan ID: out\n- Status: APPROVED\n", encoding="utf-8")
            (repo / "IMPLEMENTATION_PLAN.md").unlink()
            (repo / "IMPLEMENTATION_PLAN.md").symlink_to(outside)
            lang_sym = emit_plan_approval(repo)
            self.assertNotIn('"APPROVED"', lang_sym)
            self.assertIn('"UNSAFE_PLAN_PATH"', lang_sym)

    def test_cli_read_only_across_all_formats(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _seed_bridge_repo(repo)
            before = _snapshot(repo)
            for fmt in ("json", "markdown", "html"):
                with self.subTest(fmt=fmt):
                    proc = subprocess.run(
                        [str(NORTHSTAR), "bridge", "snapshot", "--repo", str(repo), "--format", fmt],
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)
                    if fmt == "json":
                        self.assertTrue(json.loads(proc.stdout)["read_only"])
                    elif fmt == "html":
                        self.assertIn("<!doctype html>", proc.stdout.lower())
                    else:
                        self.assertIn("# Captain's Bridge Snapshot", proc.stdout)
            self.assertEqual(_snapshot(repo), before)


if __name__ == "__main__":
    unittest.main()
