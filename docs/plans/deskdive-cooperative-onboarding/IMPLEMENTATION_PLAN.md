# Optional cooperative guidance during product onboarding

Approved by Captain · #490 · 2026-12-31 · plan ID `deskdive-cooperative-onboarding`

## Outcome

Give the Captain a choice during onboarding. A normal NorthStar install
keeps its existing behavior. Opting in provisions the reviewed offline
[cooperative kit](../../../examples/cooperative-guidance/README.md)
and shows how to validate a product workflow. The product application
remains responsible for its own predicates, consent UI and identity.
Installing a kit grants no runtime trust or approval authority.

## Commands and ownership

Run from a trusted control checkout against an explicit Git checkout root.

| Intent | Command |
| --- | --- |
| New onboarding with the kit | `./scripts/install.sh --with-cooperative PRODUCT` |
| Add or refresh only the kit | `./scripts/install.sh --cooperative-only PRODUCT` |
| Inspect the kit without writing | `./scripts/doctor.sh --cooperative PRODUCT` |
| Remove only an unchanged managed kit | `./scripts/uninstall.sh --yes --cooperative-only PRODUCT` |

- Use a dedicated managed directory at `.agent/cooperative/kit/`.
  Keep product-owned descriptors and synthetic transcripts outside it,
  for example in `.agent/cooperative/workflows/`. Provide a copy-once
  example and a validation command in the onboarding instructions.
  Never infer a real application identity from a path or repository name.
- Default install, update and uninstall must never implicitly provision,
  refresh or delete the optional kit. In particular, update.sh delegates
  to install.sh --force. Force applies only to the existing base workflow.
  Preserve the kit and product workflows even with --purge-docs. Explain
  explicit removal before base uninstallation.
- Kit-only operations require a valid existing NorthStar installation for
  addition or refresh. Removal must still work after base uninstall.
  Reject ambiguous flag combinations and missing or extra targets.
  No Python dependency for ordinary installation. Opt-in operations use
  isolated standard-library Python on supported POSIX hosts.

## Implementation sequence after approval

1. Open a follow-up to #488. Prepare a dedicated worktree, feature branch
   and rollback checkpoint from f28fd61. Stack the draft PR on #489.
   Limit edits to installer, doctor and uninstall integration, scoped helper and
   tests, onboarding documentation, help, plan and evidence. No real
   product writes. Use only disposable repositories and worktrees.
2. Add opt-in parsing and a shared control-side helper. Validate the Git
   root, reject self-install including linked control worktrees, and
   preflight optional source and destination before base mutation. Refuse
   symlinks, unsafe ancestors, hard-linked or nonregular files and
   unrecognized destinations. Never run code from the target. Use a fixed
   allowlist of kit files. Exclude caches, local edits outside that list,
   native binaries, secrets and the control orchestrator.
3. Record kit format, source revision and file digests in an ownership
   manifest. Verify against trusted control-side release data before
   replacing or removing files. A product-side manifest alone cannot
   authorize deletion. Treat an identical install as a no-op. Refuse
   drift, extra files, forged metadata, unsupported revisions and
   downgrades, including with --force. Stage privately on the same
   filesystem, verify before publication, restore on managed swap failure
   and avoid deleting unowned files. Report partial base installation
   honestly if base installation succeeded but optional publication failed.
4. Provide read-only status for absent, current, changed and unsupported
   kits. Dispatch the explicit doctor flag before general checks so it
   cannot invoke target scripts. Keep ordinary doctor behavior unchanged.
   Show next steps and document trusted checker use, clean-copy CI,
   review before executing vendored code, refresh, opt-out and rollback
   in the [onboarding guide](../../PRODUCT_ONBOARDING.md), relevant
   install prompts and CLI help. Ask about the capability only as an
   optional choice. No prompts in unattended scripts.
5. Rehearse fresh opt-in, existing kit-only adoption, idempotence, update,
   removal and recovery. Validate both example workflows from a clean
   copy and exercise the trusted control CLI against synthetic product
   inputs. Review the final diff, record aggregate evidence and prepare
   the dependent draft PR.

## Acceptance and rollback

Run tests/run.sh and focused installer and DeskDive regressions. Cover
paths with spaces, linked worktrees, self and subdirectory refusal, bad
flags, no opt-in, missing prerequisites, concurrent or interrupted writes,
unsafe paths, forged manifests and preservation of all product-owned
files. Compare before/after snapshots for kit-only operations. Check
help, exit codes, noninteractive behavior and file cleanup. No GUI,
screen capture, permission changes, auto-registration, Git commits in
real products or changes to signed practice or live capture paths.

Rollback by removing the verified unchanged managed kit explicitly,
leaving product workflows intact, then reverting this phase's commits.
If drift is detected, preserve the directory for review. Do not use
blanket recursive deletion as a fallback.

## Autonomy budget

Approved limits are eight implementation and validation iterations, five failed
cycles, 75 active minutes and $0 incremental spend. Track each cycle in
.agent/budgets/deskdive-cooperative-onboarding.md. Stop at the first
limit, destructive action, scope expansion or unresolved high safety
risk and write .agent/evidence/deskdive-cooperative-onboarding/BUDGET_STOP_REPORT.md.

## Outcome

Implemented in the dedicated #490 worktree based on #489. See the
[validation and rollback review](../../../.agent/evidence/deskdive-cooperative-onboarding/README.md).
The capability stays opt-in. No real products were modified.
