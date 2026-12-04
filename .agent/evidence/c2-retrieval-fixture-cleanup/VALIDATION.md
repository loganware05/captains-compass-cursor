# C2 retrieval fixture cleanup (#350)

At baseline `e645e6d`, one run of the module left eight fixture roots containing 706 paths including their parent. Tested implementation `4880905` in a clean clone. Each fixture now enters a TemporaryDirectory context before seeding. Review of the test diff confirmed the original setup, retrieval assertions, service calls, CLI calls and gold-set checks are preserved.

## Isolation verification

Ran the 11 cases twice in the same checkout with TMPDIR pointing to an empty external directory. A Python audit hook recorded the paths created by tempfile.mkdtemp. Both runs passed all 11 cases, each created eight distinct C2 fixture roots, and the external parent was empty after each run.

Injected a RuntimeError into fixture seeding after writing a partial file. The runner observed the intended error. The partially populated directory was removed and the external parent was empty. For both normal passes and the injected failure, Git status with all untracked files stayed clean and the source .agent inventory matched the starting 1,345 entries byte for byte (paths, mode, nanosecond modification time, content hashes and symlink targets).

## Rollback

Revert the merged PR through review. Baseline checkpoint: `rollback/pre-c2-retrieval-fixture-cleanup` at `e645e6d`.

## Repository validation

Doctor passed with zero errors and zero warnings. All 139 harness checks passed, including the 1,012-case orchestrator run (11 skipped) and 43 evals. Git status was clean and .agent/tmp-c2-tests was absent after the full suite. Other tests still changed ignored paths, including plans, cycles, training exports, UI and temporary directories for other modules.
