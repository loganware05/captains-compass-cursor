"""No live sessions or network in these tests."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from orchestrator.usage.refresh import refresh, send


def rows(age=240):
    return [dict(provider=p, source="t3-status", observed_at=1000-age, status="fresh")
            for p in ("cursor", "antigravity")]


class Refresh(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cache = Path(tmp.name)
        self.calls = []

    def run_check(self, before, after, request=None):
        def accepted(targets):
            self.calls.append(targets)
            return dict.fromkeys(targets, "accepted")
        with patch("orchestrator.usage.refresh.report", return_value=after):
            return refresh(self.cache, before, cache=self.cache, clock=lambda: 1000,
                           sleep=lambda _: None, request=request or accepted)

    def test_fresh_and_custom_home(self):
        self.assertEqual(self.run_check(rows(239), rows()), {})
        self.assertEqual(refresh(self.cache, rows(), request=self.fail), {})
        self.assertFalse(self.calls)

    def test_one_due(self):
        before = [rows()[0], rows(20)[1]]
        self.assertEqual(self.run_check(before, rows(0)), {"cursor": "updated"})
        self.assertEqual(self.calls, [["cursor"]])

    def test_codex_is_never_requested_for_refresh(self):
        codex_stale = dict(provider="codex", source="t3-status", observed_at=500, status="stale")
        result = self.run_check([rows(20)[0], rows(20)[1], codex_stale], rows(0))
        self.assertEqual(result, {})
        self.assertFalse(self.calls)

    def test_unchanged_and_backoff(self):
        result = self.run_check(rows(), [rows()[0], rows(0)[1]])
        self.assertEqual(result, {"cursor": "unchanged", "antigravity": "updated"})
        self.assertEqual(self.run_check(rows(), rows(0))["cursor"], "backoff")
        self.assertEqual(len(self.calls), 1)

    def test_stale_and_missing(self):
        stale = dict(rows(301)[0], status="stale")
        self.assertEqual(set(self.run_check(rows(500), [stale]).values()), {"unchanged"})

    def test_concurrent(self):
        def nested(targets):
            self.assertEqual(set(self.run_check(rows(), rows()).values()), {"in_progress"})
            return {"cursor": "refused", "antigravity": "accepted"}
        self.assertEqual(self.run_check(rows(), rows(0), nested),
                         {"cursor": "refused", "antigravity": "updated"})

    def test_sanitized_failures(self):
        with patch("subprocess.run", side_effect=subprocess.TimeoutExpired("client", 1)):
            self.assertEqual(send(["cursor"]), {"cursor": "timeout"})
        with patch("subprocess.run", return_value=subprocess.CompletedProcess([],4,"PRIVATE")):
            self.assertEqual(send(["cursor"]), {"cursor": "permission_denied"})
