# Session — fix-457-worktree-install

- Issue: #457 (`install.sh` / `uninstall.sh` rejected Git worktrees)
- Branch: `fix/457-worktree-install` (from `origin/main` @ `271982c`)
- Rollback tag: `rollback/pre-fix-457-worktree-install` @ `271982c`
- Scope: `scripts/install.sh`, `scripts/uninstall.sh`, `tests/run.sh`, and `.agent/` notes for this task.
- Status: Validation passed (`doctor.sh` ok, `tests/run.sh` 150/150, `tests/evals/run.sh` 44/44, `.agent` inventory 1597/1597 unchanged); ready for PR.
