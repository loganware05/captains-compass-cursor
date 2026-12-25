"""Mission control composition, rendering and filesystem boundaries."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from orchestrator.bridge import mission_control as mc


class MissionControlTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.repo = self.root / "repo"
        self.repo.mkdir()
        (self.repo / "README").write_bytes(b"unchanged")
        self.manifest = self.root / "portfolio.json"
        self.manifest.write_text(
            json.dumps(
                {
                    "repos": [
                        {"id": "alpha", "path": str(self.repo), "requests_codex": True}
                    ]
                }
            )
        )
        self.ledger = self.root / "ledger.json"
        self.ledger.write_text(
            json.dumps(
                {
                    "records": [
                        {
                            "record_id": "r1",
                            "provider": "openai",
                            "model": "test",
                            "task": "review",
                            "merged": True,
                            "conflict_free": True,
                            "first_pass_ci": True,
                        }
                    ]
                }
            )
        )

    def cli(self, *args, success=True):
        result = subprocess.run(
            [sys.executable, "-B", "-m", mc.__name__, "--repo", self.repo, *args],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode == 0, success, result.stderr)
        return result.stdout + result.stderr

    def test_baseline(self):
        report = mc.build_mission_control(self.repo)
        self.assertEqual(report["schema_version"], "northstar.mission_control.v1")
        self.assertEqual(
            report["checklist"], mc.build_action_checklist(report["snapshot"])
        )
        self.assertTrue(report["read_only"])
        for key in (
            "authority_mutation",
            "auto_dispatched",
            "auto_applied",
            "emits_mutating_flags",
        ):
            self.assertIs(report[key], False)
        self.assertEqual(report["attention_required"], bool(report["alerts"]))
        for flag in ("--apply", "--force", "COMPASS_CAPTAIN_APPROVE=1"):
            self.assertNotIn(flag, json.dumps(report))
            with patch.object(
                mc, "build_action_checklist", return_value={"command": flag}
            ):
                with self.assertRaises(AssertionError):
                    mc.build_mission_control(self.repo)

    def test_all_sections(self):
        old = mc.build_bridge_snapshot(self.repo)
        old["alerts"] = ["old_alert"]
        report = mc.build_mission_control(self.repo, previous_snapshot=old)
        self.assertIn("old_alert", report["diff"]["alerts_resolved"])
        previous = self.root / "previous"
        previous.write_text(json.dumps(old))
        args = (
            "--previous",
            previous,
            "--portfolio-manifest",
            self.manifest,
            "--allowed-root",
            self.root,
            "--calibration-ledger",
            self.ledger,
            "--min-samples",
            "1",
            "--codex-weekly-remaining",
            "1",
        )
        data = json.loads(self.cli(*args, "--format", "json"))
        self.assertTrue(data["diff"]["changed"])
        self.assertEqual(data["portfolio"]["repos"][0]["id"], "alpha")
        self.assertEqual(data["calibration"]["summary"]["advisory_groups"], 1)
        self.assertEqual(
            data["alerts"],
            sorted(
                set(data["snapshot"]["alerts"] + data["portfolio"]["portfolio_alerts"])
            ),
        )
        for fmt in ("markdown", "html"):
            output = self.cli(*args, "--format", fmt)
            for value in ("Changes", "alpha", "Observed 1 samples"):
                self.assertIn(value, output)

    def test_optional_errors(self):
        target = self.root / "private-target"
        target.write_text("{")
        link = self.root / "link"
        link.symlink_to(target)
        for path in (target, link, self.root / "missing"):
            output = self.cli(
                "--previous",
                path,
                "--portfolio-manifest",
                path,
                "--calibration-ledger",
                path,
                "--format",
                "json",
            )
            self.assertNotIn(target.name, output)
            data = json.loads(output)
            for alert in (
                "previous_snapshot_error",
                "portfolio_error",
                "calibration_error",
            ):
                self.assertIn(alert, data["alerts"])
            self.assertTrue(data["attention_required"])
            self.assertIsNotNone(data["snapshot"])
        report = mc.build_mission_control(
            self.repo, previous_snapshot=link, calibration_ledger=self.ledger
        )
        self.assertIsNotNone(report["calibration"])

    def test_escape(self):
        report = mc.build_mission_control(self.repo)
        report["alerts"] = [
            "<script>alert(1)</script>[link](javascript:x)|*_`&\"'\n# attack"
        ]
        md = mc.render_mission_control_markdown(report)
        page = mc.render_mission_control_html(report)
        for output in (md, page):
            self.assertNotIn("<script", output)
            self.assertIn("&lt;script&gt;", output)
            self.assertIn("&amp;&quot;&#x27;", output)
        for token in ("[link]", "(javascript:", "|", "\n# attack", "`"):
            self.assertNotIn(token, md)
        self.assertNotIn("<a ", page)
        self.assertIn(
            "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'",
            page,
        )

    def test_stdout_only(self):
        def tree():
            return {
                p: p.read_bytes() if p.is_file() else None for p in self.repo.rglob("*")
            }

        before = tree()
        for fmt in ("json", "markdown", "html"):
            self.assertTrue(self.cli("--format", fmt))
            self.assertEqual(tree(), before)

    def test_atomic_output(self):
        out = self.root / "brief"
        out.write_text("old")
        inode = out.stat().st_ino
        self.assertEqual(self.cli("--format", "json", "--out", out), "")
        self.assertNotEqual(out.stat().st_ino, inode)
        self.assertTrue(json.loads(out.read_text())["read_only"])
        secret = self.root / "secret"
        secret.mkdir()
        target = secret / "target"
        target.write_text("preserve")
        link = self.root / "file-link"
        link.symlink_to(target)
        parent = self.root / "dir-link"
        parent.symlink_to(secret)
        for path in (link, parent / "target", parent / ".." / "brief"):
            self.assertNotIn("secret", self.cli("--out", path, success=False))
        self.assertEqual(target.read_text(), "preserve")
        self.assertTrue(link.is_symlink())

    def test_invalid_arguments(self):
        for flag, value in (
            ("--min-samples", "0"),
            ("--stale-minutes", "0"),
            ("--log-limit", "-1"),
            ("--codex-weekly-remaining", "nan"),
        ):
            self.assertIn("error", self.cli(flag, value, success=False))
