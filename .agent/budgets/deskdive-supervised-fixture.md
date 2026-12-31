# Autonomy Budget Ledger

## Metadata

- Plan ID: deskdive-supervised-fixture
- Issue: #483
- Branch: feature/483-window-guide
- Created: 2026-12-31
- Last updated: 2026-12-31
- Status: STOPPED at live evidence and safety gates

## Limits (from approved plan)

- Maximum iterations: 8
- Maximum failed validation cycles: 5
- Maximum estimated cost (USD): 0
- Maximum elapsed minutes: 75
- Stop on scope change: true
- Stop on destructive operation: true
- Stop on unresolved security high: true

## Usage

- Iterations used: 3
- Failed validation cycles: 0
- Estimated cost used (USD): 0
- Cost is estimate: true
- Elapsed minutes: 8

## Cycle log

<!-- One line per cycle: date | iteration N | result | notes -->


2026-12-31 | 1 | Probe and fixture key regression passed, both builds and policy checks passed.

2026-12-31 | 2 | Separate validation queue, deadline and delayed overlap checks passed. Both builds and refusal checks passed.

2026-12-31 | 3 | Stale Start rejection and signed offline checks passed. Stop at live evidence gate.

## Stop condition

When any usage field meets or exceeds its limit, stop immediately and write a
Budget Stop Report under `.agent/evidence/<slug>/BUDGET_STOP_REPORT.md`.
