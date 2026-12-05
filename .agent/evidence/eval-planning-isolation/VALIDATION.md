# Shell eval planning isolation (#356)

At baseline `94ccd67`, one standalone run created eight directories and 24 files in the checkout. The stub and file provider checks now build plans in a fresh directory under the shell harness's existing EXIT cleanup trap. Golden inputs are read from the source fixtures and both builds for each scenario use the same temporary target and plan ID.

The harness requires all six named golden fixtures and still runs any additional JSON scenarios. It reads and parses the resolve, task graph and manifests documents for each scenario and both provider plans while the workspace exists. The code review confirmed the provider, authority and determinism assertions are retained.

## Rollback

Revert the merged PR via review. Baseline checkpoint: `rollback/pre-eval-planning-isolation` at `94ccd67`.

## Verification

Shell syntax passed. In one clean clone, two standalone eval runs each passed 43 checks and parsed all 24 expected JSON documents. The source plan inventory was empty before and after both runs. The temporary harness root was absent from the controlled temporary parent after each run. Git status including untracked files stayed clean.

Doctor reported zero errors and zero warnings. All 139 full-suite checks passed, including the 1,012-case orchestrator run (11 skips) and 43 evaluations. Git status was clean and none of the eight eval directories appeared under the source .agent/plans. Eleven unrelated plan IDs remained: nine milestone test plans, smoke-test and test-file-ti.
