# Review & validation — batch3-closeout (#445)

- **Plan:** `northstar-2027-batch-3` (Track D — CLI Wiring, Calibration Fixture, ADR-129 & Closeout PR)
- **Base:** `c8970e8` (`origin/main`, PRs #442/#443/#444 merged)
- **Branch:** `feat/445-batch3-closeout`
- **Batch rollback tag:** `rollback/pre-northstar-2027-batch-3` @ `228093c`
- **Track D rollback tag:** `rollback/pre-batch3-closeout` @ `c8970e8`

## Merged Batch 3 PRs

| Track | Milestone | Issue | PR | Merge SHA | Merged (UTC) | Provider / Model | Validation |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C | M8 Domain Manifest | #441 | [#442](https://github.com/loganware05/captains-compass-cursor/pull/442) | `45e1bfb` | `2026-12-25T06:45:59Z` | `antigravity` / `gemini-helium` (`high`) | 41 targeted tests (`test_domain_manifest` + `test_domain_sdk`) |
| B | M5 Dispatch Receipts | #440 | [#443](https://github.com/loganware05/captains-compass-cursor/pull/443) | `f0f0b8e` | `2026-12-25T06:46:11Z` | `antigravity` / `gemini-helium` (`high`) | 16 new receipt tests (47/47 combined w/ `test_multi_model_execution`) |
| A | M4 Mission Control | #439 | [#444](https://github.com/loganware05/captains-compass-cursor/pull/444) | `c8970e8` | `2026-12-25T06:46:22Z` | `codex` / `gpt-6.3-astra` (`medium`) | 20 targeted tests (mission control, bridge, watch) |

## Integrated validation results

Executed once on `feat/445-batch3-closeout` (`c8970e8` + Batch 3D edits) with the `.agent` inventory guard (duration: `1m54s`, exit code `0`):

- `./scripts/doctor.sh`: **Doctor passed: 0 errors, 0 warning(s)**
- `./tests/run.sh`: **Ran 1300 tests in 84.887s**; **Results: 140 passed, 0 failed**
- `./tests/evals/run.sh`: **Eval results: 44 passed, 0 failed**
- `python3 tests/agent_inventory.py check`: **Inventory matched for 1571 entries.**
- `PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_northstar_batch3_cli -v`: **6/6 passed (1.034s)**
- `./scripts/northstar calibrate report --ledger tests/fixtures/calibration/northstar-2027-batches.json --format json`: exit `0`, `proposal_only: true`, `scores_invented: false`, `total_records: 9`

## Security & scope review

- **Exact 11-path ownership:** Strictly confined to `scripts/northstar`, `tests/orchestrator/test_northstar_batch3_cli.py`, `tests/fixtures/calibration/northstar-2027-batches.json`, `PROGRESS.md`, `TESTING.md`, `docs/INDEX.md`, `DECISIONS.md`, `docs/plans/northstar-2027-batch-3/IMPLEMENTATION_PLAN.md`, `.agent/budgets/batch3-closeout.md`, `.agent/evidence/batch3-closeout/review.md`, and `.agent/sessions/batch3-closeout.md`.
- **Read-only, profile-bypassing CLI dispatch:** `bridge mission-control`, `exec verify-receipt`, and `domain audit` bypass `COMPASS_PROFILE` via `python3 -I -B -c`, slice `sys.argv[1:]` safely, preserve all existing subcommands (`bridge snapshot`, `bridge watch`, `domain list`), and fail closed with exit `2` on unknown subcommands.
- **Calibration honesty:** `tests/fixtures/calibration/northstar-2027-batches.json` uses exact `null` for unmeasured or shared per-PR metrics. Only PR `#428` carries `quota_pts_delta: 11.5` (sole Cursor PR in Batch 1, `monthly-other` `78.6%` → `67.1%`). `tests_added` reflects exact `def test_` counts from each added test file on `origin/main`.
- **K1 header parity:** `docs/plans/northstar-2027-batch-3/IMPLEMENTATION_PLAN.md` uses exact-value `- Status: **APPROVED**` with approval notes on the following line.
- **No secrets or credential leaks:** Verified clean diff containing only CLI dispatch wiring, test fixtures, PR links, merge SHAs, and validation evidence.

## Rollback

Revert this PR commit or reset to `rollback/pre-batch3-closeout` (`c8970e8`). To roll back all of Batch 3, reset to `rollback/pre-northstar-2027-batch-3` (`228093c`).
