# Implementation Plan — SIM Attempt Memory (v1.99.0)

- Status: **COMPLETE** (PR pending merge)
- Plan ID: `sim-attempt-memory`
- Issue: [#328](https://github.com/loganware05/captains-compass-cursor/issues/328)
- Branch: `feature/328-sim-attempt-memory`
- Baseline: `origin/main` @ `2dc20ef` / **v1.98.0**
- Rollback: `rollback/pre-sim-attempt-memory` @ `2dc20ef`
- Release: **v1.99.0**
- Durable copy: `docs/plans/SIM_ATTEMPT_MEMORY.md`
- Budget: `.agent/budgets/sim-attempt-memory.md`
- Evidence: `.agent/evidence/sim-attempt-memory/VALIDATION.md`
- ADR: ADR-118

## Approval Record

| Field | Value |
|---|---|
| Approved by | Captain |
| Approved at | 2026-11-29 |
| Explicit reply | Approve |

## Acceptance Criteria

- [x] Schema + `.agent/attempts/` store with authority locks
- [x] CLI append/list/show/compare
- [x] Bitcoin Phase 1 seed fixture (disposition=reject)
- [x] Unit tests + doctor green
- [x] ADR-118 + handbook/Skill cross-links
- [x] VERSION 1.99.0 + CHANGELOG + evidence
- [ ] PR merged (Captain-only)

## Validation

- Unit: 9 passed
- Doctor: 0 errors
- `./tests/run.sh`: 138 passed, 0 failed
