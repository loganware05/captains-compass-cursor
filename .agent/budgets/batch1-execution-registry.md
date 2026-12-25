# Autonomy Budget Ledger

## Metadata

- Plan ID: northstar-2027-batch-1 (Track B)
- Issue: #424
- Branch: feature/424-execution-registry
- Created: 2026-12-25 (UTC)
- Last updated: 2026-12-25 (UTC)
- Status: VALIDATED (focused checks; full suite left to the First Mate and CI)

## Limits (from approved plan)

- Maximum iterations: 2
- Maximum failed validation cycles: 2
- Maximum estimated cost (USD): 5 coordination, 0 paid inference
- Maximum elapsed minutes: 60
- Stop on scope change: true
- Stop on destructive operation: true
- Stop on unresolved security high: true

## Usage

- Iterations used: 1
- Failed validation cycles: 0
- Estimated cost used (USD): not measured; no paid inference calls made by this work
- Elapsed minutes: about 5

## Cycle log

2026-12-25 · 05:43 UTC · Started from 087009d. Confirmed the Captain's approval in the coordinating thread.

2026-12-25 · 05:46 UTC · Cycle 1 focused tests passed. Self-review found that a very large integer cost raised OverflowError. Fixed with regression cases, then reran the tests.

## Stop condition

When any usage field meets or exceeds its limit, stop immediately and write a
Budget Stop Report under `.agent/evidence/batch1-execution-registry/BUDGET_STOP_REPORT.md`.
