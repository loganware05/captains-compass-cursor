# Matched pilot comparison — #381

Date: 2026-12-12. Protocol commit `a291f0ea92ed72152de6a8b894fa723f77afb99f`. One pair is a pilot, not a ranking.

Hosted `northstar review quality` reports are **unavailable**: the approved plan deferred merge-target PRs until both arms existed. Local evidence is cited below.

## Arms

| | Cursor Auto | GPT-6.2 Astra (high) |
|---|---|---|
| Thread | [Audit NorthStar Feature Gaps](t3-thread://v2/6f2ef0e3-84db-45f4-b721-1941b59842dd/5465d230-f117-41c5-80c9-a7705e76123b) | [Astra arm: C2 searchable capture fields (#381)](t3-thread://v2/6f2ef0e3-84db-45f4-b721-1941b59842dd/mcp:launch:76d9d2ad4dfb3926b628b45020a125612affb07388221db8983adc105f13202e) |
| Branch | `feature/381-c2-search-fields-auto` | `feature/381-c2-search-fields-astra` |
| Head | `1d789c31a08e4bb31c012a27e29c7ece56e54642` | `abd14fb62576ce37ba3e34dc9b607740c4851718` |
| Wall clock (thread/session) | ~7 minutes implement+validate after protocol freeze | Astra run 2026-12-12T21:59:34Z–22:06:09Z (~6.5 minutes) |
| Usage / tokens | unknown | unknown |
| Tests (arm-reported) | 11 focused, OK | 13 focused, OK |
| Independent re-run (coordinator) | 11/11 OK | 13/13 OK |
| Doctor | 0 errors, 0 warnings | 0 errors, 0 warnings (Astra record) |

## Frozen rubric

| Criterion | Auto | Astra |
|---|---|---|
| C1 body-only Astra search | Pass | Pass; also proved an unrelated body word is **not** indexed |
| C2 issue/PR search | Pass | Pass; also scored ingested `model`/`issue`/`pr` with empty keywords |
| C3 show fields | Pass | Pass; plus Model-line precedence and `/pull/N` |
| C4 capture regression | Pass | Pass |
| C5 authority locks | Pass | Pass |
| C6 old records | Pass | Pass |
| C7 doctor | Pass | Pass |
| C8 session note names model | Pass (Cursor Auto) | Pass (GPT-6.2 Astra high) |
| C9 isolation | Pass | Pass |

## Material differences (not a winner)

1. **Upgrade recapture.** Astra treats a previously captured note that lacks the new fields as `already_captured` and keeps the stored bytes. Auto would treat the new extracted fields as a conflict. Frozen test 4 used fresh temp repos, so both passed C4. The upgrade path is extra on Astra.
2. **Test depth.** Astra added five CLI tests inside the existing capture module, including negative body search and pre-metadata recapture. Auto added a separate three-test module covering the frozen cases only.
3. **Schema.** Both added optional `model`/`issue`/`pr`. Astra added `#N` patterns and a runtime check. Auto used `minLength`.
4. **Keywords.** Auto also indexes bare issue/PR digits. Astra stores `#N` values only.
5. **Evidence bulk.** Auto committed doctor and unittest transcripts. Astra recorded tables in VALIDATION.md without the full doctor log.
6. **Tokenizer.** Astra also indexes single-digit tokens. Auto kept the existing 2-character minimum.

## What this pair shows

Both workflows met the frozen contract from the same starting commit, with similar wall-clock and unknown usage. Astra’s arm was stricter on upgrade recapture, negative search, and schema shape. Auto’s arm was sufficient for the written acceptance list and left a fuller command log.

Do not generalize from this one C2 task. Repeat on a different task type before any model ranking.

## Captain pick (later)

Choose which implementation, if either, becomes a merge-target PR. Merge remains Captain-only.

## Closeout addendum — 2026-12-12

The original pick paragraph above is preserved. After both arms passed the frozen rubric, the Captain merged the Astra arm as [PR #382](https://github.com/loganware05/captains-compass-cursor/pull/382) at `506a33e`. The Auto arm remains unmerged at `1d789c3`. Usage, tokens, and billed cost are still unknown. This pair is still one C2 task, not a model ranking.

## Usage addendum — 2026-12-12

Local T3 logs now supply token units. Cursor Auto arm `run-f5ef896a-5ebf-44bd-be0e-e91a0ebfb7c7`: 21 calls; uncached input 51148; cached input 3781376; output 17111; reasoning 3812. GPT-6.2 Astra arm Codex totals: total 784116; uncached input 34191; cached input 744832; output 5093; reasoning 383. Dollar cost for each arm is still not isolated from daily T3 estimates. This pair is still one C2 task, not a model ranking. Snapshots: `.agent/evidence/t3-usage-snapshot/`.
