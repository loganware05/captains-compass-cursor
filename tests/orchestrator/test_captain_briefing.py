"""Unit tests for Captain Briefing, Socratic prompts, and opt-in dictation import."""

from __future__ import annotations

import contextlib
import io
import json
import os
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from orchestrator.attempts.store import write_attempt
from orchestrator.briefing import (
    BriefingError,
    build_captain_briefing,
    import_dictation_note,
    locked_briefing_fields,
    render_json,
    render_markdown,
)
from orchestrator.briefing.cli import main as cli_main
from orchestrator.cognitive.session_memory import ingest_observation, show_observation
from orchestrator.integrations.t3.store import write_execution
from orchestrator.knowledge.index import write_index
from orchestrator.knowledge.store import write_knowledge_item

REPO_ROOT = Path(__file__).resolve().parents[2]


def _snapshot(root: Path) -> dict[str, bytes]:
    out: dict[str, bytes] = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        for name in sorted(filenames):
            path = Path(dirpath) / name
            rel = str(path.relative_to(root))
            if path.is_symlink():
                out[rel] = f"SYMLINK:{os.readlink(path)}".encode("utf-8")
            else:
                out[rel] = path.read_bytes()
    return out


def _seed_repo(
    repo: Path,
    *,
    plan_text: str | None = None,
    decisions_text: str | None = None,
) -> None:
    (repo / "VERSION").write_text("1.103.0\n", encoding="utf-8")
    (repo / "IMPLEMENTATION_PLAN.md").write_text(
        plan_text
        if plan_text is not None
        else (
            "# Captain Briefing Plan\n\n"
            "- Plan ID: northstar-2027-batch-6\n"
            "- Status: **APPROVED**\n"
        ),
        encoding="utf-8",
    )
    (repo / "DECISIONS.md").write_text(
        decisions_text
        if decisions_text is not None
        else (
            "# Decisions\n\n"
            "## ADR-132 · Batch 5 parallel delivery (#465–#467, #471)\n\n"
            "Accepted 2026-12-29. Local memory and Codex routing preference.\n\n"
            "## ADR-131 · Sandbox rollout and dual-gated live dispatch\n\n"
            "Accepted 2026-12-29. Five fail-closed gates.\n\n"
            "## ADR-130 · Batch 4 parallel delivery\n\n"
            "Accepted 2026-12-25. Honest formal boundary.\n\n"
            "## ADR-129 · Batch 3 parallel delivery\n\n"
            "Accepted 2026-12-25. Read-only CLI expansion.\n\n"
            "## ADR-128 · Batch 2 parallel delivery\n\n"
            "Accepted 2026-12-25. Codex weekly-reset override.\n\n"
            "## ADR-127: Disjoint parallel PR batches\n\n"
            "Accepted 2026-12-25. Deferred closeout pattern.\n"
        ),
        encoding="utf-8",
    )


def _seed_attempt(repo: Path, attempt_id: str, *, created_at: str, disposition: str = "retain") -> None:
    write_attempt(
        repo,
        {
            "attempt_id": attempt_id,
            "problem_id": "prob-briefing",
            "problem_hypothesis": "Keyword retrieval prevents network calls",
            "candidate_change": "Force mode=keyword",
            "rationale": "Stay offline",
            "prediction": "Zero hosted vector calls",
            "observed_outcome": "Zero hosted vector calls observed",
            "disposition": disposition,
            "plan_id": "northstar-2027-batch-6",
            "created_at": created_at,
        },
    )


def _seed_stale_execution(repo: Path) -> None:
    old = datetime(2020, 1, 1, 0, 0, tzinfo=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    write_execution(
        repo,
        {
            "schema_version": "1",
            "execution_id": "t3-exec-stale-1",
            "plan_id": "northstar-2027-batch-6",
            "mode": "fixture",
            "provider": "fixture",
            "model": "",
            "objective": "demo",
            "status": "running",
            "thread_ref": "fixture-thread-1",
            "timeline": [{"at": old, "status": "running"}],
            "artifacts": [],
            "collected_summary": "",
            "created_at": old,
            "updated_at": old,
            "approved_for_execution": False,
            "authority_mutation": False,
            "auto_promoted": False,
            "bypassed_plan_gate": False,
        },
    )


def _seed_knowledge(repo: Path) -> None:
    write_knowledge_item(
        repo,
        {
            "item_id": "know-briefing-1",
            "kind": "knowledge",
            "title": "Captain Briefing Design",
            "summary": "Briefing uses keyword retrieval only with locked flags.",
            "keywords": ["briefing", "keyword", "captain"],
            "source_artifact": {
                "type": "markdown",
                "id": "guide-captain-briefing",
                "path": "docs/guides/captain-briefing.md",
            },
            "created_at": "2026-12-29T00:00:00Z",
            "updated_at": "2026-12-29T00:00:00Z",
        },
    )
    write_index(repo)


def _run_cli(argv: list[str], *, stdin_text: str = "") -> tuple[int, str, str]:
    stdout_buf = io.StringIO()
    stderr_buf = io.StringIO()
    with (
        mock.patch("sys.stdin", io.StringIO(stdin_text)),
        contextlib.redirect_stdout(stdout_buf),
        contextlib.redirect_stderr(stderr_buf),
    ):
        rc = cli_main(argv)
    return rc, stdout_buf.getvalue(), stderr_buf.getvalue()


class LockedFieldsTests(unittest.TestCase):
    def test_locked_briefing_fields_returns_fresh_dict(self) -> None:
        first = locked_briefing_fields()
        self.assertEqual(
            first,
            {
                "approved_for_execution": False,
                "authority_mutation": False,
                "non_authoritative_reference": True,
            },
        )
        first["approved_for_execution"] = True
        second = locked_briefing_fields()
        self.assertFalse(second["approved_for_execution"])
        self.assertFalse(second["authority_mutation"])
        self.assertTrue(second["non_authoritative_reference"])


class BriefingBuilderTests(unittest.TestCase):
    def test_briefing_gate_off_is_pure_read_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _seed_repo(repo)
            _seed_attempt(repo, "attempt-0001", created_at="2026-12-29T01:00:00Z")
            _seed_stale_execution(repo)
            before = _snapshot(repo)

            with mock.patch.dict(os.environ, {}, clear=True):
                briefing = build_captain_briefing(
                    repo,
                    objective="Review Batch 6 boundaries",
                    max_adrs=5,
                    max_attempts=5,
                )

            after = _snapshot(repo)
            self.assertEqual(before, after)
            self.assertTrue(briefing["read_only"])
            self.assertFalse(briefing["approved_for_execution"])
            self.assertFalse(briefing["authority_mutation"])
            self.assertTrue(briefing["non_authoritative_reference"])
            self.assertFalse(briefing["brain_context"]["enabled"])
            self.assertEqual(briefing["brain_context"]["status"], "disabled")
            self.assertFalse(briefing["session_observations"]["enabled"])
            self.assertEqual(briefing["session_observations"]["status"], "disabled")
            self.assertIn("stale_executions", briefing["bridge"]["alerts"])
            self.assertEqual(len(briefing["recent_attempts"]["items"]), 1)
            adr_ids = [item["adr_id"] for item in briefing["recent_adrs"]["items"]]
            self.assertEqual(adr_ids, ["adr-132", "adr-131", "adr-130", "adr-129", "adr-128"])

    def test_briefing_brain_on_uses_keyword_only_and_never_calls_hosted_vector(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _seed_repo(repo)
            _seed_knowledge(repo)
            env = {
                "COMPASS_BRAIN_ENABLED": "1",
                "COMPASS_SESSION_MEMORY_ENABLED": "1",
                "COMPASS_VECTOR_PROVIDER": "pgvector",
            }
            with mock.patch.dict(os.environ, env, clear=True):
                ingest_observation(
                    repo,
                    document={
                        "observation_id": "obs-existing-1",
                        "title": "Existing note",
                        "summary": "Session observation summary",
                        "body": "Full body",
                        "source": {"type": "manual"},
                    },
                )
                with mock.patch(
                    "orchestrator.knowledge.query.query_hosted_vector_scores",
                    side_effect=AssertionError("hosted vector backend must not be called"),
                ):
                    briefing = build_captain_briefing(
                        repo, objective="Captain Briefing keyword", max_adrs=5
                    )

            brain = briefing["brain_context"]
            self.assertTrue(brain["enabled"])
            self.assertEqual(brain["status"], "ok")
            self.assertEqual(brain["mode"], "keyword")
            self.assertTrue(brain["evidence_linked"])
            self.assertTrue(any(h["item_id"] == "know-briefing-1" for h in brain["hits"]))
            obs = briefing["session_observations"]
            self.assertTrue(obs["enabled"])
            self.assertEqual(obs["status"], "ok")
            self.assertEqual(len(obs["items"]), 1)
            self.assertEqual(obs["items"][0]["observation_id"], "obs-existing-1")

    def test_real_repo_decisions_include_adr_128_through_133(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=True):
            briefing = build_captain_briefing(REPO_ROOT, max_adrs=6)
        adr_ids = [item["adr_id"] for item in briefing["recent_adrs"]["items"]]
        for expected in ("adr-128", "adr-129", "adr-130", "adr-131", "adr-132", "adr-133"):
            self.assertIn(expected, adr_ids)

    def test_learning_prompts_are_deterministic_and_fact_grounded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            empty_repo = Path(tmp) / "empty"
            empty_repo.mkdir()
            with mock.patch.dict(os.environ, {}, clear=True):
                empty_brief = build_captain_briefing(empty_repo)
            self.assertEqual(
                [p["source_ref"] for p in empty_brief["learning_prompts"]],
                ["alert:plan_unsafe_or_conflicting"],
            )

            repo = Path(tmp) / "seeded"
            repo.mkdir()
            _seed_repo(repo)
            _seed_attempt(repo, "attempt-0002", created_at="2026-12-29T02:00:00Z")
            _seed_stale_execution(repo)
            with mock.patch.dict(os.environ, {}, clear=True):
                first = build_captain_briefing(repo)
                second = build_captain_briefing(repo)
            self.assertEqual(first["learning_prompts"], second["learning_prompts"])
            categories = [p["category"] for p in first["learning_prompts"]]
            self.assertIn("alert_check", categories)
            self.assertIn("plan_gate", categories)
            self.assertIn("adr_tradeoff", categories)
            self.assertIn("attempt_prediction", categories)
            sources = {p["source_ref"] for p in first["learning_prompts"]}
            self.assertIn("alert:stale_executions", sources)
            self.assertIn("adr-132", sources)
            self.assertIn("attempt-0002", sources)

    def test_symlinked_repo_and_optional_stores_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            real_repo = base / "real"
            real_repo.mkdir()
            link_repo = base / "link"
            link_repo.symlink_to(real_repo)
            with self.assertRaises(BriefingError):
                build_captain_briefing(link_repo)

            outside = base / "outside.md"
            outside.write_text("## ADR-999 · SECRET OUTSIDE\n\nShould not leak.\n", encoding="utf-8")
            (real_repo / "DECISIONS.md").symlink_to(outside)
            with mock.patch.dict(os.environ, {"COMPASS_BRAIN_ENABLED": "1"}, clear=True):
                briefing = build_captain_briefing(real_repo)
            self.assertEqual(briefing["recent_adrs"]["error"], "decisions_path_unsafe")
            self.assertEqual(briefing["recent_adrs"]["items"], [])
            self.assertEqual(briefing["brain_context"]["error"], "decisions_path_unsafe")
            self.assertNotIn("SECRET OUTSIDE", render_json(briefing))

            outside_dir = base / "outside_dir"
            outside_dir.mkdir()
            agent_dir = real_repo / ".agent"
            agent_dir.mkdir(exist_ok=True)
            (agent_dir / "attempts").symlink_to(outside_dir)
            (agent_dir / "session-memory").symlink_to(outside_dir)
            with mock.patch.dict(
                os.environ,
                {"COMPASS_BRAIN_ENABLED": "1", "COMPASS_SESSION_MEMORY_ENABLED": "1"},
                clear=True,
            ):
                briefing2 = build_captain_briefing(real_repo)
            self.assertEqual(briefing2["recent_attempts"]["error"], "attempts_path_unsafe")
            self.assertEqual(
                briefing2["session_observations"]["error"], "session_memory_path_unsafe"
            )


class RenderTests(unittest.TestCase):
    def test_markdown_escapes_untrusted_text(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _seed_repo(
                repo,
                plan_text=(
                    "# <script>alert(1)</script> [click](javascript:evil()) | `boom`\n\n"
                    "- Plan ID: plan-xss\n"
                    "- Status: **APPROVED**\n"
                ),
                decisions_text=(
                    "# Decisions\n\n"
                    "## ADR-132 · <img src=x onerror=alert(1)> | [bad](http://evil)\n\n"
                    "Summary with `<script>` and pipes | brackets [x].\n"
                ),
            )
            with mock.patch.dict(os.environ, {}, clear=True):
                briefing = build_captain_briefing(
                    repo, objective="<script>obj()</script> [x](javascript:1)"
                )
            md = render_markdown(briefing)
            self.assertNotIn("<script>", md)
            self.assertNotIn("<img ", md)
            self.assertNotIn("[click](javascript:", md)
            self.assertIn("&lt;script&gt;", md)
            self.assertIn("&lt;img ", md)
            self.assertIn("&#124;", md)
            self.assertIn("&#91;", md)
            self.assertIn("&#93;", md)
            self.assertIn("&#96;", md)

            raw_json = render_json(briefing)
            parsed = json.loads(raw_json)
            self.assertFalse(parsed["approved_for_execution"])
            self.assertFalse(parsed["authority_mutation"])
            self.assertTrue(parsed["non_authoritative_reference"])


class DictationTests(unittest.TestCase):
    def test_dry_run_writes_zero_files_even_with_gates_off(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _seed_repo(repo)
            note = repo / "exported-note.md"
            note.write_text("Focus on Track A boundary checks tomorrow.", encoding="utf-8")
            before = _snapshot(repo)

            with mock.patch.dict(os.environ, {}, clear=True):
                result = import_dictation_note(
                    repo, source_path=note, title="Evening dictation", apply=False
                )

            self.assertEqual(before, _snapshot(repo))
            self.assertTrue(result["dry_run"])
            self.assertFalse(result["written"])
            self.assertIsNone(result["observation_id"])
            self.assertFalse(result["approved_for_execution"])
            self.assertFalse(result["authority_mutation"])
            self.assertTrue(result["non_authoritative_reference"])

    def test_rejects_private_db_and_recording_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _seed_repo(repo)
            bad_paths = [
                repo / "notes.db",
                repo / "ARCHIVE.DB",
                repo / "cache.sqlite",
                repo / "data.SQLITE3",
                repo / "history.db",
                repo / "recordings" / "clip.txt",
                repo / "Recordings" / "note.md",
                repo / "com.pais.handy" / "export.md",
                repo / "Com.Pais.Handy" / "export.txt",
            ]
            for bad in bad_paths:
                bad.parent.mkdir(parents=True, exist_ok=True)
                bad.write_text("safe text", encoding="utf-8")
                with self.subTest(path=str(bad)):
                    with self.assertRaises(BriefingError) as ctx:
                        import_dictation_note(repo, source_path=bad)
                    self.assertEqual(ctx.exception.code, "forbidden_path")

            with self.assertRaises(BriefingError) as ctx:
                import_dictation_note(repo, source_path=repo / ".." / "escape.md")
            self.assertEqual(ctx.exception.code, "unsafe_path")

    def test_rejects_symlinks_on_file_and_parent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "repo"
            repo.mkdir()
            _seed_repo(repo)
            target = base / "real-note.md"
            target.write_text("exported dictation text", encoding="utf-8")
            link_file = repo / "link-note.md"
            link_file.symlink_to(target)
            with self.assertRaises(BriefingError) as ctx:
                import_dictation_note(repo, source_path=link_file)
            self.assertEqual(ctx.exception.code, "unsafe_path")

            real_dir = base / "real_dir"
            real_dir.mkdir()
            (real_dir / "note.md").write_text("exported dictation text", encoding="utf-8")
            link_dir = repo / "linked_dir"
            link_dir.symlink_to(real_dir)
            with self.assertRaises(BriefingError) as ctx:
                import_dictation_note(repo, source_path=link_dir / "note.md")
            self.assertEqual(ctx.exception.code, "unsafe_path")

    def test_rejects_secret_like_patterns_in_text_and_title(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _seed_repo(repo)
            samples = [
                "api_key=abcdef123456",
                "token: my-token-value",
                "password=hunter2password",
                "secret: topsecretval",
                "Authorization: Bearer eyJhbGciOiJIUzI1NiJ9",
                "cookie: sessionid=abc123",
                "use sk-1234567890abcdef for testing",
                "oauth gho_1234567890abcdef",
                "header bearer xyz987654321",
            ]
            for sample in samples:
                with self.subTest(sample=sample):
                    with self.assertRaises(BriefingError) as ctx:
                        import_dictation_note(repo, text=sample)
                    self.assertEqual(ctx.exception.code, "secret_detected")

            with self.assertRaises(BriefingError) as ctx:
                import_dictation_note(
                    repo, text="clean body", title="api_key=should-reject"
                )
            self.assertEqual(ctx.exception.code, "secret_detected")

    def test_apply_requires_gates_and_creates_fresh_ids_without_overwriting(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _seed_repo(repo)

            with mock.patch.dict(os.environ, {}, clear=True):
                with self.assertRaises(BriefingError) as ctx:
                    import_dictation_note(repo, text="note one", apply=True)
                self.assertEqual(ctx.exception.code, "gate_disabled")

            with mock.patch.dict(os.environ, {"COMPASS_BRAIN_ENABLED": "1"}, clear=True):
                with self.assertRaises(BriefingError) as ctx:
                    import_dictation_note(repo, text="note one", apply=True)
                self.assertEqual(ctx.exception.code, "gate_disabled")

            env = {
                "COMPASS_BRAIN_ENABLED": "1",
                "COMPASS_SESSION_MEMORY_ENABLED": "1",
            }
            with mock.patch.dict(os.environ, env, clear=True):
                first = import_dictation_note(
                    repo, text="Same dictation content", title="Dictation", apply=True
                )
                second = import_dictation_note(
                    repo, text="Same dictation content", title="Dictation", apply=True
                )
                self.assertTrue(first["written"])
                self.assertFalse(first["dry_run"])
                self.assertTrue(second["written"])
                self.assertTrue(first["observation_id"].startswith("obs-"))
                self.assertTrue(second["observation_id"].startswith("obs-"))
                self.assertNotEqual(first["observation_id"], second["observation_id"])

                obs1 = show_observation(repo, first["observation_id"])
                obs2 = show_observation(repo, second["observation_id"])
                self.assertEqual(obs1["body"], "Same dictation content")
                self.assertEqual(obs2["body"], "Same dictation content")
                self.assertFalse(obs1["approved_for_execution"])
                self.assertFalse(obs1["authority_mutation"])


class CliTests(unittest.TestCase):
    def test_cli_show_and_validation_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _seed_repo(repo)
            with mock.patch.dict(os.environ, {}, clear=True):
                rc, out, _ = _run_cli(
                    ["show", "--repo", str(repo), "--format", "markdown"]
                )
                self.assertEqual(rc, 0)
                self.assertIn("# Captain Briefing", out)

                rc, out, _ = _run_cli(
                    ["show", "--repo", str(repo), "--format", "json", "--objective", "test"]
                )
                self.assertEqual(rc, 0)
                payload = json.loads(out)
                self.assertEqual(payload["objective"], "test")
                self.assertTrue(payload["non_authoritative_reference"])

                rc, _, err = _run_cli(
                    ["show", "--repo", str(repo), "--max-adrs", "-1"]
                )
                self.assertEqual(rc, 2)
                self.assertIn("error:", err)

                rc, _, _ = _run_cli(["show", "--rep", str(repo)])
                self.assertEqual(rc, 2)

                rc, _, _ = _run_cli(["unknown-cmd"])
                self.assertEqual(rc, 2)

    def test_cli_import_dictation_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _seed_repo(repo)
            note = repo / "export.txt"
            note.write_text("Remember to verify rollback tag.", encoding="utf-8")

            with mock.patch.dict(os.environ, {}, clear=True):
                # Missing source fails closed.
                rc, _, _ = _run_cli(["import-dictation", "--repo", str(repo)])
                self.assertEqual(rc, 2)

                # Dry-run from file succeeds.
                rc, out, _ = _run_cli(
                    ["import-dictation", "--repo", str(repo), "--path", str(note), "--json"]
                )
                self.assertEqual(rc, 0)
                self.assertTrue(json.loads(out)["dry_run"])

                # Dry-run from stdin succeeds.
                rc, out, _ = _run_cli(
                    ["import-dictation", "--repo", str(repo), "--stdin"],
                    stdin_text="Quick voice note",
                )
                self.assertEqual(rc, 0)
                self.assertIn("dry_run=true", out)

                # Private DB path rejected.
                db_path = repo / "history.db"
                db_path.write_text("nope", encoding="utf-8")
                rc, _, _ = _run_cli(
                    ["import-dictation", "--repo", str(repo), "--path", str(db_path)]
                )
                self.assertEqual(rc, 2)

                # Secret rejected.
                rc, _, _ = _run_cli(
                    ["import-dictation", "--repo", str(repo), "--stdin"],
                    stdin_text="sk-1234567890abcdef",
                )
                self.assertEqual(rc, 2)

                # --apply with gates off fails closed.
                rc, _, _ = _run_cli(
                    ["import-dictation", "--repo", str(repo), "--stdin", "--apply"],
                    stdin_text="Persist me",
                )
                self.assertEqual(rc, 2)

            env = {
                "COMPASS_BRAIN_ENABLED": "1",
                "COMPASS_SESSION_MEMORY_ENABLED": "1",
            }
            with mock.patch.dict(os.environ, env, clear=True):
                rc, out, _ = _run_cli(
                    [
                        "import-dictation",
                        "--repo",
                        str(repo),
                        "--stdin",
                        "--apply",
                        "--json",
                        "--title",
                        "Voice memo",
                    ],
                    stdin_text="Persist me safely",
                )
                self.assertEqual(rc, 0)
                data = json.loads(out)
                self.assertTrue(data["written"])
                self.assertTrue(data["observation_id"].startswith("obs-"))


if __name__ == "__main__":
    unittest.main()
