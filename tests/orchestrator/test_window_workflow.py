"""Offline regression tests for the window helper trust boundary."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from orchestrator.integrations.deskdive import window as w


class WindowWorkflowTests(unittest.TestCase):
    def test_protocol(self):
        good = dict(
            source="window",
            reason="ok",
            requested=2,
            accepted=2,
            pattern=True,
            monitor=True,
            hud=True,
            permission=True,
        )
        self.assertTrue(w.parse(good, 0, "self-check")["ok"])
        for change in (
            dict(requested=True),
            dict(accepted=3),
            dict(accepted=1),
            dict(source="display"),
            dict(reason=[]),
            dict(hud=False),
            dict(extra="private"),
            dict(permission=1),
            dict(monitor=False),
        ):
            with self.assertRaises(ValueError):
                w.parse(dict(good, **change), 0, "self-check")
        for code in (4, -9, 1):
            with self.assertRaises(ValueError):
                w.parse(good, code, "self-check")
        with self.assertRaises(ValueError):
            w.parse(good, 0, "doctor")
        guide = dict(
            source="window", requested=3, accepted=3, confirmed=True, reason="ok"
        )
        self.assertTrue(w.parse(guide, 0, "guide")["confirmed"])
        for change in (
            dict(confirmed=False),
            dict(confirmed=1),
            dict(requested=121),
            dict(reason="private"),
        ):
            with self.assertRaises(ValueError):
                w.parse(dict(guide, **change), 0, "guide")
        stopped = dict(guide, reason="stopped", confirmed=False)
        self.assertFalse(w.parse(stopped, 4, "guide")["ok"])

    def test_reviewed_install(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(
            subprocess, "run"
        ) as verify:
            root = Path(temp).resolve() / "private"
            root.mkdir(mode=0o700)
            binary = root / w.FIXTURE
            binary.write_bytes(b"fixture")
            binary.chmod(0o700)
            pin = root / "reviewed.json"
            pin.write_text(
                json.dumps({w.FIXTURE: hashlib.sha256(b"fixture").hexdigest()})
            )
            pin.chmod(0o600)
            self.assertEqual(w.verify(root, w.FIXTURE), binary)
            verify.assert_called_once()
            verify.reset_mock()
            pin.chmod(0o644)
            with self.assertRaises(ValueError):
                w.verify(root, w.FIXTURE)
            pin.chmod(0o600)
            binary.write_bytes(b"modified")
            with self.assertRaises(ValueError):
                w.verify(root, w.FIXTURE)
            binary.unlink()
            binary.symlink_to(pin)
            with self.assertRaises(ValueError):
                w.verify(root, w.FIXTURE)
            verify.assert_not_called()
            for data in (b'{"x":1,"x":2}', b" " * 2048 + b"{}", b"\xff"):
                pin.write_bytes(data)
                with self.assertRaises(ValueError):
                    w.read(pin)

    @unittest.skipUnless(os.name == "posix", "macOS account API")
    @patch("platform.system", return_value="Darwin")
    @patch("platform.machine", return_value="arm64")
    def test_isolation_and_fresh_check(self, *_):
        account = SimpleNamespace(pw_dir="/private", pw_name="regular")
        with patch("pwd.getpwuid", return_value=account), patch.object(
            w, "verify", side_effect=lambda root, name: root / name
        ), patch.object(w, "launch") as launch:
            self.assertTrue(w.run("status")["ok"])
            self.assertEqual(w.run("guide")["reason"], "isolation_required")
            launch.assert_not_called()
            account.pw_name = "nswindowtest"
            launch.side_effect = [w.result("stopped"), w.result("ok"), w.result("ok")]
            self.assertFalse(w.run("guide")["ok"])
            self.assertTrue(w.run("guide")["ok"])
            self.assertEqual(
                [args[0][1] for args in launch.call_args_list],
                ["self-check", "self-check", "guide"],
            )
            launch.side_effect = subprocess.TimeoutExpired("secret", 1)
            self.assertEqual(w.run("doctor"), w.result("timeout"))

    @unittest.skipUnless(os.name == "posix", "launchd protocol")
    @patch("time.sleep")
    def test_ephemeral_job_success_and_malformed_cleanup(self, _):
        import plistlib

        calls = []

        def ctl(argv, **opts):
            calls.append(argv[1])
            if argv[1] == "bootstrap":
                job = plistlib.loads(Path(argv[-1]).read_bytes())
                args = job["ProgramArguments"]
                self.assertEqual(args[:2], ["/usr/bin/env", "-i"])
                self.assertIn("NS_GUIDE_PARENT=" + str(os.getpid()), args)
                self.assertNotIn("GUIDE_FIXTURE=clean", args)
                self.assertIn(w.SANDBOX, args)
                Path(job["StandardOutPath"]).write_bytes(report)
            return SimpleNamespace(stdout=b"last exit code = 0\n")

        with tempfile.TemporaryDirectory() as temp, patch.object(
            subprocess, "run", side_effect=ctl
        ):
            binary = Path(temp) / w.GUIDE
            report = json.dumps(
                dict(
                    source="window",
                    reason="ok",
                    requested=2,
                    accepted=2,
                    confirmed=True,
                )
            ).encode()
            self.assertTrue(w.launch(binary, "guide")["confirmed"])
            report = b"malformed"
            with self.assertRaises(ValueError):
                w.launch(binary, "guide")
            self.assertEqual(calls, ["bootstrap", "print", "bootout"] * 2)
            self.assertEqual(list(Path(temp).iterdir()), [])

    def test_selection_reasons_are_guide_only(self):
        guide = dict(source="window", requested=0, accepted=0, confirmed=False)
        fixture = dict(
            source="window",
            requested=0,
            accepted=0,
            monitor=False,
            permission=True,
            pattern=False,
            hud=False,
        )
        for reason in w.GUIDE_REFUSALS:
            report = w.parse(dict(guide, reason=reason), 4, "guide")
            self.assertEqual(report["reason"], reason)
            self.assertFalse(report["ok"])
            with self.assertRaises(ValueError):
                w.parse(dict(fixture, reason=reason), 4, "doctor")
        with self.assertRaises(ValueError):
            w.parse(dict(guide, reason="window_title:private"), 4, "guide")
