# Execution registry verification · #424 · December 25, 2026 (UTC)

Base and rollback checkpoint: `rollback/pre-northstar-2027-batch-1` at `087009d`.

## Validation

| Check | Result |
| --- | --- |
| `tests.orchestrator.test_multi_model_execution` | 31 passed |
| `tests.orchestrator.test_kernel_authority` and `test_provider_routing` | 29 passed |
| `./scripts/doctor.sh` | 0 errors, 0 warnings |
| Guide example, approved and `NOT APPROVED` | `prepared`, then `held` with `state_denied` |
| `git diff --check` and changed-path check | Clean; only the ten Track B paths |

Not run here: `./tests/run.sh` and `./tests/evals/run.sh`. The First Mate assigned them to CI to limit local memory pressure. No UI, deployment or production build changed.

## Adversarial self-review

The implementing agent did this review. It is not an independent review.

- Plan gate: spies confirm that missing, conflicting, negated and mismatched plans stop before `recommend` and every adapter `prepare`. An unsafe plan ID is not echoed.
- Quota: stale, expired and conflicting windows, Codex at or below 22%, cost beyond the margin and concurrent Codex work all hold without calling an adapter.
- Substitution: with the recommended adapter missing, the other registered adapters are never called, even when one offers the recommended model.
- Adapter trust: a preparation that names another provider, model or plan, or fails to affirm any lock, is held. Exceptions are held without repeating their text.
- Isolation: planning passes with `open`, `subprocess.Popen` and `socket.socket` blocked.
- Fixed during review: an integer cost too large for a float raised `OverflowError` instead of holding.

## Known limits

- The planner validates an adapter's reply, not its behavior. A badly written adapter could still act inside `prepare`.
- The caller supplies plan text and quota readings. Recheck both before any real dispatch.
- Routing permits one probe when Cursor or Antigravity capacity is unknown. The planner does not remember used probes.

## Rollback

Revert the feature commit. No existing module imports the package and there is no migration.
