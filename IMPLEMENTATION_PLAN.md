# Launchpad PR A — Freeze the next-task baseline

- Status: **APPROVED**
- Plan ID: `launchpad-a-baseline`
- Baseline: `734e1b1` (#388), v1.102.0
- Issue: #390. #387 is closed and #237 remains paused.
- Rollback: `rollback/pre-launchpad-a-baseline` at the verified base

## Decision

Can the First Mate recommend one useful next action, including waiting when
appropriate, from information available to the Captain at the time?
The #384 closeout showed why a stale approved plan can misdirect the next session.
Freeze a reproducible evaluation before changing how NorthStar selects work.

## Approved scope

1. Recheck main for overlapping work, open an issue, create the rollback tag,
   feature branch and isolated implementation worktree. Start the budget ledger.
2. Document candidate selection in `docs/plans/LAUNCHPAD_A_BASELINE.md`.
   Walk first-parent history backward from the baseline. Select distinct
   decision points with a dated Captain decision and recoverable prior evidence.
   Reserve one each for a stale plan, rejected attempt and justified no-start.
   Fill remaining slots newest first, one per underlying decision. Record
   exclusions and reasons. Exclude #378 and #381 and their derivatives from
   scoring. If fewer than 12 qualify, report the shortfall and stop.
3. Under `.agent/evidence/launchpad-a-baseline/`, freeze 12 numbered input
   packets with UTC cutoff, pinned commit, objective, constraints, alternatives,
   and source excerpts available by cutoff. Use immutable revisions or dated
   events. Omit mutable current status, later edits, private logs and secrets.
   Keep Captain decisions, outcome citations, acceptable equivalents and
   disqualifying actions in a separate reviewer key. A merge alone cannot
   establish the Captain's reasoning.
4. Add an offline, test-only validator and negative tests for duplicate IDs,
   wrong count, missing sources, future evidence, excluded cases, answer fields
   in inputs and mismatched keys. Record SHA-256 hashes of the frozen files.
   Review every packet manually for indirect clues and unsupported assumptions.
5. Document a later blind run using only exported inputs without repository,
   key, network or prior session access. Require one action, cited rationale and
   approval boundary per case. Lock responses before revealing the key.
   Captain judges each recommendation once against the frozen rubric.
   Report accepted / 12, counting missing responses and unauthorized starts as
   failures. Target at least 10/12. PR A records no measured score.
6. Record validation and scope in the startup docs, identify the frozen corpus
   by hash, and open a Captain-reviewed PR. Approval ends at merge.

## Acceptance and validation

Exactly 12 distinct, auditable inputs and matching private-to-review keys,
all three special cases represented, reproducible hashes and zero known leaks.
The key is separated by export, not protected from repository readers.
Run the offline validator and negative tests, verify a clean inputs-only export,
inspect source dates and redactions, then run `./scripts/doctor.sh`,
`./scripts/northstar evidence drift --repo .` and `git diff --check`.
Review the final diff for scope and secrets. No UI or deployment surface changes.

## Boundaries and rollback

No production selector, scoring run, ICM guide, Bridge, Paperclip, usage changes,
GPU work, release, deployment or agent merge. Revert the PR changes to restore
the checkpoint without rewriting shared history.

## Autonomy budget

Approved limits are 3 iterations, 2 failed validation cycles, 90 minutes and
$10 estimated. Track in `.agent/budgets/launchpad-a-baseline.md`. At any limit
stop and write `.agent/evidence/launchpad-a-baseline/BUDGET_STOP_REPORT.md`.
Captain approved the freeze on 2026-12-13. No scoring or merge authority.

Frozen corpus and SHA-256 are in [the protocol](docs/plans/LAUNCHPAD_A_BASELINE.md).
