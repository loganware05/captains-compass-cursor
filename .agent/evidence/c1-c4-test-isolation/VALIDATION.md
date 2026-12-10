# C1 and C4 test isolation

Issue #362, baseline `69cfd91`, tested implementation `e5b306d`.

On the baseline, the 18 passing cases left three temporary directory entries plus two execution-run and two experience JSON files in the source checkout. Ordinary Git status was clean.

## Acceptance checks

In a clean worktree, both passes completed all 10 snapshot and 8 adaptive-cycle cases. Each pass used an external TMPDIR. After each pass the temporary parent was empty, Git status including untracked files was clean, and the inventory of 1,601 entries under .agent, .cursor/skills and orchestrator/reference-profiles matched the baseline. Inventory comparison included paths, modes, modification times, file digests and symlink targets.

Three deliberate exceptions exercised cleanup. One interrupted C1 setUp after writing a partial seed file. Two interrupted C4 immediately after the real service or CLI had persisted its cycle, run and experience files. Each test reported the expected exception. All three independent fixture roots disappeared. The source inventory still matched.

Compared with the baseline by test method, all 28 original C1 assertions and 40 original C4 assertions were preserved. C4 additionally checks that the three files identified by each close response exist in that case's repository. The copy of the rejected attempt supplies the original citation, and both assessment paths read real Skills and reference profiles. C1 still creates real commits and verifies the stale snapshot after HEAD advances.

The first verification attempt lacked a temporary inventory script from a previous session. The acceptance run above used a newly generated verifier and a fresh worktree. Python compilation and Git whitespace checks passed. Doctor reported zero errors and zero warnings.

## Rollback

Revert the merged PR through review. The checkpoint `rollback/pre-c1-c4-test-isolation` points to `69cfd91`.

## Full-suite results

All 139 checks passed. The orchestrator runner executed 1,012 cases with 11 skips, and all 43 evaluations passed. Git status was clean, both former temporary roots stayed absent, and the inventory contained no new run or experience files. The full suite added 24 unrelated paths under capabilities, specialized datasets, GPU jobs, specialized-model temporary directories, training exports and UI. Six existing inventory entries changed and all baseline paths remained present.
