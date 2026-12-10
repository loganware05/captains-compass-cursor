# Specialized-model fixture isolation for issue #364

Baseline `2291213`; verified implementation `1b3e445`. On the baseline the 26 passing tests left four dataset files, four GPU job files and four adapter files in the checkout.

## Targeted acceptance and review

Ran unittest discovery twice against the same clean implementation worktree, once with the system temporary parent under /var and once with its canonical /private/var path. All 26 cases passed on each run. After each run the temporary parent was empty, Git status including untracked files was clean, and recursive inventories of .agent and the specialized-model fixture trees matched the starting inventory. Comparisons included names, modes, modification times, hashes and symlink targets.

For each level, an injected exception interrupted an existing case immediately after the service wrote a baseline summary or dry-run adapter metrics. The probes confirmed persistence, checked for the expected exception, then verified all three distinct workspaces were removed. The same source inventory and Git status checks passed afterward.

Reviewed the test-method and assertion changes against the baseline. All 26 original cases remain. The LoRA negative case checks two distinct refusals: an adapter inside the repository, and a missing trainer when given an external adapter path. The GPU test still requires the cost-acknowledgement diagnostic. The new containment and adapter-file checks run before cleanup. The second implementation iteration canonicalized only the fixture root; it retained both containment assertions.

Doctor passed with zero errors and warnings. The test suite used local dry runs and exercised the existing CLI. Git whitespace validation passed.

## Rollback

Revert the merged PR through review. The baseline is available at `rollback/pre-specialized-model-test-isolation` (`2291213`).

## Full suite

All 139 checks passed, including 43 evaluations. The orchestrator suite ran 1,012 cases with 11 skips. Dotted-module invocation also passed all 26 specialized-model cases with Python site packages disabled.

Git status was clean. No specialized fixture or source dataset, GPU job, model scratch or dry-run adapter paths were added or modified. Four unrelated ignored files were created: the compiled capability registry, one training export, a UI plan and an HTML preview. Four existing directories changed metadata. All baseline paths remained present.
