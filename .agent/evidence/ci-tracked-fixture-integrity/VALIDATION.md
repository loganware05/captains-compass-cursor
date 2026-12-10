# Tracked fixture integrity in CI

Issue #372. Baseline `95593c2`. Implementation tested at `ad2d209`.

The final doctor-and-tests step runs after a successful checkout, including if another validation step failed. Git porcelain status covers both HEAD-to-index and index-to-working-tree changes in tests/fixtures. Git reports the two status columns and path; the step prints only that output and fails when it is nonempty. The existing .agent check keeps its own condition and result.

## Local regression probes

Parsed the workflow YAML, checked the checkout identifier, final condition and step order, and ran the exact guard shell body from that workflow under Bash with exit-on-error. Results from a disposable worktree:

| Fixture state | Exit | Porcelain status |
| --- | ---: | --- |
| Clean | 0 | Empty |
| Unstaged metrics edit | 1 | Working-tree M |
| Staged metrics edit | 1 | Index M |
| Staged metrics edit with working file restored to HEAD contents | 1 | MM |
| Unstaged metrics deletion | 1 | Working-tree D |
| New untracked fixture | 0 | Empty |
| Same fixture after staging | 1 | Index A |
| Tracked edit outside tests/fixtures | 0 | Empty |

The edited files contained a synthetic marker. It did not appear in guard output. Git status was clean after restoring the disposable worktree. Git whitespace checks passed.

## Rollback

Revert the merged PR through review. The local checkpoint `rollback/pre-ci-tracked-fixture-integrity` points to `95593c2`.

## Full validation sequence

In a separate fresh macOS worktree, doctor passed with zero errors and warnings. All 139 suite checks passed, including the 1,012-case orchestrator suite (11 skips) and 43 evaluations. The standalone evaluation command passed all 43 again. The .agent inventory matched all 1,393 entries; the new fixture guard passed with empty output. Overall Git status was clean. Hosted Ubuntu results are reported separately by GitHub Actions on the PR.
