import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from orchestrator.deskdive_pilot import (
    build_pilot_plan,
    evaluate_pilot_evidence,
    locked_pilot_fields,
    render_json,
    render_markdown,
)
from orchestrator.deskdive_pilot.cli import main
from orchestrator.integrations.deskdive import TARGETS, build_policy


class PilotTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.file = self.root / "evidence.json"
        self.evidence = dict(
            artifact_verified=True,
            task_kind="guide",
            confirm_non_bypassable=True,
            double_esc_stop_verified=True,
            password_manager_excluded=True,
            no_unattended_mode=True,
            no_telemetry_observed=True,
            zero_spend_cap_verified=True,
            policy_hash=build_policy()["policy_hash"],
            authority_locks=locked_pilot_fields(),
        )

    def invoke(self, code, *args):
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(io.StringIO()):
            self.assertEqual(main(list(args)), code)
        if code:
            self.assertEqual(out.getvalue(), "")
        return out.getvalue()

    def test_plan(self):
        for kind in ("guide", "plan"):
            plan = build_pilot_plan(self.root, task_kind=kind)
            self.assertEqual(plan["version"], "v0.5.2")
            self.assertEqual(plan["expected_sha256"], TARGETS["aarch64-apple-darwin"])
            self.assertEqual(plan["policy"], build_policy(task_kind=kind))
            self.assertEqual(plan["policy"]["max_session_micro_usd"], 0)
            self.assertIs(plan["policy"]["protect_password_managers"], True)
            self.assertIn("SHA256SUMS", render_json(plan))
        self.assertEqual(list(self.root.iterdir()), [])

    def test_unsafe_plan(self):
        for kind in ("run", "unattended", "other"):
            with self.assertRaises(ValueError):
                build_pilot_plan(".", task_kind=kind)
        for path in ("", " ", "bad\npath", "bad\x00", "../sandbox"):
            with self.assertRaises(ValueError):
                build_pilot_plan(path)

    def test_symlinks(self):
        self.file.write_text("{}")
        link = self.root / "link"
        link.symlink_to(self.root)
        with self.assertRaises(ValueError):
            build_pilot_plan(link / "sandbox")
        self.invoke(2, "score", "--evidence", str(link / self.file.name))
        alias = self.root / "alias"
        alias.symlink_to(self.file)
        self.invoke(2, "score", "--evidence", str(alias))

    def test_locks(self):
        fields = locked_pilot_fields()
        self.assertEqual(
            set(fields),
            {
                "can_approve_plan",
                "can_merge_pr",
                "can_bypass_confirm",
                "unattended_allowed",
                "authority_mutation",
            },
        )
        for doc in (build_pilot_plan("."), evaluate_pilot_evidence({})):
            for key in fields:
                self.assertIs(doc[key], False)
        fields.clear()
        self.assertEqual(len(locked_pilot_fields()), 5)

    def test_gates(self):
        for kind in ("guide", "plan"):
            result = evaluate_pilot_evidence(dict(self.evidence, task_kind=kind))
            self.assertEqual(result["verdict"], "ready_for_plan_mode")
            self.assertEqual(
                [c["id"] for c in result["checks"]],
                [f"ASI{i:02}" for i in range(1, 11)],
            )
            self.assertIn("ASI10", render_markdown(result))
        for key, value in self.evidence.items():
            result = evaluate_pilot_evidence({**self.evidence, key: None})
            self.assertEqual(result["verdict"], "incomplete")
            self.assertEqual(result["missing_items"], [key])
            if type(value) is bool:
                result = evaluate_pilot_evidence({**self.evidence, key: False})
                self.assertEqual(result["verdict"], "hold")
                self.assertEqual(result["failed_items"], [key])

    def test_hold_dominates_missing(self):
        for kind in ("run", "unattended"):
            self.assertEqual(
                evaluate_pilot_evidence({"task_kind": kind})["verdict"], "hold"
            )
        locks = self.evidence["authority_locks"]
        del locks["can_merge_pr"]
        self.assertEqual(
            evaluate_pilot_evidence(self.evidence)["verdict"], "incomplete"
        )
        locks["can_bypass_confirm"] = True
        self.assertEqual(evaluate_pilot_evidence(self.evidence)["verdict"], "hold")

    def test_closed_schema(self):
        for (
            key
        ) in "screenshot image frame pixels typed_text clipboard prompt password api_key token secret authorization cookie".split():
            with self.assertRaises(ValueError):
                evaluate_pilot_evidence(
                    {"authority_locks": {"can_merge_pr": [{key: "x"}]}}
                )
        for doc in (
            {"policy_hash": "Bearer sensitive"},
            {"task_kind": "sk-example"},
            {"artifact_verified": 1},
            {"authority_locks": {"can_merge_pr": 0}},
            [],
        ):
            with self.assertRaises(ValueError):
                evaluate_pilot_evidence(doc)

    def test_render(self):
        plan = build_pilot_plan(self.root / "<script>![x](y)*")
        md = render_markdown(plan)
        self.assertNotIn("<script>", md)
        self.assertIn(r"\!\[x\]\(y\)\*", md)
        self.assertNotIn("<script>", render_json(plan))
        self.assertEqual(json.loads(render_json(plan)), plan)

    def test_cli(self):
        self.assertIn("DeskDive", self.invoke(0, "prepare"))
        self.invoke(2, "prepare", "--task-kind", "run")
        self.invoke(2, "prepare", "--target", "unknown")
        args = ("score", "--evidence", str(self.file), "--format", "json")
        for raw in (
            "{",
            '{"token":"x"}',
            '{"authority_locks":{"can_merge_pr":true,"can_merge_pr":false}}',
        ):
            self.file.write_text(raw)
            self.invoke(2, *args)
        for doc, verdict in (
            ({}, "incomplete"),
            ({"artifact_verified": False}, "hold"),
            (self.evidence, "ready_for_plan_mode"),
        ):
            self.file.write_text(json.dumps(doc))
            self.assertEqual(json.loads(self.invoke(0, *args))["verdict"], verdict)
