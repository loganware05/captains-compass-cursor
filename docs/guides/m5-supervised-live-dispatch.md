# Supervised live dispatch

Import `dispatch_supervised` from `orchestrator.execution.live_dispatch`. Supply
the same routing inputs and preparation registry as `build_dispatch_plan`, plus
a caller-owned T3 execution adapter. No client is constructed by the dispatcher.

```python
result = dispatch_supervised(
    task, available, windows, plan_text, plan_id, registry, live_adapter,
    objective=objective, cost=estimated_points, receipt_path=audit_path,
)
```

This example defaults to dry-run. For a supervised start, pass the literal
`confirm_live=True` and set both `COMPASS_T3_EXEC_LIVE` and
`COMPASS_M5_LIVE_DISPATCH_ENABLED` to the string `1`. An explicit `env`
mapping replaces the process environment for these checks. K1 approval, fresh
quota, reserve and concurrency checks, and an exact registered model still apply.
To require detached approval verification, pass both `attestation` and a
`secret_key` in bytes from a trusted source. A key alone does not request verification.

Inspect the outer status for `held`, `dry_run`, or `dispatched`. A receipt
describes the pre-start plan and cannot prove that a remote task ran. Planning
holds include an in-memory receipt. Invalid attestations and receipt failures
can return `receipt_valid=False`. For prepared plans, an explicit path replaces
an existing file even in dry-run or with closed environment gates. Use a dedicated
file in an existing, trusted directory whose parents cannot be swapped by other
writers. The receipt includes the objective, so keep credentials out of task text.

A successful call returns a local execution ID in `start_result` and a recognized
status when available. Retain the adapter for follow-up. A start exception or
rejected response raises `ExecutionError`. Check remote state before retrying
because a remote start may already have happened.

Disable either gate to stop further starts. Revert the feature commit to roll
back to the behavior at `rollback/pre-m5-supervised-live-dispatch` (`d5e532e`).
Existing receipts and remote tasks are unaffected.
