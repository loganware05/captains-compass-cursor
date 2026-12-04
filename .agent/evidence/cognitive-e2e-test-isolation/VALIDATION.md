# Validation for #348

Tested commit `66071f9` in a clean clone based on `966d517`. The two runner tests call the real seven-stage pipeline through its Python and CLI entry points. The N3 comparison wraps the actual cognitive sync to count both calls, uses the normal scorecard evidence directory inside the fixture, and reads back the linked baseline, with-evidence and comparison reports. The scope review found code edits only in the two test modules and their shared fixture.

## Targeted verification

Ran unittest discovery for test_e2e_cognitive_core_evaluation.py (6 cases) and test_n3_adaptive_intelligence.py (5 cases) twice in the same checkout. Each pass succeeded and git status with all untracked files was empty. The complete .agent inventory, including ignored files, matched before and after each pass. All 1,340 paths matched in type/mode, modification time and content hash or link target. Inventory digest: `1ca1371955ec15546fc20f4d156c94cfcb44cc74f406b0309894074b56529e75`.

## Rollback

Revert the merged PR via review to restore the prior tests. Baseline checkpoint: `rollback/pre-cognitive-e2e-test-isolation` at `966d517`. Earlier attribution and the initial budget stop are documented in [the stop report](BUDGET_STOP_REPORT.md).

## Full-suite verification

Doctor passed with zero errors and zero warnings. All 139 harness checks passed, including 43 evaluations and the 1,012-case orchestrator run (11 skipped). Git status with all untracked files was empty. The inventory of top-level cognitive project-state evidence summaries matched exactly before and after the full suite. Other harness paths still changed, including ignored capabilities, cycles, runs, experience, training exports, UI and temporary fixture directories. The full suite's isolation claim is limited to the specified acceptance checks.
