# Progress

## Current status

**IN PROGRESS:** [#328](https://github.com/loganware05/captains-compass-cursor/issues/328)
`sim-attempt-memory` on `feature/328-sim-attempt-memory` → **v1.99.0**.

| Item | Value |
|---|---|
| Baseline | **v1.98.0** @ `2dc20ef` |
| Plan | `sim-attempt-memory` **APPROVED** |
| Issue | [#328](https://github.com/loganware05/captains-compass-cursor/issues/328) |
| Rollback | `rollback/pre-sim-attempt-memory` @ `2dc20ef` |

### Prior closeout

- Operator/Tuner Bitcoin Phase 1 (#325 / #326 / #327) — retain baseline
- Bend CI enable **v1.98.0** (#323 / #322)
- XRV live-local **v1.97.0** (#317 / #316)

## Standing order

Approve ⇒ implement → validate → commit → open PR. Merge remains Captain-only.

## Validation (local)

- Unit `test_sim_attempt_memory.py`: 9 passed
- `./scripts/doctor.sh`: 0 errors, 0 warnings
- `./tests/run.sh`: 138 passed, 0 failed

## Blockers

None.
