"""Unit tests for offline HMAC-SHA256 K1 approval attestation (issue #449)."""

from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from orchestrator.kernel.attestation import (
    AttestationError,
    MIN_KEY_BYTES,
    SCHEMA_VERSION,
    create_approval_attestation,
    main,
    verify_approval_attestation,
)
from orchestrator.kernel.authority import revision_hash

TEST_KEY = b"synthetic-test-key-0123456789abcdef"
OTHER_KEY = b"different-test-key-fedcba9876543210"
PLAN_ID = "northstar-sample-plan"
PLAN = (
    f"# Implementation Plan\n"
    f"- Plan ID: {PLAN_ID}\n"
    f"- Status: **APPROVED**\n"
    f"### Wave A — Attestation\n"
)
APPROVED_AT = "2026-12-25T07:00:00Z"


class AttestationCreateVerifyTests(unittest.TestCase):
    def test_round_trip_valid(self) -> None:
        att = create_approval_attestation(
            PLAN,
            PLAN_ID,
            "Captain Test",
            TEST_KEY,
            approved_at=APPROVED_AT,
        )
        self.assertEqual(att["schema_version"], SCHEMA_VERSION)
        self.assertEqual(att["plan_id"], PLAN_ID)
        self.assertEqual(att["plan_revision"], revision_hash(PLAN))
        self.assertEqual(att["plan_state"], "APPROVED")
        self.assertEqual(att["approved_by"], "Captain Test")
        self.assertEqual(att["approved_at"], APPROVED_AT)
        self.assertTrue(att["signature"].startswith("hmac-sha256:"))
        self.assertIs(att["authority_mutation"], False)
        self.assertIs(att["replaces_git_signing"], False)
        self.assertNotIn(TEST_KEY.decode("utf-8"), json.dumps(att))

        result = verify_approval_attestation(att, PLAN, PLAN_ID, TEST_KEY)
        self.assertTrue(result["valid"])
        self.assertEqual(result["reasons"], [])
        self.assertEqual(result["plan_id"], PLAN_ID)
        self.assertEqual(result["plan_revision"], revision_hash(PLAN))
        self.assertIs(result["replaces_git_signing"], False)

    def test_default_approved_at_generated(self) -> None:
        att = create_approval_attestation(PLAN, PLAN_ID, "Captain", TEST_KEY)
        self.assertTrue(att["approved_at"].endswith("Z"))
        result = verify_approval_attestation(att, PLAN, PLAN_ID, TEST_KEY)
        self.assertTrue(result["valid"])

    def test_one_byte_plan_edit_breaks_verification(self) -> None:
        att = create_approval_attestation(
            PLAN, PLAN_ID, "Captain", TEST_KEY, approved_at=APPROVED_AT
        )
        for edited in (PLAN + " ", PLAN + "\n", PLAN.replace("Wave A", "Wave B")):
            with self.subTest(edited=edited):
                result = verify_approval_attestation(att, edited, PLAN_ID, TEST_KEY)
                self.assertFalse(result["valid"])
                self.assertTrue(
                    any("plan_revision" in r for r in result["reasons"])
                )

    def test_invalid_plan_states_and_ids_refused_on_create_and_verify(self) -> None:
        valid_att = create_approval_attestation(
            PLAN, PLAN_ID, "Captain", TEST_KEY, approved_at=APPROVED_AT
        )
        bad_plans = {
            "not_approved": PLAN.replace("APPROVED", "NOT APPROVED"),
            "awaiting_approval": PLAN.replace("APPROVED", "AWAITING APPROVAL"),
            "paused": PLAN.replace("APPROVED", "PAUSED"),
            "conflicting_status": PLAN + "| Status | PAUSED |\n",
            "conflicting_id": PLAN + "- Plan ID: other-plan\n",
            "mismatched_id": PLAN.replace(PLAN_ID, "other-plan"),
            "missing_id": "- Status: **APPROVED**\n",
            "missing_status": f"- Plan ID: {PLAN_ID}\n",
            "commented": f"<!--\n{PLAN}-->\n",
            "fenced_backticks": f"```md\n{PLAN}```\n",
            "fenced_tildes": f"~~~md\n{PLAN}~~~\n",
        }
        for label, bad_plan in bad_plans.items():
            with self.subTest(case=label):
                with self.assertRaises(AttestationError):
                    create_approval_attestation(
                        bad_plan, PLAN_ID, "Captain", TEST_KEY, approved_at=APPROVED_AT
                    )
                result = verify_approval_attestation(
                    valid_att, bad_plan, PLAN_ID, TEST_KEY
                )
                self.assertFalse(result["valid"])

    def test_mismatched_expected_plan_id_rejected(self) -> None:
        att = create_approval_attestation(
            PLAN, PLAN_ID, "Captain", TEST_KEY, approved_at=APPROVED_AT
        )
        result = verify_approval_attestation(att, PLAN, "other-plan", TEST_KEY)
        self.assertFalse(result["valid"])
        with self.assertRaises(AttestationError):
            create_approval_attestation(
                PLAN, "bad plan id", "Captain", TEST_KEY, approved_at=APPROVED_AT
            )
        invalid_id_result = verify_approval_attestation(
            att, PLAN, "bad plan id", TEST_KEY
        )
        self.assertFalse(invalid_id_result["valid"])

    def test_secret_key_validation_and_no_leak(self) -> None:
        short_key = b"short-secret-12"
        self.assertLess(len(short_key), MIN_KEY_BYTES)
        str_key = "string-key-should-never-leak-123456"
        att = create_approval_attestation(
            PLAN, PLAN_ID, "Captain", TEST_KEY, approved_at=APPROVED_AT
        )

        # Wrong key on verify.
        wrong = verify_approval_attestation(att, PLAN, PLAN_ID, OTHER_KEY)
        self.assertFalse(wrong["valid"])
        self.assertNotIn(OTHER_KEY.decode("utf-8"), json.dumps(wrong))
        self.assertNotIn(TEST_KEY.decode("utf-8"), json.dumps(wrong))

        # Short and non-bytes keys rejected on create without leaking value.
        for bad_key, needle in (
            (short_key, short_key.decode("utf-8")),
            (str_key, str_key),
            (bytearray(TEST_KEY), TEST_KEY.decode("utf-8")),
            (None, "None"),
        ):
            with self.subTest(bad_key_type=type(bad_key).__name__):
                with self.assertRaises(AttestationError) as ctx:
                    create_approval_attestation(
                        PLAN, PLAN_ID, "Captain", bad_key, approved_at=APPROVED_AT  # type: ignore[arg-type]
                    )
                if bad_key is not None:
                    self.assertNotIn(needle, str(ctx.exception))

                result = verify_approval_attestation(att, PLAN, PLAN_ID, bad_key)
                self.assertFalse(result["valid"])
                self.assertIs(result["replaces_git_signing"], False)
                if bad_key is not None:
                    self.assertNotIn(needle, json.dumps(result))

    def test_approved_by_and_approved_at_control_and_bidi_rejected(self) -> None:
        for bad_text in (
            "",
            "   ",
            "Captain\nLine2",
            "Captain\rLine2",
            "Captain\tTab",
            "Captain\u202eOverride",
            "Captain\u2028Sep",
            "Captain\u2029Para",
            "Captain\ud800Surrogate",
        ):
            with self.subTest(bad_text=repr(bad_text)):
                with self.assertRaises(AttestationError):
                    create_approval_attestation(
                        PLAN, PLAN_ID, bad_text, TEST_KEY, approved_at=APPROVED_AT
                    )
                with self.assertRaises(AttestationError):
                    create_approval_attestation(
                        PLAN, PLAN_ID, "Captain", TEST_KEY, approved_at=bad_text
                    )

    def test_tampered_fields_and_malformed_inputs_never_raise(self) -> None:
        base = create_approval_attestation(
            PLAN, PLAN_ID, "Captain", TEST_KEY, approved_at=APPROVED_AT
        )
        tampered_cases: dict[str, object] = {
            "approved_by": {**base, "approved_by": "Mallory"},
            "approved_at": {**base, "approved_at": "2026-12-25T07:00:01Z"},
            "signature_flip": {
                **base,
                "signature": base["signature"][:-1]
                + ("0" if base["signature"][-1] != "0" else "1"),
            },
            "signature_bad_prefix": {
                **base,
                "signature": "sha256:" + base["signature"].split(":", 1)[1],
            },
            "signature_uppercase": {
                **base,
                "signature": "hmac-sha256:"
                + base["signature"].split(":", 1)[1].upper(),
            },
            "wrong_schema": {**base, "schema_version": "northstar.other.v99"},
            "wrong_state": {**base, "plan_state": "PAUSED"},
            "authority_mutation_true": {**base, "authority_mutation": True},
            "authority_mutation_int": {**base, "authority_mutation": 0},
            "replaces_git_signing_true": {**base, "replaces_git_signing": True},
            "extra_field": {**base, "unexpected": "value"},
            "missing_signature": {k: v for k, v in base.items() if k != "signature"},
            "missing_approved_by": {
                k: v for k, v in base.items() if k != "approved_by"
            },
            "non_dict_list": [base],
            "non_dict_str": "not-a-dict",
            "non_dict_none": None,
            "non_dict_int": 42,
        }
        for label, candidate in tampered_cases.items():
            with self.subTest(case=label):
                result = verify_approval_attestation(
                    candidate, PLAN, PLAN_ID, TEST_KEY
                )
                self.assertFalse(result["valid"])
                self.assertTrue(result["reasons"])
                self.assertIs(result["replaces_git_signing"], False)


class AttestationCLITests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.plan_path = self.root / "IMPLEMENTATION_PLAN.md"
        self.plan_path.write_text(PLAN, encoding="utf-8")
        self.att = create_approval_attestation(
            PLAN, PLAN_ID, "Captain", TEST_KEY, approved_at=APPROVED_AT
        )
        self.att_path = self.root / "approval.json"
        self.att_path.write_text(json.dumps(self.att), encoding="utf-8")

    def _run_cli(
        self, argv: list[str], env: dict[str, str]
    ) -> tuple[int, str, str]:
        stdout = io.StringIO()
        stderr = io.StringIO()
        with patch.dict(os.environ, env, clear=True), \
                redirect_stdout(stdout), \
                redirect_stderr(stderr):
            code = main(argv)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_cli_verify_valid_exit_0(self) -> None:
        key_val = TEST_KEY.decode("utf-8")
        code, out, err = self._run_cli(
            [
                "verify",
                "--plan",
                str(self.plan_path),
                "--attestation",
                str(self.att_path),
                "--plan-id",
                PLAN_ID,
                "--key-env",
                "NORTHSTAR_TEST_HMAC_KEY",
                "--json",
            ],
            {"NORTHSTAR_TEST_HMAC_KEY": key_val},
        )
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertNotIn(key_val, out)
        payload = json.loads(out)
        self.assertTrue(payload["valid"])
        self.assertIs(payload["replaces_git_signing"], False)

    def test_cli_verify_human_output_valid_and_invalid(self) -> None:
        key_val = TEST_KEY.decode("utf-8")
        code, out, err = self._run_cli(
            [
                "verify",
                "--plan",
                str(self.plan_path),
                "--attestation",
                str(self.att_path),
                "--plan-id",
                PLAN_ID,
                "--key-env",
                "NORTHSTAR_TEST_HMAC_KEY",
            ],
            {"NORTHSTAR_TEST_HMAC_KEY": key_val},
        )
        self.assertEqual(code, 0)
        self.assertIn("valid", out)
        self.assertNotIn(key_val, out + err)

        wrong_val = OTHER_KEY.decode("utf-8")
        code, out, err = self._run_cli(
            [
                "verify",
                "--plan",
                str(self.plan_path),
                "--attestation",
                str(self.att_path),
                "--plan-id",
                PLAN_ID,
                "--key-env",
                "NORTHSTAR_TEST_HMAC_KEY",
            ],
            {"NORTHSTAR_TEST_HMAC_KEY": wrong_val},
        )
        self.assertNotEqual(code, 0)
        self.assertIn("invalid", out)
        self.assertNotIn(wrong_val, out + err)

    def test_cli_verify_tampered_and_wrong_key_exit_nonzero(self) -> None:
        wrong_val = OTHER_KEY.decode("utf-8")
        code, out, err = self._run_cli(
            [
                "verify",
                "--plan",
                str(self.plan_path),
                "--attestation",
                str(self.att_path),
                "--plan-id",
                PLAN_ID,
                "--key-env",
                "NORTHSTAR_TEST_HMAC_KEY",
                "--json",
            ],
            {"NORTHSTAR_TEST_HMAC_KEY": wrong_val},
        )
        self.assertNotEqual(code, 0)
        self.assertNotIn(wrong_val, out + err)
        self.assertFalse(json.loads(out)["valid"])

        tampered = {**self.att, "approved_by": "Eve"}
        self.att_path.write_text(json.dumps(tampered), encoding="utf-8")
        key_val = TEST_KEY.decode("utf-8")
        code, out, err = self._run_cli(
            [
                "verify",
                "--plan",
                str(self.plan_path),
                "--attestation",
                str(self.att_path),
                "--plan-id",
                PLAN_ID,
                "--key-env",
                "NORTHSTAR_TEST_HMAC_KEY",
                "--json",
            ],
            {"NORTHSTAR_TEST_HMAC_KEY": key_val},
        )
        self.assertNotEqual(code, 0)
        self.assertNotIn(key_val, out + err)
        self.assertFalse(json.loads(out)["valid"])

    def test_cli_verify_env_var_errors_and_short_key(self) -> None:
        # Missing env var.
        code, out, err = self._run_cli(
            [
                "verify",
                "--plan",
                str(self.plan_path),
                "--attestation",
                str(self.att_path),
                "--plan-id",
                PLAN_ID,
                "--key-env",
                "MISSING_KEY_ENV",
            ],
            {},
        )
        self.assertNotEqual(code, 0)
        self.assertIn("not set", err)
        self.assertEqual(out, "")

        # Bad env var names.
        for bad_name in ("lower_case", "1BAD", "BAD-NAME", "BAD;NAME", "BAD\n"):
            with self.subTest(env_name=bad_name):
                code, out, err = self._run_cli(
                    [
                        "verify",
                        "--plan",
                        str(self.plan_path),
                        "--attestation",
                        str(self.att_path),
                        "--plan-id",
                        PLAN_ID,
                        "--key-env",
                        bad_name,
                    ],
                    {},
                )
                self.assertNotEqual(code, 0)
                self.assertIn("environment variable name", err)
                self.assertEqual(out, "")

        # Short env var value never printed.
        short_val = "too-short-key"
        code, out, err = self._run_cli(
            [
                "verify",
                "--plan",
                str(self.plan_path),
                "--attestation",
                str(self.att_path),
                "--plan-id",
                PLAN_ID,
                "--key-env",
                "SHORT_KEY",
                "--json",
            ],
            {"SHORT_KEY": short_val},
        )
        self.assertNotEqual(code, 0)
        self.assertNotIn(short_val, out + err)
        self.assertFalse(json.loads(out)["valid"])

    def test_cli_rejects_symlinks_without_target_leak(self) -> None:
        key_val = TEST_KEY.decode("utf-8")
        secret_dir = self.root / "secret_target_dir"
        secret_dir.mkdir()
        real_plan = secret_dir / "real_plan.md"
        real_plan.write_text(PLAN, encoding="utf-8")
        real_att = secret_dir / "real_att.json"
        real_att.write_text(json.dumps(self.att), encoding="utf-8")

        plan_link = self.root / "plan_link.md"
        plan_link.symlink_to(real_plan)
        att_link = self.root / "att_link.json"
        att_link.symlink_to(real_att)
        dir_link = self.root / "dir_link"
        dir_link.symlink_to(secret_dir)

        # Direct symlinked --plan, symlinked --attestation, and symlink/../sibling traversal.
        sibling_plan = f"{dir_link}{os.sep}..{os.sep}{self.plan_path.name}"
        sibling_att = f"{dir_link}{os.sep}..{os.sep}{self.att_path.name}"
        for plan_arg, att_arg in (
            (str(plan_link), str(self.att_path)),
            (str(self.plan_path), str(att_link)),
            (sibling_plan, str(self.att_path)),
            (str(self.plan_path), sibling_att),
            (str(dir_link / "real_plan.md"), str(self.att_path)),
        ):
            with self.subTest(plan_arg=plan_arg, att_arg=att_arg):
                code, out, err = self._run_cli(
                    [
                        "verify",
                        "--plan",
                        plan_arg,
                        "--attestation",
                        att_arg,
                        "--plan-id",
                        PLAN_ID,
                        "--key-env",
                        "NORTHSTAR_TEST_HMAC_KEY",
                    ],
                    {"NORTHSTAR_TEST_HMAC_KEY": key_val},
                )
                self.assertNotEqual(code, 0)
                self.assertIn("symlink", err)
                self.assertNotIn("secret_target_dir", err + out)
                self.assertNotIn("real_plan.md", err + out)
                self.assertNotIn("real_att.json", err + out)
                self.assertNotIn(key_val, err + out)

    def test_cli_rejects_non_finite_and_duplicate_json(self) -> None:
        key_val = TEST_KEY.decode("utf-8")
        for label, bad_json in (
            ("nan", '{"schema_version": NaN}'),
            ("infinity", '{"schema_version": Infinity}'),
            (
                "duplicate_key",
                json.dumps(self.att)[:-1]
                + f', "plan_id": "{PLAN_ID}"}}',
            ),
            ("not_object", "[1, 2, 3]"),
        ):
            with self.subTest(case=label):
                self.att_path.write_text(bad_json, encoding="utf-8")
                code, out, err = self._run_cli(
                    [
                        "verify",
                        "--plan",
                        str(self.plan_path),
                        "--attestation",
                        str(self.att_path),
                        "--plan-id",
                        PLAN_ID,
                        "--key-env",
                        "NORTHSTAR_TEST_HMAC_KEY",
                    ],
                    {"NORTHSTAR_TEST_HMAC_KEY": key_val},
                )
                self.assertNotEqual(code, 0)
                self.assertEqual(out, "")
                self.assertNotIn(key_val, err)


if __name__ == "__main__":
    unittest.main()
