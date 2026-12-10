# Reconcile the tracker and completion record for issue #364

**Approved by the Captain.** Plan ID `specialized-model-issue-closeout`. Planning baseline `47232d3`, merge of PR #375.

## Finding

GitHub lists issue #364 as open. PROGRESS.md says PR #365 closed it, and the issue body still contains the original pending-approval plan. Git identifies `85b46f2` as the merge of PR #365. The committed validation record documents the approved second iteration, both rejection guards, interruption probes and full-suite results. On the current merged baseline the 26 specialized-model tests passed again, with matching source .agent inventories and clean tracked fixtures.

## Requested closeout

1. Use existing issue #364 as the work item. After approval create a narrow documentation branch, worktree, rollback checkpoint and budget ledger. Recheck issue state, merge ancestry and recent comments for any newly reported unmet criterion.
2. Reconcile the progress entry with the verified merge and acceptance evidence. Preserve the original issue body as history. Prepare a closeout PR referencing the existing issue and its validation record; the Captain retains merge authority.
3. Once completion is verified, close the existing GitHub issue as completed if it is still open, with a short comment linking PR #365 and its evidence. Approval of this plan authorizes that external update. Re-read the issue to verify the resulting state. If already closed, avoid a duplicate comment. If new evidence shows work remains, document it and leave the issue open.
4. Check documentation links, the staged diff and whitespace. Record the targeted run, issue state and rollback. No product or workflow implementation is proposed; #237 remains paused. To reverse the closeout, reopen #364 and revert the documentation change through review.

Proposed limits are one implementation iteration, one failed verification cycle, 20 minutes and zero paid external calls.
Outcome: issue #364 closed as completed after verification. [Evidence and rollback](.agent/evidence/specialized-model-issue-closeout/VALIDATION.md).
