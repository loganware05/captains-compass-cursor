# Captain's Bridge Watch — Snapshot Diff & Dry-Run Action Checklist

`python3 -m orchestrator.bridge.watch` compares the current read-only Captain's Bridge snapshot (`northstar.captains_bridge.v1`) against an optional previous JSON snapshot, computes structured deltas (`northstar.captains_bridge_diff.v1`), and generates a deterministic, strictly read-only/dry-run remediation checklist (`northstar.captains_bridge_checklist.v1`).

> Note: Wiring `northstar bridge watch` into `scripts/northstar` and `orchestrator/bridge/cli.py` is deferred to the Track D closeout PR.

```bash
# Read-only Markdown output (writes zero files)
python3 -m orchestrator.bridge.watch --repo . --format markdown

# Compare against a previous snapshot and emit JSON
python3 -m orchestrator.bridge.watch --repo . --previous prev.json --format json

# Write atomically to a non-symlink output path
python3 -m orchestrator.bridge.watch --repo . --previous prev.json --format markdown --out bridge-watch.md
```

## Options

| Flag | Default | Notes |
| --- | --- | --- |
| `--repo PATH` | `.` | Repository root to inspect |
| `--previous PATH` | *(none)* | Optional previous JSON snapshot (accepts `northstar.captains_bridge.v1` or a prior watch JSON envelope; symlink-guarded) |
| `--stale-minutes N` | `30` | Staleness threshold in minutes (`> 0`) |
| `--log-limit N` | `10` | Recent audit entries included in snapshot (`>= 0`) |
| `--format markdown\|json` | `markdown` | Output format |
| `--out PATH` | *(none)* | Optional output path; refuses symlinks and writes atomically (`mkstemp` + `fsync` + `os.replace`) |

## Security & authority guarantees

- Pure read-only when `--out` is omitted: zero writes, zero network calls, zero background services.
- Authority locks on diff: `read_only: true`, `authority_mutation: false`, `auto_resumed: false`, `auto_cancelled: false`.
- Authority locks on checklist: `read_only: true`, `authority_mutation: false`, `emits_mutating_flags: false`.
- Generated remediation commands NEVER emit `--apply`, `--force`, or `COMPASS_CAPTAIN_APPROVE=1`.
- Execution IDs, corrupt record filenames, and plan IDs are validated conservatively and quoted with `shlex.quote`; unsafe identifiers are omitted from generated commands and fall back to read-only inspection.
- Markdown output escapes HTML (`<>&"'`) and Markdown control characters (`` |[]()*_`\ ``) on all dynamic fields.
- Symlinked `--previous` and `--out` paths (and symlinked non-system parent directories) fail closed without leaking symlink target paths.

## Rollback

Revert this PR commit or reset to `rollback/pre-northstar-2027-batch-1` (`087009d567851f98bd37c2caa2ca5748fb273ae8`). No schema migration or persistent format change is introduced.
