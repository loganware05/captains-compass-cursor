# PrizePicksBot — XRV Pilot C Inventory

Captured: 2026-11-11 (read-only discovery; control-repo evidence).
Checkout: `/Users/loganware/Documents/Personal/Code/PrizePicksBot` @ `d9481b9`
(+ uncommitted paper-trade/Guarantee WIP left on `feature/local-paper-trade-calibration-v1`).

## Stack

| Item | Value |
|---|---|
| Language | Python ≥3.11 |
| Package | `flex_friday` (`src/` layout) |
| Version | project 0.1.0 / runtime `__version__` 0.4.0 on WIP tree |
| Entrypoint | `flex-friday` → `flex_friday.cli:main` |
| Deps | `httpx`; optional `pytest`; `requirements.txt` also lists `requests` |

Major modules: `board`, `odds_api`, `odds_file`, `pipeline`, `assemble`, `checklist`,
`consensus`, `grade`, `report` (+ WIP `paper_trade`, `guarantee`).

## NorthStar install markers

| Marker | Present |
|---|---|
| `AGENTS.md` | Yes |
| `.cursor/` rules/skills/agents/hooks | Yes |
| Memory docs (CONTEXT/DECISIONS/PROGRESS/TESTING/PLAN) | Yes |
| `.agent/COMPASS_VERSION` | **1.22.0** (control at v1.85.0 — lag noted) |
| Root `VERSION` | No |
| `.agent/evidence/`, `.agent/budgets/` | Yes |

## Tests

- Command: `pytest` / `pytest -q`
- Fixtures under `tests/fixtures/` (board/odds JSON); unit suite is offline
- Strengths: paper caps (WIP), no-submit string bans
- Gaps: no httpx mocks, no retries, no formal schema, no board age TTL

## External APIs

| Surface | Mode | Notes |
|---|---|---|
| PrizePicks board file | Offline | Preferred ops path |
| `--board-url` GET | Live read-only | Often HTTP 403 / captcha |
| The Odds API | Optional live | `ODDS_API_KEY`; soft-skip markets; no retry |
| Paper CLI | Local JSON | Never places entries |
| Submit / login | **Absent** | Architectural deny |

## Access / permissions risks

- `ODDS_API_KEY` passed as query param (URL logging risk)
- PP HTTP blocked → manual dumps; ADR forbids captcha bypass
- Playwright skill present for Compass validation only — not product submit
- Residual money risk = human misuse of research output, not a code wager path
- Dirty WIP tree must not be overwritten by Pilot C

## Money-safety

DENIED: live wagers, PrizePicks write/submit, cookie replay, captcha bypass,
`approved_for_execution: true`.

ALLOWED for Pilot C: fixtures, paper ledger, mocked HTTP, control readiness assess.

## Recommended first task

Board dump **schema validation + stale-age gate** (fixture-only), analogous to
Bitcoin stale-data / schema hardening. Odds API retries deferred.
