# Isolate specialized-model test outputs at levels 0–2

**Approved by the Captain for issue #364.** Plan ID `specialized-model-test-isolation`. Baseline `2291213`, the merge of PR #363.

## Reproduced behavior

All 26 cases passed in a fresh worktree (10 level 0, 8 level 1, 8 level 2). Git status was clean, but the checkout contained four generated dataset records, four GPU job records, and four adapter manifest/metrics files. The tests also create scratch directories under the source .agent tree. The job records come from local tests.

## Implementation and acceptance

1. After approval, open an issue and create a feature worktree, rollback checkpoint and budget ledger from the verified baseline.
2. Give each write-producing case a temporary repository with cleanup registered before seeding. Use the actual gold, export, LoRA and GPU fixtures where the service expects them. Run the existing CLI commands and direct their writable repo and evidence paths into that case's workspace. Keep production default output paths intact.
3. Preserve the feature gates, schema and authority assertions, dry-run semantics and negative cases. Preserve each negative case's intended guard, including path containment and cost acknowledgement where relevant. Verify the expected records and adapter outputs before cleanup. Keep real training, GPU submission, paid calls and production code outside scope.
4. Run all 26 cases twice in one fresh checkout. Compare recursive source .agent and specialized fixture inventories and Git status with the starting state after each pass. Verify temporary roots are removed even when a case is interrupted after persistence. Check assertion parity and the actual rejection reasons during review.
5. Run doctor and the full suite, then identify any remaining source writes independently of the targeted runs. Update the relevant scratch-directory guidance in TESTING.md, record evidence and rollback instructions, and open a PR for Captain review.

Proposed budget is two iterations, one failed validation cycle, 45 minutes and zero paid external calls. Roll back by reverting the reviewed PR. Leave existing checkout artifacts in place.

## Execution status

Paused at the approved failed-validation limit. [Budget stop and remaining acceptance checks](.agent/evidence/specialized-model-test-isolation/BUDGET_STOP_REPORT.md).

The Captain authorized a total of two failed validation cycles. All other limits stand. Iteration two resumes with fixture path canonicalization.

Iteration two completed local acceptance. [Results and rollback](.agent/evidence/specialized-model-test-isolation/VALIDATION.md) are ready for Captain review.
