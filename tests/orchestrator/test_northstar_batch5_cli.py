"""Batch 5 launcher and ADR retrieval regressions (#471)."""

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from orchestrator.cognitive.decisions import load_decision_entries

ROOT = Path(__file__).resolve().parents[2]
CLI = ROOT / "scripts" / "northstar"
LEDGER = ROOT / "tests/fixtures/calibration/northstar-2027-batches.json"


class Batch5CLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def cli(self, *args, status=0, stdin=""):
        result = subprocess.run(
            [CLI, *args], cwd=self.root, input=stdin, text=True,
            capture_output=True, timeout=30, env={**os.environ, "CI": "1"},
        )
        self.assertEqual(result.returncode, status, result.stderr or result.stdout)
        return result.stdout

    def test_help_and_invalid_commands(self):
        help_text = self.cli("help")
        for family in ("memory-mcp", "models", "deskdive"):
            with self.subTest(family=family):
                self.assertIn(f"northstar {family} ", help_text)
                self.assertIn("usage:", self.cli(family, "--help"))
                self.cli(family, "unknown", status=2)
                self.cli(family, status=2)

    def test_stdio_version(self):
        request = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
                   "params": {"protocolVersion": "2025-06-18"}}
        response = self.cli("memory-mcp", "serve", stdin=json.dumps(request) + "\n")
        result = json.loads(response)["result"]
        self.assertEqual(result["protocolVersion"], "2025-06-18")
        self.assertTrue(result["serverInfo"]["version"])

    def test_export_dry_run_and_returned_error_status(self):
        repo = self.root / "repo"
        repo.mkdir()
        args = ("memory-mcp", "export-obsidian", "--repo", repo, "--output-dir")
        mirror = self.root / "mirror"
        report = json.loads(self.cli(*args, mirror, "--json"))
        self.assertTrue(report["dry_run"])
        self.assertFalse(report["written"])
        self.assertFalse(mirror.exists())
        # Valid argv triggers main's returned 2 after parsing.
        self.cli(*args, repo / "unsafe", status=2)

    def test_read_only_models(self):
        ledger = self.root / "ledger.json"
        original = LEDGER.read_bytes()
        ledger.write_bytes(original)
        catalog = json.loads(self.cli("models", "list", "--json"))
        self.assertGreater(catalog["count"], 0)
        comparison = json.loads(self.cli(
            "models", "compare", "--ledger", ledger, "--task-class", "execution-registry",
            "--primary", "claude-opus-5-6", "--challenger", "gemini-helium", "--json",
        ))
        for result in (catalog, comparison):
            for key in ("authority_mutation", "auto_promote", "auto_substituted_provider"):
                self.assertIs(result[key], False)
        self.assertEqual(ledger.read_bytes(), original)

    def test_deskdive_defaults_and_offline_checks(self):
        policy = json.loads(self.cli("deskdive", "policy", "--format", "json"))
        self.assertEqual(policy["task_kind"], "guide")
        self.assertEqual(policy["max_session_micro_usd"], 0)
        self.assertTrue(policy["protect_password_managers"])
        config = json.loads(self.cli("deskdive", "config", "--host", "codex", "--json"))
        self.assertEqual(config["mcp_servers"]["deskdive"]["args"], ["mcp"])
        report = json.loads(self.cli(
            "deskdive", "verify", "--artifact", LEDGER, "--json", status=2,
        ))
        self.assertEqual(report["version"], "v0.5.2")
        self.assertFalse(report["verified"])
        self.cli("deskdive", "preflight", "--binary", "deskdive", status=2)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_decision_headings(self):
        (self.root / "DECISIONS.md").write_text(
            "## ADR-100: Title\nLegacy\n## ADR-131 · Title: detail\nRecent\n"
            "## ADR-132 — Title\n## ADR-133 – Title\n## ADR-134 - Title\n",
            encoding="utf-8",
        )
        entries = load_decision_entries(self.root)
        self.assertEqual([e["adr_id"] for e in entries],
                         ["adr-100", "adr-131", "adr-132", "adr-133", "adr-134"])
        self.assertEqual(entries[0]["body"], "Legacy")
        self.assertEqual(entries[1]["title"], "ADR-131 · Title: detail")
        self.assertEqual(entries[1]["summary"], "Recent")
