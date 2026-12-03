# Test isolation verification for #346

## Targeted regression

At baseline `4a0b058`, the three modules passed all 16 cases but left two cognitive project-state summaries and one overseer summary in a clean checkout. The persistent service and CLI tests now target a disposable Git repository with the Bitcoin attempt fixture and project memory documents. The tests read back the expected files by snapshot or run ID.

In a fresh clone of the changed test code, ran each named module via `python3 -m unittest discover -s tests/orchestrator -p <module>.py`. Repeated the entire group in the same checkout without resetting it.

| Module | First pass | Second pass |
|---|---:|---:|
| test_attempts_learning_bridge | 3/3 | 3/3 |
| test_attempts_status_oversight | 5/5 | 5/5 |
| test_read_only_persistent_oversight | 8/8 | 8/8 |

After each pass, `git status --porcelain --untracked-files=all` was empty. A recursive inventory covered all 1,336 paths under `.agent`, including ignored files and directories. Compared path, mode, nanosecond modification time, file content SHA-256 and symlink target where applicable. The inventory matched byte for byte before and after each pass (digest `47360b52a6d1a50b2093d10816c6abd054d82294d5b55008662ab1128980bbff`).

## Review and rollback

The source checkout supplies read-only fixture inputs and the real CLI executable. Temporary repositories own the writable stores. The negative CLI gate test also receives an isolated target. The tests retain their authority, citation, schema and persistence checks. The code diff is confined to the three test modules and their shared fixture.

Revert the merged PR through review to restore the prior tests. The rollback checkpoint is `rollback/pre-oversight-test-isolation` at `4a0b058`.

## Repository validation and residual writes

Doctor passed with zero errors and zero warnings. The full suite passed all 139 checks, including 1,012 orchestrator tests and 43 harness evaluations.

After broader validation, Git listed one untracked cognitive project-state summary (`pstate-5402ebf0dddc-summary.json`). The inventory also differed in runtime directories including project-state, cycles, runs, UI, training exports and temporary fixture directories. These changes appeared after the targeted passes. Their individual producers have not been attributed. The original audit finding therefore remains open beyond the three verified modules.
