# Kernel K1 plan authority

NorthStar reads the repository's active `IMPLEMENTATION_PLAN.md` before T3 start and before wave initialization, advancement or continuation. Eligibility is one prerequisite. Existing execution gates, pauses and merge checks still apply. The decision does not verify who wrote the file or authorize a merge.

| Exact status | T3 start | Wave operations |
| --- | --- | --- |
| APPROVED, IN PROGRESS | Eligible | Eligible |
| VALIDATING | Eligible | Denied |
| Other, missing or conflicting | Denied | Denied |

## Worked example

For a request using the ID `sample`, this document makes all four actions eligible.

```markdown
- Plan ID: sample
- Status: **APPROVED**

### Wave A — Test
```

Changing the status to `NOT APPROVED` yields `state_denied`. Adding a second row `| Status | PAUSED |` to the original yields `conflicting_metadata`. Neither case starts an adapter or updates the wave ledger.

Use a dedicated line with an optional dash or a two-column Markdown row such as `| Plan ID | sample |`. Values accept matching single or double asterisks or backticks. Status ignores case and repeated ASCII whitespace. IDs are case-sensitive, start with an ASCII letter or digit and may also contain dots, underscores and hyphens. Equivalent declarations can repeat. Keep examples fenced and avoid other metadata-like lines. This parser supports a limited Markdown subset.

## Reconciliation

Use `northstar plan waves status --plan-id sample` to inspect the ledger after a plan edit. Compare the approved plan version and completed PRs with the current plan. A change to the text, even a formatting edit, can cause `stale_revision`. Restore the approved version or ask the Captain to review the change and reconcile recorded progress before resuming. Preserve the original ledger. Neither `--force` nor `--from` can substitute approval. The latter must resolve to the active document.

For isolated T3 tests only, `--allow-fixture-plan` permits the fixture adapter to simulate a missing plan in a test root without a `.git` entry. An existing plan always governs. Live mode always requires the active plan.

## Rollback

Pause affected dispatch, revert the K1 commit and rerun the adapter and wave suites. No schema migration is required. Keep dispatch paused until the earlier substring and stale-ledger weaknesses are addressed.
