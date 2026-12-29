# Autonomy Budget Ledger

## Metadata

- Plan ID: deskdive-macos-coverage
- Issue: #481
- Branch: feature/481-deskdive-coverage
- Created: 2026-12-29
- Last updated: 2026-12-29
- Status: HOLD (revision 2 cursor geometry unverified)

## Limits (from approved plan)

- Maximum iterations: unspecified
- Maximum failed validation cycles: unspecified
- Maximum estimated cost (USD): unspecified
- Maximum elapsed minutes: unspecified
- Stop on scope change: true
- Stop on destructive operation: true
- Stop on unresolved security high: true

## Usage

- Iterations used: 8
- Failed validation cycles: 5
- Estimated cost used (USD): 0 external spend, provider usage unavailable
- Cost is estimate: true
- Elapsed minutes: 21

## Cycle log

<!-- One line per cycle: date | iteration N | result | notes -->

2026-12-29 | setup | Stock hashes saved and source tag verified. Provider cost unavailable.
2026-12-29 | iteration 1 | Stock reproduction and fixtures passed. Native filter feasibility pending.

2026-12-29 | iteration 2 | Native probe matched 2/2. Initial Rust build failed on CGPoint comparison.
2026-12-29 | iteration 3 | Build rejected unsafe Objective-C message call. Native assertions passed.
2026-12-29 | iteration 4 | Frozen build and offline suites passed. Separate candidate grants pending.

2026-12-29 | iteration 5 | Screen grant confirmed, Accessibility denied and Desktop failed. Redacted reporting tests passed.

2026-12-29 | iteration 6 | Both grants confirmed. Desktop refused with extra surfaces and during a cursor transition. Safety hold.

2026-12-29 | iteration 7 | Revision 2 approved. Stage diagnostics built and offline validation passed. Separate grants required.

2026-12-29 | iteration 8 | Both grants confirmed. Initial coverage refused listed cursor windows. Independent geometry mismatch triggered safety hold.

## Stop condition

When any usage field meets or exceeds its limit, stop immediately and write a
Budget Stop Report under `.agent/evidence/<slug>/BUDGET_STOP_REPORT.md`.
