# Isolate planning output from the shell eval harness

Status: **APPROVED — issue #356**

Plan ID: `eval-planning-isolation`. Baseline: `94ccd67`, merge of #355.

In a clean clone, tests/evals/run.sh passed all 43 checks and created eight eval-prefixed directories containing 24 files under the source .agent/plans. Git status stayed clean. The stub and file technology-intelligence checks each call the planner once. The determinism check runs it twice for each of six planning fixtures. All three sections pass the source checkout as the writable target.

## Execution after Captain approval

1. Open the issue, checkpoint the verified baseline, create the implementation worktree and start the budget ledger.
2. Give the three planning sections a disposable target under the harness's existing cleanup lifecycle. Seed the real Skills and reference profiles. Keep code and scenario inputs readable from the source checkout. Ensure the six golden scenarios actually execute, both builds use the same target and plan ID, and the provider and authority assertions remain effective.
3. Run the standalone harness twice against one clean checkout. Require all 43 checks to pass, verify all eight expected plans and their JSON artifacts are produced in the temporary target, and verify the source plan inventory stays identical. Check temporary target cleanup. Run doctor and the full suite and verify none of the eight eval plan IDs appear in the checkout.
4. Document residual unrelated writers, validation and rollback, review the scoped diff and open a PR for Captain merge.

Scope covers planning within tests/evals/run.sh and any necessary test fixture support. Roll back through a reviewed revert. Proposed budget: two iterations, one failed validation cycle, 45 minutes and zero paid calls.

Implementation and local validation complete. Captain merge pending. See [validation evidence](.agent/evidence/eval-planning-isolation/VALIDATION.md).
