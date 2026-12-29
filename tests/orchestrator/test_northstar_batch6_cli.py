"""Exercise the Batch 6 launcher from a clean working directory."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

CLI = Path(__file__).resolve().parents[2] / "scripts" / "northstar"


class Batch6CLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def cli(self, *args, status=0, stdin=""):
        result = subprocess.run(
            [CLI, *args], cwd=self.root, input=stdin, text=True,
            capture_output=True, timeout=30,
        )
        self.assertEqual(result.returncode, status, result.stderr or result.stdout)
        return result.stdout

    def test_help_and_unknown_subcommands(self):
        help_text = self.cli("help")
        for family in ("briefing", "handoff", "deskdive-pilot"):
            with self.subTest(family=family):
                self.assertIn(f"northstar {family} ", help_text)
                self.cli(family, "unknown", status=2)

    def test_briefing_and_dictation_preview(self):
        doc = self.cli("briefing", "show", "--objective", "Review logs", "--format", "json")
        self.assertEqual(json.loads(doc)["objective"], "Review logs")
        preview = json.loads(self.cli(
            "briefing", "import-dictation", "--stdin", "--json", stdin="Review logs"
        ))
        self.assertTrue(preview["dry_run"])
        self.assertFalse(preview["written"])
        self.assertEqual(list(self.root.iterdir()), [])

    def test_handoff_preview_and_verification(self):
        path = self.root / "packet.json"
        preview = json.loads(self.cli(
            "handoff", "create", "--plan-id", "batch-6",
            "--from-provider", "cursor", "--from-model", "a",
            "--to-provider", "codex", "--to-model", "b", "--task-class", "review",
            "--objective", "Check logs", "--next-action", "Review findings",
            "--output", path, "--json",
        ))
        self.assertFalse(path.exists())
        packet = preview["packet"]
        path.write_text(json.dumps(packet))
        args = ("handoff", "verify", "--path", path)
        self.assertTrue(json.loads(self.cli(*args))["valid"])
        packet["objective"] = "Changed"
        path.write_text(json.dumps(packet))
        self.assertFalse(json.loads(self.cli(*args, status=2))["valid"])

    def test_mcp_check_is_read_only(self):
        path = self.root / "mcp.json"
        memory = dict(command="./scripts/northstar", args=["memory-mcp", "serve"])
        raw = json.dumps({"mcpServers": {"memory": memory}})
        path.write_text(raw)
        self.assertTrue(json.loads(self.cli("handoff", "check-mcp", "--path", path))["valid"])
        self.assertEqual(path.read_text(), raw)

    def test_pilot_prepare_is_offline(self):
        plan = json.loads(self.cli("deskdive-pilot", "prepare", "--format", "json"))
        self.assertEqual(plan["policy"]["max_session_micro_usd"], 0)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_pilot_score_exit_codes(self):
        path = self.root / "evidence.json"
        args = ("deskdive-pilot", "score", "--evidence", path, "--format", "json")
        path.write_text('{"artifact_verified": false}')
        self.assertEqual(json.loads(self.cli(*args))["verdict"], "hold")
        path.write_text('{"token": "forbidden"}')
        self.assertEqual(self.cli(*args, status=2), "")
