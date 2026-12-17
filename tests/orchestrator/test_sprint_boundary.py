"""Supplemental renderer, schema and local authority checks for sprint proposals."""
import html
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from orchestrator.sprint import LIMIT, literal, local_path, propose, read_json, validate_input


class BoundaryTests(unittest.TestCase):
    def test_literal_preserves_display(self):
        for value in ("<script>alert(1)</script>", "`[text](url)` & <b>", "# hi", "a | b"):
            encoded = literal(value)
            self.assertEqual(html.unescape(encoded), value)
            self.assertFalse(set("<>[`|#") & set(encoded))

    def test_bounded_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("../secret", "/etc/passwd", ".git/config", "a//b"):
                with self.assertRaises(ValueError):
                    local_path(root, name)
            path = root / "input.json"
            for raw in ('{"version":"1","version":"2"}', " " * LIMIT + "{}"):
                path.write_text(raw)
                with self.assertRaises(ValueError):
                    read_json(path)
        with self.assertRaises(ValueError):
            validate_input({"version": "2", "revision": "a" * 40, "candidates": []}, "obj")

    def test_empty_offline(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def git(*args):
                return subprocess.check_output(["git", "-c", "core.hooksPath=/dev/null", *args],
                                               text=True, cwd=root).strip()
            git("init", "-q")
            (root / ".gitattributes").write_text("facts filter=trap\n")
            (root / "facts").write_text("one")
            git("add", ".")
            git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "test")
            git("config", "filter.trap.clean", "touch unexpected && cat")
            git("config", "core.fsmonitor", "./unexpected-monitor")
            (root / "facts").write_text("two")
            data = {"version": "1", "revision": git("rev-parse", "HEAD"), "candidates": []}
            with patch("socket.socket.connect", side_effect=AssertionError("network access")), \
                    patch("subprocess.check_output", wraps=subprocess.check_output) as calls:
                result = propose(root, "obj", data, 1)
                self.assertTrue(all(call.args[0][0] == "git" for call in calls.call_args_list))
            self.assertFalse(result["ready"])
            self.assertFalse((root / "unexpected").exists())
            self.assertTrue(result["dirty"])
            json.dumps(result)
