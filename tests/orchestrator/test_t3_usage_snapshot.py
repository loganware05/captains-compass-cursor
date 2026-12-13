"""Hermetic T3 usage snapshot contract."""
import json
import os
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests/fixtures/t3-usage/home"


class T3UsageSnapshotTests(unittest.TestCase):
    def cli(self, *args, enabled=True):
        env = os.environ.copy()
        env.pop("COMPASS_T3_USAGE_ENABLED", None)
        if enabled:
            env["COMPASS_T3_USAGE_ENABLED"] = "1"
        return subprocess.run(
            [ROOT / "scripts/northstar", "usage", "snapshot", "--t3-home", FIXTURE, *args],
            capture_output=True,
            text=True,
            env=env,
        )

    def test_gate_fail_closed(self):
        proc = self.cli("--day", "2026-12-12", enabled=False)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("COMPASS_T3_USAGE_ENABLED", proc.stderr)

    def test_daily_totals_and_no_account_cache(self):
        proc = self.cli("--day", "2026-12-12")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        snap = json.loads(proc.stdout)
        self.assertFalse(snap["invented"])
        self.assertTrue(snap["cost_is_estimate"])
        self.assertFalse(snap["source"]["account_cache_read"])
        self.assertEqual(snap["summary"]["day_cost_usd"], 30.0425)
        models = {(b["provider"], b["model"]): b for b in snap["summary"]["buckets"]}
        self.assertEqual(models[("cursor", "default")]["uncached_input_tokens"], 1471178)
        self.assertEqual(models[("codex", "gpt-6.2-astra")]["cached_input_tokens"], 5940864)
        dumped = json.dumps(snap)
        self.assertNotIn("ACCOUNT_CACHE_MUST_NOT_APPEAR", dumped)
        self.assertNotIn("fixture-should-not-be-copied", dumped)
        self.assertNotIn("cursor-account:", dumped)

    def test_cursor_run_units(self):
        proc = self.cli(
            "--thread", "thread-auto",
            "--run", "run-f5ef896a-5ebf-44bd-be0e-e91a0ebfb7c7",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        thread = json.loads(proc.stdout)["thread"]
        self.assertEqual(thread["provider"], "cursor")
        self.assertEqual(thread["calls"], 2)
        self.assertEqual(thread["cached_input_tokens"], 312576)
        self.assertEqual(thread["uncached_input_tokens"], 4196)
        self.assertEqual(thread["output_tokens"], 1620)
        self.assertEqual(thread["reasoning_tokens"], 939)
        self.assertEqual(thread["started_at"], "2026-12-12T21:57:47.197Z")
        self.assertEqual(thread["completed_at"], "2026-12-12T21:58:01.132Z")
        self.assertLessEqual(thread["started_at"], thread["completed_at"])
        self.assertIsNone(thread["codex_total_tokens"])

    def test_codex_last_totals(self):
        proc = self.cli("--thread", "mcp:launch:76d9d2ad4dfb3926b628b45020a125612affb07388221db8983adc105f13202e")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        thread = json.loads(proc.stdout)["thread"]
        self.assertEqual(thread["provider"], "codex")
        self.assertEqual(thread["codex_total_tokens"], 784116)
        self.assertEqual(thread["codex_input_tokens"], 779023)
        self.assertEqual(thread["cached_input_tokens"], 744832)
        self.assertEqual(thread["uncached_input_tokens"], 34191)
        self.assertEqual(thread["output_tokens"], 5093)
        self.assertEqual(thread["reasoning_tokens"], 383)

    def test_missing_home_sources_stay_unknown(self):
        empty = Path(self.id().replace(".", "_"))
        # use a temp dir via fixture sibling
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp:
            home = Path(tmp) / "t3"
            home.mkdir()
            env = os.environ.copy()
            env["COMPASS_T3_USAGE_ENABLED"] = "1"
            proc = subprocess.run(
                [ROOT / "scripts/northstar", "usage", "snapshot", "--t3-home", home, "--thread", "missing"],
                capture_output=True,
                text=True,
                env=env,
            )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        snap = json.loads(proc.stdout)
        self.assertFalse(snap["summary"]["present"])
        self.assertIsNone(snap["summary"]["day_cost_usd"])
        self.assertIn("summary_cache", snap["unavailable"])
        self.assertIsNone(snap["thread"]["uncached_input_tokens"])
        self.assertIn("thread_logs", snap["unavailable"])


if __name__ == "__main__":
    unittest.main()
