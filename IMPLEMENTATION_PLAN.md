# Implementation Plan — #386 memory closeout

- Status: **APPROVED**

## Metadata

| Field | Value |
|---|---|
| Status | **APPROVED** |
| Plan ID | `386-memory-closeout` |
| Issue | [#387](https://github.com/loganware05/captains-compass-cursor/issues/387). [#384](https://github.com/loganware05/captains-compass-cursor/issues/384) stays closed. |
| Proposed release | Docs only; no VERSION bump |
| Baseline | `origin/main` @ `89a1945` / **v1.102.0** |
| Rollback | `rollback/pre-386-memory-closeout` @ `89a1945` |
| Approval | Captain approved on 2026-12-13 for #387 only. |

Budget after approval: `.agent/budgets/386-memory-closeout.md`
Durable: `docs/plans/386_MEMORY_CLOSEOUT.md`
Capability artifacts: `.agent/plans/386-memory-closeout/`

## Problem

PR [#386](https://github.com/loganware05/captains-compass-cursor/pull/386) merged the `#384` memory closeout at `89a1945`. Issue `#384` is closed. Disk memory on `origin/main` still says **CLOSEOUT IN REVIEW**, still treats `384-memory-closeout` as the active approved plan, still lists Captain merge of that closeout as next work, and still names tip `74727fd`. A fresh agent following the startup sequence would treat finished closeout as the current task. That is the same walk-test failure this thread ranked first.

## Historical snapshot before #387

Verified on `origin/main` @ `89a1945` after the Captain merged `#386`:

- `PROGRESS.md` says **CLOSEOUT IN REVIEW** for `#384`.
- `IMPLEMENTATION_PLAN.md` is still **APPROVED** for `384-memory-closeout`.
- `PROJECT_CONTEXT.md` still names tip `74727fd` and the `#384` closeout as the active docs change.
- `docs/plans/384_MEMORY_CLOSEOUT.md` still says **APPROVED** without the `#386` merge SHA.
- Issue [#384](https://github.com/loganware05/captains-compass-cursor/issues/384) is **closed**.
- Open GitHub issues: only [#237](https://github.com/loganware05/captains-compass-cursor/issues/237), paused.
- Open pull requests: none.
- `CHANGELOG.md` already lists `northstar usage snapshot` (#384 / #385).
- `docs/plans/T3_USAGE_SNAPSHOT.md` already says **COMPLETE** at `74727fd`.

## Desired behavior

After this closeout, a fresh session reading `origin/main` can tell that `#384` / `#385` / `#386` shipped, cite merge `89a1945`, and move to the next planning-gated item. No usage CLI behavior changes.

## Ranking used for this plan

From the start of this thread:

1. Reconcile memory after a merge, because stale status makes the next-task walk test fail.
2. Freeze the 12-case next-task baseline (launchpad PR A).
3. Compare an ICM-style PR-review guide with the current walker, only after A.

`#381` closeout, `#384` usage ingest, and `#384` memory closeout are done on GitHub. `#237` remains paused. Bridge / Paperclip live integration stays deferred. This plan is item 1 for the `#386` merge.

## Approved scope

1. Record `#384` / `#385` / `#386` as merged in `PROGRESS.md`, with baseline `89a1945`.
2. Replace the active `IMPLEMENTATION_PLAN.md` with this closeout plan.
3. Mark `docs/plans/384_MEMORY_CLOSEOUT.md` complete and point at merge `89a1945`.
4. Update `PROJECT_CONTEXT.md` current priorities to the post-`#386` baseline.
5. Leave `CHANGELOG.md` `#384` product line intact unless a merge citation is missing.
6. After approval, open a new issue for this closeout. Do not reopen `#384`.
7. Leave `#237` paused. No VERSION bump. No usage CLI change. No PR A freeze. No ICM guide. No Bridge work.

## Out of scope

Launchpad PR A 12-case freeze, ICM workflow guide, Captain’s Bridge adapter, Paperclip clone, `#237` Level 3, deployment, merge.

## Assumptions

- `#386` is the complete closeout merge for `#384`.
- `#384` remaining closed is correct GitHub state.
- Docs-only closeout is enough to restore walk-test honesty.
- A later PR A plan can start only after this memory is honest on `main`.

## Capability note

Matcher artifacts live under `.agent/plans/386-memory-closeout/`. The matcher inferred frontend/React work and ranked `react-engineering`, `docker-cloud`, and `ios-engineering`. Those are false positives. This change is documentation and issue closeout. Human scope overrides those matches. No capability gaps were reported.

## Acceptance criteria

- Disk memory on the closeout branch names `#386` / `89a1945` as the merged `#384` closeout.
- `IMPLEMENTATION_PLAN.md` status is APPROVED for `386-memory-closeout`.
- `PROGRESS.md` no longer describes the `#384` closeout as in review.
- `./scripts/doctor.sh` passes.
- No orchestrator or product-code change.

## Validation

```bash
./scripts/doctor.sh
./scripts/northstar evidence drift --repo .
```

Confirm progress, plan, durable `#384` closeout note, and project context cite merge `89a1945`.

## Security

Docs only. Do not read `usage-cursor-account-cache-v2.json`. Do not copy account hashes into evidence.

## Rollback

Revert the closeout commit, or reset to `rollback/pre-386-memory-closeout` @ `89a1945`. The `#386` merge stays in place. `#384` / `#385` stay merged.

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

Approval covers only this documentation change. Once merged, this plan is historical. Merge remains Captain-only. PR A, ICM guidance, Bridge work, and `#237` stay unapproved.
