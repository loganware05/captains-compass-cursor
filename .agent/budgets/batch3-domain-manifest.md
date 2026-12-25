# Autonomy Budget Ledger

## Metadata

- Plan ID: northstar-2027-batch-3 (Track C — Milestone 8 Domain SDK PR 2)
- Issue: #441
- Branch: feature/441-domain-manifest
- Created: 2026-12-25 (UTC)
- Last updated: 2026-12-25 (UTC)
- Status: VALIDATED (focused checks; full suite left to CI)

## Limits (from approved plan)

- Maximum iterations: 2
- Maximum failed validation cycles: 2
- Maximum estimated cost (USD): 5 coordination, 0 paid inference
- Maximum elapsed minutes: 60
- Stop on scope change: true
- Stop on destructive operation: true
- Stop on unresolved security high: true

## Usage

- Iterations used: 1
- Failed validation cycles: 0
- Estimated cost used (USD): not measured; no paid inference calls made by this work
- Elapsed minutes: about 4

## Cycle log

2026-12-25 · 06:39 UTC · Branched `feature/441-domain-manifest` cleanly from `origin/main` (`228093c`, tag `rollback/pre-northstar-2027-batch-3`). Read `orchestrator/domain_sdk/contract.py`, `orchestrator/domain_sdk/registry.py`, `orchestrator/calibration/ledger.py`, `orchestrator/calibration/render.py`, `orchestrator/calibration/scorer.py`, and Batch 2 Domain SDK docs/evidence.

2026-12-25 · 06:41 UTC · Implemented `orchestrator/domain_sdk/manifest.py`, `tests/orchestrator/test_domain_manifest.py`, and `docs/guides/domain-manifest.md`. Ran `tests.orchestrator.test_domain_manifest` + `tests.orchestrator.test_domain_sdk` (41 passed in 0.326s), `./scripts/doctor.sh` (0 errors, 0 warnings), and `git diff --check` (clean).

## Stop condition

When any usage field meets or exceeds its limit, stop immediately and write a
Budget Stop Report under `.agent/evidence/batch3-domain-manifest/BUDGET_STOP_REPORT.md`.
