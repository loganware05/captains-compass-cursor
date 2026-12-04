# Isolate cognitive-core end-to-end validation

Status: **APPROVED — issue #348**

Plan ID: `cognitive-e2e-test-isolation`. Baseline: `966d517`, merge of #347.

## Reproduction and attribution

All six cases in `tests/orchestrator/test_e2e_cognitive_core_evaluation.py` passed in a disposable clone. The run left a new project-state evidence summary in Git status. A Python filesystem audit hook in a repeat run identified both writers: `RunnerTests.test_cli_enable_gates_smoke` and `RunnerTests.test_hermetic_run`. Each passed the checkout as the writable target. Both reached cognitive sync through `run_cognitive_core_e2e` and wrote the same summary path. Redirecting the final report covered only one output. The same cases also wrote project-state snapshots, cycles, runs, experience records and training exports inside the checkout.

## Implementation and acceptance

1. After approval, open the issue, checkpoint the verified baseline, create the implementation worktree and budget ledger.
2. Seed a temporary Git repository outside the source tree for the service and CLI tests, including the actual registry and other read-only inputs needed to exercise all seven stages. Reuse existing fixture helpers where suitable. Give the closed-gate CLI check an isolated target too.
3. Preserve real service and subprocess execution. Verify the stage sequence, report persistence, authority locks and upload gate. Confirm the affected stages perform their expected work in the fixture so a missing input cannot turn a previously exercised stage into a passing warning.
4. Run all six cases twice in the same clean checkout. Require clean Git status and a matching inventory of the entire source .agent directory, including ignored files, after each run.
5. Run doctor and the complete suite. Verify the checkout has no new cognitive project-state summary, and report any remaining unrelated writes separately. Review the diff, record evidence and open a PR for Captain merge.

Scope covers cognitive-core E2E test isolation and its governance records. Other test modules that create ignored runtime files are separate findings. Rollback by reverting the reviewed PR. Proposed limits are two implementation iterations, one failed validation cycle, 45 minutes and zero paid calls.

## Scope amendment — Captain approved

Issue #348 tracing identified one additional test writer in ScorecardTests.test_compare_scorecard. Authorize one implementation and validation cycle (up to 45 minutes, zero paid calls) to give that test a disposable Git repository containing the required registry, project and experience inputs. Run the real baseline and with-evidence scorecard phases with persistence enabled. Verify the branch exercises cognitive sync and skill reuse, and verify both scorecard output and the cognitive summary reside in the fixture. Preserve existing schema, delta and authority assertions. Run the N3 and E2E modules twice, then doctor and the complete suite in a clean checkout. Require no new source project-state summary, document unrelated runtime writes separately and prepare the PR for Captain merge if acceptance passes. Roll back through a reviewed revert.

Implementation and local validation complete. Captain merge pending. See [validation evidence](.agent/evidence/cognitive-e2e-test-isolation/VALIDATION.md).
