# Dispatch receipts and verifier

`orchestrator/execution/receipts.py` creates, verifies, loads, and compares content-addressed receipts for dry-run dispatch plans produced by `build_dispatch_plan()` (issue #440). It is strictly offline and read-only; nothing in this module dispatches work or grants execution, approval, or merge authority.

## Schema

Receipts use `SCHEMA_VERSION = "northstar.execution_receipt.v1"`:

```json
{
  "schema_version": "northstar.execution_receipt.v1",
  "created_at": "2026-12-25T06:40:00Z",
  "receipt_digest": "sha256:<64 lowercase hex>",
  "payload": {
    "status": "prepared",
    "plan_id": "sample",
    "plan_revision": "<16-hex>",
    "provider": "cursor",
    "model": "claude-opus-5-6",
    "task": "coding",
    "objective": "Add receipt verifier",
    "reason": "coding selects cursor claude-opus-5-6",
    "limiting_window": "monthly",
    "next_check": "after_completion",
    "dry_run": true,
    "dispatched": false,
    "approved_for_execution": false,
    "authority_mutation": false,
    "bypassed_plan_gate": false,
    "auto_merged": false,
    "auto_substituted_provider": false
  }
}
```

`receipt_digest` is the SHA-256 hex digest (prefixed with `sha256:`) over canonical JSON (`sort_keys=True`, `separators=(",", ":")`, `allow_nan=False`, UTF-8) of `payload`. Because the digest binds `payload` only, identical dry-run plans produce identical digests across timestamps.

## Python API

- `create_receipt(dispatch_plan, *, created_at=None) -> dict` — validates `status` (`prepared` or `held`), `plan_id` (Kernel K1 identifier when non-empty), strict finite JSON, absence of credential-like keys, and exact authority locks (`dry_run is True`, `dispatched is False`, all `locked_authority_fields()` explicitly `False`). Extracts `task` and `objective` from top-level keys or `dispatch_plan["preparation"]`.
- `verify_receipt(receipt) -> dict` — never raises on malformed or tampered inputs. Returns `{"valid", "reasons", "receipt_digest", "computed_digest"}` after checking schema version, required keys, strict finite JSON, credential-key absence, status/provider/model consistency, authority locks, and constant-time (`hmac.compare_digest`) digest verification.
- `compare_receipts(expected, actual) -> dict` — compares two receipts and returns `expected_valid`, `actual_valid`, `matches`, `diffs`, and drift flags (`plan_revision_changed`, `provider_changed`, `model_changed`, `status_changed`, `authority_lock_broken`). Uses type-strict equality (`False != 0`).
- `load_receipts(path) -> list[dict]` — symlink-guarded JSONL loader rejecting symlinked files and parent directories (including `symlink/../sibling` traversals) without leaking target paths. Allows macOS system prefixes (`/var`, `/tmp`, `/etc`) on `darwin`, opens with `O_RDONLY | O_NOFOLLOW`, verifies `S_ISREG`, rejects `NaN`/`Infinity` via `parse_constant`, and rejects non-object lines, credential-like keys, and duplicate `receipt_digest` values.

## Read-only CLI

```sh
python3 -m orchestrator.execution.receipts verify --path receipts.jsonl --json
python3 -m orchestrator.execution.receipts compare --expected expected.json --actual actual.jsonl --json
```

- `verify` exits `0` only when the JSONL file contains at least one receipt and every receipt passes `verify_receipt()`.
- `compare` accepts either a single JSON receipt document or a 1-line JSONL file for `--expected` and `--actual`, and exits `0` only when both receipts are valid and `matches` is `True`.
- Symlink, JSON, duplicate-digest, and credential-key errors exit non-zero with safe messages on `stderr`.

## Tests and rollback

```sh
PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_execution_receipts tests.orchestrator.test_multi_model_execution -v
```

Rollback checkpoint: `rollback/pre-northstar-2027-batch-3` at `228093c`. Nothing outside this module imports it, so reverting its commit removes it cleanly with no migration.
