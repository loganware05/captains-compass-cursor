# Experience-routing reputation review

The Captain approved the transfer on 2026-12-03 for issue #344. At baseline
`e802ced`, the pending lineage was `skl-923d3882d36f42e3` to
`skl-4fdd1bd25719f69d`. The current Skill documents optional attempt citations.

## Scope and checks

- Ran the generator with the single slug `--captain-approved experience-routing`. It indexed 52 Skills and reported an empty pending list.
- Independently parsed the index and per-Skill JSON from both Git and the worktree. Changing only the approved boolean in each baseline document produced exact equality with each generated document. Verified that these were the only two registry files changed.
- The inode consistency check passed. The five attempts/EER coupling tests passed, including the comparison of routing proposals with and without citations.
- Doctor passed with zero errors and zero warnings. The v1.102.0 closeout recorded one pending carry-over warning.

- Full repository suite passed 139 checks, including the 1,012-test orchestrator run. Standalone harness evals passed 43 of 43.

## Rollback

Revert the merged PR via a reviewed revert. Compare both registry records to
`e802ced` (local checkpoint `rollback/pre-experience-routing-reputation-review`),
run the inode consistency check and confirm doctor reports the pending decision again.
