# Isolate golden planning integration tests

Status: **APPROVED — issue #354**

Plan ID: `golden-plan-test-isolation`. Baseline: `4089dc1`, merge of #353.

## Finding

Running test_integration.py alone in a fresh clone passed all seven tests but created eight golden plan directories containing 24 files in the source .agent/plans. The tests pass the checkout to the planning pipeline. The separate eval harness uses its own eval-prefixed IDs.

## Work after approval

1. Open the issue, prepare a rollback checkpoint and implementation worktree on the verified baseline, and start the budget ledger.
2. Give the golden integration tests a disposable planning workspace seeded with the real Skills and reference profiles. Reuse the setup from #352 where practical. Keep both calls in each determinism comparison against the same fixture and plan ID. Preserve the six input scenarios, rankings, gap detection, security manifest, parallel task assertions and rendered sections.
3. Run the seven integration tests twice in one clean checkout. Compare Git status and the complete source .agent inventory before and after each pass. If extracting shared fixture support, also run the five plan-writer tests. Run doctor and the full suite, check all eight golden directories are absent, and record unrelated outputs separately.
4. Review the diff, update progress and validation evidence, and open a PR for Captain merge.

Scope covers the golden integration tests, necessary test fixture support and governance records. Roll back by reverting the reviewed PR. Proposed limits are two iterations, one failed validation cycle, 45 minutes and zero paid calls.

Local implementation and verification complete. See [validation and rollback](.agent/evidence/golden-plan-test-isolation/VALIDATION.md). Captain merge pending.
