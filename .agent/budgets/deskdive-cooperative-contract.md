# Autonomy Budget Ledger

## Metadata

- Plan ID: deskdive-cooperative-contract
- Issue: #488
- Branch: feature/488-cooperative-contract
- Created: 2026-12-31
- Last updated: 2026-12-31
- Status: COMPLETE (offline contract)

## Limits (from approved plan)

- Maximum iterations: 8
- Maximum failed validation cycles: 5
- Maximum estimated cost (USD): 0
- Maximum elapsed minutes: 75
- Stop on scope change: true
- Stop on destructive operation: true
- Stop on unresolved security high: true

## Usage

- Iterations used: 6
- Failed validation cycles: 0
- Estimated cost used (USD): 0
- Cost is estimate: true
- Elapsed minutes: 18

## Cycle log

<!-- One line per cycle: date | iteration N | result | notes -->


2026-12-31 | 1 | Initial portable descriptor check passed with isolated standard library.

2026-12-31 | 2 | Both examples replayed and setup CLI compatibility passed.

2026-12-31 | 3 | Portable conformance and Swift vectors passed. Correct the literal interpolation in the test summary.

2026-12-31 | 4 | 27 tests passed including clean-copy isolation, schema and adversarial file checks.

2026-12-31 | 5 | Expired completion rejected. Seven portable tests, 16 Swift vectors, signed practice checks, 27 DeskDive and six launcher tests passed. Offline status ready.

2026-12-31 | 6 | Final clean-copy, CLI positive and negative examples, syntax and link checks passed.

## Stop condition

When any usage field meets or exceeds its limit, stop immediately and write a
Budget Stop Report under `.agent/evidence/<slug>/BUDGET_STOP_REPORT.md`.
