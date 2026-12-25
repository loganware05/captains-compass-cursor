# December 2026 provider routing, 20% Codex reserve, and live Codex status

- Status: **APPROVED by Captain on 2026-12-24**
- Issue: #411
- Rollback tag: `rollback/pre-provider-routing-dec2026` @ `71ee0a7`
- Plan ID: `provider-routing-dec2026`
- Base ref: `origin/main` at `71ee0a7` (canonical checkout `main` trails by 15 commits and has unrelated untracked files; preserve it untouched)
- Prior plans: `provider-routing` (#399 / #400), `provider-monitoring` (#401 / #402), `provider-refresh` (#403 / #404)
- Date: 2026-12-24

## Goal and starting evidence

Update NorthStar's provider routing defaults, Codex weekly reserve floor, and local T3 quota reader to match the December 2026 model lineup and live T3 cache layout:

1. **Model defaults (T3 verified via `orchestrator_capabilities` on 2026-12-24):**
   - `cursor` (Grok Build, authenticated): `grok-4.7` → **`claude-opus-5-6`** (`reasoning_effort`: `low`→`max`, `contextWindow`: `300k`/`1m`)
   - `antigravity` (authenticated): `gemini-4-hydrogen` → **`gemini-helium`** (`thought_level`: `low`→`xhigh`, 1M context)
   - `codex` (authenticated): **`gpt-6.3-astra`** (`reasoningEffort`: `low`→`ultra`/`persistent`, unchanged)
   - Direct `claudeAgent` remains unauthenticated in T3; Opus 5.6 routes strictly via `cursor` (Grok Build) and draws from Cursor's `apiPercentUsed` (`monthly-other`) and `totalPercentUsed` (`monthly`) pools.
2. **Codex weekly reserve:**
   - Raise `_PROTECTED` from `10.0` to **`20.0`** (explicit Captain requirement: keep 20% Codex weekly reserve).
   - Raise `_EARLY_STOP` from `12.0` to **`22.0`** (preserving the established 2-point lag/rounding buffer above the protected reserve).
   - At the live 2026-12-24 `codex.json` reading of **47% weekly remaining**, discretionary margin above the 22% stop is **25 percentage points** (resetting `2026-12-26T17:00:19-06:00`).
3. **Live Codex status cache (`~/.t3/caches/codex.json`):**
   - Currently `scripts/northstar usage quota --passive` reads Codex only from `userdata/logs/provider/events._global.log` (requiring `--confirm-single-account`), which returned a **34-hour-old** reading (`48%`, Dec 23).
   - Meanwhile `~/.t3/caches/codex.json` already carries fresh structured `usageLimits.windows` (`primary` / `session`, `secondary` / `weekly`) with `checkedAt: 2026-12-25T02:37:58.768Z`, `instanceId: "codex"`, `driver: "codex"`, `enabled: true`, `installed: true`, `status: "ready"`, `auth.status: "authenticated"`, `models` containing `gpt-6.3-astra`, and **no** `accounts`/`accountId` fields.
   - Confirmed live schema compatibility on all three caches (`codex.json`, `cursor.json`, `antigravity.json`) for the three new model slugs.
4. **Refresh scope guard:**
   - `orchestrator/usage/refresh.py` currently imports `MODELS` from `provider_status.py`, while `scripts/t3-limits-client.py` allowlists only `{"cursor", "antigravity"}`. Adding `codex` to `provider_status.MODELS` without decoupling `refresh.py`'s target list would cause `refresh.py` to pass `"codex"` and trigger exit code `2` (`unavailable`). Decouple explicitly via `REFRESH_PROVIDERS = ("cursor", "antigravity")` in `refresh.py` (do **not** expand `t3-limits-client.py` in this PR).

## Planned changes (after approval)

1. **Setup (per `AGENTS.md`):**
   - Open a GitHub issue for this wave.
   - Create rollback tag `rollback/pre-provider-routing-dec2026` at `origin/main` (`71ee0a7`).
   - Create feature branch and isolated worktree under `/Users/loganware/Documents/Personal/Code/NorthStar/worktrees/` from `origin/main`.
   - Create `.agent/budgets/provider-routing-dec2026.md`.
2. **`orchestrator/route/providers.py`:**
   - Update defaults:
     - `MODEL_OPUS = "claude-opus-5-6"` under `CURSOR` (primary for `coding` and `review`; retain no silent fallback — caller must pass exact available ID).
     - `MODEL_HELIUM = "gemini-helium"` under `ANTIGRAVITY` (primary for `execution`).
     - `MODEL_ASTRA = "gpt-6.3-astra"` under `CODEX` (primary for `decision` and `high_risk=True`).
   - Update `_PROTECTED = 20.0` and `_EARLY_STOP = 22.0`, and update all user-facing hold/selection messages to state `20%` reserve / `22%` early stop.
   - Keep the return dictionary contract `{"provider", "model", "reason", "next_check", "limiting_window"}` intact so existing callers stay compatible; document recommended effort levels per task class in `docs/guides/provider-routing.md` and note recommended effort in `reason` only if concise and non-breaking.
   - Preserve fail-closed behavior: unknown/stale/expired/conflict/past-reset readings hold; no silent cross-provider substitution; Codex still requires bounded `--cost` and rejects `--concurrent`.
3. **`orchestrator/usage/provider_status.py`:**
   - Update `MODELS` to:
     ```python
     MODELS = {
         "cursor": "claude-opus-5-6",
         "antigravity": "gemini-helium",
         "codex": "gpt-6.3-astra",
     }
     ```
   - Add `"codex"` to `POOLS`:
     ```python
     "codex": {
         "primary": ("session", "short"),
         "secondary": ("weekly", "weekly"),
     },
     ```
   - Keep all existing security checks unchanged (`O_NOFOLLOW`, `O_NONBLOCK`, regular file / `st_nlink == 1`, `MAX_BYTES`, `accounts`/`accountId` rejection, atomic per-provider parsing, no metadata export, never read `usage-cursor-account-cache-*`).
4. **`orchestrator/usage/refresh.py`:**
   - Replace `MODELS` references for refresh eligibility with `REFRESH_PROVIDERS = ("cursor", "antigravity")` so active refresh remains scoped strictly to the two providers allowlisted by `scripts/t3-limits-client.py`.
   - Leave `scripts/t3-limits-client.py` untouched (no new session scopes or refresh targets).
5. **`orchestrator/usage/quota.py`:**
   - Fix the conflict source label so a conflict between `t3` (`events._global.log`) and `t3-status` (`codex.json`) reports `"t3+t3-status"` (or `f"{prev['source']}+{row['source']}"`) instead of hardcoding `"t3+manual"`.
   - Keep `--confirm-single-account` required for `events._global.log`; document that `t3-status` (`codex.json`) carries no account ID, matching `cursor.json` and `antigravity.json`, and is disabled by `--no-provider-status`.
   - Note: `codex.json` `resetCredits` is intentionally not read or spent.
6. **Documentation (`docs/guides/provider-routing.md`, `DECISIONS.md`, `PROGRESS.md`, `TESTING.md`):**
   - Document the December 2026 model lineup (`claude-opus-5-6` via Grok Build, `gemini-helium` via Antigravity, `gpt-6.3-astra` via Codex) and the proficiency matrix + burn-order playbook (spend expiring Antigravity first, pace Codex above the 22% stop / 20% reserve, protect Cursor's monthly `apiPercentUsed` / `monthly-other` pool across the billing cycle).
   - Document recommended effort tiers:
     - `claude-opus-5-6`: `low` for PR review, `medium` for coding; escalate to `high`/`xhigh`/`max` only for complex deadlocks.
     - `gpt-6.3-astra`: `medium` default; `high`/`xhigh` for deep architecture; `persistent` for long unattended jobs.
     - `gemini-helium`: `low` for mechanical checks, `medium`/`high` default for discovery/execution/docs, `xhigh` for repo-wide sweeps or bounded fixes.
   - Document explicit manual fallback (`grok-4.7` / `composer-2.5` under `Cursor Models`, or `gemini-helium` at `xhigh`) when `monthly-other` is tight — never auto-substituted by the CLI.
   - Update CLI examples and the `20%` protected / `22%` early-stop Codex reserve guidance.
   - Add an ADR in `DECISIONS.md` and update `PROGRESS.md` / `TESTING.md`.
7. **Tests (`tests/orchestrator/test_provider_routing.py`, `test_provider_monitoring.py`, `test_provider_refresh.py`, `test_provider_quota.py`):**
   - Update model fixtures and assertions for `claude-opus-5-6`, `gemini-helium`, `gpt-6.3-astra`.
   - Update reserve boundary tests: `<= 20%` (inside protected reserve), `20 < x <= 22` (at early stop), `23%` with `cost=1` (allowed, margin `1`), `23%` with `cost=2` (held).
   - Add hermetic tests for `codex.json` parsing (valid `primary`/`secondary`, missing slug, `accountId` present, symlink, stale/expired, `t3` vs `t3-status` conflict reporting accurate `source`).
   - Add regression test confirming `refresh.py` never passes `"codex"` to `t3-limits-client.py`.

## Explicitly out of scope

- No changes to `scripts/t3-limits-client.py` (no Codex active refresh requests in this PR).
- No changes to `usage-cursor-account-cache-*` (remains off limits).
- No automatic task dispatch, model switching, spending enforcement, or background daemon.
- No changes to `main` checkout's unrelated untracked files.
- No merge (merge remains Captain-only).

## Security & governance notes

- **Account continuity:** Like `cursor.json` and `antigravity.json`, `codex.json` lacks an `accountId`. Reading it automatically under `automatic=True` assumes the single local T3 desktop profile matches the active account; `--no-provider-status` disables all three automatic status reads if switching accounts. *(Alternative if you prefer stricter gating: read `codex.json` only when `--confirm-single-account` is passed — call this out during approval if desired.)*
- **No secrets or credential expansion:** Existing `O_NOFOLLOW` / `O_NONBLOCK` / size / schema checks remain intact. `resetCredits` is ignored.
- **No approval bypass:** Routing stays strictly advisory.

## Validation plan

1. `python3 -B -m unittest discover -s tests/orchestrator -p 'test_provider_*.py' -v`
2. `./scripts/doctor.sh`
3. `./tests/run.sh`
4. `./tests/evals/run.sh` (verify `.agent` inventory and tracked `tests/fixtures` unchanged if modified)
5. Live read-only CLI smoke checks (no refresh, no dispatch):
   - `COMPASS_T3_USAGE_ENABLED=1 scripts/northstar usage quota --passive` (confirm `codex` shows fresh `t3-status` reading matching `codex.json`, plus `cursor` and `antigravity` pools)
   - `COMPASS_T3_USAGE_ENABLED=1 COMPASS_ROUTE_ENABLED=1 scripts/northstar model provider --passive --task coding --available claude-opus-5-6`
   - `COMPASS_T3_USAGE_ENABLED=1 COMPASS_ROUTE_ENABLED=1 scripts/northstar model provider --passive --task execution --available gemini-helium`
   - `COMPASS_T3_USAGE_ENABLED=1 COMPASS_ROUTE_ENABLED=1 scripts/northstar model provider --passive --task decision --available gpt-6.3-astra --cost 1`
6. `git diff --check` and adversarial security/scope review of the final diff (secrets, paths, authority locks, reserve boundary math).
7. No UI, browser, or deployment changes in scope.

## Rollback

- Disable at runtime by unsetting `COMPASS_T3_USAGE_ENABLED` / `COMPASS_ROUTE_ENABLED`, or pass `--no-provider-status` to disable automatic status reads.
- Full rollback: revert the feature PR commit or reset to `rollback/pre-provider-routing-dec2026` (`71ee0a7`).

## Proposed budget

- 2 implementation cycles, 2 failed validation cycles, 45 active minutes, $0 additional paid spend.
- Track usage in `.agent/budgets/provider-routing-dec2026.md`; stop with `.agent/evidence/provider-routing-dec2026/BUDGET_STOP_REPORT.md` if any limit is hit.

## Open confirmation items for Captain approval

1. **Buffer above 20% reserve:** Confirm `22%` early stop (`20%` protected + `2`-point lag/rounding buffer, matching the prior `10%`/`12%` convention), or prefer hard `20%`.
2. **`codex.json` gating:** Confirm reading `codex.json` automatically alongside `cursor.json` and `antigravity.json` (default proposed above), or require `--confirm-single-account` for `codex.json` as well.
3. **Approve plan:** Reply `Approve` (or specify adjustments) to begin implementation on an isolated branch/worktree based on `origin/main` (`71ee0a7`).
