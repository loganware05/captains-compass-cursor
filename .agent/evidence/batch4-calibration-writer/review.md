# Review & validation — batch4-calibration-writer (#448)

- **Base:** `64ec80d143b08489c5386ab8793d0228e5a6bbf7` (`origin/main`)
- **Rollback tag:** `rollback/pre-northstar-2027-batch-4` @ `64ec80d`
- **Branch:** `feature/448-calibration-writer`

## Security & adversarial review

- **Dry-run default (`orchestrator/calibration/writer.py`):**
  - `append_outcome_record()` defaults to `apply=False` and CLI defaults without `--apply`.
  - When `apply=False`, zero filesystem writes occur and zero parent directories are created.
  - Non-boolean `apply` values are rejected.
- **Symlink & path traversal defense:**
  - `_guard_path()` checks the raw `os.fspath(path)` before `pathlib.Path` normalization so trailing slashes (`path/to/dir/`), empty paths, null bytes, and trailing `.` / `..` are rejected.
  - Reuses `_reject_symlink_path()` from `orchestrator/calibration/ledger.py`, rejecting symlinked ledger paths, dangling symlinks, symlinked `--record-json` inputs, and symlinked parent directory components (including `symlink/../sibling` traversal). Allows only macOS system symlinks (`/var`, `/tmp`, `/etc`) on `darwin`.
  - Translates error messages cleanly so symlink target paths are never leaked in exceptions or stderr.
  - `_ensure_safe_parent_dirs()` walks component-by-component using `os.lstat()` and `os.mkdir()` so missing parent dirs are created without ever following a symlink.
  - `_read_record_json_file()` opens `--record-json` with `O_RDONLY | O_NOFOLLOW`, verifies `stat.S_ISREG()`, and enforces `MAX_RECORD_JSON_BYTES = 65536`.
- **Input validation & credential hygiene:**
  - Enforces strict JSON parsing via `parse_constant=_reject_non_finite_json` (`NaN`, `Infinity`, `-Infinity`) and `object_pairs_hook=_strict_object_pairs_hook` (rejects credential keys and duplicate keys anywhere in nested objects).
  - Caps both stdin and `--record-json` inputs at 64 KiB (`65536` bytes).
  - Recursively rejects credential-like keys (`token`, `api_key`, `apikey`, `secret`, `password`, `passwd`, `authorization`, `private_key`, `bearer`, `credential`, `access_key`, `client_secret`, `session_key`, `cookie`, `auth`, `pwd`) without echoing values.
  - Rejects unexpected/unknown record keys, non-mapping inputs, duplicate `record_id` values, bad identifiers, non-bools for bool fields, bools passed as numbers, negative numbers, non-finite floats, and integer-to-float overflows (e.g. `10**400`).
  - Preserves `None` for unmeasured optional fields — never invents `0`.
  - Validates directly constructed `OutcomeRecord` instances through the same validators as raw mappings.
- **Atomic write & authority locks:**
  - On `apply=True`, writes deterministic `{"records": [...]}` JSON (`allow_nan=False`) via `tempfile.mkstemp(dir=path.parent)` + `os.fsync` + pre-replace symlink re-check + `os.replace`, cleans up temp files on failure, fsyncs parent dir best-effort, and re-validates via `load_outcome_ledger(path)` confirming exact round-trip equality with prior and new records.
  - Emits schema `northstar.outcome_calibration_write.v1` with authority locks: `auto_applied: false`, `routing_mutated: false`, `scores_invented: false`, `authority_mutation: false`.
- **Finding resolved during validation:**
  - `test_directory_ledger_path_and_trailing_slash_rejected` caught that `Path(f"{root}/sub/")` strips trailing slashes before `_guard_path()` inspects the path. Fixed `_guard_path()` to check raw `os.fspath(path)` prior to `Path()` construction and updated CLI to pass `args.ledger` and `args.record_json` directly.

## Validation results

- `PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_calibration_writer tests.orchestrator.test_outcome_calibration -v`: **37/37 passed** (`test_calibration_writer`: 15/15, `test_outcome_calibration`: 22/22)
- `./scripts/doctor.sh`: **Doctor passed: 0 errors, 0 warning(s)**
- `git diff --check`: **clean**
- Note: `./tests/run.sh` and `./tests/evals/run.sh` intentionally skipped per task instructions.
