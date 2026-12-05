# Isolate plan-writer unit test output

Status: **APPROVED — issue #352**

Plan ID: `plan-writer-test-isolation`. Baseline: `12b45ce`, merge of #351.

In a clean clone of merged main, all five tests in test_plan_writer.py passed and left 15 JSON files in five new directories under .agent/plans. Git status stayed clean because these outputs are ignored. Each test passes the source checkout as the repository supplied to build_capability_plan. Reusing fixed plan IDs also lets the artifact-existence test encounter files from an earlier run.

## Implementation after approval

1. Open the issue, create the implementation worktree and rollback checkpoint, and start the budget ledger.
2. Run each case against a fresh temporary repository containing the inputs required for real capability resolution and rendering. Use normal persistence and check the returned artifact paths and JSON contents inside the fixture. Preserve section, gap, React and TI assertions.
3. Run all five tests twice in the same clean checkout. Require the Git status and the complete source .agent inventory to match the baseline after each run. Verify the five named test output directories are absent after doctor and the full suite. Record unrelated plan writers separately.
4. Review the scoped diff, record validation and rollback evidence, and open a PR for Captain merge.

Scope covers test_plan_writer.py, any necessary test fixture support and governance records. Existing checkout artifacts belong to their owner. Rollback by reverting the reviewed PR. Proposed limits are two iterations, one failed validation cycle, 45 minutes and zero paid calls.

Implementation and local validation complete. Captain merge pending. See [validation evidence](.agent/evidence/plan-writer-test-isolation/VALIDATION.md).
