# Golden planning test isolation (#354)

Before the change, the seven integration tests created eight directories and 24 JSON files in the source checkout. Each case now owns a temporary workspace with real Skills and reference profiles. Planning fixture inputs are read from the checkout. Both builds in every determinism comparison receive the same workspace, objective, context and plan ID.

Reviewed the integration test diff for preservation of all six scenarios, rankings, gap detection, the security-review manifest, parallel task checks and rendered sections. The five plan-writer tests now share the same workspace setup and cleanup. All product code is outside this change.

## Rollback

Revert the merged PR through review. The baseline checkpoint is `rollback/pre-golden-plan-test-isolation` at `4089dc1`.

## Verification

In one clean clone, ran unittest discovery for test_integration.py and test_plan_writer.py twice. Both runs passed all seven integration cases and all five unit cases. After each combined run, Git status including all untracked files was empty. All 1,353 source .agent paths matched the starting inventory in mode, modification time, content hash or link target.

Doctor passed with zero errors and zero warnings. All 139 harness checks passed, including the 1,012-case unit run (11 skips) and 43 evaluations. All eight targeted golden directories were absent afterward and Git status remained clean. Other harness paths wrote 19 plan IDs: eight eval-prefixed plans, nine milestone test plans, smoke-test and test-file-ti.
