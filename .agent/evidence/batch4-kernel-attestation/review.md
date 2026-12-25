# Review & validation — batch4-kernel-attestation (#449)

- **Base:** `64ec80d143b08489c5386ab8793d0228e5a6bbf7` (`origin/main`)
- **Rollback tag:** `rollback/pre-northstar-2027-batch-4` @ `64ec80d`
- **Branch:** `feature/449-kernel-attestation`

## Security & adversarial review

- **Trust boundary:**
  - Strictly stdlib-only, offline, zero network calls, zero file writes.
  - Module docstring, CLI description, and guide explicitly document that HMAC-SHA256 proves possession of a shared local Captain key and does **not** replace Git commit GPG/SSH signing or external PKI.
  - Returned attestations and verifier outputs lock `authority_mutation: False` (on create/verify check) and `replaces_git_signing: False`.
- **Creation (`create_approval_attestation`):**
  - Requires `secret_key` to be `bytes` (rejects `str`, `bytearray`, `None`) with `len(secret_key) >= 16`; key material never appears in return values or error messages.
  - Validates `plan_id` with Kernel K1 `valid_id()`.
  - Validates `approved_by` and `approved_at` as non-empty single-line text rejecting Unicode categories `Cc`, `Cf` (including bidi overrides), `Cs`, `Zl`, and `Zp`.
  - Parses `plan_text` via `parse_plan_document()` and enforces exact `parsed_id == plan_id` and `parsed_state == "APPROVED"`, refusing missing, conflicting, negated (`NOT APPROVED`), `AWAITING APPROVAL`, `PAUSED`, commented, and fenced metadata.
  - Signs canonical JSON (`sort_keys=True`, `separators=(",", ":")`, `allow_nan=False`, UTF-8) of the 6 payload fields using `hmac.new(..., hashlib.sha256)`.
- **Verification (`verify_approval_attestation`):**
  - Non-raising on malformed, tampered, or non-dict inputs.
  - Validates secret key, `expected_plan_id`, `plan_text` metadata/state, exact schema keys (rejecting missing or unexpected keys), `schema_version`, `plan_state`, strict boolean identity checks (`authority_mutation is False`, `replaces_git_signing is False`), `plan_revision`, `approved_by`, `approved_at`, and signature format.
  - Uses `hmac.compare_digest` for constant-time comparison of both `plan_revision` and `signature`.
  - Never includes secret key material in `reasons` or return fields.
- **CLI (`python3 -m orchestrator.kernel.attestation verify`):**
  - Reads secret key strictly from `os.environ[ENV_NAME]` (UTF-8 encoded); never accepts key bytes on argv.
  - Validates `ENV_NAME` with `fullmatch(r"[A-Z_][A-Z0-9_]*")`.
  - Rejects symlinked `--plan` and `--attestation` files and parent directories (including `symlink/../sibling` and trailing separators) before opening, allows macOS system prefixes (`/var`, `/tmp`, `/etc`) on `darwin`, opens with `O_RDONLY | O_NOFOLLOW`, verifies `stat.S_ISREG`, and never leaks symlink target paths or env var values in stdout/stderr.
  - Strict JSON loader rejects `NaN`/`Infinity`, duplicate object keys, and non-object roots.
  - Exits `0` only when `valid is True`; exits non-zero otherwise.

## Validation results

- `PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_kernel_attestation tests.orchestrator.test_kernel_authority -v`: **20/20 passed** in 0.035s (14 new in `test_kernel_attestation`, 6 existing in `test_kernel_authority`).
- `./scripts/doctor.sh`: **Doctor passed: 0 errors, 0 warning(s)**.
- `git diff --check`: **clean** (exit 0).
- Note: Full `./tests/run.sh` and `./tests/evals/run.sh` intentionally skipped per instructions (handled by First Mate/CI).
