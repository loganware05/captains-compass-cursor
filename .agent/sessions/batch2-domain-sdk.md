# Batch 2 Track C · #433

Added `orchestrator/domain_sdk/` under approved plan `northstar-2027-batch-2`, starting from `14c2929` (`rollback/pre-northstar-2027-batch-2`). It provides an offline, fail-closed adapter contract, opt-in registry, Kernel K1 guardrail evaluator, and two offline fixtures (`research-brief` and `ops-runbook`).

See the [guide](../../docs/guides/domain-sdk.md), [validation](../evidence/batch2-domain-sdk/review.md), and [budget](../budgets/batch2-domain-sdk.md).

## Key choices

- `DomainPack.capabilities` is recursively validated and frozen via `MappingProxyType` / `tuple` so callers cannot mutate capabilities after construction.
- Forbidden authority keys (`auto_execute_live`, `bypass_captain_gate`, `authority_mutation`, `approved_for_execution`, `auto_executed`, `bypassed_captain_gate`) reject any value other than `False`, recursively across nested mappings and sequences.
- `DomainRegistry.register()` re-validates and snapshots `adapter.pack` so bypassing `DomainPack.__post_init__` or mutating the adapter cannot weaken risk or approval metadata.
- Registered domains are disabled by default; callers must opt in via `enabled=True` or `registry.enable(domain_id)`.
- Low-risk, no-external-effects domains (`research-brief`) do not require a K1 plan document (`k1_checked=False`), though invalid non-empty `plan_id` strings are still rejected without echoing. High/critical, approval-required, or external-effect domains (`ops-runbook`) always gate on `decide(Action.T3_START, plan_id, plan_text)`.

The Captain retains merge authority.
