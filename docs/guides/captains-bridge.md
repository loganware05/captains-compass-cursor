# Captain's Bridge — read-only mission-control snapshot

`northstar bridge snapshot` composes Kernel K1 plan authority, Persistent Runtime recovery status, recent recovery audit log entries, and repository inventory into a single read-only briefing.

```bash
./scripts/northstar bridge snapshot --repo . --format markdown
./scripts/northstar bridge snapshot --repo . --format json
./scripts/northstar bridge snapshot --repo . --format html > bridge.html
```

## Security & authority guarantees

- Pure read-only: writes zero files, makes zero network calls, starts no server, and locks `read_only: true`, `authority_mutation: false`, `auto_resumed: false`, and `auto_cancelled: false`.
- Symlinked `IMPLEMENTATION_PLAN.md` and symlinked/corrupt `.agent/runtime/recovery-log.jsonl` fail closed with alerts and never leak external targets.
- HTML output uses a strict Content-Security-Policy (`default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'`), zero JavaScript, zero external assets, and `html.escape(..., quote=True)` on every dynamic value.
- Markdown output escapes HTML, pipes, brackets, and backticks.
- `orchestrator/openui/emitters.py::emit_plan_approval()` now guards against symlinked plans and parses metadata via `orchestrator.kernel.authority.parse_plan_document()`.

## Rollback

Revert the PR commit. No schema migration or persistent format change is required.
