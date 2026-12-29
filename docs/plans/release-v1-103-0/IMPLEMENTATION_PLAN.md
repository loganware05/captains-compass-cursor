# Release v1.103.0 and CI formal contracts

- Plan ID: `release-v1-103-0`
- Status: **APPROVED**
  Captain approval for #455 reported by the coordinating agent on 2026-12-25.

Update release metadata, group the changelog, document validation and run exhaustive Python contracts after harness evals in default CI. Leave Bend opt-in.

Verify evidence drift, contracts, doctor, tests, evals, source inventory, fixtures and diff hygiene. Open a review PR. The Captain controls merge and subsequent tagging.

To roll back, revert the merged PR and compare with `rollback/pre-release-v1-103-0` at `fd77f9a`.
