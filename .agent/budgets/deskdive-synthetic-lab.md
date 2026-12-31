# Autonomy Budget Ledger

## Metadata

- Plan ID: deskdive-synthetic-lab
- Issue: #483
- Branch: feature/483-window-guide
- Created: 2026-12-31
- Last updated: 2026-12-31
- Status: COMPLETE (synthetic only)

## Limits (from approved plan)

- Maximum iterations: 8
- Maximum failed validation cycles: 5
- Maximum estimated cost (USD): 0
- Maximum elapsed minutes: 75
- Stop on scope change: true
- Stop on destructive operation: true
- Stop on unresolved security high: true

## Usage

- Iterations used: 5
- Failed validation cycles: 1
- Estimated cost used (USD): 0
- Cost is estimate: true
- Elapsed minutes: 13

## Cycle log

<!-- One line per cycle: date | iteration N | result | notes -->


2026-12-31 | 1 | Build failed on optional manifest role comparison.

2026-12-31 | 2 | Both simulated methods passed with 32 ms overlap and process faults.

2026-12-31 | 3 | Repeated synthetic trials, tamper, wrong parent and supervisor-loss tests passed.

2026-12-31 | 4 | Both repetitions passed 35 cases plus identity and cleanup checks.

2026-12-31 | 5 | Existing CompareTests passed, signed refusal checks passed, helper reference digests unchanged.

## Stop condition

When any usage field meets or exceeds its limit, stop immediately and write a
Budget Stop Report under `.agent/evidence/<slug>/BUDGET_STOP_REPORT.md`.
