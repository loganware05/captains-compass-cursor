# Review & validation — batch2-closeout (#437)

- **Plan:** `northstar-2027-batch-2` (Track D — Unified CLI Wiring & Closeout PR)
- **Base:** `7f08f6b` (`origin/main`, PRs #434/#435/#436 merged)
- **Branch:** `feat/437-batch2-closeout`
- **Batch rollback tag:** `rollback/pre-northstar-2027-batch-2` @ `14c2929`
- **Track D rollback tag:** `rollback/pre-batch2-closeout` @ `7f08f6b`

## Merged Batch 2 PRs

| Track | Milestone | Issue | PR | Merge SHA | Merged (UTC) | Provider / Model | Tests |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A | M5 T3 Bridge | #431 | [#434](https://github.com/loganware05/captains-compass-cursor/pull/434) | `3e4a9b0` | `2026-12-25T06:26:06Z` | `codex` / `gpt-6.3-astra` (`medium`) | 50 |
| C | M8 Domain SDK | #433 | [#435](https://github.com/loganware05/captains-compass-cursor/pull/435) | `9f4d009` | `2026-12-25T06:26:23Z` | `antigravity` / `gemini-helium` (`high`) | 29 |
| B | M7 Outcome Calibration | #432 | [#436](https://github.com/loganware05/captains-compass-cursor/pull/436) | `7f08f6b` | `2026-12-25T06:26:39Z` | `antigravity` / `gemini-helium` (`high`) | 22 |

## Integrated validation results

Executed on `feat/437-batch2-closeout` (`7f08f6b` + Batch 2D CLI wiring and doc edits) with the `.agent` inventory guard (duration: `1m43s`, exit code `0`):

- `./scripts/doctor.sh`: **Doctor passed: 0 errors, 0 warning(s)**
- `./tests/run.sh`: **Ran 1253 tests in 82.061s** (**OK (skipped=11)**); **Results: 140 passed, 0 failed**
- `./tests/evals/run.sh`: **Eval results: 44 passed, 0 failed**
- `python3 tests/agent_inventory.py check`: **Inventory matched for 1555 entries.**
- `PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_northstar_batch2_cli -v`: **6/6 passed**

Note: the initial full run caught a `sys.argv` slicing bug in `scripts/northstar` (`domain list`), fixed by slicing `args = sys.argv[1:]` after `sys.argv.pop(1)`, then re-validated end-to-end with exit code `0`.

## Security & scope review

- **Strict file ownership:** Confined exclusively to the 10 authorized Track D paths (`scripts/northstar`, `tests/orchestrator/test_northstar_batch2_cli.py`, `PROGRESS.md`, `TESTING.md`, `docs/INDEX.md`, `DECISIONS.md`, `docs/plans/northstar-2027-batch-2/IMPLEMENTATION_PLAN.md`, `.agent/budgets/batch2-closeout.md`, `.agent/evidence/batch2-closeout/review.md`, `.agent/sessions/batch2-closeout.md`).
- **Read-only, profile-bypassing dispatchers:** `bridge watch`, `portfolio status`, `calibrate report`, and `domain list` use `python3 -I -B -c`, perform zero network calls and zero writes by default, and fail closed with exit code `2` on unknown subcommands or unexpected flags. `bridge snapshot` continues routing to `orchestrator.bridge.cli:main` unchanged.
- **Fixture-only domain listing:** `northstar domain list` explicitly labels outputs `fixture_only: true`, `read_only: true`, `disabled_by_default: true` with all domains disabled.
- **K1 header parity:** `docs/plans/northstar-2027-batch-2/IMPLEMENTATION_PLAN.md` uses exact-value `- Status: **APPROVED**` with approval notes on the next line.
- **No secrets or credential leaks:** Verified diff contains only CLI dispatchers, hermetic subprocess tests, governance metadata, PR links, merge SHAs, quota notes, and validation counts.

## Quota spend across Batch 2

- **Cursor:** `monthly-other` **0.0 pts spent** (`66.8%` untouched)
- **Antigravity:** `gemini-5h` 55.7% → 54.4%, `gemini-weekly` 88.9% → 87.8%
- **Codex:** one-time Captain weekly-reset override for Track A; cache stale at `02:37:58Z` (`primary` 97.0%, `secondary` 47.0%)

## Rollback

Revert this PR commit or reset to `rollback/pre-batch2-closeout` (`7f08f6b`). To roll back all of Batch 2, reset to `rollback/pre-northstar-2027-batch-2` (`14c2929`).
