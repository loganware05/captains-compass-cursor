# Implementation Plan — #384 memory closeout

- Status: **APPROVED**

## Metadata

| Field | Value |
|---|---|
| Status | **APPROVED** |
| Plan ID | `384-memory-closeout` |
| Issue | [#384](https://github.com/loganware05/captains-compass-cursor/issues/384) |
| Proposed release | Docs only; no VERSION bump |
| Baseline | `origin/main` @ `74727fd` / **v1.102.0** |
| Rollback | `rollback/pre-384-memory-closeout` @ `74727fd` |
| Approval | Captain replied **Approve** on 2026-12-12. Scope is this closeout only. |

Budget: `.agent/budgets/384-memory-closeout.md`  
Durable: `docs/plans/384_MEMORY_CLOSEOUT.md`  
Capability artifacts: `.agent/plans/384-memory-closeout/`

## Problem

PR [#385](https://github.com/loganware05/captains-compass-cursor/pull/385) merged the gated T3 usage snapshot at `74727fd`. Control-repo memory still describes `#384` as in review, `IMPLEMENTATION_PLAN.md` remains APPROVED for `t3-usage-snapshot`, issue `#384` is still open, and `PROJECT_CONTEXT.md` still treats `#384` as the active change. A fresh agent following the startup sequence would treat finished work as the current task.

## Current behavior

- `PROGRESS.md` says **IN REVIEW** for `#384`.
- `IMPLEMENTATION_PLAN.md` is still the approved usage-snapshot contract.
- `docs/plans/T3_USAGE_SNAPSHOT.md` still says **APPROVED**.
- Issue [#384](https://github.com/loganware05/captains-compass-cursor/issues/384) is open.
- `CHANGELOG.md` already lists `northstar usage snapshot` (#384).
- Comparison memo already has the sourced `#381` token addendum.

## Desired behavior

After this closeout, a fresh session reading `origin/main` can tell that `#384` / `#385` shipped, cite merge `74727fd`, and move to the next planning-gated item. No usage CLI behavior changes.

## Approved scope

1. Record `#384` / `#385` as merged in `PROGRESS.md`.
2. Replace the active `IMPLEMENTATION_PLAN.md` with this closeout plan.
3. Mark `docs/plans/T3_USAGE_SNAPSHOT.md` complete and point at merge `74727fd`.
4. Update `PROJECT_CONTEXT.md` current priorities to the post-`#385` baseline.
5. Leave `CHANGELOG.md` `#384` line intact unless a merge citation is missing.
6. Close `#384` when the closeout PR merges.
7. Leave `#237` paused. No VERSION bump. No usage CLI change. No PR A freeze. No ICM guide. No Bridge work.

## Out of scope

Launchpad PR A 12-case freeze, ICM workflow guide, Captain’s Bridge adapter, Paperclip clone, `#237` Level 3, deployment, merge.

## Capability note

Matcher artifacts live under `.agent/plans/384-memory-closeout/`. Ranked Skills such as `docker-cloud` and `ios-engineering` are false positives. This change is documentation and issue closeout. Human scope overrides those matches.

## Acceptance criteria

- Disk memory on the closeout branch names `#385` / `74727fd` as the merged usage-snapshot result.
- `IMPLEMENTATION_PLAN.md` is APPROVED for `384-memory-closeout`.
- `PROGRESS.md` no longer describes `#384` as in review.
- `./scripts/doctor.sh` passes.
- No orchestrator or product-code change.

## Validation

```bash
./scripts/doctor.sh
./scripts/northstar evidence drift --repo .
```

## Security

Docs only. Do not read `usage-cursor-account-cache-v2.json`. Do not copy account hashes into evidence.

## Rollback

Revert the closeout commit, or reset to `rollback/pre-384-memory-closeout` @ `74727fd`. The product merge `#385` stays in place.

## Autonomy budget

| Limit | Value |
|---|---|
| Iterations | 2 |
| Failed validation cycles | 1 |
| Elapsed minutes | 45 |
| Estimated cost | $5 |

## Deferred next decision

After this closeout merges, the next launchpad item is PR A: freeze 12 historical next-task decisions, excluding `#378` and `#381` from scoring. That needs its own plan.

## Approval Boundary

Captain **Approve** recorded 2026-12-12. Implementation may proceed on this closeout only. Merge remains Captain-only. PR A, ICM guidance, Bridge work, and `#237` stay unapproved.
