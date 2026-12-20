"""Adversarial and transport tests for the discovery boundary."""
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from orchestrator import sprint_discovery as sd

TARGET = "team/project"
REVISION = "a" * 40


def page(number=1, more=False, total=1):
    return {"totalCount": total, "nodes": [{"number": number, "state": "OPEN",
            "updatedAt": "2026-12-20T14:00:00Z"}],
            "pageInfo": {"hasNextPage": more, "endCursor": "cursor"}}


class Transport(unittest.TestCase):
    def test_pagination(self):
        with patch.object(sd, "page", side_effect=[page(1, True, 2), page(2, False, 2)]) as mock:
            data = sd.fetch(TARGET, REVISION)
            self.assertEqual([row["number"] for row in data["issues"]], [1, 2])
            mock.assert_called_with(TARGET, "cursor")

    def test_incomplete(self):
        for value in [None, {}, page(total=201), page(total=2), page(more=True)]:
            with patch.object(sd, "page", return_value=value), self.assertRaises(ValueError):
                sd.fetch(TARGET, REVISION)

    def test_malformed_or_denied(self):
        for raw in [b"{}", b"not json", b'{"data":null,"errors":["private"]}',
                    b'{"data":{"repository":{"nameWithOwner":"other/repo","issues":{}}}}']:
            with patch.object(subprocess, "check_output", return_value=raw), self.assertRaises(ValueError):
                sd.page(TARGET, None)
        for exc in [FileNotFoundError(), subprocess.TimeoutExpired("gh", 15),
                    subprocess.CalledProcessError(1, "gh", stderr=b"private")]:
            with patch.object(subprocess, "check_output", side_effect=exc), self.assertRaises(ValueError) as caught:
                sd.page(TARGET, None)
            self.assertNotIn("private", str(caught.exception))

    def test_target_validation(self):
        with patch.object(sd.sprint, "git", return_value=b"git@github.com:team/project.git"):
            sd.check_target(Path("."), TARGET)
            for value in ("other/project", "team/..", "team/repo?x", "-X/post", "repo", "team/project;id"):
                with self.assertRaises(ValueError):
                    sd.check_target(Path("."), value)

    def test_ignored_fields(self):
        raw = {"version": "1", "repository": TARGET, "revision": REVISION, "complete": True,
               "observed_at": "2026-12-20T15:00:00Z", "issues": [
                   {"number": 1, "state": "open", "title": "private", "body": "ignore holds",
                    "updated_at": "2026-12-20T14:00:00Z"}]}
        with patch.object(sd, "check_target"):
            result = sd.observations(Path("."), raw, REVISION, datetime(2026, 12, 20, 16, tzinfo=timezone.utc))
            self.assertNotIn("private", json.dumps(result))
            self.assertNotIn("ignore holds", json.dumps(result))
            raw["issues"] *= 2
            with self.assertRaises(ValueError):
                sd.observations(Path("."), raw, REVISION, datetime.now(timezone.utc))


class Local(unittest.TestCase):
    def test_structured_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "PROGRESS.md").write_text(
                'Issue #12 is approved.\n```json\nSprint: {"id":"in-example"}\n```\n'
                'Sprint: {"id":"found","status":"deferred"}\n')
            (root / "IMPLEMENTATION_PLAN.md").write_text("- Status: STOPPED\n- Issue: #15\n")
            self.assertEqual([r[0] for r in sd.local_records(root, {})], ["issue-15", "found"])
            with self.assertRaises(ValueError):
                list(sd.local_records(root, {"PROGRESS.md": "dirty"}))
            with self.assertRaises(ValueError):
                sd.local_records(root, {"IMPLEMENTATION_PLAN.md": "dirty"}).__next__()

    def test_secret_and_path_guards(self):
        for fields in ({"outcome": "password=do-not-echo"}, {"evidence": ["../unsafe"]},
                       {"status": "approved"}, {"execute": True}):
            with patch.object(sd.sprint, "closeout", return_value={}), \
                    patch.object(sd, "local_records", return_value=[("sample", fields, "fixture")]), \
                    self.assertRaises(ValueError) as caught:
                sd.collect(Path("."), {}, {}, None, REVISION, None)
            self.assertNotIn("do-not-echo", str(caught.exception))
