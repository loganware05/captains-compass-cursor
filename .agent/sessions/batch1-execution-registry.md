# Batch 1 Track B · #424

Added `orchestrator/execution/` under the approved plan `northstar-2027-batch-1`, starting from `087009d`. It plans dry runs only and has no live adapter. See the [guide](../../docs/guides/multi-model-execution.md), [validation](../evidence/batch1-execution-registry/review.md) and [budget](../budgets/batch1-execution-registry.md).

Choices to review:

- Invalid planner input returns a hold. Constructing an `ExecutionRequest` directly raises `ExecutionError`.
- An omitted objective gets a generated description. The planner cannot tell an explicit empty string from an omitted one.
- Adapters must affirm every dry-run lock in the preparation they return.

For Track D: update the shared docs, decide on CLI wiring, and check the plan header before testing the planner against it. The batch plan's `Status` line has text after `APPROVED`. K1 requires an exact value, so it should deny that line as `state_denied`.

The Captain retains merge authority.
