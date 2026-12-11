# Measure engineering quality on a completed pull request

**Status** Approved by the Captain for issue #379. Plan ID `pr-quality-evidence`. Baseline `c6de910`. The first subject is NorthStar PR #378 for issue #377. Implementation issue [#379](https://github.com/loganware05/captains-compass-cursor/issues/379).

## Decision this supports

Can the Captain trace what a workflow was asked to deliver, which acceptance criteria have evidence, and what remains unknown? The first deliverable is one reproducible report on a real PR. One recorded outcome is a baseline for a future matched comparison.

## Deliverable

Add a read-only `northstar review quality` command to the existing review launcher. Accept a local Git checkout and a saved, bounded JSON evidence manifest. The manifest identifies the repository, issue, PR, head and merge commits, source artifacts, and an exported snapshot of hosted check and review outcomes. Print a schema-validated JSON report to stdout. Provide a documented example for #378 and a readable evidence summary. Running the report from saved inputs requires no network or model call.

## Implementation steps

1. After approval, create the implementation issue, feature branch, worktree, baseline rollback checkpoint and budget ledger. Inspect existing review intent, report, schema and CLI helpers before adding code.
2. Define the minimal manifest and report format. Read tracked artifacts at the named commit. Validate repository-relative paths, commit identity and the link between the reported head and hosted check evidence. Reject malformed input and inconsistent identity with actionable errors.
3. Record the approved plan and approval source, each acceptance criterion and its supporting artifact, local validation totals and skips, individual hosted check conclusions, submitted reviews, documented defects and rework, and workflow/model/effort attribution. Record timings and usage only when the evidence establishes their meaning and units. Each material claim needs a source. Represent missing evidence explicitly. A green suite alone cannot mark every criterion verified. Preserve the distinction between zero submitted reviews, zero known findings and unavailable review evidence.
4. Build the #378 example from the committed plan, validation record and session note at head `6631878`, plus GitHub metadata for the merged PR. Its plan lists numbered work items under “Work after approval.” Use explicitly mapped criteria with source references if the existing intent parser cannot extract them. Document any manual mappings. Attribute the model setting to the session note. Preserve neutral checks and report missing token or quota data as unknown.
5. Document reproduction and inspect the rendered example against its original sources. Add a short matched-pilot protocol specifying identical task, starting commit, acceptance tests and review rubric in separate checkouts. Record correctness, defects, rework, elapsed time and available usage separately. Running model sessions, changing N4 scoring, and adding session-memory search fields are separate follow-ups.

## Acceptance and validation

- The public command can reproduce the #378 report offline from the documented inputs. Running it twice with identical inputs produces the same data. Run it against a checkout with later or uncommitted plan changes and verify that cited content still comes from the pinned revision.
- The report identifies #377, #378, the full head and merge SHAs, the source of Astra/high attribution, local skips, and hosted check outcomes. A reader can follow each criterion to evidence or see where evidence is missing.
- Exercise missing optional evidence, neutral and failing checks, zero submitted reviews, a mismatch between PR and check head, invalid paths, and a second minimal PR fixture without model or usage fields. Confirm Git status is unchanged after report generation.
- Run focused CLI and schema tests, existing review regressions, doctor, the full suite, standalone evals and both CI integrity guards. Inspect the final diff for sensitive data and verify the new command cannot post reviews or mutate repository state. Record local results and open a PR for Captain review.

## Budget and rollback

Proposed limits are two implementation iterations, one failed validation cycle, 60 elapsed minutes and zero paid external calls. Track usage in the plan ledger. Roll back through a reviewed revert of the command, schema and example. The report reads existing evidence and requires no data migration.

## Outcome

Implemented and locally verified in one iteration. The [worked example](.agent/evidence/pr-quality-evidence/README.md) and [validation record](.agent/evidence/pr-quality-evidence/VALIDATION.md) document reproduction, limitations, regression checks and rollback. The matched model pilot remains future work.
