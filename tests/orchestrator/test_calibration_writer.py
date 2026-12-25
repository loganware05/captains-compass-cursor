"""Unit tests for Batch 4 Track B (M7) — dry-run-first calibration ledger writer."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from orchestrator.calibration import (
    CalibrationError,
    OutcomeRecord,
    load_outcome_ledger,
    score_outcomes,
)
from orchestrator.calibration.writer import (
    MAX_RECORD_JSON_BYTES,
    SCHEMA_VERSION,
    append_outcome_record,
)


def _record_dict(record_id: str = "rec-1", **overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
        "record_id": record_id,
        "provider": "antigravity",
        "model": "gemini-helium",
        "task": "calibration-writer",
        "merged": True,
        "conflict_free": True,
        "first_pass_ci": True,
    }
    base.update(overrides)
    return base


class CalibrationWriterTests(unittest.TestCase):
    def _assert_authority_locks(
        self,
        result: dict[str, object],
        *,
        dry_run: bool,
        written: bool,
    ) -> None:
        self.assertEqual(result["schema_version"], SCHEMA_VERSION)
        self.assertIs(result["dry_run"], dry_run)
        self.assertIs(result["written"], written)
        self.assertIs(result["auto_applied"], False)
        self.assertIs(result["routing_mutated"], False)
        self.assertIs(result["scores_invented"], False)
        self.assertIs(result["authority_mutation"], False)

    def test_dry_run_default_nonexistent_file_and_missing_parents_no_write(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "nested" / "dir" / "ledger.json"
            result = append_outcome_record(target, _record_dict("dry-1"))
            self._assert_authority_locks(result, dry_run=True, written=False)
            self.assertEqual(result["record_id"], "dry-1")
            self.assertEqual(result["existing_count"], 0)
            self.assertEqual(result["new_count"], 1)
            self.assertFalse(target.exists())
            self.assertFalse((root / "nested").exists())

    def test_dry_run_default_existing_file_unchanged(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "ledger.json"
            original = '{"records": [\n  {"record_id": "orig-1", "provider": "p", "model": "m", "task": "t", "merged": true, "conflict_free": true, "first_pass_ci": true}\n]}\n'
            ledger.write_text(original, encoding="utf-8")
            before_bytes = ledger.read_bytes()

            result = append_outcome_record(ledger, _record_dict("dry-2"))
            self._assert_authority_locks(result, dry_run=True, written=False)
            self.assertEqual(result["existing_count"], 1)
            self.assertEqual(result["new_count"], 2)
            self.assertEqual(ledger.read_bytes(), before_bytes)

    def test_apply_creates_new_ledger_and_parent_dirs_preserving_none(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "deep" / "sub" / "ledger.json"
            rec = _record_dict(
                "new-1",
                quota_pts_delta=None,
                duration_minutes=None,
                human_edits=None,
                tests_added=None,
            )
            result = append_outcome_record(target, rec, apply=True)
            self._assert_authority_locks(result, dry_run=False, written=True)
            self.assertEqual(result["existing_count"], 0)
            self.assertEqual(result["new_count"], 1)
            self.assertTrue(target.exists())

            raw = json.loads(target.read_text(encoding="utf-8"))
            self.assertEqual(list(raw.keys()), ["records"])
            entry = raw["records"][0]
            self.assertIsNone(entry["quota_pts_delta"])
            self.assertIsNone(entry["duration_minutes"])
            self.assertIsNone(entry["human_edits"])
            self.assertIsNone(entry["tests_added"])

            loaded = load_outcome_ledger(target)
            self.assertEqual(len(loaded), 1)
            self.assertIsNone(loaded[0].quota_pts_delta)
            self.assertIsNone(loaded[0].duration_minutes)
            self.assertIsNone(loaded[0].human_edits)
            self.assertIsNone(loaded[0].tests_added)

            # No lingering temp files in parent directory.
            self.assertEqual([p.name for p in target.parent.iterdir()], ["ledger.json"])

    def test_apply_appends_atomically_and_preserves_prior_records(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "ledger.json"
            first = _record_dict(
                "r1",
                quota_pts_delta=2.5,
                duration_minutes=12.0,
                human_edits=1,
                tests_added=5,
            )
            second = OutcomeRecord(
                record_id="r2",
                provider="antigravity",
                model="gemini-helium",
                task="calibration-writer",
                merged=True,
                conflict_free=True,
                first_pass_ci=False,
                quota_pts_delta=None,
                duration_minutes=8.5,
                human_edits=None,
                tests_added=3,
            )
            third = _record_dict(
                "r3",
                merged=False,
                conflict_free=True,
                first_pass_ci=False,
                quota_pts_delta=0.0,
                human_edits=0,
                tests_added=0,
            )

            res1 = append_outcome_record(ledger, first, apply=True)
            res2 = append_outcome_record(ledger, second, apply=True)
            res3 = append_outcome_record(ledger, third, apply=True)

            self._assert_authority_locks(res1, dry_run=False, written=True)
            self._assert_authority_locks(res2, dry_run=False, written=True)
            self._assert_authority_locks(res3, dry_run=False, written=True)
            self.assertEqual((res2["existing_count"], res2["new_count"]), (1, 2))
            self.assertEqual((res3["existing_count"], res3["new_count"]), (2, 3))

            loaded = load_outcome_ledger(ledger)
            self.assertEqual([r.record_id for r in loaded], ["r1", "r2", "r3"])
            self.assertEqual(loaded[0].quota_pts_delta, 2.5)
            self.assertIsNone(loaded[1].quota_pts_delta)
            self.assertIsNone(loaded[1].human_edits)
            self.assertEqual(loaded[2].quota_pts_delta, 0.0)
            self.assertEqual(loaded[2].human_edits, 0)
            self.assertEqual(loaded[2].tests_added, 0)

            # Round-trip directly into score_outcomes().
            report = score_outcomes(loaded, min_samples=3)
            self.assertIs(report["proposal_only"], True)
            self.assertIs(report["auto_applied"], False)
            self.assertIs(report["routing_mutated"], False)
            self.assertIs(report["scores_invented"], False)
            self.assertIs(report["authority_mutation"], False)
            group = report["groups"][0]
            self.assertEqual(group["status"], "advisory")
            self.assertEqual(group["count"], 3)
            self.assertEqual(group["merged_count"], 2)
            # Only r1 is merged with measured quota_pts_delta.
            self.assertEqual(group["quota_samples"], 1)
            self.assertEqual(group["quota_pts_per_merged"], 2.5)
            self.assertEqual(group["total_tests_added"], 8)

    def test_duplicate_record_id_rejected_without_mutating_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "ledger.json"
            append_outcome_record(ledger, _record_dict("dup-1"), apply=True)
            before_bytes = ledger.read_bytes()

            with self.assertRaises(CalibrationError) as ctx:
                append_outcome_record(ledger, _record_dict("dup-1"), apply=True)
            self.assertIn("duplicate record_id", str(ctx.exception))
            self.assertEqual(ledger.read_bytes(), before_bytes)

            with self.assertRaises(CalibrationError):
                append_outcome_record(ledger, _record_dict("dup-1"), apply=False)
            self.assertEqual(ledger.read_bytes(), before_bytes)

    def test_credential_keys_rejected_recursively_without_leaking_values(self) -> None:
        cases = [
            _record_dict(token="secret-tok-val"),
            _record_dict(api_key="sk-secret-val"),
            _record_dict(Authorization="Bearer secret-bearer"),
            _record_dict(auth="yes"),
            _record_dict(pwd="pw-val"),
            _record_dict(task={"nested": {"client-secret": "cs-val"}}),
            _record_dict(provider=[{"private_key": "pk-val"}]),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "ledger.json"
            for bad in cases:
                with self.assertRaises(CalibrationError) as ctx:
                    append_outcome_record(ledger, bad, apply=True)
                msg = str(ctx.exception)
                self.assertIn("credential-like key", msg)
                for leak in ("secret-tok-val", "sk-secret-val", "secret-bearer", "cs-val", "pk-val"):
                    self.assertNotIn(leak, msg)
            self.assertFalse(ledger.exists())

    def test_non_finite_numbers_and_overflow_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "ledger.json"
            for bad_val in (float("nan"), float("inf"), float("-inf"), 10**400):
                for field in ("quota_pts_delta", "duration_minutes"):
                    with self.assertRaises(CalibrationError):
                        append_outcome_record(
                            ledger,
                            _record_dict(**{field: bad_val}),
                            apply=True,
                        )
            self.assertFalse(ledger.exists())

    def test_bool_as_number_and_non_bool_for_bool_fields_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "ledger.json"
            for field in ("quota_pts_delta", "duration_minutes", "human_edits", "tests_added"):
                for bad in (True, False):
                    with self.assertRaises(CalibrationError):
                        append_outcome_record(ledger, _record_dict(**{field: bad}), apply=True)
            for field in ("merged", "conflict_free", "first_pass_ci"):
                for bad in (1, 0, "true", None):
                    with self.assertRaises(CalibrationError):
                        append_outcome_record(ledger, _record_dict(**{field: bad}), apply=True)
            # Also reject invalid OutcomeRecord instances constructed directly.
            with self.assertRaises(CalibrationError):
                append_outcome_record(
                    ledger,
                    OutcomeRecord("r1", "p", "m", "t", True, True, True, human_edits=True),  # type: ignore[arg-type]
                    apply=True,
                )
            self.assertFalse(ledger.exists())

    def test_negative_wrong_type_unknown_keys_and_bad_identifiers_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "ledger.json"
            bad_records: list[dict[str, object]] = [
                _record_dict(quota_pts_delta=-0.1),
                _record_dict(duration_minutes=-1),
                _record_dict(human_edits=-1),
                _record_dict(human_edits=1.5),
                _record_dict(tests_added=-2),
                _record_dict(tests_added=2.0),
                _record_dict(quota_pts_delta="1.5"),
                _record_dict(unexpected="nope"),
                _record_dict(extra_metric=12),
            ]
            for field in ("record_id", "provider", "model", "task"):
                for bad_id in ("", "-dash", "has space", "bad\nid", "bad$char", "a" * 129):
                    bad_records.append(_record_dict(**{field: bad_id}))

            for bad in bad_records:
                with self.assertRaises(CalibrationError):
                    append_outcome_record(ledger, bad, apply=True)
            self.assertFalse(ledger.exists())

    def test_non_mapping_record_and_non_bool_apply_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "ledger.json"
            with self.assertRaises(CalibrationError):
                append_outcome_record(ledger, ["not", "a", "mapping"])  # type: ignore[arg-type]
            with self.assertRaises(CalibrationError):
                append_outcome_record(ledger, _record_dict(), apply=1)  # type: ignore[arg-type]
            self.assertFalse(ledger.exists())

    def test_symlinked_ledger_and_parent_rejected_without_target_leak(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            secret_target = root / "super-secret-target.json"
            secret_target.write_text('{"records": []}', encoding="utf-8")
            link_file = root / "ledger-link.json"
            link_file.symlink_to(secret_target)

            with self.assertRaises(CalibrationError) as ctx:
                append_outcome_record(link_file, _record_dict("s1"), apply=True)
            self.assertNotIn("super-secret-target", str(ctx.exception))
            self.assertNotIn(str(secret_target), str(ctx.exception))

            # Dangling symlink must also be refused.
            dangling = root / "dangling-link.json"
            dangling.symlink_to(root / "secret-nonexistent-target.json")
            with self.assertRaises(CalibrationError) as ctx_d:
                append_outcome_record(dangling, _record_dict("s2"), apply=True)
            self.assertNotIn("secret-nonexistent-target", str(ctx_d.exception))

            # Symlinked parent directory and symlink/../sibling traversal.
            real_dir = root / "secret-real-dir"
            real_dir.mkdir()
            sibling = root / "sibling"
            sibling.mkdir()
            link_dir = root / "linked-parent"
            link_dir.symlink_to(real_dir)

            for bad_path in (
                link_dir / "ledger.json",
                link_dir / "nested" / "ledger.json",
                link_dir / ".." / "sibling" / "ledger.json",
            ):
                with self.assertRaises(CalibrationError) as ctx_p:
                    append_outcome_record(bad_path, _record_dict("s3"), apply=True)
                self.assertNotIn("secret-real-dir", str(ctx_p.exception))
                self.assertNotIn(str(real_dir), str(ctx_p.exception))

            self.assertFalse((real_dir / "ledger.json").exists())
            self.assertFalse((sibling / "ledger.json").exists())

    def test_directory_ledger_path_and_trailing_slash_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(CalibrationError):
                append_outcome_record(root, _record_dict("d1"), apply=True)
            with self.assertRaises(CalibrationError):
                append_outcome_record(f"{root}/sub/", _record_dict("d2"), apply=True)  # type: ignore[arg-type]
            with self.assertRaises(CalibrationError):
                append_outcome_record(root / "sub" / "..", _record_dict("d3"), apply=True)
            self.assertFalse((root / "sub").exists())


class CalibrationWriterCliTests(unittest.TestCase):
    def _run_cli(
        self,
        args: list[str],
        *,
        stdin_text: str | None = None,
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-B", "-m", "orchestrator.calibration.writer", *args],
            input=stdin_text,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_cli_stdin_dry_run_then_apply(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "nested" / "ledger.json"
            payload = json.dumps(_record_dict("cli-1", tests_added=4, quota_pts_delta=None))

            # Default is dry-run: zero writes, no parent dir created.
            dry = self._run_cli(["--ledger", str(ledger)], stdin_text=payload)
            self.assertEqual(dry.returncode, 0, msg=dry.stderr)
            dry_out = json.loads(dry.stdout)
            self.assertEqual(dry_out["schema_version"], SCHEMA_VERSION)
            self.assertIs(dry_out["dry_run"], True)
            self.assertIs(dry_out["written"], False)
            self.assertIs(dry_out["auto_applied"], False)
            self.assertIs(dry_out["routing_mutated"], False)
            self.assertIs(dry_out["scores_invented"], False)
            self.assertIs(dry_out["authority_mutation"], False)
            self.assertEqual(dry_out["existing_count"], 0)
            self.assertEqual(dry_out["new_count"], 1)
            self.assertFalse(ledger.exists())
            self.assertFalse(ledger.parent.exists())

            # With --apply: creates parent dir and writes record atomically.
            applied = self._run_cli(
                ["--ledger", str(ledger), "--apply", "--format", "json"],
                stdin_text=payload,
            )
            self.assertEqual(applied.returncode, 0, msg=applied.stderr)
            app_out = json.loads(applied.stdout)
            self.assertIs(app_out["dry_run"], False)
            self.assertIs(app_out["written"], True)
            self.assertIs(app_out["auto_applied"], False)
            self.assertIs(app_out["routing_mutated"], False)
            self.assertIs(app_out["scores_invented"], False)
            self.assertIs(app_out["authority_mutation"], False)

            loaded = load_outcome_ledger(ledger)
            self.assertEqual(len(loaded), 1)
            self.assertEqual(loaded[0].record_id, "cli-1")
            self.assertEqual(loaded[0].tests_added, 4)
            self.assertIsNone(loaded[0].quota_pts_delta)

    def test_cli_record_json_file_and_symlink_rejection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ledger = root / "ledger.json"
            secret_rec = root / "secret-record-source.json"
            secret_rec.write_text(json.dumps(_record_dict("file-1")), encoding="utf-8")
            link_rec = root / "record-link.json"
            link_rec.symlink_to(secret_rec)

            # Symlinked --record-json must fail without leaking target path.
            bad = self._run_cli(
                ["--ledger", str(ledger), "--record-json", str(link_rec), "--apply"]
            )
            self.assertNotEqual(bad.returncode, 0)
            self.assertNotIn("secret-record-source", bad.stderr)
            self.assertNotIn(str(secret_rec), bad.stderr)
            self.assertFalse(ledger.exists())

            # Regular --record-json succeeds.
            ok = self._run_cli(
                ["--ledger", str(ledger), "--record-json", str(secret_rec), "--apply"]
            )
            self.assertEqual(ok.returncode, 0, msg=ok.stderr)
            self.assertEqual([r.record_id for r in load_outcome_ledger(ledger)], ["file-1"])

            # Symlinked --ledger via CLI must fail without leaking target path.
            secret_ledger = root / "secret-ledger-target.json"
            secret_ledger.write_text('{"records": []}', encoding="utf-8")
            link_ledger = root / "ledger-link.json"
            link_ledger.symlink_to(secret_ledger)
            bad_ledger = self._run_cli(
                ["--ledger", str(link_ledger), "--record-json", str(secret_rec), "--apply"]
            )
            self.assertNotEqual(bad_ledger.returncode, 0)
            self.assertNotIn("secret-ledger-target", bad_ledger.stderr)

    def test_cli_rejects_nan_infinity_credential_duplicate_and_oversized_stdin(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "ledger.json"
            append_outcome_record(ledger, _record_dict("exists-1"), apply=True)
            before_bytes = ledger.read_bytes()

            cases = [
                '{"record_id":"n1","provider":"p","model":"m","task":"t","merged":true,"conflict_free":true,"first_pass_ci":true,"quota_pts_delta":NaN}',
                '{"record_id":"n2","provider":"p","model":"m","task":"t","merged":true,"conflict_free":true,"first_pass_ci":true,"duration_minutes":Infinity}',
                '{"record_id":"n3","provider":"p","model":"m","task":"t","merged":true,"conflict_free":true,"first_pass_ci":true,"api_key":"sk-nope"}',
                '{"record_id":"n4","provider":"p","model":"m","task":"t","merged":true,"conflict_free":true,"first_pass_ci":true,"extra":"nope"}',
                '{"record_id":"n5","record_id":"n6","provider":"p","model":"m","task":"t","merged":true,"conflict_free":true,"first_pass_ci":true}',
                "[]",
                json.dumps(_record_dict("exists-1")),
                " " * (MAX_RECORD_JSON_BYTES + 1),
            ]
            for raw in cases:
                proc = self._run_cli(["--ledger", str(ledger), "--apply"], stdin_text=raw)
                self.assertNotEqual(proc.returncode, 0, msg=f"expected failure for {raw[:60]!r}")
                self.assertNotIn("sk-nope", proc.stderr)
                self.assertEqual(ledger.read_bytes(), before_bytes)


if __name__ == "__main__":
    unittest.main()
