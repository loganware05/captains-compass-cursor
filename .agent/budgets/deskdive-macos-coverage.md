# Autonomy Budget Ledger

## Metadata

- Plan ID: deskdive-macos-coverage
- Issue: #481
- Branch: feature/481-deskdive-coverage
- Created: 2026-12-29
- Last updated: 2026-12-29
- Status: ACTIVE

## Limits (from approved plan)

- Maximum iterations: unspecified
- Maximum failed validation cycles: unspecified
- Maximum estimated cost (USD): unspecified
- Maximum elapsed minutes: unspecified
- Stop on scope change: true
- Stop on destructive operation: true
- Stop on unresolved security high: true

## Usage

- Iterations used: 1
- Failed validation cycles: 0
- Estimated cost used (USD): 0 external spend, provider usage unavailable
- Cost is estimate: true
- Elapsed minutes: 4

## Cycle log

<!-- One line per cycle: date | iteration N | result | notes -->

2026-12-29 | setup | Stock hashes saved and source tag verified. Provider cost unavailable.
2026-12-29 | iteration 1 | Stock reproduction and fixtures passed. Native filter feasibility pending.

## Stop condition

When any usage field meets or exceeds its limit, stop immediately and write a
Budget Stop Report under `.agent/evidence/<slug>/BUDGET_STOP_REPORT.md`.
