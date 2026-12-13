# Autonomy Budget Ledger

## Metadata

- Plan ID: t3-usage-snapshot
- Issue: #384
- Branch: feature/384-t3-usage-snapshot
- Created: 2026-12-12
- Last updated: 2026-12-12
- Status: ACTIVE

## Limits (from approved plan)

- Maximum iterations: 4
- Maximum failed validation cycles: 2
- Maximum estimated cost (USD): 8
- Maximum elapsed minutes: 90
- Stop on scope change: true
- Stop on destructive operation: true
- Stop on unresolved security high: true

## Usage

- Iterations used: 2
- Failed validation cycles: 0
- Estimated cost used (USD): 4
- Cost is estimate: true
- Elapsed minutes: 40

## Cycle log

| 2026-12-12 | iteration 1 | pass | focused tests, doctor, full harness |
| 2026-12-12 | iteration 2 | pass | mixed-thread and timestamp fixes; live snapshots |

## Stop condition

When any usage field meets or exceeds its limit, stop immediately and write a
Budget Stop Report under `.agent/evidence/t3-usage-snapshot/BUDGET_STOP_REPORT.md`.
