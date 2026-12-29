# Review — fix-457-worktree-install (issue #457)

## Root Cause
`scripts/install.sh` and `scripts/uninstall.sh` checked `[[ ! -d "$TARGET/.git" ]]`, which rejects valid Git worktrees where `.git` is a regular file containing `gitdir: ...`.

## Change
- Replaced `[[ ! -d "$TARGET/.git" ]]` in both scripts with a `git -C "$TARGET" rev-parse --show-toplevel` check compared canonically via `pwd -P` against `TARGET`.
- Switched `SOURCE_ROOT` and `TARGET` in `install.sh` and `TARGET` in `uninstall.sh` to `pwd -P` so macOS symlink paths (e.g. `/var` -> `/private/var`) match reliably and the self-install guard remains intact.
- Preserved exact error strings: `error: target is not a Git repository: $TARGET` (`install.sh`) and `error: not a git repository: $TARGET` (`uninstall.sh`).
- Added regression checks in `tests/run.sh` for fake `.git` file rejection, git subdirectory rejection, and `install.sh`/`update.sh`/`uninstall.sh --yes` lifecycle on a real `git worktree add` checkout.

## Risk & Rollback
- Risk: Low. Strict canonical top-level check rejects non-git dirs, corrupt `.git` files, and repo subdirectories while accepting standard repos and worktrees.
- Rollback: Revert PR or reset to `rollback/pre-fix-457-worktree-install` (`271982c`).
