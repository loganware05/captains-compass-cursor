# Progress

## Current status

**IN REVIEW:** [#384](https://github.com/loganware05/captains-compass-cursor/issues/384)
`t3-usage-snapshot` — gated local T3 usage ingest for quality evidence.

| Item | Value |
|---|---|
| Baseline | **v1.102.0** @ `b75b321` |
| Active plan | `t3-usage-snapshot` **APPROVED** |
| Issue | [#384](https://github.com/loganware05/captains-compass-cursor/issues/384) |
| Rollback | `rollback/pre-t3-usage-snapshot` @ `b75b321` |

### Prior closeout

- #381 memory closeout [#383](https://github.com/loganware05/captains-compass-cursor/pull/383) merged at `b75b321`
- C2 searchable capture fields [#381](https://github.com/loganware05/captains-compass-cursor/issues/381) / [#382](https://github.com/loganware05/captains-compass-cursor/pull/382) merged (Astra arm)

### Prior product (unversioned after v1.102.0)

- C2 searchable capture fields [#381](https://github.com/loganware05/captains-compass-cursor/issues/381) / [#382](https://github.com/loganware05/captains-compass-cursor/pull/382) **MERGED** (Astra arm). Auto arm remains unmerged at `1d789c3`.
- PR quality report [#379](https://github.com/loganware05/captains-compass-cursor/issues/379) / [#380](https://github.com/loganware05/captains-compass-cursor/pull/380) **COMPLETE**
- C2 closeout capture [#377](https://github.com/loganware05/captains-compass-cursor/issues/377) / [#378](https://github.com/loganware05/captains-compass-cursor/pull/378)
- Experience-routing reputation [#344](https://github.com/loganware05/captains-compass-cursor/issues/344) / [#345](https://github.com/loganware05/captains-compass-cursor/pull/345)
- Last tagged release remains **v1.102.0** (#341 / #342)

## Standing order

Approve ⇒ implement → validate → commit → open PR. Merge remains Captain-only.

## Next

- Finish T3 usage snapshot ingest and Captain review
- After this: freeze the 12-case next-task baseline (launchpad PR A), still planning-gated
- XRV production / remote live deploy (deferred)
- Specialized Model Level 3 (#237) — paused

## Blockers

None.
