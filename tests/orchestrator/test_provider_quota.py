"""Fixture and CLI tests for provider quota reporting."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest
from datetime import datetime, timezone

from orchestrator.usage.quota import report

ROOT = Path(__file__).resolve().parents[2]


class QuotaTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.log = self.home / "userdata/logs/provider/events._global.log"
        self.log.parent.mkdir(parents=True)
        self.now = int(time.time())
        self.limits = dict(limitId="codex",
            primary=dict(usedPercent=2, windowDurationMins=300, resetsAt=self.now+900),
            secondary=dict(usedPercent=81, windowDurationMins=10080, resetsAt=self.now+30000))
        self.payload = dict(method="account/rateLimits/updated", emittedAtMs=self.now*1000,
                            params=dict(rateLimits=self.limits))
        self.event = dict(provider="codex", protocol="codex.app-server", kind="protocol",
                          providerSessionId="sensitive",
                          event=dict(direction="incoming", stage="decoded", payload=self.payload))

    def write(self):
        stamp = datetime.fromtimestamp(self.now, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        self.log.write_text(f"[{stamp}] NTIVE: " + json.dumps(self.event) + "\n")

    def rows(self, delta=0, readings=()):
        return {r["window"]: r for r in report(self.home, self.now+delta, readings, True)}

    def test_windows(self):
        self.write()
        self.assertEqual(self.rows()["weekly"]["remaining"], 19)
        self.assertEqual(self.rows()["short"]["seconds_to_reset"], 900)
        self.assertEqual(self.rows(301)["weekly"]["status"], "stale")
        self.assertEqual(self.rows(900)["short"]["status"], "expired")
        self.assertTrue(all(r["status"] == "unknown" for r in report(self.home, self.now)))
        self.assertNotIn("sensitive", json.dumps(self.rows()))
        reading = f"codex,weekly,55,{self.now},{self.now+30000}"
        self.assertEqual(self.rows(readings=[reading])["weekly"]["status"], "conflict")

    def test_new_limit_invalidates_earlier_headroom(self):
        self.write()
        first = self.log.read_text()
        self.limits["rateLimitReachedType"] = "weekly"
        self.write()
        self.log.write_text(first + self.log.read_text())
        self.assertEqual(self.rows()["weekly"]["status"], "unknown")

    def test_message_cannot_be_a_quota_source(self):
        self.write()
        nested = self.log.read_text()
        self.payload["method"] = "message"
        self.payload["params"] = {"text": nested}
        self.write()
        self.assertEqual(self.rows()["weekly"]["status"], "unknown")

    def test_invalid_readings(self):
        for raw in ("cursor,weekly,nan", "cursor,daily,101", "other,daily,50", "cursor,wrong,10"):
            with self.assertRaises(ValueError):
                self.rows(readings=[f"{raw},{self.now},{self.now+100}"])
        with self.assertRaises(ValueError):
            self.rows(readings=[f"cursor,daily,5,{self.now+1},{self.now+100}"])

    def test_untrusted_events(self):
        for target, key, value in (
            (self.event, "provider", "cursor"), (self.payload, "method", "message"),
            (self.payload, "emittedAtMs", 0), (self.limits, "limitId", "other"),
            (self.limits, "accountId", "wrong"), (self.limits["secondary"], "usedPercent", -1)):
            previous = target.get(key)
            target[key] = value
            self.write()
            self.assertEqual(self.rows()["weekly"]["status"], "unknown")
            if previous is None:
                del target[key]
            else:
                target[key] = previous
        self.log.unlink()
        self.log.symlink_to(self.home / "usage-cursor-account-cache-v2.json")
        with self.assertRaises(ValueError):
            self.rows()

    def cli(self, command, *args, usage="1", route="1"):
        return subprocess.run([str(ROOT/"scripts/northstar"), *command.split(),
                               "--t3-home", str(self.home), *args], text=True, capture_output=True,
                              env=dict(os.environ, COMPASS_T3_USAGE_ENABLED=usage, COMPASS_ROUTE_ENABLED=route))

    def test_cli(self):
        self.write()
        self.assertNotEqual(self.cli("usage quota", usage="0").returncode, 0)
        args = ("--task","decision","--available","gpt-6.3-astra","--cost","1","--confirm-single-account")
        self.assertNotEqual(self.cli("model provider", *args, route="0").returncode, 0)
        held = self.cli("model provider", *args)
        self.assertEqual(held.returncode, 0, held.stderr)
        held_rec = json.loads(held.stdout)["recommendation"]
        self.assertIsNone(held_rec["model"])
        self.assertIn("20%", held_rec["reason"])
        self.assertNotIn("sensitive", held.stdout)
        self.limits["secondary"]["usedPercent"] = 71
        self.write()
        result = self.cli("model provider", *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["recommendation"]["model"], "gpt-6.3-astra")
        self.assertNotIn("sensitive", result.stdout)
        result = self.cli("model provider", "--task", "execution", "--available", "gemini-helium",
                          "--reading", f"antigravity,daily,30,{self.now},{self.now+100}")
        self.assertEqual(json.loads(result.stdout)["recommendation"]["model"], "gemini-helium")

    def test_codex_log_and_status_conflict_label(self):
        self.write()
        caches = self.home / "caches"
        caches.mkdir()
        stamp = datetime.fromtimestamp(self.now, timezone.utc).isoformat().replace("+00:00", "Z")
        reset = datetime.fromtimestamp(self.now + 30000, timezone.utc).isoformat().replace("+00:00", "Z")
        (caches / "codex.json").write_text(json.dumps(dict(
            instanceId="codex", driver="codex", enabled=True, installed=True, status="ready",
            auth=dict(status="authenticated"), models=[dict(slug="gpt-6.3-astra")],
            usageLimits=dict(checkedAt=stamp, windows=[
                dict(id="primary", kind="session", usedPercent=2, resetsAt=reset),
                dict(id="secondary", kind="weekly", usedPercent=50, resetsAt=reset),
            ]))))
        weekly = self.rows()["weekly"]
        self.assertEqual(weekly["status"], "conflict")
        self.assertEqual(weekly["source"], "t3+t3-status")
        self.assertIsNone(weekly["remaining"])
