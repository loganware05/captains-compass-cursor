# Progress

## Current status

**IN PR:** `bend-ci-enable` / [#322](https://github.com/loganware05/captains-compass-cursor/issues/322)
→ proposed **v1.98.0** (docs + verify for opt-in Bend CI var).

| Item | Value |
|---|---|
| Baseline | **v1.97.0** / `23464c7` |
| Plan | `bend-ci-enable` **APPROVED** / implementing |
| Issue | [#322](https://github.com/loganware05/captains-compass-cursor/issues/322) |
| Branch | `feature/322-bend-ci-enable` |
| Rollback | Unset var; `rollback/pre-bend-ci-enable` @ `23464c7` |

### Prior closeout

- XRV live-local **v1.97.0** (#317 / #316) + docs (#321)
- PrizePicks Slack **v1.96.0** (#319 / #318)
- B4 supervised FIX→SUBMIT **v1.95.0** (#314 / #313)

## Standing order

Approve ⇒ implement → validate → commit → open PR. Merge remains Captain-only.

## Next

After #322 merge: Captain sets `COMPASS_BEND_STRICT_LAWS_CI=1`, then XRV production deploy (deferred) or #237 (paused).

## Blockers

None (var unset until Captain/ops enable — by design Q2).
