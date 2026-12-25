"""Hermetic T3 provider status, recommendation and watch checks."""
import json
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch
from datetime import datetime, timezone

from orchestrator.usage.quota import report
from orchestrator.usage.watch import watch, deadline

CLI = Path(__file__).resolve().parents[2] / "scripts/northstar"


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).isoformat().replace("+00:00", "Z")


class Monitoring(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        (self.home / "caches").mkdir()
        self.now = int(time.time())
        self.cursor = self.snapshot("cursor", "claude-opus-5-6", [
            ("totalPercentUsed", "monthly", 20), ("autoPercentUsed", "monthly", 40),
            ("apiPercentUsed", "monthly", 0)])
        self.gemini = self.snapshot("antigravity", "gemini-helium", [
            ("gemini-5h", "session", 5), ("gemini-weekly", "weekly", 2)])
        self.codex = self.snapshot("codex", "gpt-6.3-astra", [
            ("primary", "session", 0), ("secondary", "weekly", 53)])
        self.save()

    def snapshot(self, name, model, pools):
        return dict(instanceId=name, driver=name, enabled=True, installed=True, status="ready",
                    auth=dict(status="authenticated", email="PRIVATE"), models=[dict(slug=model)],
                    usageLimits=dict(checkedAt=iso(self.now), windows=[
                        dict(id=i, kind=k, usedPercent=u, resetsAt=iso(self.now+900))
                        for i, k, u in pools]))

    def save(self):
        for name, snapshot in (("cursor", self.cursor), ("antigravity", self.gemini),
                               ("codex", self.codex)):
            (self.home/"caches"/(name+".json")).write_text(json.dumps(snapshot))

    def rows(self, **kwargs):
        self.save()
        return {r["window"]: r for r in report(self.home, self.now, **kwargs)
                if r["provider"] == "cursor"}

    def command(self, *args):
        return [str(CLI), *args, "--t3-home", str(self.home)]

    def cli(self, *args):
        return subprocess.check_output(self.command(*args), text=True,
            env=dict(os.environ, COMPASS_T3_USAGE_ENABLED="1", COMPASS_ROUTE_ENABLED="1"))

    def test_live_shape(self):
        self.assertEqual({k:r["remaining"] for k,r in self.rows().items()},
                         {"monthly":80, "monthly-cursor":60, "monthly-other":100})
        result = self.cli("usage", "quota")
        self.assertNotIn("PRIVATE", result)
        gem = [r for r in json.loads(result)["windows"] if r["provider"] == "antigravity"]
        self.assertEqual([r["remaining"] for r in gem], [95,98])
        self.assertEqual(gem[0]["reset_at"], self.now+900)
        self.assertIn("unknown", self.rows(automatic=False))

    def test_scope(self):
        a,b,c = self.cursor["usageLimits"]["windows"]
        a.update(modelIds=["claude-opus-5-6"], providerIds=["cursor"])
        b.update(modelIds=["other"])
        c.update(providerIds=["antigravity"])
        self.assertEqual(list(self.rows()), ["monthly"])
        self.cursor["instanceId"] = "other"
        self.assertIn("unknown", self.rows())

    def test_ambiguous_or_invalid(self):
        initial = dict(self.cursor)
        for update in [dict(accounts=[1,2]), dict(auth={}), dict(driver="codex"), dict(models=[])]:
            self.cursor.update(update)
            self.assertIn("unknown", self.rows())
            self.cursor = dict(initial)

    def test_malformed_window_rejects_entire_provider(self):
        a = self.cursor["usageLimits"]["windows"][0]
        for u in (101, -1, True, float("nan")):
            a["usedPercent"] = u
            self.assertIn("unknown", self.rows())
        a["usedPercent"] = 42
        a["resetsAt"] = "2027-01-01T00:00:00"
        self.assertIn("unknown", self.rows())

    def test_clock(self):
        limits = self.cursor["usageLimits"]
        limits["checkedAt"] = iso(self.now+10)
        self.assertIn("unknown", self.rows())
        limits["checkedAt"] = iso(self.now-301)
        self.assertEqual(self.rows()["monthly"]["status"], "stale")
        limits["windows"][0]["resetsAt"] = iso(self.now-5)
        self.assertEqual(self.rows()["monthly"]["status"], "expired")
        del limits["windows"][0]["resetsAt"]
        self.assertEqual(self.rows()["monthly"]["status"], "missing_reset")

    def test_manual_conflict(self):
        rows = self.rows(readings=[f"cursor,monthly,99,{self.now},{self.now+900}"])
        self.assertEqual(rows["monthly"]["status"], "conflict")
        self.assertEqual(rows["monthly"]["source"], "t3-status+manual")
        self.assertIsNone(rows["monthly"]["remaining"])

    def test_codex_status_and_boundaries(self):
        rows = {r["window"]: r for r in report(self.home, self.now) if r["provider"] == "codex"}
        self.assertEqual((rows["short"]["remaining"], rows["weekly"]["remaining"]), (100, 47))
        self.assertEqual(rows["weekly"]["source"], "t3-status")
        # Missing slug or accountId invalidates the snapshot cleanly.
        bad = dict(self.codex, models=[dict(slug="other")])
        (self.home/"caches/codex.json").write_text(json.dumps(bad))
        rows = {r["window"]: r for r in report(self.home, self.now) if r["provider"] == "codex"}
        self.assertEqual(rows["weekly"]["status"], "unknown")
        bad = dict(self.codex, accountId="PRIVATE")
        (self.home/"caches/codex.json").write_text(json.dumps(bad))
        rows = {r["window"]: r for r in report(self.home, self.now) if r["provider"] == "codex"}
        self.assertEqual(rows["weekly"]["status"], "unknown")
        # Symlinked codex.json is refused without affecting other providers.
        path = self.home/"caches/codex.json"
        path.unlink()
        path.symlink_to(self.home/"caches/antigravity.json")
        rows = report(self.home, self.now)
        self.assertTrue(all(r["status"] == "unknown" for r in rows if r["provider"] == "codex"))
        self.assertEqual(len([r for r in rows if r["provider"] == "antigravity"]), 2)

    def test_file_boundary(self):
        path = self.home/"caches/cursor.json"
        path.unlink()
        path.symlink_to(self.home/"caches/antigravity.json")
        rows = report(self.home, self.now)
        self.assertEqual([r["status"] for r in rows if r["provider"]=="cursor"], ["unknown"])
        self.assertEqual(len([r for r in rows if r["provider"]=="antigravity"]), 2)

    def test_routing_refresh(self):
        args = ("model","provider","--task","coding","--available","claude-opus-5-6")
        self.assertEqual(json.loads(self.cli(*args))["recommendation"]["model"], "claude-opus-5-6")
        self.cursor["usageLimits"]["windows"][0]["usedPercent"] = 100
        self.save()
        result = json.loads(self.cli(*args))
        self.assertIsNone(result["recommendation"]["model"])
        self.assertIn("cursor/monthly", result["exhausted"])

    def test_changes_backoff_recovery(self):
        good = dict(windows=report(self.home, self.now))
        same = dict(windows=report(self.home, self.now+1))
        results = iter([good,same,None,None,good])
        delays, outputs = [], []
        def read():
            value = next(results)
            if value is None:
                raise OSError("PRIVATE")
            return value
        with self.assertRaises(StopIteration):
            watch(read, outputs.append, sleep=delays.append)
        self.assertEqual(delays, [60,60,60,120,60])
        self.assertEqual(len(outputs), 3)
        self.assertNotIn("PRIVATE", str(outputs))

    def test_timeout_propagates_from_adapter(self):
        with patch("orchestrator.usage.provider_status._read", side_effect=TimeoutError):
            with self.assertRaises(TimeoutError):
                report(self.home, self.now)

    def test_timeout(self):
        with self.assertRaises(TimeoutError), deadline(0.02):
            time.sleep(1)

    def test_interrupt(self):
        with subprocess.Popen(self.command("usage","quota","--watch"), stdout=subprocess.PIPE,
                text=True, env=dict(os.environ, COMPASS_T3_USAGE_ENABLED="1")) as proc:
            try:
                with deadline():
                    self.assertIn("windows", json.loads(proc.stdout.readline()))
                proc.send_signal(signal.SIGINT)
                self.assertEqual(proc.wait(timeout=4), 0)
            finally:
                if proc.poll() is None:
                    proc.kill()
