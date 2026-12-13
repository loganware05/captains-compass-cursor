# Implementation Plan — #381 memory closeout

- Status: **APPROVED**

## Metadata

| Field | Value |
|---|---|
| Status | **APPROVED** |
| Plan ID | `381-memory-closeout` |
| Issue | [#381](https://github.com/loganware05/captains-compass-cursor/issues/381) |
| Proposed release | Docs only; no VERSION bump |
| Baseline | `origin/main` @ `506a33e` / **v1.102.0** |
| Rollback | `rollback/pre-381-memory-closeout` @ `506a33e` |
| Approval | Captain replied **Approve** on 2026-12-12 after the 2027 launchpad brief. Scope is this closeout only. |

Budget: `.agent/budgets/381-memory-closeout.md`  
Durable: `docs/plans/381_MEMORY_CLOSEOUT.md`

## Problem

PR [#382](https://github.com/loganware05/captains-compass-cursor/pull/382) merged the Astra arm of the matched pilot at `506a33e`. Control-repo memory still described `#381` as in progress, `IMPLEMENTATION_PLAN.md` remained APPROVED for the pilot, CHANGELOG stopped at `#380`, and the comparison memo lived only on `docs/381-pilot-protocol`. A fresh agent following the startup sequence would treat finished work as the current task.

## Approved scope

1. Record the matched pilot as complete in `PROGRESS.md` and this plan.
2. Add `#381` / `#382` to `CHANGELOG.md` under Unreleased.
3. Update `PROJECT_CONTEXT.md` current priorities to the post-`#382` baseline.
4. Copy the comparison memo onto `main` and add a dated closeout note that preserves the original “Captain pick (later)” text.
5. Point the durable Astra plan at the merged result.
6. Leave `#237` paused. No VERSION bump. No Bridge, Paperclip, ICM guide, or new model comparison.

## Out of scope

PR A 12-case freeze, ICM workflow guide, Captain’s Bridge adapter, Paperclip clone, jcode, LittleBit, deployment, merge.

## Acceptance criteria

- Disk memory on this branch names `#382` / `506a33e` as the merged pilot result.
- `IMPLEMENTATION_PLAN.md` status is APPROVED for `381-memory-closeout`, not the finished Astra/Auto pilot.
- Comparison memo is present under `.agent/evidence/astra-auto-matched-pilot/`.
- `./scripts/doctor.sh` passes.
- No orchestrator or product-code change.

## Validation

- `./scripts/doctor.sh`
- `./scripts/northstar evidence drift --repo .`
- Confirm changelog, progress, plan, and comparison paths cite merge `506a33e`.

## Rollback

Revert the closeout commit, or reset to `rollback/pre-381-memory-closeout` @ `506a33e`. The product merge `#382` stays in place.

## Autonomy budget

| Limit | Value |
|---|---|
| Iterations | 2 |
| Failed validation cycles | 1 |
| Elapsed minutes | 45 |
| Estimated cost | $5 |

## Approval Boundary

Approved for this docs closeout through validation and a Captain-reviewed PR. Merge remains Captain-only. Next-task scoring, ICM guidance, and Bridge work stay unapproved.
