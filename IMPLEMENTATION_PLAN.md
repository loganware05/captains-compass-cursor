# Isolate temporary test repositories for difficulty assessment, session memory and plan waves

Status: **APPROVED** by the Captain for issue #360.

Plan ID: `temporary-test-roots`. Baseline: `af12f41`, merge of #359.

On a clean clone, all 27 tests across the three modules passed. Their helpers called mkdtemp under the source .agent directory. C3 difficulty assessment left one fixture root (11 paths including its parent), C2 session memory left three (14 paths), and plan waves left seven (34 paths). Git status was clean because the leftovers are ignored. Total: 11 fixture roots and 59 paths.

## Approved work

1. Create an issue, rollback checkpoint, implementation worktree and budget ledger from the verified baseline.
2. Give the affected cases system temporary directories with cleanup registered before seeding. Preserve CLI and service execution, product-to-control fallback, authority checks, and plan-wave filesystem assertions. Keep read-only control inputs reachable.
3. Run all 27 cases twice from one clean checkout with a controlled external temporary parent. Verify all 11 fixture roots are allocated outside the checkout and removed after each pass. Exercise cleanup when initialization or an assertion raises. Compare source .agent inventory and Git status before and after each targeted pass.
4. Run doctor and the full suite. Confirm the three named source directories remain absent and record unrelated writes separately. Review assertion parity, document evidence and rollback, and open a PR for Captain merge.

Scope covers the three affected test modules and their test fixture support. Preserve existing user checkout artifacts. Roll back by reverting the reviewed PR. Proposed limits are two iterations, one failed validation cycle, 45 minutes and zero paid calls.

## Outcome

Implementation and local validation are complete. [Results and rollback instructions](.agent/evidence/temporary-test-roots/VALIDATION.md) are ready for Captain review.
