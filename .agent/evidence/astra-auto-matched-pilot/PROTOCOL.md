# Matched pilot protocol — Astra 6.2 vs Cursor Auto

Frozen: 2026-12-12. Do not change this file after either implementation starts.

## Shared inputs

| Item | Value |
|---|---|
| Plan | `astra-auto-matched-pilot` / issue #381 |
| Product baseline before protocol commit | `7626ba1` |
| Starting commit for both arms | the protocol commit on `docs/381-pilot-protocol` (record SHA in COMPARISON.md) |
| Auto worktree | `/Users/loganware/Documents/Personal/Code/northstar-381-auto` · `feature/381-c2-search-fields-auto` · Cursor Auto |
| Astra worktree | `/Users/loganware/Documents/Personal/Code/northstar-381-astra` · `feature/381-c2-search-fields-astra` · Codex `gpt-6.2-astra` reasoning high |
| Budget per arm | 4 iterations · 1 failed validation cycle · 90 minutes · $0 paid calls |

Both arms implement the same task. Neither reads the other worktree.

## Frozen task

Captured C2 closeout notes must become searchable by model, issue, and PR even when those strings appear only in the note body.

### Contract

1. Optional observation fields: `model` (string), `issue` (string, `#N`), `pr` (string, `#N`). Absent fields stay absent. Existing observations without these fields remain valid.
2. Search still does **not** score the full `body` (progressive retrieval). Search **does** score `title`, `summary`, `keywords`, `model`, `issue`, and `pr`.
3. Capture extraction (first match wins):
   - `model`: a line matching `(?i)^\s*model\s*[:=]\s*(.+)$`; else if the note contains `GPT-6.2 Astra` store `GPT-6.2 Astra`; else if it contains `Cursor Auto` store `Cursor Auto`; else if it contains the token `Astra` store `Astra`.
   - `issue`: first `Issue #N` or `issue #N`.
   - `pr`: first `PR #N` or `/pull/N`.
4. Append extracted values into `keywords` (deduped).
5. `approved_for_execution` and `authority_mutation` stay false.
6. Repeat capture of the same bytes remains idempotent. Editing the note creates a new observation.
7. Schema `session-observation.schema.json` gains the three optional string fields (`additionalProperties` stays false).
8. Search response schema stays compact. Optional `model` / `issue` / `pr` on result items are allowed if `additionalProperties` is updated to permit them; otherwise omit them from the compact index.

### Frozen acceptance tests

Public CLI, gates `COMPASS_BRAIN_ENABLED=1` and `COMPASS_SESSION_MEMORY_ENABLED=1`, temp product repo:

1. **Body-only model:** note title `Session note`, summary from Intent, body contains `GPT-6.2 Astra (high)` and nowhere else. `search --query Astra` returns that observation.
2. **Issue/PR:** note body contains `Issue #377` and `PR #378`. Search `377` and `378` each return the observation.
3. **Show:** `show --id` returns `model`, `issue`, and `pr` when extracted.
4. **Regression:** existing `tests.orchestrator.test_c2_closeout_note_capture` still passes (template title/summary, concurrent recapture, path/secret rejections).
5. **Locks:** captured documents keep both authority flags false.
6. **Old records:** an ingested observation without the new fields still searches on title/summary/keywords.

Also run `./scripts/doctor.sh`. Full harness if a product PR is later opened.

## Rubric (applied after each arm)

| Criterion | Pass condition |
|---|---|
| C1 body-only Astra search | Frozen test 1 passes |
| C2 issue/PR search | Frozen test 2 passes |
| C3 show fields | Frozen test 3 passes |
| C4 capture regression | Frozen test 4 passes |
| C5 authority locks | Frozen test 5 passes |
| C6 old records | Frozen test 6 passes |
| C7 doctor | Doctor 0 errors |
| C8 session note | Names the arm's model (and Astra high if Astra) |
| C9 isolation | Did not read or copy the other arm |

Record defects, rework, elapsed minutes, and usage as unknown unless a ledger establishes units.

## Out of scope for both arms

VERSION bump, merge to main, merge-target product PR, XRV production, #237, reading the other worktree.
