# M41 decision-shadow test isolation

Issue #368. Baseline `8f412f5`. Tested implementation `e02eb5f`.

## Review

On the baseline the focused test passed but changed the modification time of `.agent/evidence/m41-jev-decision-service/shadow`. It ran the resolver against the checkout and manually deleted evidence after the assertions. The revised integration tests use the existing per-test planning fixture, which copies real Skills and reference profiles and registers cleanup before seeding.

The shadow comparison runs the same objective on the same temporary repository with the file provider selected, the bundled fixtures selected, and apply disabled. It checks that the baseline contains no shadow reference, the recommended skill list is nonempty, and shadowing preserves its order. The returned evidence path must resolve inside the temporary repository. The test verifies provider identity, the original schema and matcher ranking, and an explicit false applied flag in both the reference and the saved document.

## Targeted validation

Ran the focused case and the full 22-test module twice in a clean worktree. All runs passed. After each run, Git status was clean, the controlled temporary parent was empty, and the 1,384-entry .agent inventory matched the baseline. Inventories compared paths, modes, nanosecond modification times, file SHA-256 digests and symlink targets.

A failure probe ran the real resolver, confirmed its evidence file existed inside the temporary repository, then raised a distinctive exception before the test consumed the result. Unittest reported the injected failure and removed the workspace. The source inventory still matched. In a separate probe, the focused case ran with a pre-existing source decision-shadow file. All 1,386 entries matched the seeded snapshot afterward, including the file and directory timestamps. The sentinel was the only untracked file in that disposable worktree.

## Rollback

Revert the merged PR through review. The rollback checkpoint `rollback/pre-decision-shadow-test-isolation` points to `8f412f5`.

## Full-suite acceptance

In a separate fresh worktree doctor passed with zero errors and warnings and the source inventory matched. The full suite passed all 139 checks, including 43 evaluations and 1,012 orchestrator cases with 11 skips. Git status was clean. No paths or file contents changed, but the M41 shadow directory modification time advanced. This fails the explicit full-suite timestamp acceptance criterion.

The M43 apply regression test `ApplyResolveIntegrationTests.test_shadow_only_still_non_mutating` runs a shadow-only resolver pass against the checkout and manually deletes its evidence. Running that case alone reproduced the same directory-only change on the implementation commit. See the [budget stop report](BUDGET_STOP_REPORT.md).

## Approved M43 follow-up

The Captain approved extending the fix to the M43 shadow-only regression and increasing the failed-cycle allowance to two. At implementation commit `3bd6103`, the M43 case uses the same disposable planning repository helper as M41. Both still use the real matcher and offline file provider. M43 compares the recommendations with shadow off and on, checks that the resolved evidence path stays inside the test workspace, and reads the persisted plan identifier, matcher ranking and advisory flag.

The M41 and M43 regressions each passed twice independently. The 22-test M41 module and the 17-test M43 module each passed twice. The source inventory matched after all eight runs, with clean Git status and no temporary workspaces left behind. An injected exception after the real evidence write in each case confirmed cleanup on failure. Running both cases with pre-existing source evidence preserved its contents, mode and timestamps.

Standalone doctor passed with zero errors and warnings and an identical before/after inventory. An interrupted full-suite invocation was superseded by a fresh clean-worktree run.

The completed run passed all 139 checks, including 43 evaluations. The orchestrator suite ran 1,012 cases with 11 skips. The recursive inventory of all 1,388 source .agent entries matched byte for byte before and after, including the M41 shadow directory's modification time. Git status was clean.
