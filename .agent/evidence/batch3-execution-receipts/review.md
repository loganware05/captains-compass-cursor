# Review & validation — batch3-execution-receipts (#440)

- **Base:** `228093cc9c48aa5e055de91e2759f407a102ec0b` (`origin/main`)
- **Rollback tag:** `rollback/pre-northstar-2027-batch-3` @ `228093c`
- **Branch:** `feature/440-execution-receipts`

## Security & adversarial review

- **Receipt creation (`create_receipt`):**
  - Requires a mapping with `status in {"prepared", "held"}` and validates all authority locks strictly via identity checks (`dry_run is True`, `dispatched is False`, all `locked_authority_fields()` explicitly `False`) on both the dispatch plan and any nested `preparation` mapping.
  - Enforces Kernel K1 `valid_id()` when `plan_id` is non-empty (preserving `""` for held plans where `build_dispatch_plan()` suppresses invalid IDs).
  - Enforces `provider is None` and `model is None` for `held` plans and non-empty strings for `prepared` plans.
  - Recursively rejects credential-like keys (including camelCase variants like `apiKey`/`clientSecret` and exact tokens `auth`/`pwd`), non-string mapping keys, and cyclic structures without echoing values.
  - Rejects `NaN`/`Infinity`/`-Infinity` anywhere in `dispatch_plan` via `json.dumps(..., allow_nan=False)`.
  - Computes content-addressed `receipt_digest` (`sha256:<64 hex>`) over canonical JSON (`sort_keys=True`, `separators=(",", ":")`, `allow_nan=False`, UTF-8) of the normalized `payload`.
- **Receipt verification (`verify_receipt`):**
  - Never raises on malformed, cyclic, non-finite, or tampered inputs.
  - Checks schema version (`northstar.execution_receipt.v1`), required envelope and payload keys, `created_at` single-line hygiene, digest format, status/provider/model consistency, strict boolean authority locks, credential-key absence, and constant-time (`hmac.compare_digest`) digest match.
  - Recomputing a receipt's digest cannot bypass broken authority locks or credential-key checks.
- **Comparison (`compare_receipts`):**
  - Reports `expected_valid`, `actual_valid`, `matches`, `diffs`, and drift flags (`plan_revision_changed`, `provider_changed`, `model_changed`, `status_changed`, `authority_lock_broken`).
  - Uses type-strict equality (`False != 0`, `True != 1`).
- **Symlink-guarded loader (`load_receipts`) & CLI (`main`):**
  - Refuses symlinked files and symlinked parent directory components (including `symlink/../sibling` traversals) by walking raw path parts without calling `.resolve()`. Allows only macOS system prefixes (`/var`, `/tmp`, `/etc`) on `darwin`.
  - Opens files with `O_RDONLY | O_NOFOLLOW` and checks `stat.S_ISREG(fstat(fd).st_mode)` with leak-free FD closing and zero target-path leakage in error messages.
  - Strict JSON parsing (`parse_constant` rejects `NaN`/`Infinity`), rejects non-object lines, credential-like keys, and duplicate `receipt_digest`.
  - Read-only CLI (`verify` and `compare`); zero network calls and zero writes. `verify` fails closed (exit 1) on empty files, invalid receipts, or loader errors. `compare` accepts single JSON or 1-line JSONL receipts and fails closed (exit 1) on multi-line JSONL, invalid receipts, or mismatches.

## Validation results

- `PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_execution_receipts tests.orchestrator.test_multi_model_execution -v`: **47/47 passed** in 0.038s (16 new in `test_execution_receipts`, 31 existing in `test_multi_model_execution`).
- `./scripts/doctor.sh`: **Doctor passed: 0 errors, 0 warning(s)**.
- `git diff --check`: verified clean before commit.
- Note: Full `./tests/run.sh` and `./tests/evals/run.sh` intentionally skipped per instructions (handled by First Mate/CI).
