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

## Kernel K2 hook alignment (#413)

Both `.cursor/hooks/plan-approval-check.sh` (critical, fail-closed) and `.cursor/hooks/pr-evidence-validation.sh` (soft, fail-open) now enforce the same exact-value status parsing rules as `orchestrator/kernel/authority.py`:

| Exact status | `plan-approval-check.sh` (product edits) | `pr-evidence-validation.sh` (`gh pr create`) | K1 T3 start | K1 Wave ops |
| --- | --- | --- | --- | --- |
| APPROVED, IN PROGRESS | Allow (with unambiguous Approval Record & non-protected branch) | Allow (with `.agent/evidence/` files) | Eligible | Eligible |
| VALIDATING | Allow (with unambiguous Approval Record & non-protected branch) | Allow (with `.agent/evidence/` files) | Eligible | Denied |
| COMPLETE | Allow (with unambiguous Approval Record & non-protected branch) | Allow (with `.agent/evidence/` files) | Denied | Denied |
| Other, negated, missing, conflicting, or symlinked | Denied (fail-closed) | Denied (unless soft skip set) | Denied | Denied |

Because `scripts/install.sh` copies `.cursor/hooks/` into product repositories without `orchestrator/`, both hooks stay self-contained and are verified for parity via `tests/orchestrator/test_kernel_hook_authority.py`.

`plan-approval-check.sh` also applies the same fenced-block, HTML-comment, and conflict checks to `Approved by` and `Approval date`, and distinguishes negated shell writes (denied as opaque) from exact status promotions (denied as shell forge). The existing M38 inline `COMPASS_CAPTAIN_APPROVE=1` command-string prefix contract remains unchanged.

## Kernel K3 approval writer (#415)

`orchestrator/openui/approval.py` (`apply_plan_decision`) now enforces the same plan invariants on write that K1 and K2 enforce on read:

- Refuses symlinked `IMPLEMENTATION_PLAN.md` and symlinked `.agent` / `.agent/sessions` / `openui-plan-reject.md` paths.
- Parses the existing document with `orchestrator.kernel.authority.parse_plan_document` before mutating and refuses missing or conflicting `Status` declarations without touching disk.
- Updates all active (non-fenced, non-indented, non-commented) `Status`, `Approved by`, `Approval date`, and `Notes` declarations consistently across bullet, bare, and two-column Markdown table formats.
- Validates `approved_by` (single-line, non-empty, non-placeholder, no `|` or control characters).
- Contains rejection feedback inside a dynamically sized fenced block so feedback prose cannot inject `Status:`, `Plan ID:`, or `Approved by:` declarations.
- Verifies the candidate output in-memory with `parse_plan_document` before writing atomically via temp file + `os.replace`, and returns `previous_revision` and `revision` hashes.

## Rollback

Pause affected dispatch, revert the K1/K2/K3 commits, refresh installed product-repo hooks with `./scripts/update.sh`, and rerun the adapter, wave, hook, and OpenUI suites. No schema migration is required. Reverting K1, K2, or K3 reintroduces the earlier substring, conflict-handling, stale-ledger, symlink, unscoped-regex, or feedback-injection weaknesses; keep dispatch paused until addressed.
