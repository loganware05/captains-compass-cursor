# Validation Evidence — provider-routing-dec2026 (#411)

- Date: 2026-12-25 UTC (2026-12-24 CST)
- Base: `origin/main` @ `71ee0a7`
- Rollback tag: `rollback/pre-provider-routing-dec2026` @ `71ee0a7`
- Branch: `feature/411-provider-routing-dec2026`

## Automated checks
- `python3 -B -m unittest discover -s tests/orchestrator -p 'test_provider_*.py'`: **50 passed, 0 failed** (0.651s)
  - Note: first run caught `test_provider_quota.QuotaTests.test_cli` using an old 19% remaining fixture, confirming the new 20% protected reserve held as intended. Updated `test_cli` to verify both hold at 19% and selection at 29%.
- `./scripts/doctor.sh`: **0 errors, 0 warnings**
- `./tests/run.sh`: **140 passed, 0 failed**
- `./tests/evals/run.sh`: **44 passed, 0 failed**
- `.agent` inventory check: **matched for 1500 entries**
- Tracked `tests/fixtures` status: **clean**
- `git diff --check`: **clean**

## Live read-only passive smoke checks (no refresh, no dispatch)
All 7 windows returned `fresh` from `t3-status` (age 181s):
- `antigravity`: `short` 97.42%, `weekly` 99.35%
- `codex`: `short` 100%, `weekly` 47% (previously 34h-stale from log events)
- `cursor`: `monthly` 72.69%, `monthly-cursor` 72.57%, `monthly-other` 78.58%

Recommendations:
- `coding` (`claude-opus-5-6`): selected `cursor` / `claude-opus-5-6` (`limiting_window: monthly-cursor`)
- `execution` (`gemini-helium`): selected `antigravity` / `gemini-helium` (`limiting_window: short`)
- `decision` (`gpt-6.3-astra`, `--cost 1`): selected `codex` / `gpt-6.3-astra` ("weekly remaining 47% leaves 25 points before the 22% early stop", `limiting_window: weekly`)

## Adversarial & scope review
- `scripts/t3-limits-client.py` untouched; `REFRESH_PROVIDERS = ("cursor", "antigravity")` prevents `codex` from ever being passed to the limits client (verified by unit test).
- `usage-cursor-account-cache-*` never read; `codex.json` `resetCredits` ignored; all `O_NOFOLLOW`/`O_NONBLOCK`/`st_nlink`/size/`accountId` guards intact.
- `recommend()` return schema unchanged.
- Dynamic conflict source labels (`t3+t3-status`, `t3-status+manual`, `t3+manual`).
- No UI, browser, or deployment changes in scope.

## Rollback
- Runtime: unset `COMPASS_T3_USAGE_ENABLED` / `COMPASS_ROUTE_ENABLED` or pass `--no-provider-status`.
- Git: revert the PR commit or reset to `rollback/pre-provider-routing-dec2026` (`71ee0a7`).
