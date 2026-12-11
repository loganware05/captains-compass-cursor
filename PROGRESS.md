# Progress

## Current status

Issue [#379](https://github.com/loganware05/captains-compass-cursor/issues/379) adds a reproducible engineering-quality report. The [first report](.agent/evidence/pr-quality-evidence/README.md) uses the merged closeout capture PR [#378](https://github.com/loganware05/captains-compass-cursor/pull/378), which closed #377 at `c6de910`.

Issue [#377](https://github.com/loganware05/captains-compass-cursor/issues/377) adds an explicit closeout step for C2 session memory. The Captain can capture one Markdown session note and retrieve it by search or ID. [Validation and rollback](.agent/evidence/c2-closeout-note-capture/VALIDATION.md).

The issue #364 closeout record merged in [#376](https://github.com/loganware05/captains-compass-cursor/pull/376) at `50b994f`.

Issue [#364](https://github.com/loganware05/captains-compass-cursor/issues/364) was verified and closed as completed after the level 0–2 specialized-model checks passed again. [Closeout verification](.agent/evidence/specialized-model-issue-closeout/VALIDATION.md).

Shell assertion reliability merged in [#375](https://github.com/loganware05/captains-compass-cursor/pull/375) at `47232d3`, closing #374.

Tracked test fixture CI validation merged in [#373](https://github.com/loganware05/captains-compass-cursor/pull/373) at `4fc8586`, closing #372.

The source .agent inventory guard merged in [#371](https://github.com/loganware05/captains-compass-cursor/pull/371) at `95593c2`, closing #370.

M41 and M43 decision-shadow test isolation merged in [#369](https://github.com/loganware05/captains-compass-cursor/pull/369) at `da8d64e`, closing #368.

Registry, OpenUI and training-export validation isolation merged in [#367](https://github.com/loganware05/captains-compass-cursor/pull/367) at `8f412f5`, closing #366.

Specialized-model test isolation merged in [#365](https://github.com/loganware05/captains-compass-cursor/pull/365) at `85b46f2`. Issue #364 was closed separately after verification.

C1 snapshot and C4 adaptive-cycle isolation merged in [#363](https://github.com/loganware05/captains-compass-cursor/pull/363) at `2291213`, closing #362.

Difficulty, session memory and wave fixture isolation merged in [#361](https://github.com/loganware05/captains-compass-cursor/pull/361) at `69cfd91`, closing #360.

Milestone, file-provider and CLI smoke plan isolation merged in [#359](https://github.com/loganware05/captains-compass-cursor/pull/359) at `af12f41`, closing #358.

Shell eval planning isolation merged in [#357](https://github.com/loganware05/captains-compass-cursor/pull/357) at `687566a`, closing #356.

Golden planning integration test isolation merged in [#355](https://github.com/loganware05/captains-compass-cursor/pull/355) at `94ccd67`, closing #354.

Plan-writer test isolation merged in [#353](https://github.com/loganware05/captains-compass-cursor/pull/353) at `4089dc1`, closing #352.

C2 retrieval fixture cleanup merged in [#351](https://github.com/loganware05/captains-compass-cursor/pull/351) at `12b45ce`, closing #350.

Cognitive-core E2E and N3 scorecard isolation merged in [#349](https://github.com/loganware05/captains-compass-cursor/pull/349) at `e645e6d`, closing #348.

Oversight test isolation merged in [#347](https://github.com/loganware05/captains-compass-cursor/pull/347) at `966d517`, closing #346.

The experience-routing reputation transfer merged in [#345](https://github.com/loganware05/captains-compass-cursor/pull/345) at `4a0b058`, closing #344.

## Last merged release

**MERGED:** [#342](https://github.com/loganware05/captains-compass-cursor/pull/342)
for [#341](https://github.com/loganware05/captains-compass-cursor/issues/341)
`attempts-eer-coupling` → **v1.102.0** @ `e82b224`.

| Item | Value |
|---|---|
| Baseline | **v1.101.1** / `dcdc90c` |
| Plan | `attempts-eer-coupling` **COMPLETE** |
| Issue | [#341](https://github.com/loganware05/captains-compass-cursor/issues/341) |
| PR | [#342](https://github.com/loganware05/captains-compass-cursor/pull/342) |
| Merge | `e82b224` |
| Tag | [`v1.102.0`](https://github.com/loganware05/captains-compass-cursor/releases/tag/v1.102.0) @ `e82b224` |
| Rollback | `rollback/pre-attempts-eer-coupling` @ `dcdc90c` |
| Evidence | `.agent/evidence/attempts-eer-coupling/` · `.agent/evidence/release-v1.102.0/` |

### Prior closeout

- Post-Astra hygiene **v1.101.0–v1.101.1** (#339 / #340)
- Attempt discovery **v1.101.1** (#337 / #338)
- Attempts status/oversight **v1.101.0** (#334 / #336)

## Standing order

Approve ⇒ implement → validate → commit → open PR. Merge remains Captain-only.

## Next

- XRV production / remote live deploy (Captain-gated; deferred)
- Specialized Model Level 3 (#237) — paused
- Or a new Captain product objective

## Blockers

None.
