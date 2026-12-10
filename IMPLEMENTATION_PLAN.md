# Prevent false failures in shell output assertions

**Approved by the Captain for issue #374.** Plan ID `shell-assertion-pipefail`. Baseline `4fc8586`, the merge of PR #373.

## Reproduction

Both integrity guards passed in the hosted CI run for PR #373. Separately, the two shell test runners still use an echo-to-grep pipeline for assert_contains. In Bash with pipefail enabled, each runner's actual helper reported a missing match when the first line was MATCH followed by 90,000 filler lines. grep returned success, but the producer received SIGPIPE (status 141) when grep stopped reading. This was a synthetic regression probe; the hosted suite passed.

## Work after approval

1. Create an issue, rollback checkpoint, feature branch and worktree. Start the approved budget ledger.
2. In tests/run.sh and tests/evals/run.sh, supply the captured output to grep without an upstream writer whose termination can invalidate a successful match. Retain extended regular expressions, per-runner pass/fail accounting, and strict shell options.
3. Exercise both actual helpers with matches at the start and end of large multiline output, a missing pattern, an empty input and representative existing regexes. Include a repeatable regression for the demonstrated early-match false failure. Check shell syntax and ensure probe logs remain bounded.
4. Correct the stale TESTING.md instruction to retry the already buffered doctor help check. Keep the scope to the two assertion helpers, their regression coverage and testing guidance.
5. Run doctor, the automated suite, standalone evaluations and both CI integrity guards. Record local results, rollback instructions and hosted CI status separately, then open a PR for Captain review.

Proposed limits: two iterations, one failed validation cycle, 45 minutes and zero paid external calls. Roll back by reverting the reviewed PR.
Local implementation and acceptance complete. [Validation results and rollback](.agent/evidence/shell-assertion-pipefail/VALIDATION.md).
