# Autonomy Budget Ledger

## Metadata

- Plan ID: `deskdive-fixture-comparison`
- Issue: `#483`
- Branch: `feature/483-window-guide`
- Created: `2026-12-30`
- Last updated: `2026-12-31`
- Status: `Offline checks passed, iteration limit reached`
- Rollback checkpoint: `rollback/pre-deskdive-fixture-comparison` (`60f263fbdbd9c99e1ef6ae5a3a6887e05e147d8f`)
- Prior closed budget: `.agent/budgets/deskdive-window-workflow.md` (`18/18` iterations remain closed)

## Limits (from approved plan)

- Maximum iterations: `4`
- Maximum failed validation cycles: `4`
- Maximum estimated cost (USD): `0`
- Maximum elapsed minutes: `30`
- Stop on scope change: `true`
- Stop on destructive operation: `true`
- Stop on unresolved security high: `true`
- No new TCC grants, no TextEdit, no automatic retries, no overwrite of installed helpers

## Usage

- Iterations used: `4`
- Failed validation cycles: `3`
- Estimated cost used (USD): `0`
- Cost is estimate: `true`
- Elapsed minutes: `12`

## Cycle log

<!-- One line per cycle: date | iteration N | result | notes -->

| Date | Iteration | Result | Notes |
| --- | --- | --- | --- |
| 2026-12-30 | 0 (setup) | ok | Recorded `rollback/pre-deskdive-fixture-comparison` @ `60f263f`, baseline helper SHA-256s, and macOS 15.2 SDK SCK headers. |
| 2026-12-30 | 1 | failed | `Compare.swift` initial build failed (`Reason` missing `Error` conformance). Counted as 1/1 failed validation cycle. |
| 2026-12-30 | 2 | failed | Added `Error` conformance; `CompareTests` compiled cleanly with `-warnings-as-errors` and strict signature, passed first 12 `AttachmentClassifier` checks, then failed `out-of-range status -> attachment_status_invalid` (`NSNumber(value: 99)`). Stopped at 2/1 failed validation cycles; cleaned temp dirs; verified installed hashes untouched; wrote Budget Stop Report. |

## Stop condition

When any usage field meets or exceeds its limit, stop immediately and write a
Budget Stop Report under `.agent/evidence/deskdive-fixture-comparison/BUDGET_STOP_REPORT.md`.

2026-12-31 | Iteration 3 | Offline suite passed. Diagnostic compile failed on actor isolation. Stopped at 3 of 3 iterations and 3 of 3 failures, approximately 11 active minutes, $0 estimated incremental.

2026-12-31 | Iteration 4 | Both builds, signature checks, offline tests and two outside-account refusals passed. Stop at 4 of 4 iterations, 3 of 4 failed cycles, approximately 12 active minutes, $0 incremental.
