# Autonomy Budget Ledger

## Metadata

- Plan ID: launchpad-a-baseline
- Issue: #390
- Branch: feature/390-launchpad-a
- Created: 2026-12-13
- Last updated: 2026-12-13
- Status: VALIDATED

## Limits (from approved plan)

- Maximum iterations: 3
- Maximum failed validation cycles: 2
- Maximum estimated cost (USD): 10
- Maximum elapsed minutes: 90
- Stop on scope change: true
- Stop on destructive operation: true
- Stop on unresolved security high: true

## Usage

- Iterations used: 1
- Failed validation cycles: 0
- Estimated cost used (USD): 3.33 (one of three cycle allowances, actual spend unavailable)
- Cost is estimate: true
- Elapsed minutes: 5

## Cycle log

<!-- One line per cycle: date | iteration N | result | notes -->

2026-12-13 | iteration 1 | passed | Corpus, history, export, negative tests, doctor and drift.

## Stop condition

When any usage field meets or exceeds its limit, stop immediately and write a
Budget Stop Report under `.agent/evidence/<slug>/BUDGET_STOP_REPORT.md`.
