"""Tests for symlink-safe domain manifest loader and policy audit (#441)."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from orchestrator.domain_sdk.contract import DomainError, DomainPack, RISK_TIERS
from orchestrator.domain_sdk.manifest import (
    SCHEMA_VERSION,
    audit_domain_manifest,
    audit_domain_packs,
    load_domain_manifest,
    render_domain_audit_markdown,
)

EXPECTED_LOCKS = {
    "authority_mutation": False,
    "auto_executed": False,
    "bypassed_captain_gate": False,
    "approved_for_execution": False,
}


def _entry(**overrides):
    data = {
        "domain_id": "research-brief",
        "title": "Research Brief",
        "risk_tier": "low",
        "description": "Summarize notes offline without side effects.",
        "requires_approval": False,
        "allows_external_effects": False,
        "capabilities": {"dry_run_only": True, "formats": ["markdown"]},
    }
    data.update(overrides)
    return data


def _write_json(path: Path, payload) -> Path:
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def _make_pack(**overrides) -> DomainPack:
    data = _entry(**overrides)
    return DomainPack(
        domain_id=data["domain_id"],
        title=data["title"],
        risk_tier=data["risk_tier"],
        description=data["description"],
        requires_approval=data["requires_approval"],
        allows_external_effects=data["allows_external_effects"],
        capabilities=data["capabilities"],
    )


class DomainManifestLoaderTests(unittest.TestCase):
    def test_valid_manifest_loads_domain_packs(self):
        with tempfile.TemporaryDirectory() as tmp:
            manifest = _write_json(
                Path(tmp) / "manifest.json",
                {
                    "schema_version": "northstar.domains.v1",
                    "notes": "Offline fixture manifest",
                    "domains": [
                        _entry(enabled_by_default=True),
                        _entry(
                            domain_id="ops-runbook",
                            title="Ops Runbook",
                            risk_tier="high",
                            description="Stage failover checklists for human execution.",
                            requires_approval=True,
                            allows_external_effects=True,
                        ),
                    ],
                },
            )
            packs = load_domain_manifest(manifest)
            self.assertEqual(len(packs), 2)
            self.assertTrue(all(isinstance(p, DomainPack) for p in packs))
            self.assertEqual([p.domain_id for p in packs], ["research-brief", "ops-runbook"])
            self.assertEqual(packs[1].risk_tier, "high")
            self.assertTrue(packs[1].requires_approval)
            self.assertTrue(packs[1].allows_external_effects)

    def test_notes_list_accepted_and_unsafe_notes_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            ok_path = _write_json(
                Path(tmp) / "ok.json",
                {"notes": ["line one", "line two"], "domains": [_entry()]},
            )
            self.assertEqual(len(load_domain_manifest(ok_path)), 1)

            bad_path = _write_json(
                Path(tmp) / "bad.json",
                {"notes": "bad\u202eoverride", "domains": [_entry()]},
            )
            with self.assertRaises(DomainError):
                load_domain_manifest(bad_path)

    def test_rejects_symlink_file_and_parent_without_leaking_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            secret_dir = root / "secret_target_dir"
            secret_dir.mkdir()
            target_file = _write_json(secret_dir / "real_manifest.json", {"domains": [_entry()]})

            file_link = root / "manifest_link.json"
            file_link.symlink_to(target_file)
            with self.assertRaises(DomainError) as ctx:
                load_domain_manifest(file_link)
            self.assertNotIn("secret_target_dir", str(ctx.exception))
            self.assertNotIn("real_manifest.json", str(ctx.exception))

            dir_link = root / "dir_link"
            dir_link.symlink_to(secret_dir)
            with self.assertRaises(DomainError) as ctx2:
                load_domain_manifest(dir_link / "real_manifest.json")
            self.assertNotIn("secret_target_dir", str(ctx2.exception))
            self.assertNotIn("real_manifest.json", str(ctx2.exception))

    def test_rejects_symlink_dotdot_sibling_without_leaking_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            secret_target = root / "secret_nested_target"
            secret_target.mkdir()
            sibling = root / "sibling"
            sibling.mkdir()
            _write_json(sibling / "manifest.json", {"domains": [_entry()]})

            link = root / "hop_link"
            link.symlink_to(secret_target)
            traversal_path = Path(str(link) + "/../sibling/manifest.json")

            with self.assertRaises(DomainError) as ctx:
                load_domain_manifest(traversal_path)
            self.assertNotIn("secret_nested_target", str(ctx.exception))

            with self.assertRaises(DomainError) as ctx2:
                audit_domain_manifest(traversal_path)
            self.assertNotIn("secret_nested_target", str(ctx2.exception))

    def test_rejects_relative_symlink_dotdot_and_fifo_and_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "hidden_target"
            target.mkdir()
            sibling = root / "sibling"
            sibling.mkdir()
            _write_json(sibling / "manifest.json", {"domains": [_entry()]})
            (root / "rel_link").symlink_to(target)

            prev_cwd = os.getcwd()
            try:
                os.chdir(root)
                with self.assertRaises(DomainError) as ctx:
                    load_domain_manifest(Path("rel_link/../sibling/manifest.json"))
                self.assertNotIn("hidden_target", str(ctx.exception))
            finally:
                os.chdir(prev_cwd)

            with self.assertRaises(DomainError):
                load_domain_manifest(root / "does_not_exist.json")

            with self.assertRaises(DomainError):
                load_domain_manifest(root)

            with self.assertRaises(DomainError):
                load_domain_manifest(Path("bad\x00path.json"))

            if hasattr(os, "mkfifo"):
                fifo = root / "manifest.fifo"
                os.mkfifo(fifo)
                with self.assertRaises(DomainError):
                    load_domain_manifest(fifo)

    def test_rejects_non_finite_json_and_duplicate_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for label, raw in (
                ("nan", '{"domains": [], "notes": NaN}'),
                ("inf", '{"domains": [], "notes": Infinity}'),
                ("neginf", '{"domains": [], "notes": -Infinity}'),
                ("dup_key", '{"domains": [], "domains": []}'),
                ("root_list", "[]"),
                ("bad_json", "{not-json"),
            ):
                with self.subTest(label=label):
                    p = root / f"{label}.json"
                    p.write_text(raw, encoding="utf-8")
                    with self.assertRaises(DomainError):
                        load_domain_manifest(p)

    def test_rejects_credential_keys_top_level_and_nested(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cases = [
                ("top_token", {"token": "abc", "domains": []}),
                ("top_api_key", {"api_key": "abc", "domains": []}),
                ("top_secret", {"secret": "abc", "domains": []}),
                ("top_password", {"password": "abc", "domains": []}),
                ("top_auth", {"authorization": "Bearer x", "domains": []}),
                ("nested_cap", {"domains": [_entry(capabilities={"nested": {"client_secret": "x"}})]}),
                ("nested_list", {"domains": [_entry(capabilities={"items": [{"api-key": "x"}]})]}),
                ("auth_exact", {"auth": "x", "domains": []}),
            ]
            for label, payload in cases:
                with self.subTest(label=label):
                    p = _write_json(root / f"{label}.json", payload)
                    with self.assertRaises(DomainError) as ctx:
                        load_domain_manifest(p)
                    self.assertNotIn("Bearer x", str(ctx.exception))
                    with self.assertRaises(DomainError):
                        audit_domain_manifest(p)

    def test_rejects_unknown_keys_and_missing_domains(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for label, payload in (
                ("missing_domains", {"schema_version": "v1"}),
                ("domains_not_list", {"domains": {}}),
                ("unknown_top", {"domains": [], "extra": True}),
                ("unknown_entry", {"domains": [_entry(extra_flag=True)]}),
                ("entry_not_obj", {"domains": ["not-an-object"]}),
                ("missing_field", {"domains": [{"domain_id": "only-id"}]}),
                ("bad_enabled_type", {"domains": [_entry(enabled_by_default="yes")]}),
            ):
                with self.subTest(label=label):
                    p = _write_json(root / f"{label}.json", payload)
                    with self.assertRaises(DomainError):
                        load_domain_manifest(p)

    def test_rejects_duplicate_domain_id_and_pack_invariants(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cases = [
                ("dup_id", {"domains": [_entry(), _entry()]}),
                ("high_no_approval", {"domains": [_entry(risk_tier="high", requires_approval=False)]}),
                ("critical_no_approval", {"domains": [_entry(risk_tier="critical", requires_approval=False)]}),
                ("ext_no_approval", {"domains": [_entry(allows_external_effects=True, requires_approval=False)]}),
                ("forbidden_flag", {"domains": [_entry(capabilities={"auto_execute_live": True})]}),
                ("forbidden_nested", {"domains": [_entry(capabilities={"a": [{"bypass_captain_gate": True}]})]}),
                ("bad_risk_tier", {"domains": [_entry(risk_tier="extreme")]}),
                ("control_char", {"domains": [_entry(title="Bad\nTitle")]}),
                ("bidi_char", {"domains": [_entry(description="Bad\u202etext")]}),
                ("bad_domain_id", {"domains": [_entry(domain_id="../escape")]}),
            ]
            for label, payload in cases:
                with self.subTest(label=label):
                    p = _write_json(root / f"{label}.json", payload)
                    with self.assertRaises(DomainError):
                        load_domain_manifest(p)
                    with self.assertRaises(DomainError):
                        audit_domain_manifest(p)

    def test_load_rejects_unsafe_default_enablement(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            high_path = _write_json(
                root / "high_default.json",
                {
                    "domains": [
                        _entry(
                            domain_id="ops-runbook",
                            risk_tier="high",
                            requires_approval=True,
                            enabled_by_default=True,
                        )
                    ]
                },
            )
            with self.assertRaises(DomainError):
                load_domain_manifest(high_path)

            ext_path = _write_json(
                root / "ext_default.json",
                {
                    "domains": [
                        _entry(
                            domain_id="webhook-notify",
                            risk_tier="low",
                            requires_approval=True,
                            allows_external_effects=True,
                            enabled_by_default=True,
                        )
                    ]
                },
            )
            with self.assertRaises(DomainError):
                load_domain_manifest(ext_path)


class DomainPolicyAuditTests(unittest.TestCase):
    def assertLocks(self, report: dict):
        self.assertEqual(report.get("schema_version"), SCHEMA_VERSION)
        for key, expected in EXPECTED_LOCKS.items():
            self.assertIs(report.get(key), expected)

    def test_audit_domain_packs_clean_pass_and_counts(self):
        packs = [
            _make_pack(domain_id="alpha-low", risk_tier="low"),
            _make_pack(domain_id="beta-med", risk_tier="medium"),
            _make_pack(
                domain_id="gamma-high",
                risk_tier="high",
                requires_approval=True,
                allows_external_effects=True,
            ),
            _make_pack(
                domain_id="delta-crit",
                risk_tier="critical",
                requires_approval=True,
                allows_external_effects=False,
            ),
        ]
        report = audit_domain_packs(packs, enabled_by_default=["alpha-low"])
        self.assertTrue(report["passed"])
        self.assertEqual(report["total"], 4)
        self.assertEqual(
            report["by_risk_tier"],
            {"low": 1, "medium": 1, "high": 1, "critical": 1},
        )
        self.assertEqual(set(report["by_risk_tier"]), set(RISK_TIERS))
        self.assertEqual(report["k1_gated_count"], 2)
        self.assertEqual(report["low_risk_count"], 1)
        self.assertEqual(report["external_effects_count"], 1)
        self.assertEqual(report["findings"], [])
        self.assertLocks(report)

    def test_audit_flags_unsafe_default_enablement_and_unknown_domain(self):
        packs = [
            _make_pack(domain_id="med-domain", risk_tier="medium"),
            _make_pack(
                domain_id="ops-runbook",
                risk_tier="high",
                requires_approval=True,
                allows_external_effects=True,
            ),
        ]
        report = audit_domain_packs(
            packs,
            enabled_by_default=["med-domain", "ops-runbook", "ghost-domain"],
        )
        self.assertFalse(report["passed"])
        codes = {(f["domain_id"], f["code"], f["severity"]) for f in report["findings"]}
        self.assertIn(("med-domain", "unsafe_default_enablement", "error"), codes)
        self.assertIn(("ops-runbook", "unsafe_default_enablement", "error"), codes)
        self.assertIn(("ghost-domain", "unknown_default_enabled_domain", "error"), codes)
        self.assertLocks(report)

    def test_audit_rejects_duplicate_and_tampered_packs_and_string_enabled(self):
        pack = _make_pack()
        with self.assertRaises(DomainError):
            audit_domain_packs([pack, pack])
        with self.assertRaises(DomainError):
            audit_domain_packs([pack], enabled_by_default="research-brief")  # type: ignore[arg-type]

        tampered = object.__new__(DomainPack)
        object.__setattr__(tampered, "domain_id", "tampered")
        object.__setattr__(tampered, "title", "Tampered")
        object.__setattr__(tampered, "risk_tier", "high")
        object.__setattr__(tampered, "description", "Bypassed.")
        object.__setattr__(tampered, "requires_approval", False)
        object.__setattr__(tampered, "allows_external_effects", False)
        object.__setattr__(tampered, "capabilities", {})
        with self.assertRaises(DomainError):
            audit_domain_packs([tampered])

    def test_audit_domain_manifest_catches_unsafe_default_enablement(self):
        with tempfile.TemporaryDirectory() as tmp:
            manifest = _write_json(
                Path(tmp) / "unsafe_default.json",
                {
                    "domains": [
                        _entry(domain_id="safe-low", risk_tier="low", enabled_by_default=True),
                        _entry(
                            domain_id="ops-runbook",
                            risk_tier="high",
                            requires_approval=True,
                            allows_external_effects=True,
                            enabled_by_default=True,
                        ),
                    ]
                },
            )
            report = audit_domain_manifest(manifest)
            self.assertFalse(report["passed"])
            self.assertEqual(report["total"], 2)
            self.assertEqual(report["k1_gated_count"], 1)
            self.assertEqual(report["external_effects_count"], 1)
            self.assertEqual(len(report["findings"]), 1)
            self.assertEqual(report["findings"][0]["code"], "unsafe_default_enablement")
            self.assertEqual(report["findings"][0]["domain_id"], "ops-runbook")
            self.assertEqual(report["findings"][0]["severity"], "error")
            self.assertLocks(report)

    def test_markdown_escaping_neutralizes_xss_and_markdown_injection(self):
        hostile_report = {
            "schema_version": SCHEMA_VERSION,
            "total": 1,
            "by_risk_tier": {"low": 1, "medium": 0, "high": 0, "critical": 0},
            "k1_gated_count": 0,
            "low_risk_count": 1,
            "external_effects_count": 0,
            "passed": False,
            "domains": [
                {
                    "domain_id": "safe-id",
                    "title": '<script>alert("x")</script> & [link](https://evil) | *b* _i_ `c`\n# hdr',
                    "risk_tier": "low",
                    "requires_approval": False,
                    "allows_external_effects": False,
                    "k1_gated": False,
                    "enabled_by_default": False,
                }
            ],
            "findings": [
                {
                    "severity": "error",
                    "code": "unsafe_default_enablement",
                    "domain_id": "safe-id",
                    "message": "bad 'quote' & <img src=x onerror=alert(1)>\r\ninjected",
                }
            ],
            **EXPECTED_LOCKS,
        }
        md = render_domain_audit_markdown(hostile_report)
        self.assertNotIn("<script>", md)
        self.assertNotIn("<img", md)
        self.assertNotIn("[link](https://evil)", md)
        self.assertNotIn("\n# hdr", md)
        self.assertNotIn("\r\n", md)
        self.assertIn("&lt;script&gt;", md)
        self.assertIn("&quot;x&quot;", md)
        self.assertIn("&#x27;quote&#x27;", md)
        self.assertIn("&#91;link&#93;&#40;https://evil&#41;", md)
        self.assertIn("&#124;", md)
        self.assertIn("&#42;b&#42;", md)
        self.assertIn("&#95;i&#95;", md)
        self.assertIn("&#96;c&#96;", md)


class DomainManifestCliTests(unittest.TestCase):
    def _run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-B", "-m", "orchestrator.domain_sdk.manifest", *args],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_cli_pass_exit_0_markdown_and_json_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = _write_json(
                root / "ok.json",
                {
                    "schema_version": "northstar.domains.v1",
                    "domains": [
                        _entry(domain_id="research-brief", risk_tier="low"),
                        _entry(
                            domain_id="ops-runbook",
                            risk_tier="high",
                            requires_approval=True,
                            allows_external_effects=True,
                        ),
                    ],
                },
            )
            before_files = sorted(p.name for p in root.iterdir())
            before_bytes = manifest.read_bytes()

            md_proc = self._run_cli("--manifest", str(manifest))
            self.assertEqual(md_proc.returncode, 0, md_proc.stderr)
            self.assertIn("PASSED", md_proc.stdout)
            self.assertIn("research-brief", md_proc.stdout)

            json_proc = self._run_cli("--manifest", str(manifest), "--format", "json")
            self.assertEqual(json_proc.returncode, 0, json_proc.stderr)
            parsed = json.loads(json_proc.stdout)
            self.assertTrue(parsed["passed"])
            self.assertEqual(parsed["schema_version"], SCHEMA_VERSION)
            for key, expected in EXPECTED_LOCKS.items():
                self.assertIs(parsed[key], expected)

            self.assertEqual(sorted(p.name for p in root.iterdir()), before_files)
            self.assertEqual(manifest.read_bytes(), before_bytes)

    def test_cli_audit_fail_and_symlink_reject_without_leak(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            unsafe = _write_json(
                root / "unsafe.json",
                {
                    "domains": [
                        _entry(
                            domain_id="ops-runbook",
                            risk_tier="high",
                            requires_approval=True,
                            allows_external_effects=True,
                            enabled_by_default=True,
                        )
                    ]
                },
            )
            fail_proc = self._run_cli("--manifest", str(unsafe), "--format", "json")
            self.assertEqual(fail_proc.returncode, 1)
            parsed = json.loads(fail_proc.stdout)
            self.assertFalse(parsed["passed"])
            self.assertEqual(parsed["findings"][0]["code"], "unsafe_default_enablement")

            secret_dir = root / "secret_cli_target"
            secret_dir.mkdir()
            target = _write_json(secret_dir / "real.json", {"domains": [_entry()]})
            link = root / "cli_link.json"
            link.symlink_to(target)

            sym_proc = self._run_cli("--manifest", str(link))
            self.assertNotEqual(sym_proc.returncode, 0)
            self.assertNotIn("secret_cli_target", sym_proc.stderr)
            self.assertNotIn("secret_cli_target", sym_proc.stdout)
            self.assertNotIn("real.json", sym_proc.stderr)

    def test_offline_no_network_or_write_calls(self):
        with tempfile.TemporaryDirectory() as tmp:
            manifest = _write_json(Path(tmp) / "ok.json", {"domains": [_entry()]})
            with patch.object(socket, "socket", side_effect=AssertionError("network forbidden")):
                report = audit_domain_manifest(manifest)
            self.assertTrue(report["passed"])


if __name__ == "__main__":
    unittest.main()
