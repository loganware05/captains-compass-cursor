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
            source="window", requested=2, accepted=2, confirmed=True, reason="ok"
        )
        self.assertTrue(w.parse(guide, 0, "guide")["confirmed"])
        for change in (
            dict(confirmed=False),
            dict(confirmed=1),
            dict(requested=1, accepted=1),
            dict(requested=3, accepted=3),
            dict(requested=121),
            dict(reason="private"),
        ):
            with self.assertRaises(ValueError):
                w.parse(dict(guide, **change), 0, "guide")
        stopped = dict(guide, reason="stopped", confirmed=False)
        self.assertFalse(w.parse(stopped, 4, "guide")["ok"])
        for n in (0, 1, 2):
            for m in range(max(0, n - 1), n + 1):
                self.assertFalse(
                    w.parse(dict(stopped, requested=n, accepted=m), 4, "guide")["ok"]
                )
        with self.assertRaises(ValueError):
            w.parse(dict(stopped, requested=3), 4, "guide")
        with self.assertRaises(ValueError):
            w.parse(dict(stopped, requested=2, accepted=0), 4, "guide")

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

        job_path = None

        def ctl(argv, **opts):
            nonlocal job_path
            calls.append(argv[1])
            if argv[1] == "bootstrap":
                job_path = argv[-1]
                job = plistlib.loads(Path(argv[-1]).read_bytes())
                args = job["ProgramArguments"]
                self.assertEqual(args[:2], ["/usr/bin/env", "-i"])
                self.assertIn("NS_GUIDE_PARENT=" + str(os.getpid()), args)
                self.assertNotIn("GUIDE_FIXTURE=clean", args)
                self.assertIn(w.SANDBOX, args)
                Path(job["StandardOutPath"]).write_bytes(report)
            if argv[1] == "bootout":
                job_path = None
            elif job_path is None:
                raise subprocess.CalledProcessError(113, argv)
            return SimpleNamespace(
                stdout=f"path = {job_path}\nlast exit code = 0\n".encode()
            )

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
            self.assertEqual(w.launch(binary, "guide")["reason"], "verification_failed")
            self.assertEqual(
                calls, ["bootstrap", "print", "print", "bootout", "print"] * 2
            )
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

    @unittest.skipUnless(os.name == "posix", "launchd protocol")
    @patch("time.sleep")
    def test_registration_and_removal_faults(self, _):
        for case, reason, removals in [
            ("lost", "timeout", 1),
            ("delayed", "timeout", 1),
            ("monitor", "monitor_failed", 1),
            ("slow_removal", "missing_report", 2),
            ("rejected", "launch_failed", 0),
            ("foreign", "cleanup_failed", 0),
            ("denied", "cleanup_failed", 0),
            ("signal", "helper_signaled", 1),
            ("missing", "missing_report", 1),
            ("lost_removal", "missing_report", 1),
            ("retry", "missing_report", 2),
            ("stuck", "cleanup_failed", 2),
        ]:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                path = None
                service = None
                prints = removed = 0

                def ctl(argv, **kwargs):
                    nonlocal path, service, prints, removed
                    if argv[1] == "bootstrap":
                        path = argv[-1]
                        service = (
                            argv[2] + "/local.northstar.window." + path.parent.name
                        )
                        if case == "rejected":
                            path = None
                            raise subprocess.CalledProcessError(5, argv)
                        if case in ("lost", "delayed", "foreign", "denied"):
                            raise subprocess.TimeoutExpired(argv, 4)
                    else:
                        self.assertEqual(argv[2], service)
                        if argv[1] == "print":
                            prints += 1
                            if case == "monitor" and prints == 1:
                                raise subprocess.CalledProcessError(5, argv)
                            if case == "slow_removal" and removed == 2 and prints >= 6:
                                path = None
                            if case == "denied":
                                raise subprocess.CalledProcessError(1, argv)
                            if not path or (case == "delayed" and prints <= 8):
                                raise subprocess.CalledProcessError(113, argv)
                            owner = "/foreign" if case == "foreign" else str(path)
                            state = (
                                "last terminating signal = Killed: 9"
                                if case == "signal"
                                else "last exit code = 4"
                            )
                            return SimpleNamespace(
                                stdout=f"\tpath = {owner}\n\t{state}\n".encode()
                            )
                        self.assertEqual(argv[1], "bootout")
                        removed += 1
                        if case in ("stuck", "slow_removal") or (
                            case == "retry" and removed == 1
                        ):
                            raise subprocess.CalledProcessError(5, argv)
                        path = None
                        if case == "lost_removal":
                            raise subprocess.TimeoutExpired(argv, 4)
                    return SimpleNamespace(stdout=b"")

                with patch.object(subprocess, "run", side_effect=ctl):
                    report = w.launch(Path(tmp) / w.GUIDE, "guide")
                self.assertFalse(report["ok"])
                self.assertEqual(report["reason"], reason)
                self.assertEqual(removed, removals)
                if case == "stuck":
                    self.assertEqual(report["session_reason"], "missing_report")
                self.assertEqual(list(Path(tmp).iterdir()), [])

    @unittest.skipUnless(os.name == "posix", "launchd protocol")
    def test_interrupt_propagates_even_if_cleanup_uncertain(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(
            subprocess, "run", side_effect=KeyboardInterrupt
        ), patch.object(w, "_cleanup", return_value=False) as cleanup:
            with self.assertRaises(KeyboardInterrupt):
                w.launch(Path(tmp) / w.GUIDE, "guide")
            cleanup.assert_called_once()
