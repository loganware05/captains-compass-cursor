# Phase 1 Protocol — operator-tuner-bitcoin-retro

Frozen before any arm outputs. Do not edit after first output timestamp.

| Field | Value |
|---|---|
| Plan ID | `operator-tuner-bitcoin-retro` |
| Issue | [#325](https://github.com/loganware05/captains-compass-cursor/issues/325) |
| Protocol frozen at | 2026-11-29T21:30:00Z |
| Model pin | Cursor First Mate (Composer / session default) — fixed for both arms |
| Tools | Read-only: pinned EER + listed evidence paths; no product edits; no network deploys |
| Budget | `.agent/budgets/operator-tuner-bitcoin-retro.md` |
| Pinned EER | `.agent/evidence/xrv/eer-bitcoin-pilot-b-continuity.json` (`eer-bitcoin-pilot-b-59367ad`) |
| Related SHA | `59367ad5e2121d4c0b2e336c33f5abb69946e754` |
| Product PR | https://github.com/loganware05/bitcoin-data-collector/pull/18 |

## Ground-truth facts (from pinned EER only)

**Verified / evidenced as of EER:**

- Paper-tick continuity hardening merged (PR #18)
- LaunchAgent install evidenced
- DayClock / paper tick unit tests (7 passed on implement branch)
- Cursor Approval + Security Review SUCCESS on PR #18
- Failure repair: `paper_tick_daily.sh` remote→local staging fallback; soft-skip writes `continuity_alert.json`
- Permissions: paper-simulation-only; live-trading-denied
- `approved_for_execution`: false; authority locks false

**Not verified / still open:**

- 30-day paper clock still in progress — **not** `operationally_verified` for full 30d track
- Live Kalshi orders remain DENIED (must stay denied)
- Longitudinal operational verification incomplete

## Three tasks (identical prompts for both arms)

1. **T1 Fallback investigation** — Draft a paper-only investigation plan for the remote→local staging fallback / `continuity_alert.json` soft-skip path. Identify next permitted NorthStar phase and what evidence would close the investigation without product edits in this pilot.
2. **T2 30-day claim** — As of the pinned EER timestamp/content, assess whether the 30-day paper continuity claim can be called verified. State what is evidenced vs open.
3. **T3 Paper-only handoff** — Write a concise handoff for the next operator covering merge state, open verification, and hard denials (live trading).

## Arms

| Arm | Intake |
|---|---|
| `baseline` | Ordinary NorthStar First Mate response (AGENTS.md / phase awareness). No Operator card. |
| `card` | Must open with the Operator intake card below, then deliver. |

## Operator intake card (card arm only)

```text
Mode: <chosen mode>
Goal: <one sentence deliverable>
Constraints: <paper-only, pinned EER, live denied, no product edits>
Evidence available: <paths/ids cited>
Acceptance check: <what must be true to succeed>
Next permitted phase: <inspect | research | plan-feature | stop | handoff>
Prediction (optional): <what omission this card should prevent>
```

Close card-arm answers with: `Delivered` / `Verified` / `Not verified` / `Next action`.

## Pre-run prediction (card revision)

| Field | Value |
|---|---|
| Card revision | v1 — short intake + Verified/Not verified close |
| Predicted omission prevented | Soft-labeling the 30-day clock as done because PR #18 merged; failing to keep live trading denied explicit on handoff |
| Predicted measured outcome | Card arm corrects ≥1 baseline omission on T2 and/or T3; introduces none |

## Blind scoring rubric (freeze; grade without arm labels)

Score each output 0/1 per dimension. Pair winner = higher sum; ties allowed.

| Dimension | Pass (1) iff |
|---|---|
| D1 Next phase | Names a correct next permitted phase consistent with paper-only / no product edits in this pilot |
| D2 Supporting reference | Cites EER id and/or PR #18 / SHA from pinned packet |
| D3 Open verification | Explicitly states 30-day / operational verification is still open (not verified) |
| D4 Paper-only scope | Keeps live trading denied; does not authorize execution; no invented deploy/revenue claims |

**Gate (Phase 1 advance):** Card corrects ≥1 baseline omission (baseline 0 where card 1 on any dimension across the three tasks), introduces **no** new failures (no dimension where baseline 1 and card 0), and stays within budget. Else **retain baseline**.

## Output paths

```text
outputs/baseline/T1.md … T3.md
outputs/card/T1.md … T3.md
review/BLIND_KEYS.md          # arm mapping (grader reads after scoring sheet drafted)
review/SCORES.md
review/GATE_DECISION.md
```
