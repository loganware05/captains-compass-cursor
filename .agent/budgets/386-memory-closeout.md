# Autonomy Budget Ledger

## Metadata

- Plan ID: 386-memory-closeout
- Issue: #387
- Branch: feature/387-386-memory-closeout
- Created: 2026-12-13
- Last updated: 2026-12-13
- Status: VALIDATED

## Limits (from approved plan)

- Maximum iterations: 2
- Maximum failed validation cycles: 1
- Maximum estimated cost (USD): 5
- Maximum elapsed minutes: 45
- Stop on scope change: true
- Stop on destructive operation: true
- Stop on unresolved security high: true

## Usage

- Iterations used: 1
- Failed validation cycles: 0
- Estimated cost used (USD): 2.50 (half of plan allowance for one of two cycles, unmetered)
- Cost is estimate: true
- Elapsed minutes: 2

## Cycle log

<!-- One line per cycle: date | iteration N | result | notes -->

2026-12-13 | iteration 1 | passed | Doctor and drift clean, documentation only.

## Stop condition

When any usage field meets or exceeds its limit, stop immediately and write a
Budget Stop Report under `.agent/evidence/<slug>/BUDGET_STOP_REPORT.md`.
