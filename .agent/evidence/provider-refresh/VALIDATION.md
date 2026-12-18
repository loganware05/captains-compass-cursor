# Local refresh verification · #403

## Baseline

At 08:16 UTC Cursor and Antigravity status ages were 269 and 276 seconds. Both advanced by 08:17:08 without a NorthStar request. This establishes that T3 can independently update observations and that timing alone cannot prove our request succeeded.

The installed T3 0.1.16 CLI has no provider refresh subcommand. Its agent tools do not expose server.refreshProviders. The server defines an authenticated limits-only operation scoped to one instance. Automatic checks must leave the user-only force flag off. The CLI exposes session issuance separately from pairing.

All 41 existing provider tests passed before implementation. The passive report still returned both providers and Codex. No authentication changes were made during discovery.

## Authorized refresh
The Captain approved temporary local orchestration read sessions. The limits-only client verified Cursor checkedAt advancing from 1797582095 to 1797582336. Antigravity initially acknowledged without a change inside two seconds. A later read showed publication lag. With six seconds allowed, the next automated request verified 1797582534 to 1797582896. The other provider stayed unchanged in both confirmed runs. No forced refresh, pairing, model call or reset credit was requested.

Doctor and 140 repository checks passed. All 47 provider tests passed again after tuning the wait. The helper requires a trusted local desktop installation and isolated Python with websockets 15. Local socket only, no proxy, no bearer printed or persisted by NorthStar. CLI status is textual. No UI or deployment changes. Roll back via --passive or revert the feature commit.
