# Review experience-routing reputation after v1.102.0

Status: **APPROVED (2026-12-03)**

Plan ID: `experience-routing-reputation-review`

Baseline: `e802ced` on main. Issue #344.

## Decision requested

Authorize the existing experience-routing reputation to carry from
`skl-923d3882d36f42e3` to `skl-4fdd1bd25719f69d`. The prior inode had
Captain approval. The only intervening Skill edit adds an optional attempt
citation to the example and documents its effect. The release doctor report
flags this pending decision, and the current inode consistency check passes.

## Implementation after approval

1. Open the issue and create the feature worktree and rollback checkpoint on the verified baseline. If either inode has changed, return for review.
2. Run the scoped registry command `./scripts/build-skill-inodes.sh --captain-approved experience-routing`. Inspect the generated diff for unintended changes to other Skills.
3. Verify the old and new IDs, lineage, and approved reputation in the registry. Run the inode consistency check, citation-only routing regression, doctor and applicable repository tests. Confirm the warning clears and that other approvals and routing defaults match baseline.
4. Record validation and rollback evidence, update progress and open a PR for Captain merge. Roll back by reverting the scoped registry and closeout changes.

## Scope and budget

Scope is Skill reputation metadata and associated governance records. Proposed maximums are two iterations, one failed validation cycle, 45 minutes and zero paid external calls. Track usage under the plan ID at execution.
