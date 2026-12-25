# Captain's Bridge PR 1 — unified read-only mission-control snapshot

- Status: **APPROVED**
- Plan ID: captains-bridge-snapshot
- Issue: #421
- Approved December 24, 2026

## Scope

1. Add `orchestrator/bridge/snapshot.py` composing K1 plan authority (`T3_START` & `WAVE_INIT`), Runtime PR 1 `inspect_runtime()`, Runtime PR 2 `read_recovery_log()`, repo inventory counts, and deterministic `alerts[]`.
2. Add `orchestrator/bridge/render.py` with escaped Markdown and CSP-restricted, zero-JS, zero-external-asset HTML renderers.
3. Add `orchestrator/bridge/cli.py` + `scripts/northstar` `bridge snapshot [--repo PATH] [--stale-minutes N] [--log-limit N] [--format json|markdown|html]`.
4. Align `orchestrator/openui/emitters.py::emit_plan_approval()` with symlink refusal and `orchestrator.kernel.authority.parse_plan_document()`.
5. Add frozen tests in `tests/orchestrator/test_captains_bridge.py`, docs (`docs/guides/captains-bridge.md`, `docs/INDEX.md`, `PROGRESS.md`, `TESTING.md`), and run full validation.

## Non-goals

- No background web server, WebSocket, Node/React build changes, or live network calls.
- No mutating actions inside Captain's Bridge.
- No changes to suspended issues (`#237`, `#392`, `#393`), K1–K3 semantics, or deployment code.

## Rollback

Revert the PR commit. No schema migration or persistent state format change.

## Autonomy budget

Three iterations, two failed validation cycles, 60 active minutes, $5 estimated coordination, zero paid inference.
