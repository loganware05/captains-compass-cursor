# Prepare a T3 request offline

Register the bridge explicitly in a provider registry. The default fixture
supports Cursor's `claude-opus-5-6`. Pass an exact provider and model list
to the constructor for other configurations.

```python
from orchestrator.execution import AdapterRegistry, build_dispatch_plan
from orchestrator.execution.t3_bridge import build_fixture_t3_bridge_adapter

registry = AdapterRegistry()
registry.register(build_fixture_t3_bridge_adapter())
# Supply the caller's current quota windows and K1 plan text.
result = build_dispatch_plan("coding", ["claude-opus-5-6"], windows,
                             plan_text, plan_id, registry)
```

The planner checks K1 eligibility and quota before resolving the exact pair.
A missing match holds the request. A prepared result echoes the plan revision
and objective with `dry_run=True` and `dispatched=False`. Direct `prepare`
only checks adapter compatibility and grants no approval.

Preparation creates no run. To query, collect or cancel an existing fixture
run, pass its original fixture instance as `inner_adapter` and use the run's
execution ID. These methods delegate to the instance and can change its state.
Treat returned artifacts and summaries as adapter data.

Inject only trusted offline implementations. The concrete live T3 adapter
is rejected because even its capability probe can make a network request.
The protocol cannot guarantee that arbitrary custom adapters are offline.
A reported `live` flag describes the inner adapter and never triggers a start.

To roll back, remove the registration and revert the bridge commit. The
pre-batch checkpoint is `rollback/pre-northstar-2027-batch-2` at `14c2929`.
