# Multi-model execution planning

`orchestrator/execution/` turns a task into a dry-run dispatch plan for one exact provider and model. It never starts work, and its output grants no approval or merge authority. There is no CLI command yet.

## Worked example

```python
from orchestrator.execution import build_dispatch_plan
from orchestrator.execution.fixtures import build_fixture_registry

plan = build_dispatch_plan(
    "coding",
    ["claude-opus-5-6"],
    [{"provider": "cursor", "window": "monthly", "remaining": 40,
      "status": "fresh", "reset_at": 4102444800}],
    "- Plan ID: sample\n- Status: **APPROVED**\n",
    "sample",
    build_fixture_registry(),
    objective="Add a regression test",
)
```

`plan["status"]` is `prepared`, with provider `cursor` and model `claude-opus-5-6`. Change the plan status to `NOT APPROVED` and the result is `held` with reason `state_denied`.

## Order of checks

| Step | Check | Reason when held |
| --- | --- | --- |
| 1 | [Kernel K1](kernel-plan-authority.md) allows T3 start for this plan ID and text | K1 reason such as `state_denied`, or `unreadable_plan_text` |
| 2 | [Provider routing](provider-routing.md) selects a provider and model within quota | Routing reason, or `unusable_routing_input` |
| 3 | The registry has that exact provider and model | `adapter_unavailable_or_model_mismatch` |
| 4 | The request is valid | `invalid_request: …` |
| 5 | The adapter prepares a matching dry run | `adapter_preparation_failed` or `adapter_preparation_rejected` |

The first failure ends planning. Routing is not consulted for an ineligible plan, and no adapter prepares work during a quota hold. A missing adapter is never replaced by another provider.

## Reading the result

Both outcomes include `plan_id`, `plan_revision`, `reason`, `next_check`, `limiting_window` and `preparation`. A hold sets `provider`, `model` and `preparation` to `None`. If routing had already chosen, `recommended_provider` and `recommended_model` show what was blocked.

Every result has `dry_run: True`. These fields are always `False`: `dispatched`, `approved_for_execution`, `authority_mutation`, `bypassed_plan_gate`, `auto_merged` and `auto_substituted_provider`.

The caller supplies the plan text and quota readings, so a result is only as current as they are. Check both again before any real dispatch. `plan_revision` identifies the exact text that was checked. An unknown Cursor or Antigravity capacity can still yield one probe. Pass used probes in `probed`, because the planner keeps no record of them.

## Adding an adapter

Implement `ProviderExecutionAdapter` from `contract.py` and register an instance with `AdapterRegistry.register()`.

- `provider` is an exact, case-sensitive ID. Each provider can be registered once.
- `supported_models` is a non-empty tuple, fixed at registration.
- `capabilities()` and `prepare()` must stay local and must not start work. The planner checks what `prepare()` returns but cannot sandbox what it does, so review adapter code before registering it.
- `prepare()` must return a dict that repeats the request's `provider`, `model`, `plan_id` and `plan_revision` and includes every value from `dry_run_fields()`.

Identifiers are rejected, not trimmed, if they contain spaces or control characters. Objectives must be a single non-blank line. If `objective` is omitted, the planner uses `<task> for plan <plan_id>`.

`fixtures.py` provides in-memory adapters for Cursor, Antigravity and Codex. They are not connected to the live T3 adapter.

## Tests and rollback

```sh
PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_multi_model_execution -v
```

Nothing else imports this package, so reverting its commit removes it without a migration. The checkpoint is `rollback/pre-northstar-2027-batch-1` at `087009d`.
