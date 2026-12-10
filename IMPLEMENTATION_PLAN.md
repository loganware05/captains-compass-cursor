# Check the source .agent inventory in NorthStar CI

**Approved by the Captain for issue #370.** Plan ID `ci-agent-inventory`. Baseline `da8d64e`, the merge of PR #369.

## Why this follows the isolation fixes

PR #369 demonstrated that a full local suite can preserve the entire source .agent inventory. The doctor-and-tests CI job runs doctor, the automated suite and harness evaluations, but has no inventory comparison. In a disposable worktree an ignored registry file was added under .agent/capabilities/compiled. Git status including untracked files stayed clean. Removing the file also left Git status clean while the parent directory modification time changed.

## Proposed work

1. On approval, open an issue and create a feature branch, worktree, rollback checkpoint and budget ledger. Limit changes to CI, its test support and testing documentation.
2. Add a standard-library inventory check for the source .agent tree. Snapshot relative paths, entry type and mode, modification time in nanoseconds, regular-file content digests and symlink targets. Include the root, ignore access time, and avoid following symlinks. Store the baseline outside the checkout in the runner's temporary directory. Compare snapshots only within the same job and checkout.
3. Capture the baseline before doctor in the existing doctor-and-tests job. Check it after the final evaluation step, including when an earlier validation command failed and the baseline was captured. Preserve existing commands, exit statuses and diagnostics. Report changed paths and change types without printing file contents.
4. Verify a clean run and deliberate regressions in disposable fixtures: retained ignored output, file edit, deletion, symlink retargeting and a directory timestamp change after a transient write. Verify useful failure diagnostics and that the checker itself leaves the source inventory untouched.
5. Run the actual doctor, suite and standalone eval sequence with the guard enabled in a fresh checkout. Record local results and distinguish hosted Ubuntu CI evidence from local results. Document local reproduction and rollback, review the diff and open a PR for Captain review.

Proposed budget: two iterations, one failed validation cycle, 45 minutes and zero paid external calls. Roll back by reverting the reviewed PR.
Implementation and local acceptance complete. [Validation and rollback](.agent/evidence/ci-agent-inventory/VALIDATION.md).
