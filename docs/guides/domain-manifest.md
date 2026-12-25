# Domain Manifest Loader & Policy Audit

`orchestrator/domain_sdk/manifest.py` adds a symlink-safe, offline, read-only loader and policy auditor for JSON domain manifests (issue #441). It performs no network calls, no filesystem writes, and no live execution.

## Manifest format

```json
{
  "schema_version": "northstar.domains.v1",
  "notes": "Offline fixture manifest",
  "domains": [
    {
      "domain_id": "research-brief",
      "title": "Research Brief",
      "risk_tier": "low",
      "description": "Summarize notes offline without side effects.",
      "requires_approval": false,
      "allows_external_effects": false,
      "enabled_by_default": false,
      "capabilities": {
        "dry_run_only": true,
        "formats": ["markdown"]
      }
    }
  ]
}
```

### Validation rules

- **Symlink safety**: refuses symlinked manifest files, symlinked parent components (including `symlink/../sibling` traversal), FIFOs, directories, and oversized files (`> 2 MiB`) without leaking symlink target paths. On macOS (`darwin`), system prefixes `/var`, `/tmp`, and `/etc` are allowed.
- **Strict JSON**: rejects `NaN`, `Infinity`, `-Infinity`, duplicate object keys, non-object roots, and unknown top-level or entry keys. Allowed top-level keys are `domains` (required list), optional `schema_version`, and optional `notes` (single-line string or list of single-line strings).
- **Credential scrubbing**: recursively rejects credential-like keys (`token`, `api_key`, `apikey`, `secret`, `password`, `passwd`, `authorization`, `private_key`, `bearer`, `credential`, `access_key`, `client_secret`, `session_key`, `cookie`, and exact `auth`/`pwd`).
- **Contract enforcement**: validates every entry through `DomainPack` (risk tiers, mandatory `requires_approval=True` for `high`/`critical` and `allows_external_effects=True`, safe ASCII identifiers, control/bidi checks, and forbidden authority flags). Rejects duplicate `domain_id` values.
- **Default enablement**: `load_domain_manifest()` raises `DomainError` if an entry sets `enabled_by_default: true` with `risk_tier` in `("high", "critical")` or `allows_external_effects: true`. `audit_domain_manifest()` still enforces all symlink, JSON, credential, and `DomainPack` invariants, then reports any non-low-risk, external-effect, or approval-required domain with `enabled_by_default: true` as an `error` finding (`unsafe_default_enablement`).

## Python API

- `load_domain_manifest(path: Path) -> list[DomainPack]`
- `audit_domain_packs(packs: list[DomainPack], *, enabled_by_default: Iterable[str] = ()) -> dict`
- `audit_domain_manifest(path: Path) -> dict`
- `render_domain_audit_markdown(report: dict) -> str`

Every audit report uses `SCHEMA_VERSION = "northstar.domain_audit.v1"` and includes `total`, `by_risk_tier`, `k1_gated_count`, `low_risk_count`, `external_effects_count`, `findings`, `passed`, `domains`, and `locked_domain_authority_fields()` (all `False`).

## CLI

```bash
python3 -m orchestrator.domain_sdk.manifest --manifest path/to/domains.json
python3 -m orchestrator.domain_sdk.manifest --manifest path/to/domains.json --format json
```

Exit codes:

- `0`: audit passed (`report["passed"] is True`)
- `1`: audit failed (`error` policy findings such as `unsafe_default_enablement`)
- `2`: invalid arguments, unsafe symlink, or malformed manifest (never leaks symlink target paths)

## Rollback

Revert the feature commit or reset to `rollback/pre-northstar-2027-batch-3` (`228093c`). No existing module is modified, and there is no persistent state or migration.
