# Review & validation — batch2-outcome-calibration (#432)

- **Base:** `14c2929663c80480c272151d0950e3156dca136b` (`origin/main`)
- **Rollback tag:** `rollback/pre-northstar-2027-batch-2` @ `14c2929`
- **Branch:** `feature/432-outcome-calibration`

## Security & adversarial review

- **Ledger safety (`orchestrator/calibration/ledger.py`):**
  - Refuses symlinked ledger paths and symlinked parent directory components (including `symlink/../sibling` traversal) before opening, allowing only macOS system symlinks (`/var`, `/tmp`, `/etc`) on `darwin`.
  - Opens files with `O_RDONLY | O_NOFOLLOW` and checks `stat.S_ISREG(fstat(fd).st_mode)` to block TOCTOU races and non-regular files, with zero FD leaks and zero target-path leakage in error messages.
  - Rejects non-finite JSON constants (`NaN`, `Infinity`, `-Infinity`) via `parse_constant`, and rejects overflowed floats such as `1e309` via `math.isfinite`.
  - Rejects credential-like keys (`token`, `api_key`, `apikey`, `secret`, `password`, `passwd`, `authorization`, `private_key`, `bearer`, `credential`, `access_key`, `client_secret`, `session_key`, `cookie`, `auth`, `pwd`) recursively across nested dicts and lists without echoing values.
  - Validates `record_id`, `provider`, `model`, and `task` with `re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}", value)` and rejects duplicate `record_id`.
  - Enforces exact booleans for `merged`, `conflict_free`, `first_pass_ci`; non-negative finite numbers (rejecting booleans) for `quota_pts_delta`/`duration_minutes`; non-negative integers (rejecting booleans) for `human_edits`/`tests_added`.
- **Scorer safety (`orchestrator/calibration/scorer.py`):**
  - Pure offline, read-only, zero network calls, zero file writes.
  - Validates `min_samples` as integer >= 1 (booleans rejected).
  - Groups deterministically by sorted `(provider, model, task)`.
  - Never invents missing optional metrics: `avg_duration_minutes`, `avg_human_edits`, `total_tests_added`, and `quota_pts_per_merged` stay `None` when unmeasured. `quota_pts_per_merged` averages strictly over merged records with measured `quota_pts_delta`.
  - Emits schema `northstar.outcome_calibration.v1` with authority locks: `proposal_only: true`, `auto_applied: false`, `routing_mutated: false`, `scores_invented: false`, `authority_mutation: false`.
  - Emits strict RFC 8259 JSON (`allow_nan=False`) from CLI and exits non-zero with safe stderr on errors.
- **Renderer safety (`orchestrator/calibration/render.py`):**
  - HTML renderer emits strict CSP (`default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'`), zero JS, zero external assets, and `html.escape(..., quote=True)` on every dynamic field.
  - Markdown renderer escapes HTML (`<>&"'`), Markdown control characters (`[]()|*_`), backticks, and newlines.
- **Read-only guarantee:**
  - CLI verified byte-for-byte non-mutating across `json`, `markdown`, and `html` formats on temporary ledgers.

## Validation results

- `PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_outcome_calibration -v`: **22/22 passed** (0.291s)
- `./scripts/doctor.sh`: **Doctor passed: 0 errors, 0 warning(s)**
- `git diff --check`: **clean**
- Note: Full `./tests/run.sh` and `./tests/evals/run.sh` intentionally skipped per instructions (handled by First Mate/CI).
