"""Offline CLI tests for `deskdive window` parsing and fail-closed dispatch."""

import contextlib
import hashlib
import io
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from orchestrator.integrations import deskdive
from orchestrator.integrations.deskdive import cli, manifest


class WindowCLITests(unittest.TestCase):
    def _patch_window_run(self, mock_run):
        mod_name = "orchestrator.integrations.deskdive.window"
        fake_window = types.ModuleType(mod_name)
        fake_window.run = mock_run
        stack = contextlib.ExitStack()
        stack.enter_context(patch.dict(sys.modules, {mod_name: fake_window}))
        stack.enter_context(patch.object(deskdive, "window", fake_window, create=True))
        if hasattr(cli, "window"):
            stack.enter_context(patch.object(cli, "window", fake_window))
        return stack

    def _invoke(self, argv, *, mock_run=None):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.ExitStack() as stack:
            if mock_run is not None:
                stack.enter_context(self._patch_window_run(mock_run))
            launcher = stack.enter_context(patch("subprocess.run"))
            stack.enter_context(contextlib.redirect_stdout(stdout))
            stack.enter_context(contextlib.redirect_stderr(stderr))
            code = cli.main(list(argv))
        launcher.assert_not_called()
        return code, stdout.getvalue(), stderr.getvalue()

    def test_valid_window_actions_return_zero_when_ok(self):
        cases = (
            (["window", "status"], "status"),
            (["window", "doctor"], "doctor"),
            (["window", "self-check"], "self-check"),
            (["window", "guide", "--exercise", "textedit"], "guide"),
        )
        for argv, expected_action in cases:
            with self.subTest(argv=argv):
                payload = {"ok": True, "reason": "ok"}
                mock_run = Mock(return_value=payload)
                code, stdout, stderr = self._invoke(argv, mock_run=mock_run)
                self.assertEqual(code, 0, stderr or stdout)
                mock_run.assert_called_once_with(expected_action)
                parsed = json.loads(stdout)
                self.assertIs(parsed["ok"], True)
                self.assertEqual(parsed["reason"], "ok")

    def test_valid_window_actions_return_two_when_not_ok(self):
        cases = (
            (["window", "status"], "status", "not_installed"),
            (["window", "doctor"], "doctor", "fixture_failed"),
            (["window", "self-check"], "self-check", "permission_denied"),
            (["window", "guide", "--exercise", "textedit"], "guide", "preflight_required"),
        )
        for argv, expected_action, reason in cases:
            with self.subTest(argv=argv):
                payload = {"ok": False, "reason": reason}
                mock_run = Mock(return_value=payload)
                code, stdout, stderr = self._invoke(argv, mock_run=mock_run)
                self.assertEqual(code, 2, stderr or stdout)
                mock_run.assert_called_once_with(expected_action)
                parsed = json.loads(stdout)
                self.assertIs(parsed["ok"], False)
                self.assertEqual(parsed["reason"], reason)

    def test_window_run_errors_fail_closed_without_leaking_details(self):
        for exc in (ValueError("private-detail"), OSError("private-detail")):
            with self.subTest(exc=type(exc).__name__):
                mock_run = Mock(side_effect=exc)
                code, stdout, stderr = self._invoke(
                    ["window", "status"], mock_run=mock_run
                )
                self.assertEqual(code, 2)
                mock_run.assert_called_once_with("status")
                self.assertNotIn("private-detail", stdout)
                self.assertNotIn("private-detail", stderr)

    def test_missing_and_unknown_window_actions_fail_closed(self):
        invalid = (
            ["window"],
            ["window", "unknown"],
            ["window", "run"],
            ["window", "capture"],
            ["window", "stop"],
            ["window", "status", "extra"],
            ["window", "doctor", "extra"],
            ["window", "self-check", "extra"],
            ["window", "guide", "textedit"],
            ["window", "guide", "--exercise", "textedit", "extra"],
        )
        for argv in invalid:
            with self.subTest(argv=argv):
                mock_run = Mock(return_value={"ok": True, "reason": "ok"})
                code, _stdout, _stderr = self._invoke(argv, mock_run=mock_run)
                self.assertEqual(code, 2)
                mock_run.assert_not_called()

    def test_invalid_flags_fail_closed(self):
        invalid = (
            ["window", "--bogus"],
            ["window", "status", "--bogus"],
            ["window", "status", "--exercise", "textedit"],
            ["window", "doctor", "--binary", "deskdive"],
            ["window", "doctor", "--exercise", "textedit"],
            ["window", "self-check", "--live"],
            ["window", "self-check", "--exercise", "textedit"],
            ["window", "guide", "--exercise", "textedit", "--bogus"],
            ["window", "guide", "--exercise", "textedit", "--allow-any-app"],
            ["window", "guide", "--exercise", "textedit", "--strict"],
            ["window", "guide", "--app", "com.apple.TextEdit"],
            ["window", "guide", "--target", "window:123"],
            ["window", "guide", "--window-id", "123"],
            ["window", "guide", "--pid", "123"],
            ["window", "guide", "--display", "0"],
            ["window", "guide", "--screen", "0"],
            ["window", "guide", "--config", "/tmp/config.toml"],
            ["window", "guide", "--binary", "/tmp/helper"],
        )
        for argv in invalid:
            with self.subTest(argv=argv):
                mock_run = Mock(return_value={"ok": True, "reason": "ok"})
                code, _stdout, _stderr = self._invoke(argv, mock_run=mock_run)
                self.assertEqual(code, 2)
                mock_run.assert_not_called()

    def test_missing_and_arbitrary_exercise_targets_fail_closed(self):
        invalid = (
            ["window", "guide"],
            ["window", "guide", "--exercise"],
            ["window", "guide", "--exercise", ""],
            ["window", "guide", "--exercise", "safari"],
            ["window", "guide", "--exercise", "finder"],
            ["window", "guide", "--exercise", "com.apple.TextEdit"],
            ["window", "guide", "--exercise", "com.apple.Passwords"],
            ["window", "guide", "--exercise", "*"],
            ["window", "guide", "--exercise", "all"],
            ["window", "guide", "--exercise", "TextEdit"],
            ["window", "guide", "--exercise", "TEXTEDIT"],
            ["window", "guide", "--exercise", " textedit"],
            ["window", "guide", "--exercise", "textedit "],
            ["window", "guide", "--exercise", "textedit\n"],
            ["window", "guide", "--exercise", "../textedit"],
            ["window", "guide", "--exercise", "textedit;echo"],
            ["window", "guide", "--exercise", "textedit", "--exercise", "safari"],
        )
        for argv in invalid:
            with self.subTest(argv=argv):
                mock_run = Mock(return_value={"ok": True, "reason": "ok"})
                code, _stdout, _stderr = self._invoke(argv, mock_run=mock_run)
                self.assertEqual(code, 2)
                mock_run.assert_not_called()

    def test_non_exact_and_abbreviated_args_fail_closed(self):
        invalid = (
            ["win", "status"],
            ["wind", "status"],
            ["window", "stat"],
            ["window", "doc"],
            ["window", "self"],
            ["window", "self_check"],
            ["window", "gui", "--exercise", "textedit"],
            ["window", "STATUS"],
            ["window", "Guide", "--exercise", "textedit"],
            ["window", "guide", "--ex", "textedit"],
            ["window", "guide", "--exer", "textedit"],
            ["window", "guide", "--exerc", "textedit"],
            ["window", "guide", "--exercise", "text"],
            ["window", "guide", "--exercise", "texted"],
        )
        for argv in invalid:
            with self.subTest(argv=argv):
                mock_run = Mock(return_value={"ok": True, "reason": "ok"})
                code, _stdout, _stderr = self._invoke(argv, mock_run=mock_run)
                self.assertEqual(code, 2)
                mock_run.assert_not_called()

    def test_stock_commands_remain_independent_of_window(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            artifact = Path(tmpdir).resolve() / "deskdive"
            artifact.write_bytes(b"synthetic-artifact")
            digest = hashlib.sha256(artifact.read_bytes()).hexdigest()

            mock_run = Mock(side_effect=AssertionError("window.run must not be called"))

            code, stdout, stderr = self._invoke(
                ["policy", "--format", "json"], mock_run=mock_run
            )
            self.assertEqual(code, 0, stderr or stdout)
            self.assertIn("policy_hash", json.loads(stdout))

            code, stdout, stderr = self._invoke(
                ["policy", "--native"], mock_run=mock_run
            )
            self.assertEqual(code, 0, stderr or stdout)
            self.assertIn("execution_mode", stdout)

            code, stdout, stderr = self._invoke(
                ["policy", "--task-kind", "run", "--strict"], mock_run=mock_run
            )
            self.assertEqual(code, 2, stderr or stdout)

            code, stdout, stderr = self._invoke(
                ["config", "--host", "codex"], mock_run=mock_run
            )
            self.assertEqual(code, 0, stderr or stdout)
            self.assertIn("[mcp_servers.deskdive]", stdout)

            with patch.object(
                manifest, "TARGETS", {manifest.DEFAULT_TARGET: digest}
            ):
                code, stdout, stderr = self._invoke(
                    ["verify", "--artifact", str(artifact), "--json"],
                    mock_run=mock_run,
                )
            self.assertEqual(code, 0, stderr or stdout)
            self.assertIs(json.loads(stdout)["verified"], True)

            with patch.object(cli, "run_preflight", return_value={"ok": True}):
                code, stdout, stderr = self._invoke(
                    ["preflight", "--binary", "deskdive", "--json"],
                    mock_run=mock_run,
                )
            self.assertEqual(code, 0, stderr or stdout)
            self.assertIs(json.loads(stdout)["ok"], True)

            mock_run.assert_not_called()

    def test_stock_commands_do_not_require_window_module_import(self):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with (
            patch.dict(
                sys.modules, {"orchestrator.integrations.deskdive.window": None}
            ),
            patch("subprocess.run") as launcher,
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            code = cli.main(["policy", "--format", "json"])
        launcher.assert_not_called()
        self.assertEqual(code, 0, stderr.getvalue() or stdout.getvalue())
        self.assertIn("policy_hash", json.loads(stdout.getvalue()))


if __name__ == "__main__":
    unittest.main()
