# NorthStar workspace organization plan

- Status: **APPROVED** by the Captain (2026-12-17): “Proceed with the organization…”
- Issue: [#396](https://github.com/loganware05/captains-compass-cursor/issues/396)
- Plan ID: `workspace-organization`
- Scope: `/Users/loganware/Documents/Personal/Code`
- Baseline: `origin/main` @ `9d3af09` (tip at execution); rollback tag `rollback/pre-workspace-organization`
- Worktree: `/Users/loganware/Documents/Personal/Code/NorthStar/worktrees/396-workspace-organization`

## Layout (executed)

```text
Code/
├── captains-compass-cursor/      # Canonical NorthStar control checkout on main
├── NORTHSTAR_WORKSPACE.md       # Code-level pointer
└── NorthStar/
    ├── README.md
    ├── worktrees/               # Active / retained linked worktrees
    ├── sandbox/captain-compass-sandbox/
    └── archive/{snapshots,manifests,legacy-empty-dirs}/
```

Compatibility: `Code/captain-compass-sandbox` → symlink to `NorthStar/sandbox/captain-compass-sandbox`.

## Outcome

PR [#397](https://github.com/loganware05/captains-compass-cursor/pull/397) merged at `2dbb411`. Issue #396 closed.


1. Archived dirty canonical and astra-closeout working trees under `NorthStar/archive/snapshots/`.
2. Retired 16 clean merged worktrees; left `MOVED.md` stubs at old paths.
3. Moved remaining control-repo worktrees under `NorthStar/worktrees/` with `MOVED.md` stubs.
4. Moved sandbox repo; kept symlink at the historical path.
5. Freed `main` and fast-forwarded the canonical checkout to `origin/main`.
6. Documented paths in `docs/ops/WORKSPACE_LAYOUT.md`, `NorthStar/README.md`, and `NORTHSTAR_WORKSPACE.md`.

Manifests: `NorthStar/archive/manifests/` (`RESTORE`, `RETIRED`, `MOVED-WORKTREES`, `PATH_MAP`).

## Non-goals (honored)

- No GitHub slug rename
- No force-publish of unpublished local drafts
- Kilo / T3 managed worktrees left to their apps
- Product-repo installed Skills left in place

## Rollback

- Git: check out `rollback/pre-workspace-organization` / revert the docs PR
- Filesystem: follow `NorthStar/archive/manifests/RESTORE-*.md`; `git worktree move` back from recorded destinations; recreate retired worktrees from recorded HEADs
