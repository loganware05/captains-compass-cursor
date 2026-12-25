"""Unit tests for Milestone 7 PR 1 — outcome calibration ledger and proposal-only scorer."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from orchestrator.calibration import (
    SCHEMA_VERSION,
    CalibrationError,
    OutcomeRecord,
    load_outcome_ledger,
    render_calibration_html,
    render_calibration_markdown,
    score_outcomes,
)


def _record_dict(record_id: str = "rec-1", **overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
        "record_id": record_id,
        "provider": "openai",
        "model": "gpt-5.4",
        "task": "impl/feature",
        "merged": True,
        "conflict_free": True,
        "first_pass_ci": True,
    }
    base.update(overrides)
    return base


class OutcomeLedgerTests(unittest.TestCase):
    def _write_ledger(self, path: Path, payload: object) -> Path:
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def test_valid_ledger_loads_records_with_optional_fields(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = self._write_ledger(
                Path(tmp) / "ledger.json",
                {
                    "records": [
                        _record_dict(
                            "rec-1",
                            quota_pts_delta=2.5,
                            duration_minutes=14.2,
                            human_edits=1,
                            tests_added=6,
                        ),
                        _record_dict(
                            "rec:2/sub_a-1.0",
                            provider="anthropic",
                            model="claude-sonnet-4.6",
                            task="review:security",
                            merged=False,
                            conflict_free=True,
                            first_pass_ci=False,
                            quota_pts_delta=None,
                        ),
                    ]
                },
            )
            records = load_outcome_ledger(ledger)
            self.assertEqual(len(records), 2)
            self.assertEqual(records[0].quota_pts_delta, 2.5)
            self.assertEqual(records[0].duration_minutes, 14.2)
            self.assertEqual(records[0].human_edits, 1)
            self.assertEqual(records[0].tests_added, 6)
            self.assertIsNone(records[1].quota_pts_delta)
            self.assertIsNone(records[1].duration_minutes)
            self.assertIsNone(records[1].human_edits)
            self.assertIsNone(records[1].tests_added)

    def test_duplicate_record_id_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = self._write_ledger(
                Path(tmp) / "ledger.json",
                {"records": [_record_dict("dup-1"), _record_dict("dup-1")]},
            )
            with self.assertRaises(CalibrationError) as ctx:
                load_outcome_ledger(ledger)
            self.assertIn("duplicate record_id", str(ctx.exception))

    def test_symlinked_file_rejected_without_target_leak(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            secret_target = root / "super-secret-target-name.json"
            self._write_ledger(secret_target, {"records": []})
            link = root / "ledger-link.json"
            link.symlink_to(secret_target)
            with self.assertRaises(CalibrationError) as ctx:
                load_outcome_ledger(link)
            self.assertNotIn("super-secret-target-name", str(ctx.exception))
            self.assertNotIn(str(secret_target), str(ctx.exception))

    def test_symlinked_parent_rejected_without_target_leak(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            real_dir = root / "secret-real-dir-name"
            real_dir.mkdir()
            self._write_ledger(real_dir / "ledger.json", {"records": []})
            link_dir = root / "linked-parent"
            link_dir.symlink_to(real_dir)

            with self.assertRaises(CalibrationError) as ctx:
                load_outcome_ledger(link_dir / "ledger.json")
            self.assertNotIn("secret-real-dir-name", str(ctx.exception))
            self.assertNotIn(str(real_dir), str(ctx.exception))

            # Also verify traversal via symlink/../real is rejected.
            sibling = root / "sibling"
            sibling.mkdir()
            self._write_ledger(sibling / "ledger.json", {"records": []})
            with self.assertRaises(CalibrationError) as ctx2:
                load_outcome_ledger(link_dir / ".." / "sibling" / "ledger.json")
            self.assertNotIn("secret-real-dir-name", str(ctx2.exception))

    def test_directory_path_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(CalibrationError):
                load_outcome_ledger(Path(tmp))

    def test_credential_keys_rejected_recursively(self) -> None:
        cases = [
            {"token": "abc", "records": []},
            {"records": [_record_dict(api_key="sk-test")]},
            {"records": [_record_dict(meta={"nested": {"Authorization": "Bearer x"}})]},
            {"records": [_record_dict(items=[{"client-secret": "nope"}])]},
            {"records": [_record_dict(auth="yes")]},
            {"records": [_record_dict(pwd="no")]},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "ledger.json"
            for payload in cases:
                self._write_ledger(ledger, payload)
                with self.assertRaises(CalibrationError) as ctx:
                    load_outcome_ledger(ledger)
                self.assertIn("credential-like key", str(ctx.exception))
                self.assertNotIn("sk-test", str(ctx.exception))
                self.assertNotIn("Bearer x", str(ctx.exception))

    def test_non_finite_json_constants_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "ledger.json"
            for raw in (
                '{"records": [{"record_id":"r1","provider":"p","model":"m","task":"t","merged":true,"conflict_free":true,"first_pass_ci":true,"quota_pts_delta":NaN}]}',
                '{"records": [{"record_id":"r1","provider":"p","model":"m","task":"t","merged":true,"conflict_free":true,"first_pass_ci":true,"quota_pts_delta":Infinity}]}',
                '{"records": [{"record_id":"r1","provider":"p","model":"m","task":"t","merged":true,"conflict_free":true,"first_pass_ci":true,"duration_minutes":-Infinity}]}',
            ):
                ledger.write_text(raw, encoding="utf-8")
                with self.assertRaises(CalibrationError):
                    load_outcome_ledger(ledger)

    def test_bool_passed_as_numeric_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "ledger.json"
            for field in ("quota_pts_delta", "duration_minutes", "human_edits", "tests_added"):
                self._write_ledger(ledger, {"records": [_record_dict(**{field: True})]})
                with self.assertRaises(CalibrationError):
                    load_outcome_ledger(ledger)
                self._write_ledger(ledger, {"records": [_record_dict(**{field: False})]})
                with self.assertRaises(CalibrationError):
                    load_outcome_ledger(ledger)

    def test_non_bool_passed_for_bool_fields_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "ledger.json"
            for field in ("merged", "conflict_free", "first_pass_ci"):
                self._write_ledger(ledger, {"records": [_record_dict(**{field: 1})]})
                with self.assertRaises(CalibrationError):
                    load_outcome_ledger(ledger)

    def test_negative_and_wrong_type_numeric_values_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "ledger.json"
            bad_cases = [
                {"quota_pts_delta": -0.1},
                {"duration_minutes": -1},
                {"human_edits": -1},
                {"human_edits": 1.5},
                {"tests_added": -2},
                {"tests_added": 2.0},
                {"quota_pts_delta": "1.2"},
            ]
            for override in bad_cases:
                self._write_ledger(ledger, {"records": [_record_dict(**override)]})
                with self.assertRaises(CalibrationError):
                    load_outcome_ledger(ledger)

    def test_bad_identifiers_rejected(self) -> None:
        bad_ids = ["", "-starts-dash", "has space", "bad\nid", "has$dollar", "a" * 129, "ok\n"]
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "ledger.json"
            for field in ("record_id", "provider", "model", "task"):
                for bad in bad_ids:
                    self._write_ledger(ledger, {"records": [_record_dict(**{field: bad})]})
                    with self.assertRaises(CalibrationError):
                        load_outcome_ledger(ledger)

    def test_invalid_root_and_json_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "ledger.json"
            for raw in ("{not-json", "[]", "{}"):
                ledger.write_text(raw, encoding="utf-8")
                with self.assertRaises(CalibrationError):
                    load_outcome_ledger(ledger)


class OutcomeScorerTests(unittest.TestCase):
    def _assert_authority_locks(self, report: dict[str, object]) -> None:
        self.assertEqual(report["schema_version"], SCHEMA_VERSION)
        self.assertIs(report["proposal_only"], True)
        self.assertIs(report["auto_applied"], False)
        self.assertIs(report["routing_mutated"], False)
        self.assertIs(report["scores_invented"], False)
        self.assertIs(report["authority_mutation"], False)

    def test_empty_ledger(self) -> None:
        report = score_outcomes([])
        self._assert_authority_locks(report)
        self.assertEqual(report["groups"], [])
        self.assertEqual(report["calibration_notes"], [])
        self.assertEqual(
            report["summary"],
            {
                "total_records": 0,
                "total_groups": 0,
                "advisory_groups": 0,
                "insufficient_sample_groups": 0,
            },
        )

    def test_invalid_min_samples_rejected(self) -> None:
        for bad in (0, -3, True, False, "3"):
            with self.assertRaises(CalibrationError):
                score_outcomes([], min_samples=bad)  # type: ignore[arg-type]

    def test_insufficient_samples_and_advisory_status(self) -> None:
        records = [
            OutcomeRecord("r1", "openai", "gpt-5.4", "task-a", True, True, True),
            OutcomeRecord("r2", "openai", "gpt-5.4", "task-a", False, True, False),
            OutcomeRecord("r3", "anthropic", "claude-sonnet", "task-b", True, True, True),
            OutcomeRecord("r4", "anthropic", "claude-sonnet", "task-b", True, False, True),
            OutcomeRecord("r5", "anthropic", "claude-sonnet", "task-b", True, True, False),
        ]
        report = score_outcomes(records, min_samples=3)
        self._assert_authority_locks(report)
        self.assertEqual(report["summary"]["advisory_groups"], 1)
        self.assertEqual(report["summary"]["insufficient_sample_groups"], 1)

        # Deterministic alphabetical order by (provider, model, task).
        self.assertEqual(
            [(g["provider"], g["model"], g["task"]) for g in report["groups"]],
            [
                ("anthropic", "claude-sonnet", "task-b"),
                ("openai", "gpt-5.4", "task-a"),
            ],
        )
        anth, oai = report["groups"]
        self.assertEqual(anth["status"], "advisory")
        self.assertEqual(anth["merge_rate"], 1.0)
        self.assertEqual(anth["conflict_free_rate"], 0.6667)
        self.assertEqual(anth["first_pass_ci_rate"], 0.6667)
        self.assertEqual(oai["status"], "insufficient_samples")
        self.assertEqual(oai["merge_rate"], 0.5)

        notes = report["calibration_notes"]
        self.assertEqual([n["status"] for n in notes], ["advisory", "insufficient_samples"])
        self.assertIn("routing is not mutated", notes[0]["message"])

    def test_missing_optional_metrics_stay_none_never_invented(self) -> None:
        records = [
            OutcomeRecord("r1", "p", "m", "t", True, True, True),
            OutcomeRecord("r2", "p", "m", "t", False, False, False),
        ]
        group = score_outcomes(records, min_samples=2)["groups"][0]
        self.assertIsNone(group["avg_duration_minutes"])
        self.assertIsNone(group["avg_human_edits"])
        self.assertIsNone(group["total_tests_added"])
        self.assertIsNone(group["quota_pts_per_merged"])
        self.assertEqual(group["quota_samples"], 0)

    def test_quota_pts_per_merged_only_uses_merged_measured_records(self) -> None:
        records = [
            OutcomeRecord("r1", "p", "m", "t", True, True, True, quota_pts_delta=2.0),
            OutcomeRecord("r2", "p", "m", "t", True, True, True, quota_pts_delta=4.0),
            OutcomeRecord("r3", "p", "m", "t", True, True, True, quota_pts_delta=None),
            # Unmerged record with quota must NOT affect quota_pts_per_merged.
            OutcomeRecord("r4", "p", "m", "t", False, True, False, quota_pts_delta=99.0),
        ]
        group = score_outcomes(records, min_samples=3)["groups"][0]
        self.assertEqual(group["quota_samples"], 2)
        self.assertEqual(group["quota_pts_per_merged"], 3.0)

        # Unmerged only -> quota_pts_per_merged must be None.
        unmerged_only = [
            OutcomeRecord("u1", "p", "m", "t", False, True, False, quota_pts_delta=10.0)
        ]
        u_group = score_outcomes(unmerged_only, min_samples=1)["groups"][0]
        self.assertEqual(u_group["quota_samples"], 0)
        self.assertIsNone(u_group["quota_pts_per_merged"])


class OutcomeRendererTests(unittest.TestCase):
    def _xss_report(self) -> dict[str, object]:
        payload = "<script>alert(1)</script> [click](https://evil.test) | *bold* _it_ `cmd`\ninjected"
        return {
            "schema_version": payload,
            "min_samples": 3,
            "proposal_only": True,
            "auto_applied": False,
            "routing_mutated": False,
            "scores_invented": False,
            "authority_mutation": False,
            "summary": {
                "total_records": 1,
                "total_groups": 1,
                "advisory_groups": 0,
                "insufficient_sample_groups": 1,
            },
            "groups": [
                {
                    "provider": payload,
                    "model": "m|1",
                    "task": "t_1",
                    "count": 1,
                    "merged_count": 1,
                    "merge_rate": 1.0,
                    "conflict_free_rate": 1.0,
                    "first_pass_ci_rate": 1.0,
                    "avg_duration_minutes": None,
                    "avg_human_edits": None,
                    "total_tests_added": None,
                    "quota_pts_per_merged": None,
                    "quota_samples": 0,
                    "status": "insufficient_samples",
                }
            ],
            "calibration_notes": [
                {
                    "provider": payload,
                    "model": "m|1",
                    "task": "t_1",
                    "count": 1,
                    "min_samples": 3,
                    "status": "insufficient_samples",
                    "message": payload,
                }
            ],
        }

    def test_markdown_escapes_html_markdown_pipes_backticks_and_newlines(self) -> None:
        md = render_calibration_markdown(self._xss_report())
        self.assertNotIn("<script>", md)
        self.assertNotIn("[click](https://evil.test)", md)
        self.assertNotIn("`cmd`", md)
        self.assertNotIn("\ninjected", md)
        self.assertIn("&lt;script&gt;alert&#40;1&#41;&lt;/script&gt;", md)
        self.assertIn("&#124;", md)
        self.assertIn("&#91;click&#93;&#40;https://evil.test&#41;", md)
        self.assertIn("&#42;bold&#42;", md)
        self.assertIn("&#95;it&#95;", md)
        self.assertIn("&#96;cmd&#96;", md)
        self.assertIn("| n/a | n/a | n/a | n/a | 0 |", md)

    def test_html_has_strict_csp_zero_script_and_escapes_xss(self) -> None:
        doc = render_calibration_html(self._xss_report())
        self.assertIn(
            "content=\"default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'\"",
            doc,
        )
        self.assertNotIn("<script", doc.lower())
        self.assertNotIn("src=", doc.lower())
        self.assertNotIn("href=", doc.lower())
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", doc)
        self.assertIn("<td>n/a</td>", doc)

    def test_empty_report_renders_cleanly(self) -> None:
        report = score_outcomes([])
        self.assertIn("No outcome records available.", render_calibration_markdown(report))
        self.assertIn("No outcome records available.", render_calibration_html(report))


class OutcomeCliTests(unittest.TestCase):
    def test_cli_is_read_only_across_formats(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ledger = root / "ledger.json"
            payload = {
                "records": [
                    _record_dict("r1", quota_pts_delta=1.5, duration_minutes=10.0, human_edits=0, tests_added=3),
                    _record_dict("r2", quota_pts_delta=2.5, duration_minutes=12.0, human_edits=2, tests_added=5),
                    _record_dict("r3", quota_pts_delta=2.0, duration_minutes=8.0, human_edits=1, tests_added=4),
                ]
            }
            ledger.write_text(json.dumps(payload), encoding="utf-8")
            before_bytes = ledger.read_bytes()
            before_entries = sorted(p.name for p in root.iterdir())

            for fmt in ("json", "markdown", "html"):
                proc = subprocess.run(
                    [
                        sys.executable,
                        "-B",
                        "-m",
                        "orchestrator.calibration.scorer",
                        "--ledger",
                        str(ledger),
                        "--min-samples",
                        "3",
                        "--format",
                        fmt,
                    ],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(proc.returncode, 0, msg=proc.stderr)
                if fmt == "json":
                    parsed = json.loads(proc.stdout)
                    self.assertEqual(parsed["schema_version"], SCHEMA_VERSION)
                    self.assertIs(parsed["proposal_only"], True)
                    self.assertIs(parsed["routing_mutated"], False)
                    self.assertEqual(parsed["groups"][0]["status"], "advisory")
                    self.assertEqual(parsed["groups"][0]["quota_pts_per_merged"], 2.0)
                elif fmt == "markdown":
                    self.assertIn("# Measured Outcome Calibration", proc.stdout)
                else:
                    self.assertIn("default-src 'none'", proc.stdout)
                    self.assertNotIn("<script", proc.stdout.lower())

            self.assertEqual(ledger.read_bytes(), before_bytes)
            self.assertEqual(sorted(p.name for p in root.iterdir()), before_entries)

    def test_cli_rejects_symlink_and_bad_min_samples(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            secret = root / "hidden-target.json"
            secret.write_text('{"records": []}', encoding="utf-8")
            link = root / "link.json"
            link.symlink_to(secret)

            proc = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    "-m",
                    "orchestrator.calibration.scorer",
                    "--ledger",
                    str(link),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertNotIn("hidden-target", proc.stderr)

            proc_bad = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    "-m",
                    "orchestrator.calibration.scorer",
                    "--ledger",
                    str(secret),
                    "--min-samples",
                    "0",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(proc_bad.returncode, 0)
            self.assertIn("min_samples", proc_bad.stderr)


if __name__ == "__main__":
    unittest.main()
