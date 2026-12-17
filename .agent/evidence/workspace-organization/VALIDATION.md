# Workspace organization validation (#396)

## Canonical checkout

- Path: `/Users/loganware/Documents/Personal/Code/captains-compass-cursor`
- Branch: `main`
- Commit: `9d3af09` (matches `origin/main` at organization time)

## Sandbox

- Real path: `/Users/loganware/Documents/Personal/Code/NorthStar/sandbox/captain-compass-sandbox`
- Symlink: `/Users/loganware/Documents/Personal/Code/captain-compass-sandbox` → real path
- `test -L` and `git -C` remote: `loganware05/captain-compass-sandbox`

## Worktrees

- Linked worktrees primarily under `/Users/loganware/Documents/Personal/Code/NorthStar/worktrees/`
- Count after organization: see `git -C "/Users/loganware/Documents/Personal/Code/captains-compass-cursor" worktree list`
- Path map: `/Users/loganware/Documents/Personal/Code/NorthStar/archive/manifests/PATH_MAP-20261217T1957Z.md`

## Doctor

Recorded in `doctor.txt` in this folder.

## Doctor results

- Control `./scripts/doctor.sh`: **passed** (0 errors). See `doctor.txt`.
- Sandbox via symlink: **failed** 2 pre-existing hook embedded-Python checks
  (`plan-approval-check.sh`, `protected-branch.sh`). Path resolution via the
  symlink worked; failures are sandbox install content, not relocation.
  See `doctor-sandbox.txt`.
