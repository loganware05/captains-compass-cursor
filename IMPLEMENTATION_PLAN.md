# Clean up C2 retrieval test fixtures

Status: **APPROVED — issue #350**

Plan ID: `c2-retrieval-fixture-cleanup`. Baseline: `e645e6d`, merge of #349.

## Finding

In a fresh clone of merged main, all 11 cases in test_c2_cognitive_core_memory_retrieval.py passed. Eight cases called _mk_fixture_dir, which creates directories under the checkout's .agent/tmp-c2-tests. The module left 706 paths (files and directories, including the parent). Git status remained clean because the paths are ignored. The prior full-suite inventory also identified this directory as the largest source of new paths.

## Work after Captain approval

1. Open an issue, create the implementation worktree and rollback checkpoint, and start the budget ledger.
2. Give each fixture a system temporary directory with cleanup registered before seeding or assertions. Reuse the existing fixture contents, Git setup, service and CLI calls, and retrieval assertions.
3. Run the 11 cases twice against one clean checkout. Compare Git status and the entire source .agent inventory before and after each run. Use a controlled external temporary parent to verify all eight fixture roots are removed after each run. Check cleanup when fixture initialization raises.
4. Run doctor and the full suite, verify the checkout contains no newly created C2 retrieval fixture roots and record any other residual writes separately. Review, document rollback, and open a PR for Captain merge.

Scope covers the C2 retrieval test module and associated governance records. Leave existing user checkout artifacts in place. Rollback by reverting the reviewed PR. Proposed limits: two iterations, one failed validation cycle, 45 minutes and zero paid calls.

Implementation and local validation complete. Captain merge pending. See [evidence](.agent/evidence/c2-retrieval-fixture-cleanup/VALIDATION.md).
