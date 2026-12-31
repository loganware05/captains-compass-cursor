"""Offline practice command checks. Never launch a desktop application."""

import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from orchestrator.integrations.deskdive import cli, cooperative as app


class PracticeTests(unittest.TestCase):
    def call(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(["cooperative", *args])
        self.assertNotIn("sentinel", out.getvalue() + err.getvalue())
        return code, out.getvalue()

    def test_invalid(self):
        with patch.object(app, "run") as run:
            for args in [
                [], ["status", "sentinel"], ["guide"], ["guide", "--exercise", "textedit"],
                ["guide", "--exercise", "practice", "--exercise", "practice"],
                ["guide", "--ex", "practice"], ["guide", "--path", "sentinel"],
            ]:
                self.assertEqual(self.call(*args)[0], 2)
            run.assert_not_called()

    @patch.object(app.platform, "system", return_value="Darwin")
    def test_bad_install(self, _):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            file = root / "manifest"
            file.write_text("sentinel")
            file.chmod(0o600)
            with patch.object(app, "ROOT", root), patch.object(app.subprocess, "run") as launch:
                self.assertEqual(app.run("status")["status"], "unavailable")
                file.unlink()
                file.symlink_to(root)
                self.assertEqual(app.run("guide")["status"], "unavailable")
                launch.assert_not_called()

    @patch.object(app.platform, "system", return_value="Darwin")
    @patch.object(app, "_verify")
    def test_redacted(self, *_):
        with patch.object(app.subprocess, "run") as launch:
            self.assertEqual(json.loads(self.call("status")[1])["status"], "ready")
            launch.assert_not_called()
            for raw, rc, expected in [
                (b"done\n", 0, "confirmed"), (b"timeout\n", 0, "timeout"),
                (b"cancelled\n", 0, "cancelled"), (b"done\n", 4, "failed"),
                (b"sentinel", 0, "failed"), (b"done\ndone\n", 0, "failed"),
            ]:
                launch.return_value = Mock(stdout=raw, returncode=rc)
                code, text = self.call("guide", "--exercise", "practice")
                self.assertEqual(code, 0 if expected == "confirmed" else 2)
                result = json.loads(text)
                self.assertEqual(result["status"], expected)
                self.assertEqual(result["evidence"], "cooperative")
                self.assertNotIn("frames", result)
