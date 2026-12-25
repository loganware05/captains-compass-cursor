# Autonomy Budget Ledger

## Metadata

- Plan ID: northstar-2027-batch-2 (Track C — Milestone 8 Domain SDK PR 1)
- Issue: #433
- Branch: feature/433-domain-sdk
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
- Elapsed minutes: about 5

## Cycle log

2026-12-25 · 06:17 UTC · Branched `feature/433-domain-sdk` cleanly from `origin/main` (`14c2929`, tag `rollback/pre-northstar-2027-batch-2`). Read `orchestrator/kernel/authority.py`, `orchestrator/execution/contract.py`, `orchestrator/execution/registry.py`, and `orchestrator/execution/router_bridge.py`.

2026-12-25 · 06:19 UTC · Implemented `orchestrator/domain_sdk/` (`__init__.py`, `contract.py`, `registry.py`, `fixtures.py`), unit tests (`tests/orchestrator/test_domain_sdk.py`), and guide (`docs/guides/domain-sdk.md`). Hardened fixture `context` parsing for `sources` and `service`. Ran focused tests (29 passed), `./scripts/doctor.sh` (0 errors, 0 warnings), `git diff --check`, and guide example check.

## Stop condition

When any usage field meets or exceeds its limit, stop immediately and write a
Budget Stop Report under `.agent/evidence/batch2-domain-sdk/BUDGET_STOP_REPORT.md`.
