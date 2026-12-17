# Progress

## Current status

**IN PROGRESS:** [#396](https://github.com/loganware05/captains-compass-cursor/issues/396)
workspace organization — local `NorthStar/` layout applied; docs PR pending.

Canonical control checkout is on `main`. Supporting worktrees, sandbox, and
archives live under `/Users/loganware/Documents/Personal/Code/NorthStar/`.
See [`docs/ops/WORKSPACE_LAYOUT.md`](docs/ops/WORKSPACE_LAYOUT.md).

**T3 usage snapshot complete.** [#385](https://github.com/loganware05/captains-compass-cursor/pull/385)
merged at `74727fd`. [#386](https://github.com/loganware05/captains-compass-cursor/pull/386)
merged the documentation closeout at `89a1945` and closed [#384](https://github.com/loganware05/captains-compass-cursor/issues/384).
Evidence lives in `.agent/evidence/t3-usage-snapshot/`.

[Launchpad A](docs/plans/LAUNCHPAD_A_BASELINE.md) freezes 12 next-task
cases for #390 after #388 merged at `734e1b1`. The corpus is unscored.
The approval covers only the freeze and expires at merge.

### Prior closeout

- #381 memory closeout [#383](https://github.com/loganware05/captains-compass-cursor/pull/383) merged at `b75b321`
- C2 searchable capture fields [#381](https://github.com/loganware05/captains-compass-cursor/issues/381) / [#382](https://github.com/loganware05/captains-compass-cursor/pull/382) merged (Astra arm)

### Prior product (unversioned after v1.102.0)

- Local T3 usage snapshot [#384](https://github.com/loganware05/captains-compass-cursor/issues/384) / [#385](https://github.com/loganware05/captains-compass-cursor/pull/385) **MERGED**
- C2 searchable capture fields [#381](https://github.com/loganware05/captains-compass-cursor/issues/381) / [#382](https://github.com/loganware05/captains-compass-cursor/pull/382) **MERGED** (Astra arm). Auto arm remains unmerged at `1d789c3`.
- PR quality report [#379](https://github.com/loganware05/captains-compass-cursor/issues/379) / [#380](https://github.com/loganware05/captains-compass-cursor/pull/380) **COMPLETE**
- C2 closeout capture [#377](https://github.com/loganware05/captains-compass-cursor/issues/377) / [#378](https://github.com/loganware05/captains-compass-cursor/pull/378)
- Experience-routing reputation [#344](https://github.com/loganware05/captains-compass-cursor/issues/344) / [#345](https://github.com/loganware05/captains-compass-cursor/pull/345)
- Last tagged release remains **v1.102.0** (#341 / #342)

## Standing order

Approve ⇒ implement → validate → commit → open PR. Merge remains Captain-only.

## Next

- Seek a separate Captain decision before running the blind evaluation.
- XRV production / remote live deploy (deferred)
- Specialized Model Level 3 (#237) — paused

## Blockers

None.
