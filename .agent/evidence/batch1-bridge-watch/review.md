# Review & validation — batch1-bridge-watch (#423)

- **Plan:** `northstar-2027-batch-1` (Track A — Milestone 4, Captain's Bridge PR 2)
- **Base:** `087009d567851f98bd37c2caa2ca5748fb273ae8` (`origin/main`, PR #422 merged)
- **Rollback tag:** `rollback/pre-northstar-2027-batch-1` @ `087009d`
- **Branch:** `feature/423-bridge-watch`

## Security & boundary review

- **Strictly read-only/dry-run commands:** `build_action_checklist()` validates every execution ID (`^[A-Za-z0-9][A-Za-z0-9._-]{0,160}$`), corrupt record filename (`^[A-Za-z0-9][A-Za-z0-9._-]{0,180}\.json$`), and plan ID conservatively via `fullmatch`, rejects `/`, `\`, and `..`, quotes values with `shlex.quote`, falls back to safe read-only commands on unsafe identifiers, and asserts no command contains `--apply`, `--force`, or `COMPASS_CAPTAIN_APPROVE=1`.
- **Markdown & HTML escaping:** `render_diff_markdown()` replaces ASCII control characters with spaces, applies `html.escape(..., quote=True)`, and escapes Markdown control characters (`` |[]()*_`\ ``) across all dynamic fields.
- **Symlink safety:** `--previous` and `--out` reject direct symlinks and non-system symlinked parent directories (allowing macOS `/var`, `/tmp`, `/etc`). Reads use `O_NOFOLLOW` + `stat.S_ISREG`. Writes use `tempfile.mkstemp` + `fsync` + pre-replace symlink re-check + `os.replace`. Error messages never leak symlink targets.
- **Pure read-only default:** CLI performs zero writes when `--out` is omitted (verified byte-for-byte in both `markdown` and `json` modes).
- **Authority locks:** Diff locks `read_only: true`, `authority_mutation: false`, `auto_resumed: false`, `auto_cancelled: false`. Checklist locks `read_only: true`, `authority_mutation: false`, `emits_mutating_flags: false`.
- **Scope isolation:** Modified only the 6 authorized Track A paths; zero edits to shared bridge/CLI/OpenUI/runtime/kernel/doc files (deferred to Track D closeout PR).

## Validation results

- `PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_bridge_watch -v`: **8/8 passed**
- `PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_captains_bridge -v`: **5/5 passed**
- `./scripts/doctor.sh`: **passed (0 errors, 0 warning(s))**
- `git diff --check`: **clean**
- Full suite (`./tests/run.sh`, `./tests/evals/run.sh`): intentionally deferred to First Mate / CI per Track A instructions.

## Rollback

Revert this PR commit or reset to `rollback/pre-northstar-2027-batch-1` (`087009d567851f98bd37c2caa2ca5748fb273ae8`). No schema migration or persistent state change is required.
