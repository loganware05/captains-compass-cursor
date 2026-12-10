# Isolate decision-shadow resolver evidence in the M41 integration test

**Approved by the Captain for issue #368.** Plan ID `decision-shadow-test-isolation`. Baseline `8f412f5`, the merge of PR #367.

## Reproduction

In a clean detached worktree the single test `ResolveShadowIntegrationTests.test_shadow_file_does_not_change_recommended_ids` passed. Before/after inventories of .agent showed exactly one difference: the modification time of .agent/evidence/m41-jev-decision-service/shadow. No paths were added or removed. The test creates a temporary directory but runs the resolver against the source checkout, reads the evidence there and manually deletes the output after its assertions. An earlier assertion failure bypasses that deletion.

## Work upon approval

1. Create an issue, feature branch and worktree, rollback checkpoint and budget ledger. Limit implementation to the resolver integration test and its fixture setup.
2. Use the existing test workspace pattern with real Skills and reference profiles. Run the baseline and file-backed shadow resolution against the same temporary repository with explicit shadow-off and shadow-on settings. Preserve the real matcher and offline provider path. Check that the evidence resolves inside the temporary repository, has the expected schema and matcher ranking, and is advisory. Keep the existing ranking-stability assertions.
3. Run the focused case and its module twice in a clean worktree. Compare recursive source .agent inventories including file contents, directory modification times, modes and symlink targets. Verify cleanup after interrupting the case once evidence exists. Also verify that existing source shadow evidence survives a run with its contents and timestamps intact.
4. Run doctor and the full suite in a fresh checkout. Record actual before/after .agent inventory and Git status, review assertion coverage, document rollback and open a PR for Captain review. Acceptance requires the previously reproduced directory timestamp to remain unchanged; report any other observed differences.

Proposed budget: two iterations, one failed validation cycle, 45 minutes, zero paid external calls. No production resolver or provider changes. Roll back by reverting the reviewed PR.

## Execution status

Paused after full-suite timestamp acceptance failed. The M41 case passes isolation checks. The M43 shadow-only regression also writes to the same directory. [Evidence and requested decision](.agent/evidence/decision-shadow-test-isolation/BUDGET_STOP_REPORT.md).

The Captain approved extending iteration two to the M43 shadow-only regression and raising the maximum failed validation cycles to two total. Other limits stand.
The approved second iteration passed full-suite timestamp acceptance. All 1,388 inventory entries matched. [Verification and rollback](.agent/evidence/decision-shadow-test-isolation/VALIDATION.md).
