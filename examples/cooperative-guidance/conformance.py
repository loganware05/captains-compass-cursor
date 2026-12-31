"""Portable, standard-library-only conformance suite for the bundled fixtures."""

import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import contract as c
import demo


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.definition = c.decode((ROOT / "setup.json").read_bytes())
        self.lines = [
            json.loads(line)
            for line in (ROOT / "setup.jsonl").read_bytes().splitlines()
        ]

    def test_examples(self):
        for name in ("practice", "setup"):
            self.assertTrue(
                c.check(ROOT / (name + ".json"), ROOT / (name + ".jsonl"))["ok"]
            )
        self.assertFalse(c.check(ROOT / "invalid.json")["ok"])
        self.assertFalse(c.check(ROOT / "practice.json", ROOT / "setup.jsonl")["ok"])
        self.assertEqual(demo.setup(), (ROOT / "setup.jsonl").read_bytes())
        demo.setup(cancel=True)
        for events, prompts in json.loads((ROOT / "practice-v1.json").read_bytes()):
            self.assertEqual(demo.practice(events)[0], prompts)

    def test_binding_and_format(self):
        for field, bad in [
            ("app", "other"),
            ("workflow", "other"),
            ("protocol", "cooperative.v1"),
            ("release", "r2"),
            ("session", "a" * 32),
            ("seq", 0),
            ("rev", True),
            ("rev", 99),
            ("ms", -1),
            ("ms", 60000),
            ("ms", 0.0),
            ("step", "checks"),
            ("event", "execute"),
            ("command", "sentinel"),
            ("capabilities", []),
        ]:
            with self.subTest(field=field):
                changed = self.lines.copy()
                changed[4] = dict(changed[4], **{field: bad})
                self.reject(changed)
        for field, bad in [
            ("prompt", "finish"),
            ("seq", True),
            ("rev", False),
            ("session", "0" * 32),
            ("extra", 3),
        ]:
            changed = self.lines.copy()
            changed[3] = dict(changed[3], **{field: bad})
            self.reject(changed)

    def reject(self, frames):
        with self.assertRaises(c.Invalid):
            c.replay(
                self.definition,
                b"".join(json.dumps(f).encode() + b"\n" for f in frames),
            )

    def test_sequence_and_cleanup(self):
        for frames in [
            self.lines[:-1],
            self.lines[:-2],
            self.lines[2:],
            self.lines + self.lines[-2:],
            self.lines[:4] + self.lines[2:],
            self.lines[:2] + self.lines[4:],
            self.lines[:2] + self.lines[3:4] + self.lines[2:3] + self.lines[4:],
        ]:
            self.reject(frames)
        for raw in [
            b"",
            b"{}\r\n{}\n",
            b" " * 512 + b"\n{}\n",
            b"{}\n{}",
            b"[]\n{}\n",
            b'{"seq":0,"seq":0}\n{}\n',
            b"{}\n" * 514,
        ]:
            with self.assertRaises(c.Invalid):
                c.replay(self.definition, raw)

    def test_confirm_then_cancel(self):
        app = demo.Example("setup")
        app.emit("ready")
        app.emit("start")
        for step in app.session.steps:
            app.emit("advance", step)
        app.emit("confirm")
        app.emit("cancel")
        self.assertEqual(app.emit("close"), "cancelled")
        app.transcript()
        with self.assertRaises(c.Invalid):
            app.emit("close")

    def test_correction_revokes_later_steps(self):
        for event, step in [
            ("confirm", None),
            ("advance", "checks"),
            ("invalidate", "settings"),
        ]:
            app = demo.Example("setup")
            app.emit("ready")
            app.emit("start")
            for key in app.session.steps:
                app.emit("advance", key)
            app.emit("invalidate", "settings")
            with self.assertRaises(c.Invalid):
                app.emit(event, step)
            with self.assertRaises(c.Invalid):
                app.emit("advance", "settings")

    def test_teardown_deadline_and_failure(self):
        # Pending confirmation is not success. A supervisor may only close cleanly
        # before the session deadline, and cancellation wins until that point.
        for event, ms in [("close", 60000), ("failed", 1200), ("confirm", 1200)]:
            app = demo.Example("setup")
            app.emit("ready")
            app.emit("start")
            for key in app.session.steps:
                app.emit("advance", key)
            app.emit("confirm")
            with self.assertRaises(c.Invalid):
                app.session.apply(event, app.session.seq, app.session.rev, ms)
        with self.assertRaises(c.Invalid):
            c.replay(
                c.decode((ROOT / "practice.json").read_bytes()),
                (ROOT / "invalid.jsonl").read_bytes(),
            )

    def test_stale_and_expired(self):
        app = demo.Example("setup")
        app.emit("ready")
        app.emit("start")
        for key in app.session.steps:
            app.emit("advance", key)
        with self.assertRaises(c.Invalid):
            app.session.apply("confirm", app.session.seq, app.session.rev - 1, 1000)
        app = demo.Example("setup")
        app.emit("ready")
        app.emit("expire")
        self.assertEqual(app.emit("close"), "cancelled")
        app.transcript()


if __name__ == "__main__":
    unittest.main()
