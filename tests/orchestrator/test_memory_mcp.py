"""Memory MCP server, Obsidian mirror and CLI (#465)."""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from orchestrator.attempts.store import write_attempt
from orchestrator.memory_mcp import (
    MemoryMcpError,
    call_tool,
    contains_secret,
    export_obsidian_mirror,
    locked_memory_fields,
    redact_text,
    serve,
)
from orchestrator.memory_mcp.cli import main

ROOT = Path(__file__).resolve().parents[2]
LOCKS = {
    "approved_for_execution": False,
    "authority_mutation": False,
    "non_authoritative_reference": True,
}
GATES = {"COMPASS_BRAIN_ENABLED": "1", "COMPASS_SESSION_MEMORY_ENABLED": "1"}
NOTE = {"title": "Cache fix", "summary": "Fixed the cache", "body": "Full cache details"}
FAKE_SECRET = "hunter2-value"
TOOLS = {
    "northstar_memory_brief",
    "northstar_memory_search",
    "northstar_memory_show",
    "northstar_memory_timeline",
    "northstar_bridge_status",
    "northstar_attempts_list",
    "northstar_memory_record",
}


def tree(root: Path) -> dict[str, bytes]:
    return {
        str(path.relative_to(root)): path.read_bytes() if path.is_file() else b"<dir>"
        for path in sorted(root.rglob("*"))
    }


def attempt(attempt_id: str, created_at: str, **extra: str) -> dict:
    return {
        "attempt_id": attempt_id,
        "created_at": created_at,
        "problem_id": "cache",
        "problem_hypothesis": "stale key",
        "candidate_change": "new key",
        "rationale": "evidence",
        "prediction": "fewer misses",
        "observed_outcome": "fewer misses",
        "disposition": "retain",
        **extra,
    }


class MemoryMcpCase(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.repo = self.base / "repo"
        self.vault = self.base / "vault"
        self.repo.mkdir()
        (self.repo / "VERSION").write_text("1.0.0\n", encoding="utf-8")
        (self.repo / "IMPLEMENTATION_PLAN.md").write_text(
            "# Demo Plan\n\n- Plan ID: demo-plan\n- Status: **APPROVED**\n", encoding="utf-8"
        )
        (self.repo / "DECISIONS.md").write_text(
            "# Decisions\n\n## ADR-2 · Use a cache (#7)\n\nBody.\n\n"
            "## ADR-1: Start [[Elsewhere]] <b>small</b>\n\nBody.\n",
            encoding="utf-8",
        )
        environment = {k: v for k, v in os.environ.items() if not k.startswith("COMPASS_")}
        patcher = mock.patch.dict(os.environ, environment, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def enable(self) -> None:
        os.environ.update(GATES)

    def ok(self, name: str, **arguments: object) -> dict:
        payload, is_error = call_tool(self.repo, name, arguments)
        self.assertFalse(is_error, payload)
        self.assertLessEqual(LOCKS.items(), payload.items())
        return payload

    def fails(self, code: str, name: str, **arguments: object) -> dict:
        with contextlib.redirect_stderr(io.StringIO()):
            payload, is_error = call_tool(self.repo, name, arguments)
        self.assertTrue(is_error, payload)
        self.assertEqual(payload["error"], code)
        self.assertLessEqual(LOCKS.items(), payload.items())
        return payload

    def exchange(self, *messages: object) -> list[dict]:
        lines = [m if isinstance(m, str) else json.dumps(m) for m in messages]
        output = io.StringIO()
        serve(self.repo, stdin=io.StringIO("\n".join(lines) + "\n"), stdout=output)
        return [json.loads(line) for line in output.getvalue().splitlines()]


def request(method: str, request_id: object = 1, **params: object) -> dict:
    return {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params}


class ProtocolTests(MemoryMcpCase):
    def test_handshake_list_and_ping(self) -> None:
        initialized = {"jsonrpc": "2.0", "method": "notifications/initialized"}
        replies = self.exchange(
            request("initialize", protocolVersion="2025-06-18"),
            initialized,
            "",
            request("tools/list", "list"),
            request("ping", 3),
        )
        self.assertEqual([reply["id"] for reply in replies], [1, "list", 3])
        self.assertEqual(replies[0]["result"]["protocolVersion"], "2025-06-18")
        self.assertIn("tools", replies[0]["result"]["capabilities"])
        tools = {tool["name"]: tool for tool in replies[1]["result"]["tools"]}
        self.assertEqual(set(tools), TOOLS)
        writers = {n for n, t in tools.items() if not t["annotations"]["readOnlyHint"]}
        self.assertEqual(writers, {"northstar_memory_record"})
        self.assertEqual(replies[2]["result"], {})

    def test_unsupported_version_gets_a_supported_one(self) -> None:
        for version in ("1999-01-01", ["x"], None):
            reply = self.exchange(request("initialize", protocolVersion=version))[0]
            self.assertEqual(reply["result"]["protocolVersion"], "2025-11-25")

    def test_errors_keep_the_server_running(self) -> None:
        cases = [
            ("{bad json", -32700, None),
            ('{"id": NaN}', -32700, None),
            ("[" * 100_000, -32700, None),
            ([], -32600, None),
            ({"jsonrpc": "1.0", "id": 4, "method": "ping"}, -32600, 4),
            ({"jsonrpc": "2.0", "id": None, "method": "ping"}, -32600, None),
            ({"jsonrpc": "2.0", "id": True, "method": "ping"}, -32600, None),
            ({"jsonrpc": "2.0", "id": 5, "method": "ping", "params": []}, -32602, 5),
            (request("resources/list", 6), -32601, 6),
            (request("tools/call", 7, name="nope"), -32602, 7),
            (request("tools/call", 8, name=["nope"]), -32602, 8),
        ]
        replies = self.exchange(*(case[0] for case in cases), request("ping", 99))
        got = [(reply["error"]["code"], reply["id"]) for reply in replies[:-1]]
        self.assertEqual(got, [(code, request_id) for _, code, request_id in cases])
        self.assertEqual(replies[-1]["id"], 99)

    def test_oversized_line_is_drained(self) -> None:
        with mock.patch("orchestrator.memory_mcp.server.MAX_LINE_CHARS", 100):
            replies = self.exchange("x" * 950, request("ping", 2))
        self.assertEqual(replies[0]["error"]["code"], -32600)
        self.assertEqual(replies[1]["id"], 2)

    def test_tool_result_shape_and_no_tracebacks(self) -> None:
        call = request("tools/call", name="northstar_bridge_status")
        result = self.exchange(call)[0]["result"]
        self.assertFalse(result["isError"])
        self.assertEqual(json.loads(result["content"][0]["text"]), result["structuredContent"])

        failure = RuntimeError(f"{self.repo} password={FAKE_SECRET}")
        target = "orchestrator.memory_mcp.server.build_bridge_snapshot"
        errors = io.StringIO()
        with mock.patch(target, side_effect=failure), contextlib.redirect_stderr(errors):
            result = self.exchange(call)[0]["result"]
        self.assertTrue(result["isError"])
        self.assertEqual(result["structuredContent"]["error"], "tool_failed")
        for text in (json.dumps(result), errors.getvalue()):
            self.assertNotIn(FAKE_SECRET, text)
            self.assertNotIn(str(self.repo), text)

    def test_helper_prints_do_not_corrupt_stdout(self) -> None:
        def noisy(*_: object, **__: object) -> dict:
            print("noise")
            return {}

        target = "orchestrator.memory_mcp.server.build_bridge_snapshot"
        with mock.patch(target, noisy), contextlib.redirect_stderr(io.StringIO()):
            replies = self.exchange(request("tools/call", name="northstar_bridge_status"))
        self.assertEqual(len(replies), 1)

    def test_real_stdio_process(self) -> None:
        process = subprocess.run(
            [sys.executable, "-B", "-m", "orchestrator.memory_mcp.cli", "serve", "--repo", self.repo],
            input=json.dumps(request("tools/list")) + "\n",
            capture_output=True,
            text=True,
            cwd=self.base,
            env={**os.environ, "PYTHONPATH": str(ROOT)},
            timeout=60,
        )
        self.assertEqual((process.returncode, process.stderr), (0, ""))
        self.assertEqual(len(json.loads(process.stdout)["result"]["tools"]), len(TOOLS))


class ToolTests(MemoryMcpCase):
    def test_locked_fields_are_fresh(self) -> None:
        first = locked_memory_fields()
        first["authority_mutation"] = True
        self.assertEqual(locked_memory_fields(), LOCKS)

    def test_gates_fail_cleanly_and_write_nothing(self) -> None:
        before = tree(self.repo)
        session_calls = {
            "northstar_memory_search": {"query": "cache"},
            "northstar_memory_show": {"observation_id": "obs-1"},
            "northstar_memory_timeline": {},
            "northstar_memory_record": NOTE,
        }
        self.assertEqual(
            self.fails("gate_disabled", "northstar_memory_brief")["required_env"],
            ["COMPASS_BRAIN_ENABLED"],
        )
        for environment in ({}, {"COMPASS_BRAIN_ENABLED": "1"}, {"COMPASS_SESSION_MEMORY_ENABLED": "1"}):
            with mock.patch.dict(os.environ, environment):
                for name, arguments in session_calls.items():
                    with self.subTest(name=name, environment=environment):
                        payload = self.fails("gate_disabled", name, **arguments)
                        self.assertEqual(payload["required_env"], list(GATES))
        self.assertEqual(tree(self.repo), before)

    def test_record_search_show_timeline(self) -> None:
        self.enable()
        canonical = tree(self.repo)
        recorded = self.ok("northstar_memory_record", **NOTE, keywords=["cache"], issue="#465")
        observation_id = recorded["observation_id"]
        self.assertTrue((self.repo / recorded["path"]).is_file())
        after = tree(self.repo)
        self.assertEqual({name: after[name] for name in canonical}, canonical)

        found = self.ok("northstar_memory_search", query="cache", limit=1)["results"]
        self.assertEqual([item["observation_id"] for item in found], [observation_id])
        self.assertNotIn("body", found[0])
        shown = self.ok("northstar_memory_show", observation_id=observation_id)["observation"]
        self.assertEqual((shown["body"], shown["issue"]), (NOTE["body"], "#465"))
        self.assertEqual(len(self.ok("northstar_memory_timeline")["results"]), 1)

        second = self.ok("northstar_memory_record", **NOTE)
        self.assertNotEqual(second["observation_id"], observation_id)
        self.assertEqual(len(self.ok("northstar_memory_timeline", limit=1)["results"]), 1)
        self.assertEqual(tree(self.repo)[recorded["path"]], after[recorded["path"]])

    def test_record_rejects_secrets_in_every_text_field(self) -> None:
        self.enable()
        before = tree(self.repo)
        words = ("api_key", "token", "password", "secret", "authorization", "cookie")
        for word in words:
            payload = self.fails(
                "secret_rejected",
                "northstar_memory_record",
                **{**NOTE, "body": f"{word}: {FAKE_SECRET}"},
            )
            self.assertNotIn(FAKE_SECRET, json.dumps(payload))
        for field in ("title", "summary", "body", "model", "notes"):
            arguments = {**NOTE, field: f'{{"api_key": "{FAKE_SECRET}"}}'}
            self.fails("secret_rejected", "northstar_memory_record", **arguments)
        self.fails("secret_rejected", "northstar_memory_record", **NOTE, keywords=["token=abc"])
        self.assertEqual(tree(self.repo), before)

    def test_secret_patterns(self) -> None:
        for text in (
            "Authorization: Bearer abc.def.ghi",
            "Bearer abcdefghijkl",
            "ghp_" + "a" * 30,
            "sk-" + "a" * 30,
            "AKIA" + "A" * 16,
            "-----BEGIN PRIVATE KEY-----\nabc\n-----END PRIVATE KEY-----",
            "https://user:pass@example.com",
        ):
            with self.subTest(text=text):
                self.assertTrue(contains_secret(text))
                self.assertFalse(contains_secret(redact_text(text)[0]))
        self.assertNotIn("abc", redact_text("Authorization: Bearer abc.def.ghi")[0])
        self.assertFalse(contains_secret("Use fewer tokens and rotate the password often"))

    def test_brief(self) -> None:
        self.enable()
        self.ok("northstar_memory_record", **NOTE)
        write_attempt(self.repo, attempt("attempt-a", "2026-12-01T00:00:00Z"))
        before = tree(self.repo)
        plain = self.ok("northstar_memory_brief", query="start small")
        self.assertEqual(plain["decision_links"][0]["adr_id"], "adr-1")
        self.assertNotIn("bridge", plain)
        full = self.ok(
            "northstar_memory_brief",
            query="cache",
            include_bridge=True,
            include_session_memory=True,
            include_attempts=True,
        )
        self.assertEqual(full["bridge"]["plan"]["plan_id"], "demo-plan")
        self.assertEqual({hit["kind"] for hit in full["hits"]}, {"session_observation", "attempt"})
        self.ok("northstar_memory_brief")
        self.assertEqual(tree(self.repo), before)

    def test_bridge_and_attempts_are_ungated_and_read_only(self) -> None:
        self.assertEqual(self.ok("northstar_attempts_list")["attempts"], [])
        write_attempt(self.repo, attempt("attempt-old", "2026-12-01T00:00:00Z"))
        write_attempt(
            self.repo,
            attempt("attempt-new", "2026-12-02T00:00:00Z", notes=f"password: {FAKE_SECRET}"),
        )
        before = tree(self.repo)
        listed = self.ok("northstar_attempts_list", limit=1)
        self.assertEqual([item["attempt_id"] for item in listed["attempts"]], ["attempt-new"])
        self.assertEqual((listed["count"], listed["total"]), (1, 2))
        self.assertNotIn(FAKE_SECRET, json.dumps(listed))
        status = self.ok("northstar_bridge_status", stale_minutes=5, log_limit=0)
        self.assertEqual(status["plan"]["state"], "APPROVED")
        self.assertEqual(tree(self.repo), before)

    def test_invalid_arguments(self) -> None:
        self.enable()
        cases = [
            ("northstar_memory_search", {}),
            ("northstar_memory_search", {"query": "  "}),
            ("northstar_memory_search", {"query": "x", "limit": 0}),
            ("northstar_memory_search", {"query": "x", "limit": True}),
            ("northstar_memory_timeline", {"limit": "5"}),
            ("northstar_memory_timeline", {"repo_root": "/"}),
            ("northstar_bridge_status", {"stale_minutes": 0}),
            ("northstar_bridge_status", {"log_limit": -1}),
            ("northstar_memory_brief", {"include_bridge": 1}),
            ("northstar_memory_record", {**NOTE, "observation_id": "obs-1"}),
            ("northstar_memory_record", {**NOTE, "approved_for_execution": True}),
            ("northstar_memory_record", {**NOTE, "issue": "465"}),
            ("northstar_memory_record", {**NOTE, "keywords": [1]}),
            ("northstar_memory_record", {**NOTE, "title": "x" * 201}),
        ]
        for name, arguments in cases:
            with self.subTest(name=name, arguments=arguments):
                self.fails("invalid_arguments", name, **arguments)
        self.assertEqual(call_tool(self.repo, "northstar_attempts_list", [])[0]["error"], "invalid_arguments")

    def test_ids_cannot_traverse(self) -> None:
        self.enable()
        for value in ("../x", "a/../b", "/etc/passwd", "a\\b", "a..b", ".hidden", "a\n"):
            with self.subTest(value=value):
                self.fails("invalid_arguments", "northstar_memory_show", observation_id=value)
        self.fails("not_found", "northstar_memory_show", observation_id="obs-missing")

    def test_corrupt_observation_is_a_sanitized_error(self) -> None:
        self.enable()
        store = self.repo / ".agent/session-memory/observations"
        store.mkdir(parents=True)
        (store / "bad.json").write_text(f'{{"password": "{FAKE_SECRET}"', encoding="utf-8")
        payload = self.fails("tool_failed", "northstar_memory_show", observation_id="bad")
        self.assertNotIn(FAKE_SECRET, json.dumps(payload))

    def test_symlinks_are_refused(self) -> None:
        self.enable()
        outside = self.base / "outside"
        outside.mkdir()
        store = self.repo / ".agent/session-memory"
        store.mkdir(parents=True)
        (store / "observations").symlink_to(outside)
        self.fails("unsafe_path", "northstar_memory_record", **NOTE)
        self.assertEqual(list(outside.iterdir()), [])

        (store / "observations").unlink()
        (store / "observations").mkdir()
        (outside / "x.json").write_text("{}", encoding="utf-8")
        (store / "observations/x.json").symlink_to(outside / "x.json")
        self.fails("unsafe_path", "northstar_memory_show", observation_id="x")
        self.fails("unsafe_path", "northstar_memory_timeline")

        (self.repo / ".agent/attempts").symlink_to(outside)
        self.fails("unsafe_path", "northstar_attempts_list")
        (self.repo / ".agent/attempts").unlink()
        (self.repo / "DECISIONS.md").unlink()
        (self.repo / "DECISIONS.md").symlink_to(outside / "x.json")
        self.fails("unsafe_path", "northstar_memory_brief")

    def test_repo_root_is_checked(self) -> None:
        link = self.base / "link"
        link.symlink_to(self.repo)
        for root in (link, self.repo / ".." / "repo", self.base / "missing", "", "a\x00b"):
            with self.subTest(root=root):
                payload, is_error = call_tool(root, "northstar_bridge_status")
                self.assertTrue(is_error)
                self.assertEqual(payload["error"], "unsafe_path")
                with self.assertRaises(MemoryMcpError):
                    serve(root, stdin=io.StringIO(), stdout=io.StringIO())


class MirrorTests(MemoryMcpCase):
    names = ["Index.md", "ADR-Index.md", "Active-Plan.md", "Attempts.md"]

    def test_dry_run_is_deterministic_and_writes_nothing(self) -> None:
        before = tree(self.base)
        first = export_obsidian_mirror(self.repo, self.vault / "nested")
        self.assertEqual(first, export_obsidian_mirror(self.repo, self.vault / "nested"))
        self.assertEqual((first["dry_run"], first["written"]), (True, False))
        self.assertEqual([item["path"] for item in first["files"]], self.names)
        self.assertLessEqual(LOCKS.items(), first.items())
        self.assertEqual(tree(self.base), before)

    def test_apply_writes_frontmatter_and_links(self) -> None:
        write_attempt(self.repo, attempt("attempt-a", "2026-12-01T00:00:00Z"))
        source = tree(self.repo)
        planned = export_obsidian_mirror(self.repo, self.vault)
        result = export_obsidian_mirror(self.repo, self.vault, apply=True)
        self.assertEqual((result["dry_run"], result["written"]), (False, True))
        self.assertEqual(result["files"], planned["files"])
        self.assertEqual(sorted(p.name for p in self.vault.iterdir()), sorted(self.names))
        for name in self.names:
            text = (self.vault / name).read_text(encoding="utf-8")
            start, frontmatter, body = text.split("---\n", 2)
            self.assertEqual(start, "")
            fields = dict(line.split(": ", 1) for line in frontmatter.splitlines())
            values = {key: json.loads(value) for key, value in fields.items()}
            self.assertLessEqual(LOCKS.items(), values.items())
            self.assertIn("[[", body)
        index = (self.vault / "Index.md").read_text(encoding="utf-8")
        for name in self.names[1:]:
            self.assertIn(f"[[{name[:-3]}|", index)
        adrs = (self.vault / "ADR-Index.md").read_text(encoding="utf-8")
        self.assertLess(adrs.index("ADR-2"), adrs.index("ADR-1"))
        self.assertNotIn("[[Elsewhere]]", adrs)
        self.assertNotIn("<b>", adrs)
        self.assertIn("demo-plan", (self.vault / "Active-Plan.md").read_text(encoding="utf-8"))
        self.assertIn("attempt-a", (self.vault / "Attempts.md").read_text(encoding="utf-8"))

        (self.vault / "Mine.md").write_text("mine", encoding="utf-8")
        export_obsidian_mirror(self.repo, self.vault, apply=True)
        self.assertEqual((self.vault / "Mine.md").read_text(encoding="utf-8"), "mine")
        self.assertEqual(tree(self.repo), source)

    def test_secrets_are_redacted(self) -> None:
        write_attempt(
            self.repo,
            attempt("attempt-a", "2026-12-01T00:00:00Z", prediction=f"Cookie: a {FAKE_SECRET}"),
        )
        with (self.repo / "DECISIONS.md").open("a", encoding="utf-8") as handle:
            handle.write(f"\n## ADR-3: Set password={FAKE_SECRET}\n")
        result = export_obsidian_mirror(self.repo, self.vault, apply=True)
        self.assertEqual([item["redactions"] for item in result["files"]], [0, 1, 0, 1])
        for content in tree(self.vault).values():
            self.assertNotIn(FAKE_SECRET.encode(), content)

    def test_session_memory_is_opt_in_and_gated(self) -> None:
        skipped = export_obsidian_mirror(self.repo, self.vault, include_session_memory=True)
        self.assertEqual(skipped["session_memory"], "skipped_gate_disabled")
        self.assertEqual(len(skipped["files"]), 4)
        self.enable()
        self.ok("northstar_memory_record", **NOTE)
        self.assertEqual(len(export_obsidian_mirror(self.repo, self.vault)["files"]), 4)
        export_obsidian_mirror(self.repo, self.vault, apply=True, include_session_memory=True)
        text = (self.vault / "Session-Memory.md").read_text(encoding="utf-8")
        self.assertIn(NOTE["summary"], text)
        self.assertNotIn(NOTE["body"], text)

    def test_unsafe_outputs_are_refused(self) -> None:
        real = self.base / "real"
        (real / "sub").mkdir(parents=True)
        link = self.base / "link"
        link.symlink_to(real)
        a_file = self.base / "file"
        a_file.write_text("x", encoding="utf-8")
        outputs = [
            link,
            link / "sub",
            link / "new",
            self.base / "real" / ".." / "vault",
            self.repo,
            self.repo / "vault",
            a_file,
            a_file / "vault",
        ]
        before = tree(self.base)
        for output in outputs:
            for apply in (False, True):
                with self.subTest(output=output, apply=apply):
                    with self.assertRaises(MemoryMcpError):
                        export_obsidian_mirror(self.repo, output, apply=apply)
        self.assertEqual(tree(self.base), before)

    def test_unsafe_targets_block_the_whole_export(self) -> None:
        victim = self.base / "victim.md"
        victim.write_text("keep", encoding="utf-8")
        self.vault.mkdir()
        target = self.vault / "Attempts.md"
        for prepare in (
            lambda: target.symlink_to(victim),
            lambda: target.write_text("my own note", encoding="utf-8"),
            lambda: target.mkdir(),
        ):
            prepare()
            for apply in (False, True):
                with self.assertRaises(MemoryMcpError):
                    export_obsidian_mirror(self.repo, self.vault, apply=apply)
            self.assertEqual([p.name for p in self.vault.iterdir()], ["Attempts.md"])
            target.rmdir() if target.is_dir() else target.unlink()
        self.assertEqual(victim.read_text(encoding="utf-8"), "keep")

    def test_symlinked_sources_are_refused(self) -> None:
        outside = self.base / "outside.md"
        outside.write_text("## ADR-9: Outside\n", encoding="utf-8")
        for name in ("DECISIONS.md", "IMPLEMENTATION_PLAN.md"):
            original = (self.repo / name).read_bytes()
            (self.repo / name).unlink()
            (self.repo / name).symlink_to(outside)
            with self.assertRaises(MemoryMcpError):
                export_obsidian_mirror(self.repo, self.vault, apply=True)
            (self.repo / name).unlink()
            (self.repo / name).write_bytes(original)
        self.assertFalse(self.vault.exists())

    def test_failed_replace_leaves_no_temporary_file(self) -> None:
        with mock.patch("orchestrator.memory_mcp.obsidian_mirror.os.replace", side_effect=OSError):
            with self.assertRaises(MemoryMcpError):
                export_obsidian_mirror(self.repo, self.vault, apply=True)
        self.assertEqual(list(self.vault.iterdir()), [])


class CliTests(MemoryMcpCase):
    def run_cli(self, *argv: object) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = main([str(item) for item in argv])
            except SystemExit as exc:
                code = exc.code
        return code, out.getvalue(), err.getvalue()

    def test_export(self) -> None:
        base = ("export-obsidian", "--repo", self.repo, "--output-dir", self.vault)
        code, out, _ = self.run_cli(*base, "--json")
        self.assertEqual((code, json.loads(out)["dry_run"]), (0, True))
        self.assertFalse(self.vault.exists())
        code, out, _ = self.run_cli(*base, "--include-session-memory")
        self.assertEqual(code, 0)
        self.assertIn("nothing written", out)
        self.assertIn("Session memory skipped", out)
        code, out, _ = self.run_cli(*base, "--apply")
        self.assertEqual(code, 0)
        self.assertTrue((self.vault / "Index.md").is_file())

    def test_invalid_input_exits_2(self) -> None:
        for argv in (
            (),
            ("unknown",),
            ("serve", "--repo", self.base / "missing"),
            ("serve", "--port", "1"),
            ("export-obsidian", "--repo", self.repo),
            ("export-obsidian", "--repo", self.repo, "--output-dir", self.repo),
            ("export-obsidian", "--repo", self.repo, "--output-dir", self.vault, "--app"),
        ):
            with self.subTest(argv=argv):
                code, out, err = self.run_cli(*argv)
                self.assertEqual((code, out), (2, ""))
                self.assertNotIn("Traceback", err)


if __name__ == "__main__":
    unittest.main()
