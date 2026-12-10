# Detect changes to tracked test fixtures during CI validation

**Approved by the Captain for issue #372.** Plan ID `ci-tracked-fixture-integrity`. Baseline `95593c2`, the merge of PR #371.

## Finding

Both inventory steps passed in the [hosted PR run](https://github.com/loganware05/captains-compass-cursor/actions/runs/48600180250). The earlier audit also identified accidental writes to tracked adapter metrics under tests/fixtures. The existing guard inventories .agent only. In a disposable checkout, adding one newline to the tracked LoRA train-metrics.json left the inventory check green (1,392 entries matched), while Git reported the modified fixture. Restoring the file left the worktree clean. This reproduces a coverage gap, not a current write by the test suite.

## Work after approval

1. Open an issue, feature branch, rollback checkpoint and implementation worktree. Start the approved budget ledger.
2. Add a distinct end-of-job check for Git-tracked paths under tests/fixtures in the existing doctor-and-tests job. Compare the index and working tree with the checked-out commit so staged and unstaged changes are detected, including tracked additions, deletions and edits. Use path/status diagnostics without printing fixture contents. Keep the .agent check and earlier command results visible, including on validation failure. The check runs against a fresh CI checkout; document that local reproduction also compares with HEAD.
3. In disposable checkouts, verify a clean pass and failures for an unstaged metrics edit, a staged edit, a deletion, and a staged new fixture. Verify an unrelated path outside the fixture tree does not trigger this specific check. Verify diagnostics and failure propagation.
4. Run doctor, the automated suite and standalone evaluations in order on a fresh checkout; verify both guards afterward. Review the workflow conditions, update TESTING.md and record local versus hosted evidence. Open a PR for Captain review.

Scope covers the CI guard, its validation and testing documentation. No product changes or regeneration of fixture data. Proposed limits are two iterations, one failed validation cycle, 45 minutes and zero paid external calls. Roll back by reverting the reviewed PR.
Implementation and local acceptance complete. [Results and rollback](.agent/evidence/ci-tracked-fixture-integrity/VALIDATION.md).
