"""Offline tests for provider-neutral handoffs."""

import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest.mock import patch

from orchestrator.handoff import (
    build_handoff_packet,
    locked_handoff_fields,
    verify_handoff_packet,
    verify_mcp_config,
    write_handoff_packet,
)
from orchestrator.handoff.cli import main
from orchestrator.kernel.authority import revision_hash

FIELDS = dict(
    plan_id="batch-6",
    from_provider="cursor",
    from_model="a",
    to_provider="codex",
    to_model="b",
    task_class="review",
    objective="Check logs",
    next_action="Review findings",
)
MEMORY = dict(command="./scripts/northstar", args=["memory-mcp", "serve"])


class CrewHandoff(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.path = self.root / "packet.json"
        self.packet = build_handoff_packet(**FIELDS)

    def test_round_trip(self):
        packet = json.loads(json.dumps(self.packet))
        digest = packet.pop("packet_digest")
        raw = json.dumps(packet, sort_keys=True, separators=(",", ":"))
        self.assertEqual(digest, hashlib.sha256(raw.encode()).hexdigest())
        self.assertTrue(verify_handoff_packet(self.packet)["valid"])
        self.assertIsNot(locked_handoff_fields(), locked_handoff_fields())

    def test_plan(self):
        text = "- Plan ID: batch-6\n- Status: APPROVED\n"
        self.path.write_text(text)
        packet = build_handoff_packet(**FIELDS, plan=self.path)
        self.assertEqual(packet["plan_revision"], revision_hash(text))
        for key in ("expected_plan_id", "expected_revision"):
            self.assertFalse(verify_handoff_packet(packet, **{key: "other"})["valid"])
        with self.assertRaises(ValueError):
            build_handoff_packet(**FIELDS, plan=self.path, plan_revision="wrong")

    def test_tamper(self):
        self.assertFalse(
            verify_handoff_packet(dict(self.packet, objective="new"))["digest_match"]
        )
        for key, val in locked_handoff_fields().items():
            missing = self.packet.copy()
            del missing[key]
            self.assertFalse(verify_handoff_packet(missing)["valid"])
            self.assertFalse(
                verify_handoff_packet(dict(self.packet, **{key: int(val)}))["valid"]
            )
        for extra in (
            dict(token="hidden"),
            dict(memory_refs=[{"api_key": "hidden"}]),
            dict(approved_for_execution=True),
            dict(next_action="Bearer hidden"),
        ):
            packet = {**self.packet, **extra}
            del packet["packet_digest"]
            raw = json.dumps(packet, sort_keys=True, separators=(",", ":"))
            packet["packet_digest"] = hashlib.sha256(raw.encode()).hexdigest()
            result = verify_handoff_packet(packet)
            self.assertFalse(result["valid"])
            self.assertNotIn("hidden", str(result))

    def test_invalid_content(self):
        for value in (
            "sk-test",
            "gho_example",
            "api_key=x",
            "Bearer x",
            "a\nb",
            "a\x00",
            "x\u202e",
            {"cookie": "hidden"},
        ):
            with self.assertRaises(ValueError):
                build_handoff_packet(**FIELDS, open_risks=[value])
        for key in ("plan_id", "from_model", "task_class"):
            with self.assertRaises(ValueError):
                build_handoff_packet(**{**FIELDS, key: "bad id"})

    def test_atomic_write(self):
        result = write_handoff_packet(self.packet, self.path)
        self.assertTrue(result["dry_run"])
        self.assertFalse(result["written"])
        self.assertEqual(list(self.root.iterdir()), [])
        self.path.write_text("old")
        with patch("orchestrator.handoff.packet.os.replace", side_effect=OSError):
            with self.assertRaises(OSError):
                write_handoff_packet(self.packet, self.path, apply=True)
        self.assertEqual(self.path.read_text(), "old")
        self.assertEqual(list(self.root.iterdir()), [self.path])
        write_handoff_packet(self.packet, self.path, apply=True)
        self.assertEqual(json.loads(self.path.read_text()), self.packet)

    def test_links(self):
        self.path.write_text(json.dumps({"mcpServers": {"memory": MEMORY}}))
        link = self.root / "link"
        link.symlink_to(self.path)
        parent = self.root / "parent"
        parent.symlink_to(self.root)
        for path in (link, parent / self.path.name):
            for apply in (True, False):
                with self.assertRaises((ValueError, OSError)):
                    write_handoff_packet(self.packet, path, apply=apply)
            self.assertFalse(verify_mcp_config(path)["valid"])
            self.run_cli(2, "verify", "--path", str(path))

    def test_hosts(self):
        for host in ("cursor", "antigravity", "codex"):
            for extra, code in [
                (
                    dict(
                        command="deskdive", args=["mcp"], env={"API_KEY": "${env:KEY}"}
                    ),
                    None,
                ),
                (
                    dict(
                        command="deskdive",
                        args=["mcp", "--review-policy", "unattended"],
                    ),
                    "unattended",
                ),
                (dict(command="bash", args=["-c", "echo hello"]), "shell_wrapper"),
                (dict(command="cmd", args=["/c", "echo hello"]), "shell_wrapper"),
                (dict(url="https://example.org/sse"), "remote_url"),
                (dict(command="tool", env={"TOKEN": "hidden"}), "plaintext_secret"),
                (
                    dict(
                        url="http://localhost/sse", headers={"Authorization": "hidden"}
                    ),
                    "plaintext_secret",
                ),
            ]:
                with self.subTest(host=host, code=code):
                    servers = dict(memory=MEMORY, deskdive=extra)
                    if host == "codex":
                        raw = ""
                        for name, entry in servers.items():
                            raw += f"[mcp_servers.{name}]\n"
                            for k, v in entry.items():
                                if isinstance(v, dict):
                                    for a, b in v.items():
                                        raw += f"{k}.{a} = {json.dumps(b)}\n"
                                else:
                                    raw += f"{k} = {json.dumps(v)}\n"
                    else:
                        raw = json.dumps(dict(mcpServers=servers))
                    self.path.write_text(raw)
                    result = verify_mcp_config(self.path, host=host)
                    self.assertEqual(self.path.read_text(), raw)
                    self.assertTrue(result["has_memory_mcp"])
                    self.assertEqual(result["valid"], code is None)
                    if code:
                        self.assertIn(
                            dict(code=code, severity="error"), result["findings"]
                        )
                    else:
                        self.assertTrue(result["has_deskdive"])
                    self.assertNotIn("hidden", str(result))

    def run_cli(self, status, *args):
        output = io.StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            self.assertEqual(main([*args, "--json"]), status, output.getvalue())
        self.assertNotIn("hidden", output.getvalue())

    def test_cli(self):
        args = ["create"]
        for key, value in FIELDS.items():
            args.extend(["--" + key.replace("_", "-"), value])
        path = str(self.path)
        self.run_cli(2, *args, "--apply")
        self.run_cli(0, *args, "--output", path)
        self.assertFalse(self.path.exists())
        self.run_cli(0, *args, "--output", path, "--apply")
        self.run_cli(0, "verify", "--path", path)
        self.path.write_text(self.path.read_text().replace("Check logs", "changed"))
        self.run_cli(2, "verify", "--path", path)
        self.run_cli(2, "check-mcp", "--path", path)
        self.path.write_text(json.dumps(dict(mcpServers=dict(memory=MEMORY))))
        self.run_cli(0, "check-mcp", "--path", path)
        self.run_cli(2, *args, "--risk", "password=hidden")
