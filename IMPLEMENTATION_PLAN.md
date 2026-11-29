# Implementation Plan — Bend Strict-Laws CI Enable

- Status: **COMPLETE**

## Approval Record

| Field | Value |
|---|---|
| Approved by | Captain |
| Approved at | 2026-11-29 |
| Defaults | Q1=yes → v1.98.0; Q2=Captain sets var (agent docs+verify); Q3=defer live XRV/#237; Q4=SKIPPED when unset |
| Issue | [#322](https://github.com/loganware05/captains-compass-cursor/issues/322) |
| Rollback | Unset `COMPASS_BEND_STRICT_LAWS_CI`; `rollback/pre-bend-ci-enable` @ `23464c7` |
| Branch | `feature/322-bend-ci-enable` |
| Worktree | `/Users/loganware/Documents/Personal/Code/captains-compass-bend-ci-enable` |

## Metadata

| Field | Value |
|---|---|
| Status | **COMPLETE** |
| Plan ID | `bend-ci-enable` |
| Issue | [#322](https://github.com/loganware05/captains-compass-cursor/issues/322) |
| Proposed release | **v1.98.0** |
| Baseline | `origin/main` @ `23464c7` / **v1.97.0** (closeout [#321](https://github.com/loganware05/captains-compass-cursor/pull/321) merged) |
| Rollback | Unset repo var; `rollback/pre-bend-ci-enable` @ `23464c7` |
| Prior | Bend leftovers **v1.93.0** opt-in job; default CI skips when var unset |

Budget: `.agent/budgets/bend-ci-enable.md`  
Durable copy: `docs/plans/BEND_CI_ENABLE.md`

## Goal

Enable the existing opt-in CI job `bend-law-integrity` by setting GitHub Actions repository variable `COMPASS_BEND_STRICT_LAWS_CI=1`, with docs + a verify/doctor surface so operators can confirm SKIPPED → SUCCESS without changing Bend laws.

## In scope

1. Document enablement steps (repo Settings → Variables / `gh variable set`)
2. Verify script + doctor surface for expected job behavior
3. Evidence of workflow condition + var state (Captain sets var per Q2)
4. Memory/VERSION **v1.98.0**

## Out of scope

- Changing Bend laws / Lean proofs
- Forcing CI red by default without the var
- XRV production deploy
- Specialized Level 3 (#237)

## Acceptance criteria

- [x] Docs describe how to set/unset `COMPASS_BEND_STRICT_LAWS_CI`
- [x] Operator can confirm job runs (not SKIPPED) when var=1 (`verify-bend-ci-var.sh --expect-enabled` after Captain sets var)
- [x] Unset path restores SKIPPED (rollback)
- [x] No authority / auto-merge changes

## Approval Boundary

**Approved.** Implementation in progress under autonomy budget `bend-ci-enable`.


## Completion

| Field | Value |
|---|---|
| Completed at | 2026-11-29 |
| Proposed version | **v1.98.0** |
| Validation | `test_bend_ci_enable` + `verify-bend-ci-var.sh` + doctor |
| Repo var | Unset at ship time (Captain sets per Q2) |
