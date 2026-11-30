# Custom attempt discovery validation

Baseline `ccdfbc3`, issue #337.

| Check | Observation |
|---|---|
| Regression before patch | Import and show succeeded for `pilot-review-01`. Both list and snapshot assertions failed with empty arrays. |
| Focused suites | `python3 -B -m unittest tests.orchestrator.test_sim_attempt_memory tests.orchestrator.test_attempts_learning_bridge tests.orchestrator.test_attempts_status_oversight` passed all 18 tests. |
| Product upgrade smoke | Installed the v1.101.0 workflow into a temporary Git repo, then used its control CLI to append 12 dated custom IDs. Its list reported zero. Against the same repo the patched control CLI listed 12 distinct IDs, and the public status snapshot referenced IDs 12 through 3 in date order. All 12 stored file checksums matched after reading. |
| Authority | Every smoke-test ref retained its reject disposition and false auto-apply flag. The snapshot's execution and authority-mutation flags were false. The focused suite also exercised the disabled append gate. |
| Doctor | `./scripts/doctor.sh` reported zero errors and zero warnings. |

## Review

Reviewed the store, CLI, learning-review, cognitive-context and snapshot call sites. All enumerations use the shared store. Collection examines direct regular files only, validates the payload and requires agreement between filename and record ID before filtering. Tests cover invalid UTF-8, unrelated JSON, duplicate content under another name and a symlink to an otherwise valid matching record. Full ID matching also rejects a trailing newline that Python's end anchor alone accepts. There is no rewrite or migration step.

Rollback by reverting the patch. The local checkpoint at `rollback/pre-attempt-discovery-consistency` identifies the prior implementation. The upgrade smoke verified that the baseline reader still omits those custom IDs.

The full runner, `env -u COMPASS_CAPTAIN_APPROVE ./tests/run.sh`, finished with 139 checks passed and zero failures. Its orchestrator unittest run reported 1,007 tests with 11 skips. All 43 harness evaluations passed. The final diff passed `git diff --check`.
