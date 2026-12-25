# Non-Engineering Domain SDK

`orchestrator/domain_sdk/` defines the offline contract for non-engineering domain adapters (issue #433). Every adapter is dry-run only: it performs no network calls, no filesystem writes, and no live execution.

## Core components

- **`DomainPack`** (`orchestrator/domain_sdk/contract.py`) — Frozen dataclass holding `domain_id`, `title`, `risk_tier`, `description`, `requires_approval`, `allows_external_effects`, and an immutable `capabilities` mapping (`MappingProxyType`).
  - `domain_id` must match `^[a-z0-9][a-z0-9-]{0,63}$`.
  - `title` and `description` must be non-empty single-line text without control, format/bidi, surrogate, or line/paragraph separator characters.
  - `risk_tier` must be one of `("low", "medium", "high", "critical")`.
  - **Mandatory gate**: `high`/`critical` risk tiers and any domain with `allows_external_effects=True` must set `requires_approval=True`.
  - **Forbidden authority flags**: `auto_execute_live`, `bypass_captain_gate`, `authority_mutation`, `approved_for_execution`, `auto_executed`, and `bypassed_captain_gate` may never be set to anything other than `False` (checked recursively across nested dicts, lists, and tuples).
- **`DomainAdapter`** — Runtime-checkable protocol requiring `pack`, `capabilities()`, `plan(objective, context=None)`, and `validate_evidence(artifact)`.
- **`DomainRegistry`** (`orchestrator/domain_sdk/registry.py`) — Rejects duplicate IDs, non-protocol objects, and unsafe packs/capabilities. Packs are re-validated and snapshotted on registration. Registered domains start **disabled by default** and must be opted in via `enabled=True` or `registry.enable(domain_id)`.
- **`evaluate_domain_action(...)`** — Fails closed with `status: "held"` on invalid input, unregistered or disabled domains, ineligible Kernel K1 plans, adapter exceptions (without leaking exception text), or hostile adapter outputs.
  - High-risk, approval-required, and external-effect domains always invoke Kernel K1 `decide(Action.T3_START, plan_id, plan_text)` before calling `adapter.plan`.
  - Every result (held or planned) and every fixture output carries `locked_domain_authority_fields()` set to `False`: `authority_mutation`, `auto_executed`, `bypassed_captain_gate`, and `approved_for_execution`.

## Offline fixtures

`orchestrator/domain_sdk/fixtures.py` provides two offline fixtures and `build_fixture_domain_registry(enable_all=False)`:

| Fixture | `domain_id` | `risk_tier` | `requires_approval` | `allows_external_effects` |
| --- | --- | --- | --- | --- |
| `ResearchBriefAdapter` | `research-brief` | `low` | `False` | `False` |
| `OpsRunbookAdapter` | `ops-runbook` | `high` | `True` | `True` |

## Example

```python
from orchestrator.domain_sdk import build_fixture_domain_registry, evaluate_domain_action

registry = build_fixture_domain_registry()
registry.enable("research-brief")
registry.enable("ops-runbook")

low = evaluate_domain_action(
    "research-brief", "plan", "Summarize Q4 notes", "", "", registry
)
assert low["status"] == "planned"
assert low["k1_checked"] is False

held = evaluate_domain_action(
    "ops-runbook",
    "plan",
    "Stage failover checklist",
    "- Plan ID: sample-plan\n- Status: NOT APPROVED\n",
    "sample-plan",
    registry,
)
assert held["status"] == "held"
assert held["k1_checked"] is True
assert held["reason"] == "state_denied"
```

## Rollback

Revert the feature commit or reset to `rollback/pre-northstar-2027-batch-2` (`14c2929`). No existing module imports `orchestrator/domain_sdk`, and there is no state migration.
