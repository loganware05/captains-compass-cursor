"""Global Project Manager PR 1 — manifest validation, coordinator ranking, contention, and safe renderers."""

from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from orchestrator.integrations.t3.store import executions_root, write_execution
from orchestrator.portfolio import (
    PortfolioManifestError,
    RepoEntry,
    coordinate_portfolio,
    load_portfolio_manifest,
    render_portfolio_html,
    render_portfolio_markdown,
)
from orchestrator.route.providers import CODEX, _EARLY_STOP, _PROTECTED

ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 12, 25, 6, 0, 0, tzinfo=timezone.utc)


def _snapshot_tree(root: Path) -> dict[str, bytes]:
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


def _make_run(exec_id: str, *, plan_id: str, updated_at: str) -> dict:
    return {
        "schema_version": "1",
        "execution_id": exec_id,
        "plan_id": plan_id,
        "mode": "fixture",
        "provider": "fixture",
        "model": "",
        "objective": "demo",
        "status": "running",
        "thread_ref": f"fixture-thread-{exec_id}",
        "timeline": [{"at": updated_at, "status": "running"}],
        "artifacts": [],
        "collected_summary": "",
        "created_at": updated_at,
        "updated_at": updated_at,
        "approved_for_execution": False,
        "authority_mutation": False,
        "auto_promoted": False,
        "bypassed_plan_gate": False,
    }


def _seed_repo(repo: Path, *, title: str = "Demo Plan", plan_id: str = "demo-plan", status: str = "APPROVED") -> None:
    repo.mkdir(parents=True, exist_ok=True)
    (repo / "VERSION").write_text("1.0.0\n", encoding="utf-8")
    (repo / "IMPLEMENTATION_PLAN.md").write_text(
        f"# {title}\n\n- Plan ID: {plan_id}\n- Status: **{status}**\n",
        encoding="utf-8",
    )


def _assert_authority_locks(tc: unittest.TestCase, report: dict) -> None:
    tc.assertEqual(report["schema_version"], "northstar.portfolio_coordination.v1")
    tc.assertTrue(report["read_only"])
    tc.assertFalse(report["authority_mutation"])
    tc.assertFalse(report["auto_dispatched"])
    tc.assertFalse(report["cross_repo_writes"])


class PortfolioManifestTests(unittest.TestCase):
    def test_valid_manifest_with_allowed_root_and_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo_a = base / "repo-a"
            repo_b = base / "repo-b"
            _seed_repo(repo_a)
            _seed_repo(repo_b)
            manifest = base / "portfolio.json"
            manifest.write_text(
                json.dumps(
                    {
                        "repos": [
                            {
                                "id": "alpha-1.0_x",
                                "path": str(repo_a),
                                "priority": 10,
                                "tags": ["core", "prod"],
                                "requests_codex": True,
                            },
                            {
                                "id": "beta",
                                "path": "repo-b",
                            },
                        ]
                    }
                ),
                encoding="utf-8",
            )
            entries = load_portfolio_manifest(manifest, allowed_root=base)
            self.assertEqual(len(entries), 2)
            self.assertEqual(entries[0].id, "alpha-1.0_x")
            self.assertEqual(entries[0].path, repo_a.resolve())
            self.assertEqual(entries[0].priority, 10)
            self.assertEqual(entries[0].tags, ("core", "prod"))
            self.assertTrue(entries[0].requests_codex)
            self.assertEqual(entries[1].id, "beta")
            self.assertEqual(entries[1].path, repo_b.resolve())
            self.assertEqual(entries[1].priority, 100)
            self.assertEqual(entries[1].tags, ())
            self.assertFalse(entries[1].requests_codex)

    def test_duplicate_ids_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo_a = base / "a"
            repo_b = base / "b"
            repo_a.mkdir()
            repo_b.mkdir()
            manifest = base / "manifest.json"
            manifest.write_text(
                json.dumps(
                    {
                        "repos": [
                            {"id": "dup-repo", "path": str(repo_a)},
                            {"id": "dup-repo", "path": str(repo_b)},
                        ]
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(PortfolioManifestError, "duplicate repo id"):
                load_portfolio_manifest(manifest)

    def test_symlinked_manifest_rejected_without_target_leak(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            secret_target = base / "super-secret-target.json"
            secret_target.write_text(json.dumps({"repos": []}), encoding="utf-8")
            link = base / "manifest-link.json"
            link.symlink_to(secret_target)
            with self.assertRaises(PortfolioManifestError) as ctx:
                load_portfolio_manifest(link)
            self.assertNotIn("super-secret-target", str(ctx.exception))
            self.assertNotIn(str(secret_target), str(ctx.exception))

    def test_symlinked_repo_path_rejected_without_target_leak(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            real_repo = base / "real-secret-repo"
            real_repo.mkdir()
            link_repo = base / "link-repo"
            link_repo.symlink_to(real_repo)
            manifest = base / "manifest.json"
            manifest.write_text(
                json.dumps({"repos": [{"id": "linked", "path": str(link_repo)}]}),
                encoding="utf-8",
            )
            with self.assertRaises(PortfolioManifestError) as ctx:
                load_portfolio_manifest(manifest, allowed_root=base)
            self.assertNotIn("real-secret-repo", str(ctx.exception))
            self.assertNotIn(str(real_repo), str(ctx.exception))

    def test_allowed_root_escape_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            allowed = base / "allowed"
            allowed.mkdir()
            outside = base / "outside"
            outside.mkdir()
            manifest = allowed / "manifest.json"
            manifest.write_text(
                json.dumps({"repos": [{"id": "escape", "path": "../outside"}]}),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(PortfolioManifestError, "escapes allowed_root"):
                load_portfolio_manifest(manifest, allowed_root=allowed)

    def test_credential_keys_rejected_top_level_and_per_repo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "r"
            repo.mkdir()
            manifest = base / "manifest.json"
            for bad_key in ("token", "api_key", "secret", "password", "authorization", "github_token"):
                with self.subTest(scope="top", key=bad_key):
                    manifest.write_text(json.dumps({bad_key: "x", "repos": []}), encoding="utf-8")
                    with self.assertRaisesRegex(PortfolioManifestError, "credential-like"):
                        load_portfolio_manifest(manifest)
                with self.subTest(scope="repo", key=bad_key):
                    manifest.write_text(
                        json.dumps({"repos": [{"id": "r1", "path": str(repo), bad_key: "x"}]}),
                        encoding="utf-8",
                    )
                    with self.assertRaisesRegex(PortfolioManifestError, "credential-like"):
                        load_portfolio_manifest(manifest)

    def test_invalid_ids_and_field_types_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "r"
            repo.mkdir()
            manifest = base / "manifest.json"

            for bad_id in ("", "../bad", "-dash", "has space", "a/b", "trail\n", "a" * 65):
                with self.subTest(bad_id=bad_id):
                    manifest.write_text(
                        json.dumps({"repos": [{"id": bad_id, "path": str(repo)}]}),
                        encoding="utf-8",
                    )
                    with self.assertRaises(PortfolioManifestError):
                        load_portfolio_manifest(manifest)

            for bad_priority in (True, False, -1, 1.5, "10"):
                with self.subTest(bad_priority=bad_priority):
                    manifest.write_text(
                        json.dumps({"repos": [{"id": "r1", "path": str(repo), "priority": bad_priority}]}),
                        encoding="utf-8",
                    )
                    with self.assertRaises(PortfolioManifestError):
                        load_portfolio_manifest(manifest)

            for bad_tags in ("solo", [123], {"a": "b"}):
                with self.subTest(bad_tags=bad_tags):
                    manifest.write_text(
                        json.dumps({"repos": [{"id": "r1", "path": str(repo), "tags": bad_tags}]}),
                        encoding="utf-8",
                    )
                    with self.assertRaises(PortfolioManifestError):
                        load_portfolio_manifest(manifest)

            for bad_codex in (1, "true", None):
                with self.subTest(bad_codex=bad_codex):
                    manifest.write_text(
                        json.dumps({"repos": [{"id": "r1", "path": str(repo), "requests_codex": bad_codex}]}),
                        encoding="utf-8",
                    )
                    with self.assertRaises(PortfolioManifestError):
                        load_portfolio_manifest(manifest)

            manifest.write_text('{"repos": [{"id": "r1", "path": "' + str(repo) + '", "priority": NaN}]}', encoding="utf-8")
            with self.assertRaises(PortfolioManifestError):
                load_portfolio_manifest(manifest)


class PortfolioCoordinatorTests(unittest.TestCase):
    def test_deterministic_attention_ranking_and_tie_breakers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            idle_z = base / "idle-z"
            idle_a = base / "idle-a"
            ready_low = base / "ready-low"
            ready_high = base / "ready-high"
            warn_stale = base / "warn-stale"
            crit_corrupt = base / "crit-corrupt"

            _seed_repo(idle_z, plan_id="p-iz", status="DRAFT")
            _seed_repo(idle_a, plan_id="p-ia", status="DRAFT")
            _seed_repo(ready_low, plan_id="p-rl", status="APPROVED")
            _seed_repo(ready_high, plan_id="p-rh", status="APPROVED")
            _seed_repo(warn_stale, plan_id="p-ws", status="APPROVED")
            write_execution(warn_stale, _make_run("t3-exec-stale", plan_id="p-ws", updated_at="2026-12-25T04:00:00Z"))
            _seed_repo(crit_corrupt, plan_id="p-cc", status="APPROVED")
            executions_root(crit_corrupt).mkdir(parents=True, exist_ok=True)
            (executions_root(crit_corrupt) / "t3-exec-bad.json").write_text("{corrupt", encoding="utf-8")

            entries = [
                RepoEntry(id="idle-z", path=idle_z, priority=50),
                RepoEntry(id="idle-a", path=idle_a, priority=50),
                RepoEntry(id="ready-low", path=ready_low, priority=90),
                RepoEntry(id="ready-high", path=ready_high, priority=10),
                RepoEntry(id="warn-stale", path=warn_stale, priority=99),
                RepoEntry(id="crit-corrupt", path=crit_corrupt, priority=99),
            ]
            report = coordinate_portfolio(entries, stale_minutes=30, log_limit=5, now=NOW)
            _assert_authority_locks(self, report)
            ordered = [(r["rank"], r["id"], r["attention_level"]) for r in report["repos"]]
            self.assertEqual(
                ordered,
                [
                    (1, "crit-corrupt", "critical"),
                    (2, "warn-stale", "warning"),
                    (3, "ready-high", "ready"),
                    (4, "ready-low", "ready"),
                    (5, "idle-a", "idle"),
                    (6, "idle-z", "idle"),
                ],
            )
            self.assertEqual(
                report["summary"],
                {"total": 6, "critical": 1, "warning": 1, "ready": 2, "idle": 2, "errors": 0},
            )
            self.assertTrue(report["attention_required"])

    def test_per_repo_snapshot_error_isolated(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            good = base / "good"
            bad = base / "bad"
            _seed_repo(good, plan_id="good-plan", status="APPROVED")
            bad.mkdir()

            def _fake_snapshot(repo_root: Path, **kwargs):
                if repo_root == bad:
                    raise RuntimeError("secret-internal-path-boom")
                from orchestrator.bridge.snapshot import build_bridge_snapshot

                return build_bridge_snapshot(repo_root, **kwargs)

            with mock.patch("orchestrator.portfolio.coordinator.build_bridge_snapshot", side_effect=_fake_snapshot):
                report = coordinate_portfolio(
                    [RepoEntry(id="good", path=good, priority=1), RepoEntry(id="bad", path=bad, priority=99)],
                    now=NOW,
                )

            _assert_authority_locks(self, report)
            self.assertEqual(report["repos"][0]["id"], "bad")
            self.assertEqual(report["repos"][0]["attention_level"], "critical")
            self.assertEqual(report["repos"][0]["error"], "snapshot_failed")
            self.assertIn("repo_snapshot_error", report["repos"][0]["alerts"])
            self.assertNotIn("secret-internal-path-boom", json.dumps(report))
            self.assertEqual(report["repos"][1]["id"], "good")
            self.assertIsNone(report["repos"][1]["error"])
            self.assertEqual(report["summary"]["errors"], 1)

    def test_codex_contention_and_reserve_risk_thresholds(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            r1 = base / "r1"
            r2 = base / "r2"
            _seed_repo(r1, plan_id="p1", status="DRAFT")
            _seed_repo(r2, plan_id="p2", status="DRAFT")

            single = [RepoEntry(id="b-repo", path=r2, requests_codex=True), RepoEntry(id="a-repo", path=r1)]
            dual = [RepoEntry(id="b-repo", path=r2, requests_codex=True), RepoEntry(id="a-repo", path=r1, requests_codex=True)]

            rep_dual = coordinate_portfolio(dual, codex_weekly_remaining=35.0, now=NOW)
            _assert_authority_locks(self, rep_dual)
            c = rep_dual["contention"]
            self.assertEqual(c["provider"], CODEX)
            self.assertEqual(c["early_stop_threshold"], _EARLY_STOP)
            self.assertEqual(c["protected_threshold"], _PROTECTED)
            self.assertEqual(c["codex_requesters"], ["a-repo", "b-repo"])
            self.assertTrue(c["codex_contention"])
            self.assertFalse(c["codex_reserve_risk"])
            self.assertIn("codex_contention", rep_dual["portfolio_alerts"])
            self.assertNotIn("codex_reserve_risk", rep_dual["portfolio_alerts"])

            for remaining, expect_risk in (
                (None, True),
                (math.nan, True),
                (math.inf, True),
                (22.0, True),
                (20.0, True),
                (23.0, False),
            ):
                with self.subTest(remaining=remaining):
                    rep = coordinate_portfolio(single, codex_weekly_remaining=remaining, now=NOW)
                    _assert_authority_locks(self, rep)
                    self.assertFalse(rep["contention"]["codex_contention"])
                    self.assertEqual(rep["contention"]["codex_reserve_risk"], expect_risk)
                    if expect_risk:
                        self.assertIn("codex_reserve_risk", rep["portfolio_alerts"])
                    else:
                        self.assertNotIn("codex_reserve_risk", rep["portfolio_alerts"])
                    json.dumps(rep, allow_nan=False)

    def test_renderers_escape_xss_and_markdown_injection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            evil = base / "evil"
            _seed_repo(
                evil,
                title='<script>alert(1)</script> | [evil](javascript:alert(1)) *bold* _em_ `code`',
                plan_id="xss-plan",
                status="APPROVED",
            )
            report = coordinate_portfolio(
                [RepoEntry(id="evil-repo", path=evil, tags=("tag|pipe", "<img src=x onerror=alert(1)>"))],
                codex_weekly_remaining=20.0,
                now=NOW,
            )
            _assert_authority_locks(self, report)

            doc = render_portfolio_html(report)
            self.assertIn(
                "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'",
                doc,
            )
            self.assertNotIn("<script", doc.lower())
            self.assertNotIn("<img ", doc.lower())
            self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", doc)
            self.assertIn("&lt;img src=x onerror=alert(1)&gt;", doc)

            md = render_portfolio_markdown(report)
            self.assertNotIn("<script>alert(1)</script>", md)
            self.assertNotIn("[evil](javascript:alert(1))", md)
            self.assertNotIn("tag|pipe", md)
            self.assertIn("&lt;script&gt;alert&#40;1&#41;&lt;/script&gt;", md)
            self.assertIn("&#91;evil&#93;&#40;javascript:alert&#40;1&#41;&#41;", md)
            self.assertIn("&#124;", md)
            self.assertIn("&#42;bold&#42;", md)
            self.assertIn("&#95;em&#95;", md)

    def test_cli_read_only_across_formats(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            r1 = base / "r1"
            r2 = base / "r2"
            _seed_repo(r1, plan_id="p1", status="APPROVED")
            _seed_repo(r2, plan_id="p2", status="DRAFT")
            manifest = base / "portfolio.json"
            manifest.write_text(
                json.dumps(
                    {
                        "repos": [
                            {"id": "r1", "path": str(r1), "priority": 10, "requests_codex": True},
                            {"id": "r2", "path": str(r2), "priority": 20, "requests_codex": True},
                        ]
                    }
                ),
                encoding="utf-8",
            )
            before = _snapshot_tree(base)
            env = {**os.environ, "PYTHONPATH": str(ROOT)}
            for fmt in ("json", "markdown", "html"):
                with self.subTest(fmt=fmt):
                    proc = subprocess.run(
                        [
                            sys.executable,
                            "-B",
                            "-m",
                            "orchestrator.portfolio.coordinator",
                            "--manifest",
                            str(manifest),
                            "--allowed-root",
                            str(base),
                            "--codex-weekly-remaining",
                            "22.0",
                            "--format",
                            fmt,
                        ],
                        capture_output=True,
                        text=True,
                        env=env,
                        check=False,
                    )
                    self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)
                    if fmt == "json":
                        payload = json.loads(proc.stdout)
                        _assert_authority_locks(self, payload)
                        self.assertTrue(payload["contention"]["codex_contention"])
                        self.assertTrue(payload["contention"]["codex_reserve_risk"])
                    elif fmt == "html":
                        self.assertIn("<!doctype html>", proc.stdout.lower())
                        self.assertNotIn("<script", proc.stdout.lower())
                    else:
                        self.assertIn("# Global Portfolio Coordination", proc.stdout)
            self.assertEqual(_snapshot_tree(base), before)


if __name__ == "__main__":
    unittest.main()
