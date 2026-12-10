# Shell assertion reliability

Issue #374. Baseline `4fc8586`; implementation tested at `af77d81`.

The baseline helper in each runner reported failure on an early match in a multiline string larger than a pipe buffer. The underlying producer exited 141 after grep exited successfully. Both helpers now pass the captured string directly to grep using a Bash here-string; grep's exit status controls the assertion. Each runner includes the early-match regression. The main runner limits the haystack excerpt in failure messages to 1,024 characters.

Both scripts passed Bash syntax checks and Git whitespace checks. Ran each actual helper with strict mode and pipefail. It correctly passed matches on the first and last line around 90,000 filler lines, an empty line matching an empty-string anchor, and a JSON permission expression using an ERE quantifier. A missing pattern in the long input and a nonempty pattern against empty input both failed. Each runner recorded exactly four passes and two expected failures. Combined stderr for the two intentional failures was 1,103 bytes for the main runner and 69 bytes for the eval runner.

## Rollback

Revert the reviewed PR. The rollback checkpoint `rollback/pre-shell-assertion-pipefail` points to `4fc8586`.

In a fresh macOS worktree, doctor passed with zero errors and warnings. The automated suite passed all 140 checks and its orchestrator suite ran 1,012 cases with 11 skips. Both the embedded and standalone evaluation runs passed all 44 checks. The new early-match regressions account for the increment in runner totals. The source .agent inventory matched all 1,397 entries, the tracked-fixture guard passed and Git status was clean. Hosted CI is reported separately by GitHub Actions.
