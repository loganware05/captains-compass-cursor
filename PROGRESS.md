# Progress

## Current status

**IN PR:** `xrv-ops-live-local` / [#316](https://github.com/loganware05/captains-compass-cursor/issues/316)
→ proposed **v1.97.0** via [#317](https://github.com/loganware05/captains-compass-cursor/pull/317)
(local tip SHA ops smoke; `live_deploy=false`).

| Item | Value |
|---|---|
| Baseline | **v1.96.0** / `4b51cee` (after PrizePicks closeout) |
| Plan | `xrv-ops-live-local` **COMPLETE** / merge-ready |
| Issue | [#316](https://github.com/loganware05/captains-compass-cursor/issues/316) |
| PR | [#317](https://github.com/loganware05/captains-compass-cursor/pull/317) |
| Branch | `feature/316-xrv-ops-live-local` |
| Rollback | `rollback/pre-xrv-ops-live-local` @ `08c897f` |

### Prior closeout

- PrizePicks Slack suggestions **v1.96.0** (#319 / #318) + PrizePicksBot #5
- B4 supervised FIX→SUBMIT **v1.95.0** (#314 / #313) + docs (#315)
- XRV ops-verified hermetic **v1.94.0** (#311 / #310) + docs (#312)

## Standing order

Approve ⇒ implement → validate → commit → open PR. Merge remains Captain-only.

## Next

After #317 merge/tag:

- Bend CI var enable (`COMPASS_BEND_STRICT_LAWS_CI=1`) — ops, not code
- XRV production / remote live deploy (Captain-gated; still deferred)
- Specialized Model Level 3 (#237) — still paused (no paid GPU)

## Blockers

None.
