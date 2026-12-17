# NorthStar local workspace layout

Host-local organization for Captain’s Compass / NorthStar checkouts under
`~/Documents/Personal/Code`. This does **not** rename the GitHub repository.

## Canonical paths

| Role | Path |
| --- | --- |
| Control repository (canonical) | `/Users/loganware/Documents/Personal/Code/captains-compass-cursor` |
| Worktrees | `/Users/loganware/Documents/Personal/Code/NorthStar/worktrees/` |
| Sandbox product repo | `/Users/loganware/Documents/Personal/Code/NorthStar/sandbox/captain-compass-sandbox` |
| Sandbox compatibility symlink | `/Users/loganware/Documents/Personal/Code/captain-compass-sandbox` |
| Private archives / restore notes | `/Users/loganware/Documents/Personal/Code/NorthStar/archive/` |
| Code-level map | `/Users/loganware/Documents/Personal/Code/NORTHSTAR_WORKSPACE.md` |

## Environment

Scripts that default a sandbox path should honor `COMPASS_SANDBOX_PATH` and fall
back to the compatibility symlink (which points at `NorthStar/sandbox/…`).

```bash
export COMPASS_SANDBOX_PATH="${COMPASS_SANDBOX_PATH:-/Users/loganware/Documents/Personal/Code/captain-compass-sandbox}"
```

## Finding relocated checkouts

1. Open `NorthStar/README.md` or `NORTHSTAR_WORKSPACE.md`.
2. Check `NorthStar/archive/manifests/PATH_MAP-*.md`.
3. Old sibling directories often contain a `MOVED.md` pointer.

## Out of scope (leave in place)

- Kilo / T3 Code managed worktrees under `~/.local/share/kilo` and `~/.t3`
- Installed NorthStar Skills inside other product repositories
- Publishing unpublished local drafts (separate review)

## Related

- Plan: [`docs/plans/workspace-organization/IMPLEMENTATION_PLAN.md`](../plans/workspace-organization/IMPLEMENTATION_PLAN.md)
- Issue: [#396](https://github.com/loganware05/captains-compass-cursor/issues/396)
