# Restore discovery of imported attempts

- Status: **APPROVED**
- Plan ID: `attempt-discovery-consistency`
- Baseline: NorthStar v1.101.0, merged main at `ccdfbc3` (PR #336)
- Proposed release: v1.101.1
- Issue: #337
- Approval: Captain replied “Approve” on November 29, 2026.
- Owner: First Mate. Approval and merge: Captain.

## Priority and evidence

Fix silent omission of accepted evidence before extending its use. On a clean export of the baseline, importing the Bitcoin fixture with only its ID changed to `pilot-review-01` returned `appended`. CLI `show` retrieved it, but CLI `list` reported zero attempts and the status reference collector returned an empty list. This is a demonstrated behavior on a scratch repository. The number of affected user records is unknown.

The writer accepts safe caller-supplied IDs and uses the ID as the filename stem. The shared list reader enumerates only `attempt-*.json`. The default generated IDs hide the mismatch. Issue #335 duplicates the shipped feature. The Bitcoin intake experiment retained its baseline, and Level 3 remains paused. This patch addresses a distinct defect.

## Implementation sequence

1. After approval, recheck main, open a defect issue, record the approved plan at the feature checkout root, and create the feature branch, isolated worktree, rollback checkpoint and budget ledger from the verified baseline.
2. Add a regression case through the existing CLI using a temporary product repo and an imported record. Demonstrate that listing by problem and collecting snapshot references miss the stored ID on the baseline.
3. Update enumeration in `orchestrator/attempts/store.py` to recognize files the writer can produce. Reuse the store's ID and schema validation. Require a direct JSON record with a safe filename stem matching the payload ID. Preserve deterministic ordering, skip unreadable or invalid candidates without suppressing valid neighbors, and retain the existing problem filter. Check existing consumers before adjusting any caller.
4. Exercise the installed behavior through the existing CLI and Project Overseer snapshot path. Update TESTING, changelog, version references and progress for the patch. Record commands, results and review findings in the plan evidence directory and open one PR.

## Acceptance and evidence

- A safe custom ID imported before upgrading is visible immediately through show, list, matching problem filter and snapshot references. Each result cites the same ID exactly once. The record's bytes stay identical across all reads.
- A generated ID and the existing prefixed Bitcoin fixture are still discoverable. A nonmatching problem filter excludes the custom record. Empty stores and unrelated, malformed or mismatched files yield only valid matching records.
- Snapshot refs remain newest-first and bounded to ten on the public snapshot path. A rejected record remains visible as rejected. Authority flags stay false and append still requires its existing gate.
- Run focused attempt store, learning bridge and status/oversight suites, CLI smoke in a temporary installed repo, doctor and the full test runner with the Captain approval environment unset. Inspect the diff and evidence for unintended writes, path handling, and compatibility. This local filesystem change has no browser, deployment or external service dependency.

## Capabilities and budget

Use the shared Python store, CLI wrappers, existing unittest fixtures and repository validation scripts. The capability planner found no gaps. The First Mate owns implementation, validation, adversarial review and PR preparation using GPT-6.2 Astra. No new dependencies, external research, training runs or delegated work are required.

Track up to four implementation/validation cycles, two failed validation cycles, or 90 minutes from approval, with zero incremental paid services. Stop at the first limit and record a Budget Stop Report following the autonomy-budget skill. Archive the regression evidence under `.agent/evidence/attempt-discovery-consistency/`.

## Rollback and approval

Record the starting commit as `rollback/pre-attempt-discovery-consistency`. To roll back, revert the patch PR and rerun the store and snapshot smoke tests. Existing files require no migration or cleanup. The rollback restores the earlier listing limitation.

Approval authorizes this patch through PR preparation. Issue #335 housekeeping, Operator/Tuner experimentation and production operations are outside this plan.
