# Review & validation — batch1-portfolio-coordinator (#425)

- **Base:** `087009d567851f98bd37c2caa2ca5748fb273ae8` (`origin/main`)
- **Rollback tag:** `rollback/pre-northstar-2027-batch-1` @ `087009d`
- **Branch:** `feature/425-portfolio-coordinator`

## Security & adversarial review

- **Manifest safety (`orchestrator/portfolio/manifest.py`):**
  - Refuses symlinked manifest paths and symlinked repo paths before `resolve()`, with zero target-path leakage in error messages.
  - Enforces `allowed_root` containment via `resolved_repo.relative_to(resolved_allowed_root)`.
  - Rejects credential-like keys (`token`, `api_key`, `secret`, `password`, `authorization`, `private_key`, `bearer`, `credential`, etc.) at top level and per repo.
  - Rejects non-finite JSON constants (`NaN`, `Infinity`) via `parse_constant`.
  - Validates unique repo IDs with `re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", repo_id)` (rejects trailing newlines, slashes, spaces, leading punctuation, and >64 chars).
  - Validates `priority` as non-negative `int` (booleans rejected), `tags` as list of `str`, `requests_codex` as `bool`.
- **Coordinator safety (`orchestrator/portfolio/coordinator.py`):**
  - Reuses `build_bridge_snapshot` from `orchestrator.bridge.snapshot` and `CODEX`, `_EARLY_STOP`, `_PROTECTED` from `orchestrator.route.providers`.
  - Isolates per-repo exceptions into `error: "snapshot_failed"` + alert `repo_snapshot_error` without leaking internal exception messages or crashing the portfolio.
  - Locks `read_only: true`, `authority_mutation: false`, `auto_dispatched: false`, `cross_repo_writes: false`.
  - Emits strict RFC 8259 JSON (`allow_nan=False`) and treats non-finite `codex_weekly_remaining` as unusable (`None`, triggering `codex_reserve_risk` when Codex requesters exist).
- **Renderer safety (`orchestrator/portfolio/render.py`):**
  - HTML renderer emits strict CSP (`default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'`), zero JS, zero external assets, and `html.escape(..., quote=True)` on every dynamic field.
  - Markdown renderer escapes HTML (`<>&"'`), Markdown control characters (`[]()|*_`), backticks, and newlines.
- **Read-only guarantee:**
  - CLI verified byte-for-byte non-mutating across `json`, `markdown`, and `html` formats on disposable repositories.

## Validation results

- `PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_global_portfolio_coordinator -v`: **12/12 passed** (0.603s)
- `PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_captains_bridge -v`: **5/5 passed** (0.678s)
- `./scripts/doctor.sh`: **passed (0 errors, 0 warning(s))**
- `git diff --check`: **clean**
- Note: Full `./tests/run.sh` and `./tests/evals/run.sh` intentionally skipped per instructions (handled by First Mate/CI).
