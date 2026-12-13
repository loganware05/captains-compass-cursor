# TypeSafe Jev shadow ritual — 2026-10-07

## Steps 1–4

| Step | Result |
|---|---|
| 1 BTC netflow | Snapshot `btc_market_intel_20261007T203945Z.json` · provider=`file` · netflow **-5920** · signal_engine NEUTRAL 52 (spot feeds 451 this run) |
| 2 Analyst | **bullish / 0.65** · `approved_for_execution: false` |
| 3 AHF paper | research/backtest/paper OK (avoid substring `live` in objective — policy gate) |
| 4 Jev shadow | `COMPASS_JEV_MODEL_ID=jev-1.13.0` required |

## Live Jev (after model pin)

- Strategy shadow: **abstain** (`needs_specialist` gate) · `applied: false` · ~324ms
- Signal shadow: **bullish / escalate=true** · `applied: false` · ~198ms · model `jev-1.13.0`
- Credential: `TYPESAFE_API_KEY` from `~/.config/northstar/jev.env`

High confidence / escalate ≠ trade authority.
