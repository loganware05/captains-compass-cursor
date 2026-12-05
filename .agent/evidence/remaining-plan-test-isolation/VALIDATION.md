# Remaining planning test writes (#358)

Baseline: merged main at `687566a`. Six test modules and the capability-plan smoke command reproduced all 11 source plan IDs (33 JSON files). Git status alone missed these ignored files.

## Implementation review

- The six modules now direct the affected builds to per-case workspaces seeded with the real Skills and reference profiles. Fixture inputs remain readable from the control checkout.
- The M3 comparison verifies an empty initial signal list, seeds the existing contact-counter experience, then verifies its exact experience ID and compares the ranked skills across both runs.
- Existing assertions for empty knowledge, performance and procedure contexts, rendered sections and the file TI provider remain in place.
- The smoke check executes a copy of the real capability-plan.sh under the harness cleanup root. Its Python package and registry inputs are present at the paths it expects. It verifies the objective and nonempty result collections in each of the three persisted JSON documents and retains the four markdown checks.
- The diff changes tests and governance records only. No deployment, UI or production CLI behavior changed.

## Review reference for the Captain

The process used under Astra included a clean baseline reproduction, an approved plan, a dedicated issue and feature worktree, a rollback checkpoint, review of the before/after test assertions, repeat targeted runs and independent full-suite inventory checks. The Captain intends to compare these records against Cursor Auto after its usage refresh. That comparison remains pending.

## Rollback

Revert the merged PR through review. The rollback checkpoint is `rollback/pre-remaining-plan-test-isolation` at `687566a`.

## Validation results

Used a fresh clone of the implementation commit. On each of two passes, all six modules passed all 54 cases (7 file TI, 9 M3, 11 M5, 12 M7, 10 M8 and 5 M9). Ran the exact integration smoke block extracted from tests/run.sh with a separate temporary root each time. JSON and markdown checks passed. The source plan inventory was empty before testing and after each pass; Git status including all untracked files was clean.

Doctor passed with zero errors and zero warnings. All 139 full-suite checks passed, including 1,012 orchestrator cases (11 skipped) and 43 evaluations. The final source plan inventory matched the empty baseline, and Git status was clean. Other ignored runtime files were present under capabilities, experience, runs, specialized datasets and GPU jobs, training exports, UI and temporary fixture directories.
