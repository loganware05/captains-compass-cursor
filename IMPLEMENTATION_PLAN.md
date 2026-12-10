# Isolate C1 snapshot and C4 adaptive-cycle tests

Status: **Approved by the Captain for issue #362**. Plan ID: `c1-c4-test-isolation`. Baseline: `69cfd91` (merged PR #361).

## Baseline and scope

A fresh detached worktree passed all 10 C1 and 8 C4 tests. The run left .agent/tmp-c1-tests, .agent/tmp-c4-tests and a c4-life child in the checkout while ordinary Git status was clean. The C4 service and CLI lifecycle tests run against the control repository. Closing a cycle creates run and experience records, and both tests manually remove the cycle file. The service test allocates a temporary repository but never uses it. C1 seeds a Git repository during setUp, before its tearDown cleanup is guaranteed.

Scope covers these two test modules and necessary test fixture support. Existing checkout data, specialized-model tests and production code are outside this plan.

## Implementation after approval

1. Open an issue, feature worktree and rollback checkpoint from the verified baseline. Record the budget before implementing.
2. Move C1 fixture repositories to system temporary storage. Register cleanup before seeding. Preserve real Git operations, status changes, schema checks, CLI sync and local-only behavior.
3. Give each C4 lifecycle case its own writable repository. Use the real assessment inputs and seed the existing rejected-attempt fixture required by learning review. Send every service and CLI lifecycle operation to that repository. Preserve authority checks, citations, idempotence and fail-closed behavior. Verify the cycle, run and experience records there before teardown.
4. Run the 18 cases twice in one clean checkout. Compare Git status and recursive source .agent inventory before and after each pass. Inject a C1 seeding failure and a C4 failure after persistence and verify cleanup. Confirm the read-only control inputs survive and the source checkout receives no lifecycle writes.
5. Run doctor and the full suite. Inspect source residue separately from targeted runs, compare test assertions with baseline, and record evidence and rollback instructions. Open a PR for Captain review.

## Budget and rollback

Proposed limits are two iterations, one failed validation cycle, 45 minutes and zero paid external calls. Roll back by reverting the reviewed PR. This change requires local test and CLI validation only.

## Outcome

Implementation and local acceptance are complete. [Validation and rollback](.agent/evidence/c1-c4-test-isolation/VALIDATION.md) are ready for Captain review.
