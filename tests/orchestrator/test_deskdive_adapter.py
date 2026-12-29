"""Offline checks with synthetic archives and a fake subprocess boundary."""

import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

try:
    import tomllib
except ImportError:
    tomllib = None

from orchestrator.integrations import deskdive as dd
from orchestrator.integrations.deskdive import cli, manifest, policy


class AdapterTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.file = self.root / "deskdive"
        self.file.write_bytes(b"x" * (2**20 + 1))
        self.target = manifest.DEFAULT_TARGET
        self.link = self.root / "link"
        self.link.symlink_to(self.file)
        parent = self.root / "parent"
        parent.symlink_to(self.root, target_is_directory=True)
        self.unsafe = [
            self.link,
            parent / self.file.name,
            self.root,
            self.root / "missing",
        ]

    def locks(self, result):
        for name in (
            "can_approve_plan",
            "can_merge_pr",
            "can_bypass_confirm",
            "authority_mutation",
        ):
            self.assertIs(result[name], False)

    def test_verification(self):
        self.assertEqual(len(dd.TARGETS), 5)
        result = dd.verify_artifact_sha256(self.file)
        self.locks(result)
        self.assertFalse(result["verified"])
        digest = hashlib.sha256(self.file.read_bytes()).hexdigest()
        self.assertEqual(result["actual_sha256"], digest)
        with patch.object(manifest, "TARGETS", {self.target: digest}):
            self.assertTrue(dd.verify_artifact_sha256(self.file)["verified"])
            self.invoke(0, "verify", "--artifact", str(self.file), "--json")

    def test_refuse_unsafe_archive(self):
        fifo = self.root / "fifo"
        os.mkfifo(fifo)
        for path in [*self.unsafe, fifo]:
            with self.assertRaises(ValueError):
                dd.verify_artifact_sha256(path)
        with self.assertRaises(ValueError):
            dd.verify_artifact_sha256(self.file, target="other")

    def test_policy(self):
        data = dd.build_policy()
        text = dd.render_policy_toml(data)
        self.assertEqual(hashlib.sha256(text.encode()).hexdigest(), data["policy_hash"])
        self.assertEqual(data["task_kind"], "guide")
        self.assertEqual(data["review_policy"], "standard")
        self.assertIs(data["protect_password_managers"], True)
        self.assertEqual(data["max_session_micro_usd"], 0)
        self.assertEqual(data["blocked_apps"], data["excluded_apps"])
        self.assertIn("com.apple.Passwords", data["blocked_apps"])
        for key, value in policy.ROUTING.items():
            self.assertIn(f'{key} = "{value}"', text)
        if tomllib:
            self.assertEqual(
                tomllib.loads(text)["boundaries"]["blocked_apps"], data["blocked_apps"]
            )
        data["review_policy"] = "unattended"
        with self.assertRaises(ValueError):
            dd.render_policy_toml(data)

    def test_native_modes(self):
        for kind, mode in (
            ("guide", "guide"),
            ("plan", "dry_run"),
            ("run", "step_confirm"),
        ):
            native = dd.render_policy_toml(dd.build_policy(task_kind=kind), native=True)
            self.assertIn(f'execution_mode = "{mode}"', native)
            self.assertNotIn("[boundaries]", native)
            if tomllib:
                doc = tomllib.loads(native)
                self.assertEqual(
                    doc["policy"]["denied_apps"], doc["privacy"]["excluded_apps"]
                )
                self.assertEqual(doc["policy"]["denied_actions"], ["open_url"])

    def test_allowlist(self):
        for apps in (
            [],
            ["*"],
            ["org.test\n"],
            ['org.test"'],
            ["org.\x00a"],
            ["com.apple.passwords"],
            "org.test",
        ):
            with self.assertRaises(ValueError):
                dd.build_policy(task_kind="run", strict=True, only_apps=apps)
        for kwargs in (dict(review_policy="unattended"), dict(task_kind="guide\n")):
            with self.assertRaises(ValueError):
                dd.build_policy(**kwargs)
        apps = ["com.sample.B", "com.sample.A"]

        def make(items):
            return dd.build_policy(task_kind="run", strict=True, only_apps=items)

        self.assertEqual(make(apps), make(apps[::-1] + apps))

    def test_hosts(self):
        for host in ("cursor", "codex", "antigravity"):
            key = "mcp_servers" if host == "codex" else "mcpServers"
            self.assertEqual(
                dd.generate_mcp_config(host)[key]["deskdive"],
                dict(command="deskdive", args=["mcp"]),
            )
            config = dd.generate_mcp_config(
                host, binary_path=self.file, config_path=self.file
            )
            self.assertEqual(
                config[key]["deskdive"]["args"], ["mcp", "--config", str(self.file)]
            )
        for path in [
            *self.unsafe,
            "--review-policy unattended",
            "x;echo",
            "/bin/$(whoami)",
        ]:
            for key in ("binary_path", "config_path"):
                with self.assertRaises(ValueError):
                    dd.generate_mcp_config("cursor", **{key: path})
        with self.assertRaises(ValueError):
            dd.generate_mcp_config("unknown")

    def test_preflight(self):
        report = b'{"status":"ok","checks":[{"ok":true,"detail":"token=private"}]}'
        runner = Mock(return_value=subprocess.CompletedProcess([], 0, report, "secret"))
        result = dd.run_preflight("deskdive", runner=runner)
        self.assertTrue(result["ok"])
        self.locks(result)
        self.assertNotIn("private", str(result))
        self.assertEqual(
            [call.args[0] for call in runner.call_args_list],
            [["deskdive", "self-check"], ["deskdive", "doctor", "--json"]],
        )
        for call in runner.call_args_list:
            self.assertIs(call.kwargs["shell"], False)
            self.assertEqual(call.kwargs["timeout"], 15)
        with self.assertRaises(ValueError):
            dd.run_preflight(self.link, runner=runner)
        self.assertEqual(runner.call_count, 2)

    def test_no_live_ci(self):
        with patch.dict(os.environ, CI="true"), patch("subprocess.run") as launch:
            self.invoke(2, "preflight", "--binary", str(self.file))
            launch.assert_not_called()

    def test_diagnostic_failures(self):
        for failure in (
            subprocess.TimeoutExpired("private", 1),
            OSError("private"),
            subprocess.CompletedProcess([], 1, "private"),
        ):
            runner = Mock(side_effect=[failure])
            result = dd.run_preflight("deskdive", runner=runner)
            self.assertFalse(result["ok"])
            self.assertNotIn("private", str(result))
            runner.assert_called_once()
        for output in (
            "private",
            "{}",
            '{"status":"ok","checks":[{"ok":false}]}',
            "x" * 65537,
        ):
            runner = Mock(return_value=subprocess.CompletedProcess([], 0, output))
            self.assertFalse(dd.run_preflight("deskdive", runner=runner)["ok"])

    def test_evidence(self):
        args = dict(
            target=self.target,
            artifact_verified=True,
            task_kind="guide",
            policy_hash=dd.build_policy()["policy_hash"],
            tool_call_count=0,
            stop_invoked=False,
        )
        dd.locked_deskdive_fields()["authority_mutation"] = True
        self.locks(dd.build_evidence_record(**args))
        for key in (
            "screenshot image frame pixels typed_text clipboard prompt password api_key token secret authorization cookie typedText"
        ).split():
            with self.assertRaisesRegex(ValueError, "forbidden"):
                dd.build_evidence_record(**args, metadata=[{key: "private"}])
        for override in (
            dict(timestamp="Bearer private"),
            dict(policy_hash="sk-private"),
            dict(can_merge_pr=True),
            dict(tool_call_count=True),
            dict(stop_invoked=1),
        ):
            with self.assertRaises(ValueError):
                dd.build_evidence_record(**{**args, **override})

    def invoke(self, code, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            self.assertEqual(cli.main(list(argv)), code)
        self.assertNotIn("private", out.getvalue())
        return out.getvalue()

    def test_cli(self):
        self.invoke(2, "verify", "--artifact", str(self.file))
        self.invoke(2, "policy", "--task-kind", "run", "--strict")
        self.invoke(2, "config", "--host", "private")
        self.invoke(2, "preflight", "--binary", str(self.link))
        self.assertIn("execution_mode", self.invoke(0, "policy", "--native"))
        self.assertIn(
            "policy_hash", json.loads(self.invoke(0, "policy", "--format", "json"))
        )
        self.assertIn(
            "[mcp_servers.deskdive]", self.invoke(0, "config", "--host", "codex")
        )
        with patch.object(cli, "run_preflight", return_value={"ok": True}):
            self.invoke(0, "preflight", "--binary", "deskdive", "--json")
