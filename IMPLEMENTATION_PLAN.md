# Isolate the remaining planning test outputs

Status: **APPROVED — issue #358**

Plan ID: `remaining-plan-test-isolation`. Baseline: `687566a`, merge of #357.

In a fresh clone of merged main, six Python modules passed all 54 cases. Running those modules and the exact shell smoke command from tests/run.sh generated all 11 remaining plan IDs and 33 JSON documents under the source .agent/plans. Git status remained clean. Nine IDs originate in M3, M5, M7, M8 and M9 tests, one in the file TI provider test and one in the CLI smoke check.

## Approved-work boundary

After Captain approval, open an issue, create a rollback checkpoint and implementation worktree, and start the budget ledger. Scope covers the six test modules, their planning fixture support and the shell smoke check. Preserve the CLI's existing target selection and production behavior.

## Implementation and verification

1. Reuse the disposable planning workspace with the real registry inputs. Seed actual experience data for the M3 comparison and verify the expected experience signal appears alongside stable rankings. Preserve intentionally empty stores for negative cases, file-provider output and authority assertions, and checks of the rendered sections.
2. Run the real capability-plan.sh entry point from a disposable copy or installation with its required inputs. The script derives its target from its own location. Verify its three generated JSON artifacts and existing markdown assertions inside the temporary workspace.
3. Run all six modules and the isolated smoke probe twice. Compare the entire source plan inventory before and after each pass, including ignored paths. Run doctor and the full suite. Require all existing checks to pass, a clean Git status, and a source plan inventory identical to the clean starting inventory. Report unrelated runtime writes separately.
4. Review the final diff for assertion and fixture parity. Record evidence and rollback instructions, update progress and open a PR for Captain merge.

Rollback by reverting the reviewed PR. Proposed limits: two iterations, one failed validation cycle, 45 minutes and zero paid calls.

Local implementation and validation complete. See [evidence and rollback](.agent/evidence/remaining-plan-test-isolation/VALIDATION.md). Captain merge pending.
