# NorthStar workspace organization plan

- Status **AWAITING APPROVAL**
- Scope `/Users/loganware/Documents/Personal/Code`
- Baseline `origin/main` at `69cfd91` and published release `v1.102.0` at `e82b224`
- Issue to be created if the Captain approves a repository change

## Proposed layout

Use NorthStar as the name for the workspace. Keep the existing control-repo path and GitHub slug to preserve IDE settings, scripts, incoming links and the shared Git directory.

```text
Code/
├── captains-compass-cursor/      # Canonical NorthStar control checkout on main
└── NorthStar/
    ├── worktrees/               # Active work only, named <issue>-<purpose>
    ├── sandbox/                 # Separate captain-compass-sandbox repository
    └── archive/                 # Private snapshots and a restoration manifest
```

The canonical checkout's [docs index](../../INDEX.md) is the entry point for the Captain handbook, guides, integrations and plans. Keep the repository's tooling and test paths in place. Keep reviewed design sources in `docs/design/`, approved historical plans in `docs/plans/` and reproducible, reviewed evidence under the project's established paths. Keep local session output, host-specific configuration, logs and private notes in the control checkout's ignored state or a private archive, depending on whether an active workflow requires those paths.

| Other location | Proposed disposition |
| --- | --- |
| `GitHub Clone Code/captains-compass-cursor` | Retire after checking local refs, configuration, generated files and consumers of its path. It is an independent clone, clean in normal Git status, and 353 commits behind the current remote tip. |
| `captain-compass-sandbox` | Keep its separate GitHub remote and history. Move it into the proposed sandbox location only after checking installer and IDE references to its current path. |
| `The Captain’s Compass High-Performance Agentic Engineering Workflows` | The directory contains only `.DS_Store`. The original design is tracked in the control repository under `docs/design/`. Retire the empty legacy directory after path checks. |
| NorthStar files in `verdant-bvcc`, `ColorSmashBot` and the Klondike clone | Leave the installed Skills, product-specific install evidence and tracked conversation export in their owning repositories. |
| Kilo and T3 Code managed worktrees | Manage through the applications that own their paths. Check active sessions before moving or retiring a directory. |

## GitHub status

- GitHub's only branch head is `main` at `69cfd91`, the merge of [PR #361](https://github.com/loganware05/captains-compass-cursor/pull/361). [CI](https://github.com/loganware05/captains-compass-cursor/actions/runs/47582345945) succeeded on that exact commit. No PR is open.
- The current source version and the latest published [release](https://github.com/loganware05/captains-compass-cursor/releases/tag/v1.102.0) both read `1.102.0`. The release tag points to `e82b224`, with 31 later commits on `main`. Leave release publishing to a separate approved decision.
- All 64 registered checkout heads are ancestors of GitHub `main`. An additional local branch tip, `d33121d`, is outside that ancestry but has a patch-equivalent commit on `main` according to `git cherry`. Keep its original ref during this cleanup.
- The primary checkout is 160 commits behind `origin/main` and has six tracked edits and 204 untracked files. Of those untracked files, six match the bytes in `origin/main`, 40 differ at the same path, and 158 have no path at `origin/main`. A different file or a missing path warrants review before either archiving or proposing publication. Two existing stashes also need to be preserved.
- The checkout holding the local `main` branch is `captains-compass-astra-closeout`. It is 34 commits behind the remote and has one tracked edit and two untracked files. Both clones' remote-tracking refs were fetched. No checkout was switched and no remote change was needed for the committed work.

## Implementation after approval

1. Refresh the inventory for every affected checkout and record the original path, full HEAD, branch, worktree ownership, and staged, unstaged, untracked and ignored paths. Check GitHub `main` again and inspect path dependencies in IDEs, scripts and integrations. Preserve branch refs, detached heads, stashes and relevant Git configuration.
2. Save private, test-restorable copies of local work and needed ignored state before making any path or branch changes. Record checksums and restore instructions. Compare same-path plans and evidence with `origin/main` by content. Archive superseded drafts and machine-specific output. If review identifies durable unpublished material worth sharing, review it for credentials and private data and submit only that material in a separate, approved PR.
3. Begin with the 11 checkouts under `Code/` that have neither working-tree changes nor ignored entries and whose heads are already on `main`. Recheck active sessions, file inventories and path dependencies, then use ordinary `git worktree remove` without force. For the rest, retain active work under one naming scheme using Git or the managing application's worktree operations. Retire inactive worktrees only after restoring a sample from their snapshots and verifying the necessary files are present. For the independent clone, verify its refs and local-only material separately.
4. After safeguarding both dirty checkouts, release the local `main` branch from the Astra checkout, check it out in the canonical control directory, and fast-forward to the verified `origin/main`. Verify the repository URL, branch and commit. Check `git worktree list`, run `./scripts/doctor.sh`, and confirm the sandbox remote and any active Cursor/T3 paths resolve.
5. Record the resulting paths and restoration commands. Recreate a retired checkout from its recorded branch and commit, then restore its files and index from the snapshot if needed. For a moved checkout, use the same worktree or app operation to move it back. Preserve backups until the Captain verifies the layout.

## Worktree inventory

The control repository has 64 registered checkouts. Of these, 62 are under `Code/`, including the original checkout, and two are tool-managed outside it. In total, 28 have tracked or untracked changes. The ignored count below measures Git-reported entries in directory mode, so one entry may stand for a directory containing many files. All listed heads are already in `origin/main` history.

| Path relative to Code unless absolute | Branch | HEAD | Tracked edits | Untracked files | Ignored entries | Proposed action |
| --- | --- | --- | ---: | ---: | ---: | --- |
| `captains-compass-cursor` | `feature/266-xrv-portfolio-readiness` | `f51f24d` | 6 | 204 | 199 | Preserve local files, then restore clean control checkout |
| `/Users/loganware/.local/share/kilo/worktree-pool/captains-compass-cursor-d6a9fbfeaa82/emphasized-fall` | `(detached)` | `15e8866` | 0 | 0 | 0 | Review in managing app |
| `/Users/loganware/.t3/worktrees/captains-compass-cursor/feature-274-post-merge-wave-continue` | `docs/redtail-openremote-xrv-witness` | `47bf1a5` | 1 | 13 | 100 | Review in managing app |
| `captains-compass-astra-closeout` | `main` | `dcdc90c` | 1 | 2 | 52 | Preserve and review |
| `captains-compass-attempts-eer` | `feature/341-attempts-eer-coupling` | `5f196bb` | 0 | 0 | 63 | Review ignored paths, then retire if reproducible |
| `captains-compass-attempts-eer-closeout` | `docs/341-attempts-eer-coupling-closeout` | `153dceb` | 0 | 0 | 47 | Review ignored paths, then retire if reproducible |
| `captains-compass-b4-closeout` | `docs/313-b4-fix-submit-closeout` | `a9f3484` | 0 | 0 | 46 | Review ignored paths, then retire if reproducible |
| `captains-compass-b4-fix-submit` | `feature/313-b4-fix-submit-supervised` | `9bdbd7e` | 0 | 0 | 48 | Review ignored paths, then retire if reproducible |
| `captains-compass-bend-278` | `feature/278-bend-leftovers` | `27e601a` | 0 | 5 | 152 | Preserve and review |
| `captains-compass-bend-278-closeout` | `docs/278-bend-leftovers-closeout` | `6836494` | 0 | 0 | 46 | Review ignored paths, then retire if reproducible |
| `captains-compass-bend-adr-110` | `feature/278-bend-adr-110-go` | `ad6bc1d` | 1 | 3 | 111 | Preserve and review |
| `captains-compass-bend-ci-closeout` | `docs/322-bend-ci-enable-closeout` | `c35ab5d` | 0 | 0 | 46 | Review ignored paths, then retire if reproducible |
| `captains-compass-bend-ci-enable` | `feature/322-bend-ci-enable` | `5fafa1c` | 0 | 0 | 47 | Review ignored paths, then retire if reproducible |
| `captains-compass-bend-closeout` | `docs/278-bend-adr-110-go-closeout` | `d62d072` | 0 | 0 | 46 | Review ignored paths, then retire if reproducible |
| `captains-compass-cursor-ahf-p04` | `(detached)` | `3c2e376` | 0 | 6 | 19 | Preserve and review |
| `captains-compass-cursor-audit-p0` | `feature/280-audit-p0-governance-hygiene` | `c20fd39` | 0 | 4 | 131 | Preserve and review |
| `captains-compass-cursor-audit-p0-closeout` | `docs/280-audit-p0-post-merge-closeout` | `271d8c3` | 0 | 0 | 0 | First retirement batch |
| `captains-compass-cursor-audit-p1` | `feature/284-audit-p1-doctor-ui-ci` | `51368d2` | 0 | 3 | 109 | Preserve and review |
| `captains-compass-cursor-audit-p1-closeout` | `docs/284-audit-p1-post-merge-closeout` | `42cc2bc` | 0 | 0 | 0 | First retirement batch |
| `captains-compass-cursor-bend-spike` | `feature/278-bend-policy-proof-spike` | `2df6c8e` | 0 | 0 | 235 | Review ignored paths, then retire if reproducible |
| `captains-compass-cursor-superpowers-c2` | `feature/272-superpowers-c2-session-memory` | `1ede273` | 5 | 12 | 139 | Preserve and review |
| `captains-compass-cursor-v1871-tag-record` | `docs/280-record-v1871-tag` | `90a35ef` | 0 | 0 | 0 | First retirement batch |
| `captains-compass-cursor-v1872-tag-record` | `docs/284-record-v1872-tag` | `669590f` | 0 | 0 | 0 | First retirement batch |
| `captains-compass-cursor-wt-325` | `docs/next-pick-attempts-status` | `8c5b9a0` | 1 | 12 | 181 | Preserve and review |
| `captains-compass-cursor-wt-334` | `feature/334-attempts-status-oversight` | `970bed8` | 0 | 4 | 145 | Preserve and review |
| `captains-compass-cursor-xrv-pilot-c-closeout` | `docs/268-xrv-pilot-c-eer-closeout` | `a8d2c83` | 0 | 0 | 2 | Review ignored paths, then retire if reproducible |
| `captains-compass-cursor-xrv-w3-closeout` | `docs/266-xrv-w3-post-merge-closeout` | `79170a9` | 0 | 0 | 0 | First retirement batch |
| `captains-compass-p2-closeout` | `docs/288-audit-p2-post-merge-closeout` | `2977ed6` | 0 | 0 | 43 | Review ignored paths, then retire if reproducible |
| `captains-compass-p2-sentry-profiles` | `feature/288-audit-p2-sentry-profiles` | `f4a4ac6` | 0 | 3 | 108 | Preserve and review |
| `captains-compass-p3-closeout` | `docs/291-audit-p3-post-merge-closeout` | `fbe8231` | 0 | 0 | 45 | Review ignored paths, then retire if reproducible |
| `captains-compass-p3-openui-viewer` | `feature/291-audit-p3-openui-viewer` | `382adf1` | 0 | 3 | 110 | Preserve and review |
| `captains-compass-p4-closeout` | `docs/294-audit-p4-post-merge-closeout` | `8d66310` | 0 | 0 | 45 | Review ignored paths, then retire if reproducible |
| `captains-compass-p4-remote-hygiene` | `docs/294-audit-p4-remote-hygiene` | `5bacde6` | 0 | 3 | 110 | Preserve and review |
| `captains-compass-p5-closeout` | `docs/297-audit-p5-post-merge-closeout` | `bb9a7fe` | 0 | 0 | 45 | Review ignored paths, then retire if reproducible |
| `captains-compass-p5-leftover-remotes` | `docs/297-audit-p5-leftover-remote-closeout` | `c3ccab0` | 0 | 3 | 110 | Preserve and review |
| `captains-compass-prizepicks-slack` | `feature/318-prizepicks-slack-suggestions` | `1810bb1` | 0 | 0 | 47 | Review ignored paths, then retire if reproducible |
| `captains-compass-prizepicks-slack-closeout` | `docs/318-prizepicks-slack-closeout` | `478f64c` | 0 | 0 | 5 | Review ignored paths, then retire if reproducible |
| `captains-compass-specialized-closeout` | `docs/305-specialized-real-local-eval-closeout` | `c8c8a9d` | 0 | 0 | 46 | Review ignored paths, then retire if reproducible |
| `captains-compass-specialized-local` | `feature/305-specialized-real-local-eval` | `76599c4` | 0 | 3 | 118 | Preserve and review |
| `captains-compass-t3-closeout` | `docs/300-t3-mcp-live-adapter-closeout` | `e5ba6bb` | 0 | 0 | 46 | Review ignored paths, then retire if reproducible |
| `captains-compass-t3-live` | `feature/300-t3-mcp-live-adapter` | `8451051` | 0 | 3 | 110 | Preserve and review |
| `captains-compass-xrv-live-local` | `feature/316-xrv-ops-live-local` | `ab5f41d` | 0 | 0 | 47 | Review ignored paths, then retire if reproducible |
| `captains-compass-xrv-live-local-closeout` | `docs/316-xrv-ops-live-local-closeout` | `6c4cb66` | 0 | 0 | 46 | Review ignored paths, then retire if reproducible |
| `captains-compass-xrv-ops` | `feature/310-xrv-ops-verified` | `8599d9f` | 0 | 0 | 47 | Review ignored paths, then retire if reproducible |
| `captains-compass-xrv-ops-closeout` | `docs/310-xrv-ops-verified-closeout` | `410cdda` | 0 | 0 | 51 | Review ignored paths, then retire if reproducible |
| `northstar-337` | `fix/337-attempt-discovery-consistency` | `96cb831` | 0 | 3 | 114 | Preserve and review |
| `northstar-344` | `feature/344-experience-routing-reputation` | `ba46102` | 0 | 3 | 112 | Preserve and review |
| `northstar-346` | `fix/346-oversight-test-isolation` | `6badedb` | 0 | 0 | 0 | First retirement batch |
| `northstar-348` | `fix/348-cognitive-e2e-test-isolation` | `8f9aef4` | 0 | 0 | 0 | First retirement batch |
| `northstar-350` | `fix/350-c2-retrieval-fixture-cleanup` | `00bed50` | 0 | 0 | 0 | First retirement batch |
| `northstar-352` | `fix/352-plan-writer-test-isolation` | `85cf3e6` | 0 | 0 | 0 | First retirement batch |
| `northstar-354` | `fix/354-golden-plan-test-isolation` | `6d0b2c3` | 0 | 0 | 0 | First retirement batch |
| `northstar-356` | `fix/356-eval-planning-isolation` | `326ec25` | 0 | 0 | 0 | First retirement batch |
| `northstar-358` | `fix/358-remaining-plan-test-isolation` | `9e4904f` | 0 | 0 | 15 | Review ignored paths, then retire if reproducible |
| `northstar-360` | `fix/360-temporary-test-roots` | `e4efb0f` | 0 | 0 | 47 | Review ignored paths, then retire if reproducible |
| `northstar-c2-retrieval-plan` | `plan/c2-retrieval-fixtures` | `e645e6d` | 1 | 0 | 0 | Preserve and review |
| `northstar-eval-planning-plan` | `plan/eval-planning-isolation` | `94ccd67` | 1 | 0 | 0 | Preserve and review |
| `northstar-golden-plan` | `plan/golden-plan-isolation` | `4089dc1` | 1 | 0 | 0 | Preserve and review |
| `northstar-oversight-test-plan` | `plan/oversight-test-isolation` | `4a0b058` | 1 | 0 | 0 | Preserve and review |
| `northstar-plan-writer-plan` | `plan/plan-writer-test-isolation` | `12b45ce` | 1 | 0 | 0 | Preserve and review |
| `northstar-remaining-plan-writes` | `plan/remaining-plan-writes` | `687566a` | 1 | 0 | 0 | Preserve and review |
| `northstar-residual-plan` | `plan/residual-validation-writes` | `966d517` | 1 | 0 | 0 | Preserve and review |
| `northstar-temporary-roots-plan` | `plan/temporary-test-roots` | `af12f41` | 1 | 0 | 0 | Preserve and review |
| `northstar-transfer-continuity` | `plan/model-transfer-continuity` | `e802ced` | 1 | 0 | 21 | Preserve and review |
