"""Tests for content-addressed dispatch receipts and verifier (#440)."""

from __future__ import annotations

import copy
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

from orchestrator.execution.contract import ExecutionError, locked_authority_fields
from orchestrator.execution.fixtures import build_fixture_registry
from orchestrator.execution.receipts import (
    SCHEMA_VERSION,
    compare_receipts,
    create_receipt,
    load_receipts,
    main,
    verify_receipt,
)
from orchestrator.execution.router_bridge import build_dispatch_plan

FUTURE = 4_102_444_800
APPROVED_PLAN = "- Plan ID: sample\n- Status: **APPROVED**\n"
DENIED_PLAN = "- Plan ID: sample\n- Status: **NOT APPROVED**\n"
OPUS, HELIUM, ASTRA = "claude-opus-5-6", "gemini-helium", "gpt-6.3-astra"
ALL_MODELS = [OPUS, HELIUM, ASTRA]
FIXED_TIME = "2026-12-25T06:40:00Z"


def _window(provider: str, name: str, remaining: int, status: str = "fresh") -> dict:
    return {
        "provider": provider,
        "window": name,
        "remaining": remaining,
        "status": status,
        "reset_at": FUTURE,
    }


HEALTHY_WINDOWS = [
    _window("cursor", "monthly", 40),
    _window("antigravity", "daily", 40),
    _window("codex", "weekly", 60),
    _window("codex", "short", 90),
]


def _recompute_digest(payload: dict) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return f"sha256:{hashlib.sha256(raw.encode('utf-8')).hexdigest()}"


def _make_prepared_plan(**overrides) -> dict:
    plan = build_dispatch_plan(
        overrides.pop("task", "coding"),
        overrides.pop("available", ALL_MODELS),
        overrides.pop("windows", HEALTHY_WINDOWS),
        overrides.pop("plan_text", APPROVED_PLAN),
        overrides.pop("plan_id", "sample"),
        build_fixture_registry(),
        objective=overrides.pop("objective", "Add receipt verifier"),
        **overrides,
    )
    assert plan["status"] == "prepared"
    return plan


def _make_held_plan(**overrides) -> dict:
    plan = build_dispatch_plan(
        overrides.pop("task", "coding"),
        overrides.pop("available", ALL_MODELS),
        overrides.pop("windows", HEALTHY_WINDOWS),
        overrides.pop("plan_text", DENIED_PLAN),
        overrides.pop("plan_id", "sample"),
        build_fixture_registry(),
        **overrides,
    )
    assert plan["status"] == "held"
    return plan


class CreateAndVerifyReceiptTests(unittest.TestCase):
    def test_round_trip_prepared_dispatch_plans(self) -> None:
        cases = (
            ("coding", {}, "cursor", OPUS),
            ("execution", {}, "antigravity", HELIUM),
            ("decision", {"cost": 1}, "codex", ASTRA),
        )
        for task, options, expected_provider, expected_model in cases:
            with self.subTest(task=task):
                plan = _make_prepared_plan(task=task, **options)
                receipt = create_receipt(plan, created_at=FIXED_TIME)
                self.assertEqual(receipt["schema_version"], SCHEMA_VERSION)
                self.assertEqual(receipt["created_at"], FIXED_TIME)
                self.assertTrue(receipt["receipt_digest"].startswith("sha256:"))
                payload = receipt["payload"]
                self.assertEqual(payload["status"], "prepared")
                self.assertEqual(payload["provider"], expected_provider)
                self.assertEqual(payload["model"], expected_model)
                self.assertEqual(payload["task"], task)
                self.assertEqual(payload["objective"], "Add receipt verifier")
                self.assertEqual(payload["plan_id"], "sample")
                self.assertEqual(payload["plan_revision"], plan["plan_revision"])
                self.assertIs(payload["dry_run"], True)
                self.assertIs(payload["dispatched"], False)
                for key in locked_authority_fields():
                    self.assertIs(payload[key], False)
                result = verify_receipt(receipt)
                self.assertTrue(result["valid"], result["reasons"])
                self.assertEqual(result["receipt_digest"], receipt["receipt_digest"])
                self.assertEqual(result["computed_digest"], receipt["receipt_digest"])

    def test_round_trip_held_dispatch_plans(self) -> None:
        cases = (
            {"plan_text": DENIED_PLAN, "plan_id": "sample"},
            {"plan_text": APPROVED_PLAN, "plan_id": "../unsafe"},
            {
                "plan_text": APPROVED_PLAN,
                "plan_id": "sample",
                "windows": [_window("cursor", "monthly", 90, "stale")],
            },
        )
        for kwargs in cases:
            with self.subTest(kwargs=kwargs):
                plan = _make_held_plan(**kwargs)
                receipt = create_receipt(plan, created_at=FIXED_TIME)
                self.assertEqual(receipt["payload"]["status"], "held")
                self.assertIsNone(receipt["payload"]["provider"])
                self.assertIsNone(receipt["payload"]["model"])
                result = verify_receipt(receipt)
                self.assertTrue(result["valid"], result["reasons"])

    def test_digest_is_deterministic_across_timestamps(self) -> None:
        plan = _make_prepared_plan()
        r1 = create_receipt(plan, created_at="2026-12-25T06:00:00Z")
        r2 = create_receipt(plan, created_at="2026-12-25T07:00:00Z")
        self.assertEqual(r1["receipt_digest"], r2["receipt_digest"])
        self.assertEqual(r1["payload"], r2["payload"])

    def test_create_receipt_rejects_invalid_inputs(self) -> None:
        base = _make_prepared_plan()
        bad_plans = [
            None,
            [],
            "not-a-plan",
            {**base, "status": "running"},
            {**base, "dry_run": False},
            {**base, "dry_run": 1},
            {**base, "dispatched": True},
            {**base, "dispatched": 0},
            {**base, "plan_id": "../bad"},
            {**base, "plan_id": "bad id"},
            {**base, "extra": float("nan")},
            {**base, "extra": float("inf")},
            {**base, "extra": float("-inf")},
            {**base, "token": "sk-test"},
            {**base, "nested": {"api_key": "abc"}},
            {**base, "nested": {"apiKey": "abc"}},
            {**base, "nested": {"clientSecret": "abc"}},
            {**base, "preparation": {**base["preparation"], "password": "pw"}},
            {**base, "authorization": "Bearer xyz"},
            {**base, "provider": None},
            {**base, "model": ""},
        ]
        for key in locked_authority_fields():
            bad_plans.append({**base, key: True})
            bad_plans.append({**base, key: 0})
            missing = dict(base)
            missing.pop(key)
            bad_plans.append(missing)

        for idx, bad in enumerate(bad_plans):
            with self.subTest(index=idx):
                with self.assertRaises(ExecutionError):
                    create_receipt(bad, created_at=FIXED_TIME)  # type: ignore[arg-type]

        with self.assertRaises(ExecutionError):
            create_receipt(base, created_at="bad\nline")
        with self.assertRaises(ExecutionError):
            create_receipt(base, created_at="   ")


class TamperingAndVerifyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.receipt = create_receipt(_make_prepared_plan(), created_at=FIXED_TIME)

    def test_tampered_fields_fail_verification(self) -> None:
        mutations = [
            ("provider", "codex"),
            ("model", ASTRA),
            ("plan_revision", "deadbeefdeadbeef"),
            ("status", "held"),
            ("dry_run", False),
            ("dispatched", True),
            ("approved_for_execution", True),
            ("auto_substituted_provider", True),
            ("authority_mutation", True),
            ("bypassed_plan_gate", True),
            ("auto_merged", True),
        ]
        for field, value in mutations:
            with self.subTest(field=field, value=value):
                tampered = copy.deepcopy(self.receipt)
                tampered["payload"][field] = value
                result = verify_receipt(tampered)
                self.assertFalse(result["valid"])
                self.assertIn("receipt_digest mismatch", result["reasons"])

    def test_recomputed_digest_cannot_bypass_authority_locks(self) -> None:
        for field, value in (
            ("dry_run", False),
            ("dispatched", True),
            ("approved_for_execution", True),
            ("auto_substituted_provider", True),
            ("status", "held"),
        ):
            with self.subTest(field=field):
                tampered = copy.deepcopy(self.receipt)
                tampered["payload"][field] = value
                tampered["receipt_digest"] = _recompute_digest(tampered["payload"])
                result = verify_receipt(tampered)
                self.assertFalse(result["valid"])
                self.assertEqual(result["receipt_digest"], result["computed_digest"])

    def test_wrong_digest_schema_nan_and_credentials_rejected(self) -> None:
        wrong_digest = copy.deepcopy(self.receipt)
        wrong_digest["receipt_digest"] = "sha256:" + ("0" * 64)
        self.assertFalse(verify_receipt(wrong_digest)["valid"])

        bad_schema = copy.deepcopy(self.receipt)
        bad_schema["schema_version"] = "northstar.execution_receipt.v99"
        self.assertFalse(verify_receipt(bad_schema)["valid"])

        with_nan = copy.deepcopy(self.receipt)
        with_nan["payload"]["extra"] = float("nan")
        self.assertFalse(verify_receipt(with_nan)["valid"])

        with_inf = copy.deepcopy(self.receipt)
        with_inf["top_extra"] = float("inf")
        self.assertFalse(verify_receipt(with_inf)["valid"])

        with_secret = copy.deepcopy(self.receipt)
        with_secret["payload"]["api_key"] = "dummy"
        with_secret["receipt_digest"] = _recompute_digest(with_secret["payload"])
        self.assertFalse(verify_receipt(with_secret)["valid"])

        with_top_secret = copy.deepcopy(self.receipt)
        with_top_secret["token"] = "dummy"
        self.assertFalse(verify_receipt(with_top_secret)["valid"])

        missing_key = copy.deepcopy(self.receipt)
        del missing_key["created_at"]
        self.assertFalse(verify_receipt(missing_key)["valid"])

    def test_verify_never_raises_on_malformed_inputs(self) -> None:
        cyclic: dict = {}
        cyclic["self"] = cyclic
        for bad in (None, [], "abc", 42, {}, {"payload": "nope"}, cyclic):
            with self.subTest(bad=repr(bad)[:40]):
                result = verify_receipt(bad)
                self.assertFalse(result["valid"])
                self.assertTrue(result["reasons"])


class CompareReceiptsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.expected = create_receipt(_make_prepared_plan(), created_at=FIXED_TIME)

    def test_identical_receipts_match(self) -> None:
        actual = create_receipt(_make_prepared_plan(), created_at="2026-12-25T07:00:00Z")
        diff = compare_receipts(self.expected, actual)
        self.assertTrue(diff["expected_valid"])
        self.assertTrue(diff["actual_valid"])
        self.assertTrue(diff["matches"])
        self.assertEqual(diff["diffs"], [])
        self.assertFalse(diff["plan_revision_changed"])
        self.assertFalse(diff["provider_changed"])
        self.assertFalse(diff["model_changed"])
        self.assertFalse(diff["status_changed"])
        self.assertFalse(diff["authority_lock_broken"])

    def test_revision_provider_model_and_status_drift(self) -> None:
        rev_plan = _make_prepared_plan(
            plan_text="- Plan ID: sample\n- Status: **IN PROGRESS**\n"
        )
        rev_diff = compare_receipts(self.expected, create_receipt(rev_plan, created_at=FIXED_TIME))
        self.assertFalse(rev_diff["matches"])
        self.assertTrue(rev_diff["plan_revision_changed"])
        self.assertIn("plan_revision", rev_diff["diffs"])

        other_plan = _make_prepared_plan(task="execution")
        pm_diff = compare_receipts(self.expected, create_receipt(other_plan, created_at=FIXED_TIME))
        self.assertFalse(pm_diff["matches"])
        self.assertTrue(pm_diff["provider_changed"])
        self.assertTrue(pm_diff["model_changed"])

        held_diff = compare_receipts(
            self.expected, create_receipt(_make_held_plan(), created_at=FIXED_TIME)
        )
        self.assertFalse(held_diff["matches"])
        self.assertTrue(held_diff["status_changed"])
        self.assertTrue(held_diff["provider_changed"])
        self.assertTrue(held_diff["model_changed"])

    def test_authority_lock_broken_flag(self) -> None:
        tampered = copy.deepcopy(self.expected)
        tampered["payload"]["approved_for_execution"] = True
        tampered["receipt_digest"] = _recompute_digest(tampered["payload"])
        diff = compare_receipts(self.expected, tampered)
        self.assertTrue(diff["expected_valid"])
        self.assertFalse(diff["actual_valid"])
        self.assertFalse(diff["matches"])
        self.assertTrue(diff["authority_lock_broken"])
        self.assertIn("approved_for_execution", diff["diffs"])

        missing_lock = copy.deepcopy(self.expected)
        del missing_lock["payload"]["dry_run"]
        diff_missing = compare_receipts(self.expected, missing_lock)
        self.assertFalse(diff_missing["actual_valid"])
        self.assertFalse(diff_missing["matches"])
        self.assertTrue(diff_missing["authority_lock_broken"])

    def test_bool_vs_int_distinction_and_malformed_compare(self) -> None:
        int_zero = copy.deepcopy(self.expected)
        int_zero["payload"]["dispatched"] = 0
        diff = compare_receipts(self.expected, int_zero)
        self.assertFalse(diff["matches"])
        self.assertTrue(diff["authority_lock_broken"])
        self.assertIn("dispatched", diff["diffs"])

        bad = compare_receipts(None, self.expected)  # type: ignore[arg-type]
        self.assertFalse(bad["expected_valid"])
        self.assertTrue(bad["actual_valid"])
        self.assertFalse(bad["matches"])


class LoadReceiptsAndCliTests(unittest.TestCase):
    def test_load_valid_jsonl_skips_blank_lines(self) -> None:
        r1 = create_receipt(_make_prepared_plan(), created_at=FIXED_TIME)
        r2 = create_receipt(_make_held_plan(), created_at=FIXED_TIME)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "receipts.jsonl"
            path.write_text(
                json.dumps(r1) + "\n\n" + json.dumps(r2) + "\n",
                encoding="utf-8",
            )
            loaded = load_receipts(path)
            self.assertEqual(loaded, [r1, r2])

    def test_load_rejects_duplicate_digest_nan_credentials_and_non_objects(self) -> None:
        r1 = create_receipt(_make_prepared_plan(), created_at=FIXED_TIME)
        with tempfile.TemporaryDirectory() as tmp:
            dup = Path(tmp) / "dup.jsonl"
            dup.write_text(json.dumps(r1) + "\n" + json.dumps(r1) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ExecutionError, "duplicate receipt_digest"):
                load_receipts(dup)

            nan_file = Path(tmp) / "nan.jsonl"
            nan_file.write_text('{"x": NaN}\n', encoding="utf-8")
            with self.assertRaisesRegex(ExecutionError, "non-finite"):
                load_receipts(nan_file)

            non_obj = Path(tmp) / "list.jsonl"
            non_obj.write_text("[1, 2, 3]\n", encoding="utf-8")
            with self.assertRaisesRegex(ExecutionError, "JSON object"):
                load_receipts(non_obj)

            cred = Path(tmp) / "cred.jsonl"
            cred.write_text('{"secret": "value"}\n', encoding="utf-8")
            with self.assertRaisesRegex(ExecutionError, "credential-like key"):
                load_receipts(cred)

            with self.assertRaises(ExecutionError):
                load_receipts(Path(tmp) / "bad\x00name.jsonl")

            with self.assertRaises(ExecutionError):
                load_receipts(Path(tmp))

    def test_load_rejects_symlinks_without_leaking_targets(self) -> None:
        r1 = create_receipt(_make_prepared_plan(), created_at=FIXED_TIME)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            secret_dir = root / "super-secret-target-dir"
            secret_dir.mkdir()
            real_file = secret_dir / "receipts.jsonl"
            real_file.write_text(json.dumps(r1) + "\n", encoding="utf-8")

            link_file = root / "link.jsonl"
            os.symlink(real_file, link_file)
            with self.assertRaises(ExecutionError) as ctx_file:
                load_receipts(link_file)
            self.assertNotIn("super-secret-target-dir", str(ctx_file.exception))

            link_dir = root / "link-dir"
            os.symlink(secret_dir, link_dir)
            with self.assertRaises(ExecutionError) as ctx_parent:
                load_receipts(link_dir / "receipts.jsonl")
            self.assertNotIn("super-secret-target-dir", str(ctx_parent.exception))

            sibling = root / "sibling"
            sibling.mkdir()
            sibling_file = sibling / "receipts.jsonl"
            sibling_file.write_text(json.dumps(r1) + "\n", encoding="utf-8")
            traversal = link_dir / ".." / "sibling" / "receipts.jsonl"
            with self.assertRaises(ExecutionError) as ctx_trav:
                load_receipts(traversal)
            self.assertNotIn("super-secret-target-dir", str(ctx_trav.exception))

    def test_cli_verify_and_compare(self) -> None:
        r_good = create_receipt(_make_prepared_plan(), created_at=FIXED_TIME)
        r_other = create_receipt(_make_prepared_plan(task="execution"), created_at=FIXED_TIME)
        r_bad = copy.deepcopy(r_good)
        r_bad["payload"]["provider"] = "codex"

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            good_jsonl = root / "good.jsonl"
            good_jsonl.write_text(json.dumps(r_good) + "\n", encoding="utf-8")

            bad_jsonl = root / "bad.jsonl"
            bad_jsonl.write_text(json.dumps(r_bad) + "\n", encoding="utf-8")

            empty_jsonl = root / "empty.jsonl"
            empty_jsonl.write_text("\n", encoding="utf-8")

            other_json = root / "other.json"
            other_json.write_text(json.dumps(r_other, indent=2), encoding="utf-8")

            multi_jsonl = root / "multi.jsonl"
            multi_jsonl.write_text(
                json.dumps(r_good) + "\n" + json.dumps(r_other) + "\n",
                encoding="utf-8",
            )

            secret_target = root / "secret-cli-target.jsonl"
            secret_target.write_text(json.dumps(r_good) + "\n", encoding="utf-8")
            link_path = root / "cli-link.jsonl"
            os.symlink(secret_target, link_path)

            out = io.StringIO()
            err = io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = main(["verify", "--path", str(good_jsonl), "--json"])
            self.assertEqual(code, 0)
            parsed = json.loads(out.getvalue())
            self.assertTrue(parsed["valid"])
            self.assertEqual(parsed["count"], 1)

            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = main(["verify", "--path", str(bad_jsonl), "--json"])
            self.assertEqual(code, 1)
            self.assertFalse(json.loads(out.getvalue())["valid"])

            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = main(["verify", "--path", str(empty_jsonl)])
            self.assertEqual(code, 1)

            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = main(["verify", "--path", str(link_path)])
            self.assertEqual(code, 1)
            self.assertNotIn("secret-cli-target", err.getvalue())

            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = main(
                    [
                        "compare",
                        "--expected",
                        str(good_jsonl),
                        "--actual",
                        str(good_jsonl),
                        "--json",
                    ]
                )
            self.assertEqual(code, 0)
            self.assertTrue(json.loads(out.getvalue())["matches"])

            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = main(
                    [
                        "compare",
                        "--expected",
                        str(good_jsonl),
                        "--actual",
                        str(other_json),
                        "--json",
                    ]
                )
            self.assertEqual(code, 1)
            cmp_data = json.loads(out.getvalue())
            self.assertFalse(cmp_data["matches"])
            self.assertTrue(cmp_data["provider_changed"])
            self.assertTrue(cmp_data["model_changed"])

            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = main(
                    [
                        "compare",
                        "--expected",
                        str(good_jsonl),
                        "--actual",
                        str(multi_jsonl),
                    ]
                )
            self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
