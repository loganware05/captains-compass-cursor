# Isolate validation writes from NorthStar’s own evidence

Status: **APPROVED**

Plan ID: `oversight-test-isolation`
Baseline: `4a0b058` (merged #345). Issue #346.

## Finding and reproduction

In a clean local clone, running unittest discovery separately for
`test_attempts_learning_bridge.py`, `test_attempts_status_oversight.py` and
`test_read_only_persistent_oversight.py` passed 3, 5 and 8 tests respectively.
Afterward Git listed two new cognitive project-state summaries and one overseer
summary under the checkout’s .agent/evidence directory. This reproduces part
of audit finding BUG-02 on the current release. The affected tests pass the
source checkout as the writable repository to sync or oversight. A temporary
report directory covers only some of the output.

## Implementation after Captain approval

1. Open the issue, create a rollback checkpoint at the verified baseline and start an isolated implementation worktree.
2. Use existing temporary-repository fixture patterns to provide the memory documents, Git state and attempt data required by the affected tests. Direct all writable stores, including oversight snapshots, proposals and evidence, to the fixture. Keep the real service calls and the assertions on citations, authority flags and persisted records.
3. Run the three modules twice in a clean checkout. Compare Git status before and after and check for changes in the checkout’s runtime stores, including ignored files. Assert the expected reports exist inside the fixture. Do not suppress evidence, broaden ignore rules or delete output to pass verification.
4. Run doctor and the full suite. Record counts, evidence of isolation and any unrelated writes separately. Review the diff for test-only scope, update progress and open a PR for Captain merge.

Acceptance requires all 16 existing cases to pass on both runs and neither run to write evidence or runtime records to the source checkout. Scope covers these test paths and associated governance records. Production persistence behavior stays available to operators. Rollback by reverting the reviewed PR.

Proposed budget: two implementation iterations, one failed validation cycle, 45 minutes and zero paid calls. Track usage in the plan ledger after approval.
