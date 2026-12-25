# Domain SDK verification · #433 · December 25, 2026 (UTC)

Base and rollback checkpoint: `rollback/pre-northstar-2027-batch-2` at `14c2929`.

## Validation

| Check | Result |
| --- | --- |
| `PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_domain_sdk tests.orchestrator.test_kernel_authority -v` | 29 passed (0.013s) |
| `./scripts/doctor.sh` | 0 errors, 0 warnings |
| Guide example (`docs/guides/domain-sdk.md`) | `planned` (low-risk, `k1_checked=False`), then `held` (`k1_checked=True`, `state_denied`) |
| `git diff --check` | Clean |
| Changed-path check against `origin/main` | Only the 9 Track C paths |

Not run here: `./tests/run.sh` and `./tests/evals/run.sh` (excluded per task instructions; left to CI). No UI, deployment, or production build changed.

## Adversarial self-review

The implementing agent performed this review; it is not an independent review.

- **Pack invariants**: `high`/`critical` risk tiers and `allows_external_effects=True` fail with `DomainError` unless `requires_approval=True`. Non-bool flags, invalid risk tiers, unsafe `domain_id` values (uppercase, traversal, spaces, underscores, trailing newline, bidi, non-ASCII digits, >64 chars), and control/bidi characters in `title`/`description` all raise `DomainError`.
- **Capability immutability & authority lock**: `DomainPack.capabilities` is validated recursively (rejecting cycles, excessive depth, non-finite floats, unsupported mutable types) and frozen with `MappingProxyType` and `tuple`. Forbidden authority keys (`auto_execute_live`, `bypass_captain_gate`, `authority_mutation`, `approved_for_execution`, `auto_executed`, `bypassed_captain_gate`) reject any value other than `False` at any nesting depth (dicts, lists, tuples).
- **Registry hardening**: `DomainRegistry.register` rejects classes, non-protocol objects, duplicate IDs, tampered `DomainPack` instances bypassing `__post_init__`, and hostile `adapter.capabilities()` replies. Packs are snapshotted at registration, and domains start disabled by default. `capabilities_matrix()` overrides adapter claims with snapshotted pack facts and authority locks, and contains runtime capability regressions without leaking secrets.
- **K1 gating & fail-closed evaluator**: `evaluate_domain_action` holds unregistered domains, disabled domains, invalid inputs (without echoing unsafe IDs/actions), missing/draft/negated (`NOT APPROVED`)/conflicting/mismatched/unsafe-ID K1 plans for approval-required/external-effect/high/critical domains, hostile `adapter.plan()` outputs (top-level or nested forbidden flags, non-mapping replies), and adapter exceptions (without echoing secret text or tracebacks).
- **Isolation**: `test_offline_isolation` runs both fixture domains with `builtins.open`, `subprocess.Popen`, and `socket.socket` blocked.
- **Fixed during implementation**: tightened `ResearchBriefAdapter.plan()` to validate `context["sources"]` as a list/tuple of strings (preventing string iteration) and `OpsRunbookAdapter.plan()` to validate `context["service"]` as single-line non-empty text.

## Known limits

- The evaluator validates adapter outputs, not arbitrary Python side effects inside an adapter's `plan()` implementation.
- Callers supply `plan_text`; recheck against the canonical `IMPLEMENTATION_PLAN.md` before any real execution layer consumes a planned result.
- No CLI wiring or live domain integration exists in PR 1.

## Rollback

Revert the feature commit or reset to `rollback/pre-northstar-2027-batch-2` (`14c2929`). No existing module imports `orchestrator/domain_sdk/`, and no migration or persistent state is introduced.
