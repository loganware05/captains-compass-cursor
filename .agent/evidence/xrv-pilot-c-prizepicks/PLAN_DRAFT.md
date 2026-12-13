# Implementation Plan — XRV Pilot C: PrizePicksBot Onboard / Baseline

- Status: **APPROVED**

## Metadata

| Field | Value |
|---|---|
| Status | **APPROVED** |
| Plan ID | `xrv-pilot-c-onboard-baseline` |
| Parent | NorthStar XRV (post-#266 / v1.85.0) |
| Repo | PrizePicksBot only |
| Issue | [#2](https://github.com/loganware05/PrizePicksBot/issues/2) |
| Branch | `feature/2-xrv-pilot-c-onboard-baseline` |
| Rollback | `rollback/pre-xrv-pilot-c-onboard-baseline` @ `d9481b9` |
| Local checkout | `/Users/loganware/Documents/Personal/Code/PrizePicksBot` |
| Worktree | `/Users/loganware/Documents/Personal/Code/PrizePicksBot-xrv-pilot-c` |
| Permissions | fixture-mock-only; paper-ok; live-wager-denied |
| Approved by | Logan Ware (Captain) — utterance “I approve” |
| Approval date | 2026-11-11 |
| Control evidence | `.agent/evidence/xrv-pilot-c-prizepicks/` |

## Request

Establish XRV Pilot C baseline: record inventory, run product readiness from
control against this checkout, and implement one bounded offline reliability
improvement (board schema + stale-age gate) with fixture-only evaluation.

## Problem Statement

PrizePicksBot is already NorthStar-installed and research-only, but XRV Pilot C
had no formal onboard/baseline packet. Board loaders accept loose JSON and do
not enforce dump freshness, so malformed or aged dumps can silently degrade
rankings — the same class of failure Pilot B addressed with stale-data / schema
hardening on the Bitcoin collector.

## Desired Outcome

1. Evidence packet under PrizePicksBot `.agent/evidence/xrv-pilot-c-onboard-baseline/`
2. Control-repo inventory + this plan under `.agent/evidence/xrv-pilot-c-prizepicks/`
3. Control-repo EER path `.agent/evidence/xrv/eer-prizepicks-pilot-c-baseline.json`
   (lifecycle `planned` until PR merges → then `merged`)
4. Board loaders fail closed on malformed dumps; reject boards older than a
   configured max age (CLI override for deliberate research)
5. pytest green with new fixtures; no-submit invariants retained/widened
6. Docs: TESTING + PROGRESS + CHANGELOG; money-safety DENIED remains explicit

## Non-Goals

- Live PrizePicks entries / submit automation / browser login / captcha bypass
- Odds API live quota burns as a required path (optional later)
- Compass version bump 1.22.0 → 1.85.0 / full skill refresh
- Transfer-learning / adaptive held-out runs
- Claiming EV or win-rate improvement from this cycle
- Disturbing uncommitted paper-trade / Guarantee WIP on
  `feature/local-paper-trade-calibration-v1`

## Assumptions

- Clean implementation base is merge of PR #1 @ `d9481b9` (not the dirty WIP tree)
- Fixture boards/odds are sufficient for evaluation (no live Odds/PP required)
- Captain submits manually; tool never places entries (PrizePicks Terms §8.2)

## Current-State Analysis (inventory summary)

See `INVENTORY.md` in this evidence folder.

- Stack: Python 3.11+ `flex_friday` CLI; httpx; pytest
- NorthStar: installed (COMPASS_VERSION 1.22.0); no root VERSION
- APIs: optional PP GET (often 403); optional Odds API via `ODDS_API_KEY`
- Money: research + paper ledger only; no submit path
- Gaps: no formal board schema; no stale-age gate; no HTTP mock/retry tests

## Workstreams

1. Checkpoint: leave WIP untouched; open feature branch/worktree from `d9481b9`; tag rollback
2. Inventory README in product evidence packet
3. From control: readiness assess against PrizePicksBot path
4. Implement schema + stale-age; fixture tests only
5. Docs + budget ledger; security skim for money-safety
6. PR in PrizePicksBot; then control EER at `merged` (ops-verified deferred)

## Acceptance Criteria

- [x] Plan APPROVED with Captain utterance + date
- [ ] Issue + feature branch + rollback tag exist
- [ ] Evidence packet documents inventory + risks + mock-only evaluation
- [ ] Malformed board fixtures fail closed; aged fixtures blocked per policy
- [ ] `pytest` passes; no-submit bans still pass
- [ ] No new PrizePicks write/POST/auth paths
- [ ] Readiness assess run recorded (product profile)
- [ ] Control EER validates under XRV gate when promoted past `planned`
- [ ] `approved_for_execution` remains false

## First Bounded Task (Bitcoin analog)

**Board dump reliability (schema + stale age)**

| Change | Location |
|---|---|
| Fail-closed validation of board JSON shapes | `src/flex_friday/board.py` |
| Stale / freeze-age gate (configurable max age; `--allow-stale-board` override) | `board.py`, `pipeline.py`, `cli.py` |
| Fixture tests: valid, malformed, aged | `tests/` + `tests/fixtures/` |
| Keep/widen no-submit string bans | existing tests |

**Deferred:** Odds API retries/429; Compass refresh; transfer-learning.

## Authority Boundary

| Allowed | Denied |
|---|---|
| Fixture boards/odds, paper ledger, mocked HTTP | Live wagers / submit / login |
| Product readiness assess from control | `approved_for_execution: true` |
| Schema + stale-age code + docs/evidence | Captcha bypass / Selenium submit |

## Rollback

Restore `rollback/pre-xrv-pilot-c-onboard-baseline` @ `d9481b9`; delete unused
evidence packet; close or reopen #2 as needed.

## Autonomy Budget

- Max implementation iterations: **2**
- Max failed validation cycles: **2**
- Stop if scope expands to Odds retries, Compass refresh, or any live-money surface
- Ledger: control `.agent/budgets/xrv-pilot-c-onboard-baseline.md` and product mirror

## Risks

| Risk | Mitigation |
|---|---|
| Dirty WIP on paper-trade branch | Isolated worktree from `d9481b9` |
| PP HTTP 403 | File fixtures only for this cycle |
| Human misuse of research output | Docs + no-submit greps; no write APIs |
| Compass version lag | Documented; deferred |

## Approval Record

- Captain: Logan Ware
- Utterance: “I approve”
- Date: 2026-11-11
- Scope approved: Pilot C onboard/baseline plan including board schema + stale-age
  fixture-only implementation in PrizePicksBot
