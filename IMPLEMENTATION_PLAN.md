# Implementation Plan — XRV Ops Live-Local Smoke

- Status: **COMPLETE**

## Metadata

| Field | Value |
|---|---|
| Status | **COMPLETE** |
| Plan ID | `xrv-ops-live-local` |
| Issue | [#316](https://github.com/loganware05/captains-compass-cursor/issues/316) |
| PR | [#317](https://github.com/loganware05/captains-compass-cursor/pull/317) |
| Merge | `d22870e` |
| Tag | [`v1.97.0`](https://github.com/loganware05/captains-compass-cursor/releases/tag/v1.97.0) @ `d22870e` |
| Baseline | `origin/main` @ `4b51cee` / **v1.96.0** |
| Branch | `feature/316-xrv-ops-live-local` (merged) |
| Rollback | `rollback/pre-xrv-ops-live-local` @ `08c897f` |
| Release | **v1.97.0** |
| Approved | 2026-11-25 |
| Merged | 2026-11-29 |

Budget: `.agent/budgets/xrv-ops-live-local.md`  
Durable copy: `docs/plans/XRV_OPS_LIVE_LOCAL.md`  
Evidence: `.agent/evidence/xrv-ops-live-local/` · `.agent/evidence/release-v1.97.0/`

## Delivered

- `northstar evidence live-local` / `run-xrv-live-local.sh`
- Ops-verified EER bound to authentic tip SHA; `live_deploy=false`
- Production deploy claims refused in this wave

## Rollback

```bash
git checkout rollback/pre-xrv-ops-live-local
```
