"""Hermetic unit tests for orchestrator.model_registry (#466)."""

from __future__ import annotations

import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

from orchestrator.calibration import OutcomeRecord, load_outcome_ledger
from orchestrator.model_registry import (
    ALLOWED_PROVIDERS,
    ALLOWED_ROLES,
    ALLOWED_TASK_CLASSES,
    SCHEMA_VERSION,
    ModelCatalog,
    ModelEntry,
    ModelRegistryError,
    catalog_to_dict,
    compare_models,
    credential_presence,
    default_catalog,
    filter_models,
    load_catalog,
    locked_registry_fields,
)
from orchestrator.model_registry.cli import main as cli_main

FIXTURE_LEDGER = (
    Path(__file__).resolve().parents[1]
    / "fixtures"
    / "calibration"
    / "northstar-2027-batches.json"
)


class TestModelRegistrySchemaAndDefaults(unittest.TestCase):
    def test_default_catalog_matches_adr_126_and_is_valid(self) -> None:
        catalog = default_catalog()
        self.assertEqual(catalog.schema_version, SCHEMA_VERSION)
        by_key = {(e.provider, e.model_id): e for e in catalog.entries}
        self.assertEqual(len(by_key), 3)

        opus = by_key[("cursor", "claude-opus-5-6")]
        self.assertEqual(opus.role, "primary")
        self.assertEqual(opus.task_classes, ("coding", "review"))

        helium = by_key[("antigravity", "gemini-helium")]
        self.assertEqual(helium.role, "primary")
        self.assertEqual(helium.task_classes, ("execution",))

        astra = by_key[("codex", "gpt-6.3-astra")]
        self.assertEqual(astra.role, "primary")
        self.assertEqual(astra.task_classes, ("decision",))
        self.assertEqual(astra.max_quota_pct, 78.0)

    def test_locked_registry_fields_are_always_false(self) -> None:
        locked = locked_registry_fields()
        self.assertEqual(
            locked,
            {
                "auto_promote": False,
                "authority_mutation": False,
                "auto_substituted_provider": False,
            },
        )
        # Mutating returned dict does not affect subsequent calls.
        locked["auto_promote"] = True
        self.assertFalse(locked_registry_fields()["auto_promote"])

    def test_allowed_constants(self) -> None:
        self.assertEqual(
            ALLOWED_ROLES, ("primary", "challenger", "shadow", "retired")
        )
        self.assertEqual(
            ALLOWED_PROVIDERS, ("cursor", "antigravity", "codex", "local")
        )
        self.assertEqual(
            ALLOWED_TASK_CLASSES,
            ("coding", "review", "execution", "decision", "helper"),
        )

    def test_local_model_allows_none_max_quota_pct(self) -> None:
        entry = ModelEntry(
            model_id="local-qwen-32b",
            provider="local",
            role="shadow",
            task_classes=("helper",),
            effort_tiers=("low",),
            max_quota_pct=None,
            env_key_names=(),
            notes="Local evaluation model.",
            added_at="2026-12-29",
        )
        self.assertIsNone(entry.max_quota_pct)

    def test_invalid_role_provider_and_task_class_rejected(self) -> None:
        with self.assertRaises(ModelRegistryError):
            ModelEntry(
                model_id="m1",
                provider="cursor",
                role="autopilot",
                task_classes=("coding",),
            )
        with self.assertRaises(ModelRegistryError):
            ModelEntry(
                model_id="m1",
                provider="openai",
                role="challenger",
                task_classes=("coding",),
            )
        with self.assertRaises(ModelRegistryError):
            ModelEntry(
                model_id="m1",
                provider="cursor\n",
                role="challenger",
                task_classes=("coding",),
            )
        with self.assertRaises(ModelRegistryError):
            ModelEntry(
                model_id="m1",
                provider="cursor",
                role="challenger",
                task_classes=("deploy",),
            )
        with self.assertRaises(ModelRegistryError):
            ModelEntry(
                model_id="m1",
                provider="cursor",
                role="challenger",
                task_classes=(),
            )
        with self.assertRaises(ModelRegistryError):
            ModelEntry(
                model_id="m1",
                provider="cursor",
                role="challenger",
                task_classes=("coding", "coding"),
            )

    def test_invalid_quota_and_identifiers_rejected(self) -> None:
        for bad_quota in (0, 0.0, -5.0, 100.1, float("nan"), float("inf"), True, "50"):
            with self.subTest(bad_quota=bad_quota):
                with self.assertRaises(ModelRegistryError):
                    ModelEntry(
                        model_id="m1",
                        provider="cursor",
                        role="challenger",
                        task_classes=("coding",),
                        max_quota_pct=bad_quota,  # type: ignore[arg-type]
                    )

        for bad_id in ("", "bad model", "../escape", "m1\x00", "-leading-dash"):
            with self.subTest(bad_id=bad_id):
                with self.assertRaises(ModelRegistryError):
                    ModelEntry(
                        model_id=bad_id,
                        provider="cursor",
                        role="challenger",
                        task_classes=("coding",),
                    )

        with self.assertRaises(ModelRegistryError):
            ModelEntry(
                model_id="m1",
                provider="cursor",
                role="challenger",
                task_classes=("coding",),
                added_at="2026-13-45",
            )

    def test_secret_values_and_bad_env_key_names_rejected(self) -> None:
        secret_samples = (
            "sk-1234567890abcdef",
            "gho_1234567890abcdef",
            "api_key=supersecretvalue",
            "token=abc123xyz",
            "bearer eyJhbGciOiJIUzI1NiJ9.abc",
            "-----BEGIN PRIVATE KEY-----",
        )
        for sample in secret_samples:
            with self.subTest(sample=sample):
                with self.assertRaises(ModelRegistryError) as ctx:
                    ModelEntry(
                        model_id="candidate-1",
                        provider="cursor",
                        role="challenger",
                        task_classes=("coding",),
                        notes=f"do not store {sample}",
                    )
                self.assertNotIn(sample, str(ctx.exception))

        for bad_env in ("lowercase", "OPENAI_API_KEY=sk-123", "1BAD", "BAD-NAME"):
            with self.subTest(bad_env=bad_env):
                with self.assertRaises(ModelRegistryError):
                    ModelEntry(
                        model_id="candidate-1",
                        provider="cursor",
                        role="challenger",
                        task_classes=("coding",),
                        env_key_names=(bad_env,),
                    )

    def test_duplicate_model_and_duplicate_primary_rejected(self) -> None:
        entry_a = ModelEntry(
            model_id="model-a",
            provider="cursor",
            role="primary",
            task_classes=("coding", "review"),
            max_quota_pct=100.0,
        )
        entry_a_dup = ModelEntry(
            model_id="model-a",
            provider="cursor",
            role="retired",
            task_classes=("coding",),
            max_quota_pct=100.0,
        )
        with self.assertRaises(ModelRegistryError):
            ModelCatalog(entries=(entry_a, entry_a_dup))

        entry_b_primary = ModelEntry(
            model_id="model-b",
            provider="cursor",
            role="primary",
            task_classes=("review",),
            max_quota_pct=100.0,
        )
        with self.assertRaises(ModelRegistryError):
            ModelCatalog(entries=(entry_a, entry_b_primary))

        # Challenger/shadow/retired may coexist with primary for same (provider, task_class).
        entry_b_challenger = ModelEntry(
            model_id="model-b",
            provider="cursor",
            role="challenger",
            task_classes=("review",),
            max_quota_pct=50.0,
        )
        entry_c_retired = ModelEntry(
            model_id="model-c",
            provider="cursor",
            role="retired",
            task_classes=("coding",),
            max_quota_pct=50.0,
        )
        valid = ModelCatalog(entries=(entry_a, entry_b_challenger, entry_c_retired))
        self.assertEqual(len(valid.entries), 3)


class TestCatalogLoaderAndHelpers(unittest.TestCase):
    def test_load_catalog_roundtrip_and_filter(self) -> None:
        seed = default_catalog()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "catalog.json"
            path.write_text(json.dumps(catalog_to_dict(seed)), encoding="utf-8")
            loaded = load_catalog(path)
            self.assertEqual(loaded, seed)

            coding = filter_models(loaded, provider="cursor", task_class="coding")
            self.assertEqual(len(coding), 1)
            self.assertEqual(coding[0].model_id, "claude-opus-5-6")

            execution = filter_models(loaded, role="primary", task_class="execution")
            self.assertEqual(len(execution), 1)
            self.assertEqual(execution[0].model_id, "gemini-helium")

            with self.assertRaises(ModelRegistryError):
                filter_models(loaded, provider="invalid")

    def test_load_catalog_refuses_symlinks(self) -> None:
        seed = default_catalog()
        with tempfile.TemporaryDirectory() as tmp:
            real_path = Path(tmp) / "real.json"
            real_path.write_text(json.dumps(catalog_to_dict(seed)), encoding="utf-8")
            link_path = Path(tmp) / "link.json"
            os.symlink(real_path, link_path)

            with self.assertRaises(ModelRegistryError) as ctx:
                load_catalog(link_path)
            self.assertIn("symlink", str(ctx.exception).lower())
            self.assertNotIn(str(real_path), str(ctx.exception))

            dir_link = Path(tmp) / "dir_link"
            real_dir = Path(tmp) / "real_dir"
            real_dir.mkdir()
            nested = real_dir / "catalog.json"
            nested.write_text(json.dumps(catalog_to_dict(seed)), encoding="utf-8")
            os.symlink(real_dir, dir_link)
            with self.assertRaises(ModelRegistryError):
                load_catalog(dir_link / "catalog.json")

    def test_load_catalog_rejects_duplicate_json_keys_and_credential_keys(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dup_path = Path(tmp) / "dup.json"
            dup_path.write_text(
                '{"schema_version": "northstar.model_registry.v1", '
                '"entries": [], "entries": []}',
                encoding="utf-8",
            )
            with self.assertRaises(ModelRegistryError) as ctx:
                load_catalog(dup_path)
            self.assertIn("duplicate key", str(ctx.exception).lower())

            cred_path = Path(tmp) / "cred.json"
            cred_path.write_text(
                json.dumps(
                    {
                        "schema_version": SCHEMA_VERSION,
                        "entries": [
                            {
                                "model_id": "m1",
                                "provider": "cursor",
                                "role": "challenger",
                                "task_classes": ["coding"],
                                "api_key": "sk-not-allowed-1234",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaises(ModelRegistryError):
                load_catalog(cred_path)

    def test_credential_presence_returns_booleans_only(self) -> None:
        entry = ModelEntry(
            model_id="candidate-1",
            provider="cursor",
            role="challenger",
            task_classes=("coding",),
            env_key_names=("PRESENT_KEY", "EMPTY_KEY", "MISSING_KEY"),
            max_quota_pct=50.0,
        )
        fake_env = {
            "PRESENT_KEY": "sk-super-secret-value-never-return",
            "EMPTY_KEY": "   ",
        }
        presence = credential_presence(entry, env=fake_env)
        self.assertEqual(
            presence,
            {"PRESENT_KEY": True, "EMPTY_KEY": False, "MISSING_KEY": False},
        )
        for key, value in presence.items():
            self.assertIsInstance(value, bool, f"{key} must be bool")
        self.assertNotIn("sk-super-secret", repr(presence))


class TestModelComparator(unittest.TestCase):
    def _record(
        self,
        rid: str,
        model: str,
        task: str = "coding",
        *,
        provider: str = "cursor",
        merged: bool = True,
        first_pass_ci: bool = True,
        duration_minutes: float | None = None,
        quota_pts_delta: float | None = None,
        human_edits: int | None = None,
    ) -> OutcomeRecord:
        return OutcomeRecord(
            record_id=rid,
            provider=provider,
            model=model,
            task=task,
            merged=merged,
            conflict_free=True,
            first_pass_ci=first_pass_ci,
            quota_pts_delta=quota_pts_delta,
            duration_minutes=duration_minutes,
            human_edits=human_edits,
        )

    def test_insufficient_data_and_null_preservation(self) -> None:
        records = [
            self._record("r1", "primary-m", duration_minutes=None, quota_pts_delta=None),
            self._record("r2", "primary-m", duration_minutes=None, quota_pts_delta=None),
            self._record("r3", "challenger-m", duration_minutes=None, quota_pts_delta=None),
        ]
        result = compare_models(
            records,
            task_class="coding",
            primary_model="primary-m",
            challenger_model="challenger-m",
            min_samples=3,
        )
        self.assertEqual(result["recommendation"], "insufficient_data")
        self.assertIsNone(result["primary"]["median_elapsed_s"])
        self.assertIsNone(result["primary"]["median_quota_pts_delta"])
        self.assertIsNone(result["challenger"]["median_elapsed_s"])
        self.assertIsNone(result["challenger"]["median_quota_pts_delta"])
        self.assertFalse(result["auto_promote"])
        self.assertFalse(result["authority_mutation"])
        self.assertFalse(result["auto_substituted_provider"])

    def test_null_metrics_dict_stays_none_and_triggers_insufficient_data(self) -> None:
        records = [
            {"model": "p", "task_class": "coding", "success": None, "rework": None}
            for _ in range(3)
        ] + [
            {"model": "c", "task_class": "coding", "success": None, "rework": None}
            for _ in range(3)
        ]
        result = compare_models(
            records,
            task_class="coding",
            primary_model="p",
            challenger_model="c",
            min_samples=3,
        )
        self.assertEqual(result["recommendation"], "insufficient_data")
        self.assertIsNone(result["primary"]["success_rate"])
        self.assertIsNone(result["primary"]["rework_rate"])
        self.assertIsNone(result["challenger"]["success_rate"])
        self.assertIsNone(result["challenger"]["rework_rate"])

    def test_challenger_win_recommends_promote_candidate_without_auto_promote(self) -> None:
        records = [
            self._record("p1", "p", merged=True, first_pass_ci=True, duration_minutes=10, quota_pts_delta=8.0),
            self._record("p2", "p", merged=False, first_pass_ci=False, duration_minutes=12, quota_pts_delta=9.0),
            self._record("p3", "p", merged=True, first_pass_ci=False, duration_minutes=11, quota_pts_delta=10.0),
            self._record("c1", "c", merged=True, first_pass_ci=True, duration_minutes=8, quota_pts_delta=5.0),
            self._record("c2", "c", merged=True, first_pass_ci=True, duration_minutes=7, quota_pts_delta=6.0),
            self._record("c3", "c", merged=True, first_pass_ci=True, duration_minutes=9, quota_pts_delta=5.5),
        ]
        result = compare_models(
            records,
            task_class="coding",
            primary_model="p",
            challenger_model="c",
            min_samples=3,
        )
        self.assertEqual(result["recommendation"], "promote_candidate")
        self.assertEqual(result["primary"]["median_elapsed_s"], 660.0)
        self.assertEqual(result["challenger"]["median_elapsed_s"], 480.0)
        self.assertEqual(result["primary"]["median_quota_pts_delta"], 9.0)
        self.assertEqual(result["challenger"]["median_quota_pts_delta"], 5.5)
        self.assertFalse(result["auto_promote"])
        self.assertFalse(result["authority_mutation"])
        self.assertFalse(result["auto_substituted_provider"])

    def test_challenger_regression_recommends_hold(self) -> None:
        records = [
            self._record("p1", "p", merged=True, first_pass_ci=True),
            self._record("p2", "p", merged=True, first_pass_ci=True),
            self._record("p3", "p", merged=True, first_pass_ci=True),
            self._record("c1", "c", merged=True, first_pass_ci=True),
            self._record("c2", "c", merged=False, first_pass_ci=False),
            self._record("c3", "c", merged=True, first_pass_ci=False),
        ]
        result = compare_models(
            records,
            task_class="coding",
            primary_model="p",
            challenger_model="c",
            min_samples=3,
        )
        self.assertEqual(result["recommendation"], "hold")
        self.assertFalse(result["auto_promote"])

    def test_tradeoff_or_tie_recommends_continue_trial(self) -> None:
        # Quality gain paired with higher quota spend -> continue_trial.
        tradeoff_records = [
            self._record("p1", "p", merged=True, quota_pts_delta=5.0),
            self._record("p2", "p", merged=False, quota_pts_delta=5.0),
            self._record("p3", "p", merged=True, quota_pts_delta=5.0),
            self._record("c1", "c", merged=True, quota_pts_delta=12.0),
            self._record("c2", "c", merged=True, quota_pts_delta=12.0),
            self._record("c3", "c", merged=True, quota_pts_delta=12.0),
        ]
        res = compare_models(
            tradeoff_records,
            task_class="coding",
            primary_model="p",
            challenger_model="c",
            min_samples=3,
        )
        self.assertEqual(res["recommendation"], "continue_trial")

    def test_real_northstar_2027_batches_fixture(self) -> None:
        records = load_outcome_ledger(FIXTURE_LEDGER)
        self.assertEqual(len(records), 9)

        # Single measured PR for execution-registry with quota_pts_delta=11.5, duration_minutes=null.
        res = compare_models(
            records,
            task_class="execution-registry",
            primary_model="claude-opus-5-6",
            challenger_model="gemini-helium",
            min_samples=3,
        )
        self.assertEqual(res["recommendation"], "insufficient_data")
        self.assertEqual(res["primary"]["sample_count"], 1)
        self.assertEqual(res["primary"]["success_rate"], 1.0)
        self.assertEqual(res["primary"]["rework_rate"], 0.0)
        self.assertIsNone(res["primary"]["median_elapsed_s"])
        self.assertEqual(res["primary"]["median_quota_pts_delta"], 11.5)
        self.assertEqual(res["challenger"]["sample_count"], 0)
        self.assertIsNone(res["challenger"]["success_rate"])
        self.assertIsNone(res["challenger"]["median_quota_pts_delta"])
        self.assertFalse(res["auto_promote"])

        # Unmeasured quota record preserves None.
        res_b = compare_models(
            records,
            task_class="portfolio-coordinator",
            primary_model="gemini-helium",
            challenger_model="gpt-6.3-astra",
            min_samples=1,
        )
        self.assertEqual(res_b["recommendation"], "insufficient_data")
        self.assertIsNone(res_b["primary"]["median_quota_pts_delta"])
        self.assertIsNone(res_b["primary"]["median_elapsed_s"])

    def test_compare_rejects_same_model_or_bad_min_samples(self) -> None:
        with self.assertRaises(ModelRegistryError):
            compare_models(
                [],
                task_class="coding",
                primary_model="m1",
                challenger_model="m1",
            )
        with self.assertRaises(ModelRegistryError):
            compare_models(
                [],
                task_class="coding",
                primary_model="m1",
                challenger_model="m2",
                min_samples=0,
            )


class TestModelRegistryCLI(unittest.TestCase):
    def _run_cli(self, argv: list[str]) -> tuple[int, str, str]:
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = cli_main(argv)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_list_json_and_text(self) -> None:
        code, out, err = self._run_cli(["list", "--provider", "cursor", "--json"])
        self.assertEqual(code, 0, err)
        payload = json.loads(out)
        self.assertEqual(payload["count"], 1)
        self.assertEqual(payload["entries"][0]["model_id"], "claude-opus-5-6")
        self.assertFalse(payload["auto_promote"])
        self.assertFalse(payload["authority_mutation"])
        self.assertFalse(payload["auto_substituted_provider"])

        code_txt, out_txt, err_txt = self._run_cli(["list"])
        self.assertEqual(code_txt, 0, err_txt)
        self.assertIn("claude-opus-5-6", out_txt)
        self.assertIn("gemini-helium", out_txt)
        self.assertIn("gpt-6.3-astra", out_txt)
        self.assertIn("auto_promote: false", out_txt)

    def test_compare_cli_with_fixture(self) -> None:
        code, out, err = self._run_cli(
            [
                "compare",
                "--ledger",
                str(FIXTURE_LEDGER),
                "--task-class",
                "execution-registry",
                "--primary",
                "claude-opus-5-6",
                "--challenger",
                "gemini-helium",
                "--json",
            ]
        )
        self.assertEqual(code, 0, err)
        payload = json.loads(out)
        self.assertEqual(payload["recommendation"], "insufficient_data")
        self.assertEqual(payload["primary"]["median_quota_pts_delta"], 11.5)
        self.assertIsNone(payload["primary"]["median_elapsed_s"])
        self.assertFalse(payload["auto_promote"])

    def test_cli_fails_closed_exit_2(self) -> None:
        bad_invocations = [
            [],
            ["unknown-cmd"],
            ["list", "--provider", "invalid-provider"],
            ["list", "--catalog", "/nonexistent/path/catalog.json"],
            [
                "compare",
                "--ledger",
                str(FIXTURE_LEDGER),
                "--task-class",
                "execution-registry",
                "--primary",
                "same-model",
                "--challenger",
                "same-model",
            ],
            [
                "compare",
                "--ledger",
                str(FIXTURE_LEDGER),
                "--task-class",
                "execution-registry",
                "--primary",
                "m1",
                "--challenger",
                "m2",
                "--min-samples",
                "0",
            ],
        ]
        for argv in bad_invocations:
            with self.subTest(argv=argv):
                code, _out, err = self._run_cli(argv)
                self.assertEqual(code, 2, f"expected exit 2 for {argv}, got {code}")
                self.assertTrue(err.strip())


if __name__ == "__main__":
    unittest.main()
