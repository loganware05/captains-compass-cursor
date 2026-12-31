# Autonomy Budget Ledger

## Metadata

- Plan ID: deskdive-cooperative-guide
- Issue: #486
- Branch: feature/486-cooperative-guide
- Created: 2026-12-31
- Last updated: 2026-12-31
- Status: COMPLETE (attended practice confirmed)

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
- Failed validation cycles: 1
- Estimated cost used (USD): 0
- Cost is estimate: true
- Elapsed minutes: 16

## Cycle log

<!-- One line per cycle: date | iteration N | result | notes -->


2026-12-31 | 1 | Swift state, signed test peer and wrong-parent checks passed.

2026-12-31 | 2 | Python dotted test discovery failed on tests namespace. Uninstalled status correctly refused.

2026-12-31 | 3 | Directory discovery passed all 23 DeskDive tests.

2026-12-31 | 4 | Signed adversarial peer suite passed including timeout, malformed frames, tamper and parent loss.

2026-12-31 | 5 | Installed signed pair verified. 23 DeskDive and 6 launcher checks passed. Existing native comparison and refusal checks passed.

2026-12-31 | 6 | Attended practice confirmed via v1 cooperative result and exit 0.

## Stop condition

When any usage field meets or exceeds its limit, stop immediately and write a
Budget Stop Report under `.agent/evidence/<slug>/BUDGET_STOP_REPORT.md`.
