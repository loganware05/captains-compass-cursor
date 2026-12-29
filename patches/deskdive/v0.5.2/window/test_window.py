"""Offline checks. Never launch an application or request a frame."""
from contextlib import redirect_stdout
import io
from pathlib import Path
import unittest
from unittest.mock import patch

import trial


class WindowTests(unittest.TestCase):
    def test_source_boundary(self):
        root = Path(__file__).parent
        code = "\n".join((root / f).read_text() for f in ("Window.swift", "Main.swift", "Identity.c"))
        self.assertEqual(code.count("SCContentFilter("), 1)
        self.assertIn("SCContentFilter(desktopIndependentWindow: window)", code)
        self.assertEqual(code.count("SCScreenshotManager.captureImage("), 1)
        for setting in ("showsCursor", "showMouseClicks", "includeChildWindows",
                        "capturesAudio", "captureMicrophone"):
            self.assertIn(f"config.{setting}=false", code)
        for forbidden in ("CGDisplayCreateImage", "CGWindowList", "CGEventPost", "CGEventTap",
                          "AXUIElement", "SCStream(", "captureScreenshot(", "dd_screenshots",
                          "excludingWindows:", "includingApplications:", "CGWarpMouseCursorPosition"):
            self.assertNotIn(forbidden, code)

    def test_runner_denies_arbitrary_sources_before_launch(self):
        with patch("trial.subprocess.run") as launch:
            with self.assertRaises(SystemExit):
                trial.run(Path("other"), "", "doctor")
            with self.assertRaises(SystemExit):
                trial.run(Path("WindowGuide481"), "", "doctor", "terminal")
            launch.assert_not_called()

    def test_report(self):
        good = dict(source="window", reason="ok", permission=True, requested=2,
                    accepted=2, hud=True, monitor=True, pattern=True)
        with redirect_stdout(io.StringIO()) as out:
            self.assertTrue(trial.inspect(dict(good, secret="sensitive"), "self-check"))
            self.assertFalse(trial.inspect(good, "doctor"))
            for key in ("permission", "hud", "monitor", "pattern"):
                self.assertFalse(trial.inspect(dict(good, **{key: False}), "self-check"))
                with self.assertRaises(SystemExit):
                    trial.inspect(dict(good, **{key: 1}), "self-check")
            for key, value in (("reason", "sensitive"), ("source", "display"), ("accepted", 3)):
                with self.assertRaises(SystemExit):
                    trial.inspect(dict(good, **{key: value}), "self-check")
            self.assertNotIn("sensitive", out.getvalue())


if __name__ == "__main__":
    unittest.main()
