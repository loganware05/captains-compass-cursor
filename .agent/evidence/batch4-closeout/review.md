# Review & validation — batch4-closeout (#453)

- **Plan:** `northstar-2027-batch-4` (Track D — CLI Wiring, `PROGRESS.md` Drift Fix, ADR-130 & Closeout PR)
- **Base:** `8f6624f` (`origin/main`, PRs #450/#451/#452 merged)
- **Branch:** `feat/453-batch4-closeout`
- **Batch rollback tag:** `rollback/pre-northstar-2027-batch-4` @ `64ec80d`
- **Track D rollback tag:** `rollback/pre-batch4-closeout` @ `8f6624f`

## Merged Batch 4 PRs

| Track | Milestone | Issue | PR | Merge SHA | Merged (UTC) | Provider / Model | Validation |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C | M2 K1 Attestation | #449 | [#450](https://github.com/loganware05/captains-compass-cursor/pull/450) | `ab489fc` | `2026-12-25T07:20:33Z` | `antigravity` / `gemini-helium` (`high`) | 14 new tests (20/20 combined w/ `test_kernel_authority`) |
| B | M7 Calibration Writer | #448 | [#451](https://github.com/loganware05/captains-compass-cursor/pull/451) | `056e1bb` | `2026-12-25T07:20:42Z` | `antigravity` / `gemini-helium` (`high`) | 15 new tests (37/37 combined w/ `test_outcome_calibration`) |
| A | Formal Contracts & Bend Proof Skill | #447 | [#452](https://github.com/loganware05/captains-compass-cursor/pull/452) | `8f6624f` | `2026-12-25T07:26:23Z` | `codex` / `gpt-6.3-astra` (`medium`) | 248 contract checks + `bend-formal-verification` Skill (`53` total Skills; registered via `f3c1c52`) |

## Integrated validation results

Executed once on `feat/453-batch4-closeout` (`8f6624f` + Batch 4D edits) with the `.agent` inventory guard (duration: `2m0s`, exit code `0`):

- `./scripts/doctor.sh`: **Doctor passed: 0 errors, 0 warning(s)** (discovered **53 Skills**)
- `./tests/run.sh`: **Ran 1342 tests in 90.431s**; **Results: 140 passed, 0 failed**
- `./tests/evals/run.sh`: **Eval results: 44 passed, 0 failed**
- `python3 tests/agent_inventory.py check`: **Inventory matched for 1587 entries.**
- `PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_northstar_batch4_cli -v`: **5/5 passed (1.116s)**
- `git status --porcelain=v1 --untracked-files=no -- tests/fixtures`: clean (empty)

## Security & scope review

- **Exact 10-path ownership:** Strictly confined to `scripts/northstar`, `tests/orchestrator/test_northstar_batch4_cli.py`, `PROGRESS.md`, `TESTING.md`, `docs/INDEX.md`, `DECISIONS.md`, `docs/plans/northstar-2027-batch-4/IMPLEMENTATION_PLAN.md`, `.agent/budgets/batch4-closeout.md`, `.agent/evidence/batch4-closeout/review.md`, and `.agent/sessions/batch4-closeout.md`.
- **Profile-bypassing CLI dispatch:** `formal contracts`, `calibrate append`, and `kernel verify-attestation` bypass `COMPASS_PROFILE` via `python3 -I -B -c`, slice `sys.argv[1:]` safely, preserve all existing subcommands (`formal check policy-lifecycle`, `formal lock`, `calibrate report`), and fail closed with exit `2` on unknown subcommands.
- **Secret handling & trust boundaries:** `kernel verify-attestation` reads HMAC keys exclusively from `--key-env ENV_NAME` (never argv), never prints secret values on valid/tampered/wrong-key paths, and reports `replaces_git_signing: false`. `formal contracts` reports `lean_proved: false` and `authority_mutation: false`. `calibrate append` is dry-run by default (`dry_run: true`, `written: false`).
- **K1 header parity:** `docs/plans/northstar-2027-batch-4/IMPLEMENTATION_PLAN.md` uses exact-value `- Status: **APPROVED**` with approval notes on the following line.
- **Drift fix:** Updated the stale Batch 1 CLI deferral note in `PROGRESS.md` to reflect completion in Batch 2D (`#437`) and Batch 3D (`#445`).

## Rollback

Revert this PR commit or reset to `rollback/pre-batch4-closeout` (`8f6624f`). To roll back all of Batch 4, reset to `rollback/pre-northstar-2027-batch-4` (`64ec80d`).
