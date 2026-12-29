# Autonomy budget — fix-457-worktree-install

| Limit | Value | Used |
|---|---|---|
| Iterations | 5 | 1 |
| Wall time | 30 minutes | < 10 minutes |
| Scope | Fix issue #457 in `scripts/install.sh`, `scripts/uninstall.sh`, and `tests/run.sh` | held |

Constraints:

- Keep PR surgical and minimal; do not touch `PROGRESS.md` or unrelated files
- Preserve existing error messages in `install.sh` and `uninstall.sh`
- Preserve `install.sh` self-install guard and macOS symlink safety (`pwd -P`)
- Rollback tag: `rollback/pre-fix-457-worktree-install` @ `271982c`
