# Cognitive E2E isolation budget stop

Issue #348. The first validation cycle reached the approved limit of one failed cycle when the full-suite checkout acquired a new project-state summary. The test runner itself returned success.

## Completed

Local commit `118fe01` isolates both writable E2E paths and the closed-gate CLI target. All six tests passed on two consecutive runs in one clean clone. Both entry points exercised all seven stages and checked persisted reports, authority locks and the upload gate. Git status was clean after each run. All three inventories of 1,340 source .agent entries matched, including file hashes, modes, modification times and symlink targets. Inventory SHA-256: `57ce66ad2b582cc0cd4cb4aa5187d59c48af493bc24598233960d3d1dfe5d44d`.

## Remaining failure

Doctor passed with zero warnings. The full harness passed 139 checks, including the 1,012-case orchestrator run (11 skips) and 43 evaluations. The resulting Git status contained one untracked file, `.agent/evidence/c1-cognitive-core-source-of-truth/pstate-a0648a7a05fb-summary.json`. Other runtime writes included ignored cycle, run, training-export, UI and temporary fixture paths. Attribution of the additional writer is pending. Keep the full-suite acceptance criterion open.

## Budget and recovery

One iteration, one failed cycle and zero paid external calls. Estimated incremental external cost USD 0. Approximately four minutes elapsed from ledger creation through suite completion. The prior merged baseline and rollback checkpoint are `966d517` and `rollback/pre-cognitive-e2e-test-isolation`. Implementation remains local on `fix/348-cognitive-e2e-test-isolation`.

Captain decision requested: authorize one additional validation cycle and read-only tracing across the full suite. If attribution identifies another module, present its proposed remediation for approval. PR preparation remains pending.

## Approved attribution cycle

Full-suite trace at 118fe01: all 139 checks passed. Git status contained exactly one new summary, pstate-a0648a7a05fb-summary.json. A Python audit hook captured two write opens for its temporary file, both from ScorecardTests.test_compare_scorecard at tests/orchestrator/test_n3_adaptive_intelligence.py:89. The baseline and with-evidence passes at orchestrator/adaptive/service.py:147–148 each collect context_efficiency, which calls brain_sync(repo_root) at orchestrator/adaptive/metrics.py:246. The test supplies ROOT. Its mocked scorecard output directory covers only the outer reports. Both phases wrote the same snapshot summary. The trace was scoped to this summary family and does not attribute unrelated ignored files.

The additional tracing cycle is complete. The full-suite cleanliness criterion is still open. PR preparation is pending the Captain's decision on the scope amendment.

The Captain approved the scope amendment. The final verification is recorded in [VALIDATION.md](VALIDATION.md).
