# Plan-writer test isolation (#352)

Five unit tests formerly wrote 15 JSON files to the checkout. At implementation commit `e04299d`, each case builds its plan in a new temporary directory seeded with the real Skills and reference profiles. Cleanup is registered before the fixture is populated. Inspection of the test diff confirmed the original rendering, React, capability gap and TI assertions are preserved. The persistence case checks each returned relative path and compares the parsed resolve, task graph and manifests documents with their in-memory representations.

In one clean clone, ran unittest discovery for test_plan_writer.py twice. All five cases passed on each run. Git status including all untracked files was empty after each pass. A recursive source .agent inventory including ignored entries compared paths, modes, modification times and file contents or link targets. Both post-run inventories matched the baseline byte for byte.

## Rollback

Revert the reviewed PR. The local rollback checkpoint is `rollback/pre-plan-writer-test-isolation` at `12b45ce`.

## Repository validation

The targeted inventories contained 1,349 entries. Doctor passed with zero warnings. All 139 repository checks passed, including 43 evals and the 1,012-case unit run (11 skips). After the full suite, Git status remained clean and all five targeted plan IDs were absent. Other harness paths still wrote 27 distinct plan IDs, including eval-backend-api, golden-frontend-ui, m3-sig-a, smoke-test and test-file-ti.
