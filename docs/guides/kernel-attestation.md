# Offline HMAC-SHA256 K1 Approval Attestation

`orchestrator/kernel/attestation.py` creates and verifies detached HMAC-SHA256 approval attestations bound to an exact `IMPLEMENTATION_PLAN.md` revision and Kernel K1 plan ID when the plan status is unambiguously `APPROVED` (issue #449).

It is strictly stdlib-only, offline, performs zero network calls, and performs zero file writes.

> **Trust boundary:** HMAC-SHA256 verifies possession of a shared local Captain key (for example, loaded from an environment variable). It does **not** replace Git commit GPG/SSH signing or external PKI, and never mutates plan authority.

## Schema

Attestations use `SCHEMA_VERSION = "northstar.approval_attestation.v1"` and require keys of at least `MIN_KEY_BYTES = 16` bytes:

```json
{
  "schema_version": "northstar.approval_attestation.v1",
  "plan_id": "northstar-sample-plan",
  "plan_revision": "<16 lowercase hex from revision_hash>",
  "plan_state": "APPROVED",
  "approved_by": "Captain",
  "approved_at": "2026-12-25T07:00:00Z",
  "signature": "hmac-sha256:<64 lowercase hex>",
  "authority_mutation": false,
  "replaces_git_signing": false
}
```

`signature` is `hmac-sha256:` followed by the lowercase hex HMAC-SHA256 digest over the canonical JSON (`sort_keys=True`, `separators=(",", ":")`, `allow_nan=False`, UTF-8) of the 6 payload fields (`schema_version`, `plan_id`, `plan_revision`, `plan_state`, `approved_by`, `approved_at`).

## Python API

- `create_approval_attestation(plan_text, plan_id, approved_by, secret_key, *, approved_at=None) -> dict`
  - Raises `AttestationError` (a `ValueError` subclass) if `secret_key` is not `bytes` or is shorter than 16 bytes (never leaking key material), if `plan_id` fails `valid_id()`, if `approved_by` or `approved_at` is blank or contains control/bidi characters (`Cc`/`Cf`/`Cs`/`Zl`/`Zp`), or if `parse_plan_document(plan_text)` does not produce an exact `parsed_id == plan_id` and `parsed_state == "APPROVED"`.
  - Refuses missing, conflicting, negated (`NOT APPROVED`), `AWAITING APPROVAL`, `PAUSED`, commented, and fenced plan metadata.
  - Returns the attestation dictionary with `authority_mutation: False` and `replaces_git_signing: False`.
- `verify_approval_attestation(attestation, plan_text, expected_plan_id, secret_key) -> dict`
  - Never raises on malformed or tampered inputs.
  - Returns `{"valid": bool, "reasons": list[str], "plan_id": str | None, "plan_revision": str | None, "replaces_git_signing": False}`.
  - Uses `hmac.compare_digest` for constant-time signature and revision comparison.
  - Rejects wrong/short/non-bytes keys, invalid or mismatched `expected_plan_id`, non-dict/missing/unexpected/wrong-schema/wrong-state attestations, non-`APPROVED`/conflicting/negated plans, any plan text edit (`plan_revision` mismatch), tampered `approved_by` or `approved_at`, or mutated `signature`.

## Read-only CLI

```sh
python3 -m orchestrator.kernel.attestation verify \
  --plan IMPLEMENTATION_PLAN.md \
  --attestation approval.json \
  --plan-id northstar-sample-plan \
  --key-env NORTHSTAR_APPROVAL_KEY \
  --json
```

- Reads the secret key **strictly from `os.environ[ENV_NAME]`** (UTF-8 encoded); key material is never accepted on CLI arguments and never printed.
- Validates `ENV_NAME` matches `^[A-Z_][A-Z0-9_]*$`.
- Uses symlink-guarded reads for `--plan` and `--attestation` (walking raw parent path components including `symlink/../sibling`, allowing macOS system prefixes `/var`, `/tmp`, `/etc` on `darwin`, opening with `O_RDONLY | O_NOFOLLOW`, checking `stat.S_ISREG`, and never leaking symlink target paths).
- Parses `--attestation` as strict JSON rejecting `NaN`/`Infinity`, duplicate keys, and non-object roots.
- Exits `0` only when verification succeeds (`valid is True`); exits non-zero otherwise with safe error messages on `stderr`.

## Tests and rollback

```sh
PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_kernel_attestation tests.orchestrator.test_kernel_authority -v
```

Rollback checkpoint: `rollback/pre-northstar-2027-batch-4` at `64ec80d`. This module is standalone and not imported elsewhere, so reverting its commit removes it cleanly with no migration.
