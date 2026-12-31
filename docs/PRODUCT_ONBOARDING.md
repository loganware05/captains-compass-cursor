# Product Repository Onboarding

Install **NorthStar** (Captain's Compass compatibility alias) into a **product**
repository after validating the workflow in a disposable sandbox.

Control repository: https://github.com/loganware05/captains-compass-cursor  
Docs index: [`INDEX.md`](INDEX.md)  
Current control version: see root `VERSION` in the control repo (recorded in the
product as `.agent/COMPASS_VERSION` after install).

Do not install into critical production repos until sandbox validation has passed.
See [`SANDBOX_VALIDATION.md`](SANDBOX_VALIDATION.md).

## What install does (and does not)

| Installs into product | Stays in control repo only |
|---|---|
| `.cursor/` rules, Skills, agents, hooks | `scripts/northstar` and all control CLIs |
| Root memory templates (if missing) | `orchestrator/`, doctor, Learning Loop runners |
| `.agent/` layout + `COMPASS_VERSION` | Repair / precision / outcomes implementation scripts |

Run Learning Loop and Code Reviewer commands **from the control repo**, pointing
`--repo` at the product or sandbox checkout:

```bash
/path/to/captains-compass-cursor/scripts/northstar help
/path/to/captains-compass-cursor/scripts/northstar review --repo /path/to/product
```

## Prerequisites

- Git and Bash
- A local clone of this control repository (or a release checkout)
- Cursor IDE for day-to-day agent work
- Optional: authenticated `gh` for issues and pull requests

```bash
# From the control repo
./scripts/doctor.sh
./scripts/northstar help
```

## Optional cooperative guidance

Skip this step unless the Captain wants to design guided tasks inside an
application the product team controls. The offline [starter kit](../examples/cooperative-guidance/README.md)
includes a workflow contract, checker and synthetic examples. The product
still implements its own UI, consent, cancellation, identity and completion
checks. Installation grants no trust, permissions or approval authority.
It starts no sessions and registers no applications.

Use a trusted NorthStar Git checkout, Python 3.10+ on macOS or Linux, and
a physical product Git root (including a linked product worktree). Run
from the control root on a quiet checkout. Avoid symlink components, use
`pwd -P` when needed and keep other writers out during installation.

```bash
PRODUCT="/absolute/physical/path/to/my product"

# For Path A or B, replace the ordinary install command with this one
./scripts/install.sh --with-cooperative "$PRODUCT"

# OR, for an installed product, add or refresh just the kit
./scripts/install.sh --cooperative-only "$PRODUCT"

# Inspect without running any product scripts
./scripts/doctor.sh --cooperative "$PRODUCT"
```

Only `current` exits zero. An `absent` kit is fine for ordinary onboarding.
Use the kit-only command for an absent or reviewed older (`outdated`) kit.
For `changed`, `unsupported`, or an interrupted `.northstar-*` transaction,
preserve the files for review. Compare with version control and restore
only reviewed originals before retrying. A newer release requires a
control checkout that recognizes it. The helper verifies exact contents
against [pinned releases](../scripts/cooperative-kit.json). It rejects
mixed options, including `--force`. If the base installed but publication
failed, resolve the reported issue and retry with `--cooperative-only`.

### Start a product workflow

Leave the managed `.agent/cooperative/kit/` unchanged. In a reviewed checkout,
copy the sample once to a **new** product-owned directory. The subshell
stops if the directory already exists. Edit only your copies, use synthetic
inputs and run the trusted control checker again after changes.

```bash
(
  set -e
  home="$PRODUCT/.agent/cooperative"
  mkdir "$home/workflows"
  cp "$home/kit/setup.json" "$home/kit/setup.jsonl" "$home/workflows/"
  ./scripts/northstar deskdive cooperative check "$home/workflows/setup.json" \
    --transcript "$home/workflows/setup.jsonl"
)
```

Expect `compatible`. This checks the supplied data only. Never execute
unreviewed product code. For CI, copy the reviewed kit alone into a clean
temporary directory, then run these commands from inside that copy.

```bash
python3 -I -B -S conformance.py
python3 -I -B -S contract.py setup.json --transcript setup.jsonl
python3 -I -B -S contract.py practice.json --transcript practice.jsonl
```

### Opt out or roll back

Ordinary install, update and uninstall (even with `--purge-docs`) leave the
kit and workflows alone. To remove a verified kit, preferably before base
uninstallation, run the following from the control root. It also works
after base removal and preserves product workflows.

```bash
./scripts/uninstall.sh --yes --cooperative-only "$PRODUCT"
```

## Path A — New project

Generate or create the product repository first, then install NorthStar.

```bash
git clone git@github.com:<org>/<new-project>.git
cd <new-project>

# Optional: start on an install branch before the first merge
git checkout -b chore/install-northstar

/path/to/captains-compass-cursor/scripts/install.sh "$(pwd)"

git add .
git commit -m "chore(workflow): install NorthStar"
git push -u origin chore/install-northstar
# Open a PR, review, and merge
```

After merge:

1. Open the repository alone in Cursor.
2. Paste **Prompt 2** from [`AGENT_INSTALL_PROMPT.md`](AGENT_INSTALL_PROMPT.md) so the First Mate interviews you and fills `PROJECT_CONTEXT.md`.
3. Ask the First Mate to follow `AGENTS.md` for the next change.
4. Expect `IMPLEMENTATION_PLAN.md` to reach **AWAITING APPROVAL** before product code changes.

## Path B — Existing project

Always install through a dedicated branch and pull request.

```bash
cd existing-project
git checkout -b chore/install-northstar

/path/to/captains-compass-cursor/scripts/install.sh "$(pwd)"

git add .
git commit -m "chore(workflow): install NorthStar"
git push -u origin chore/install-northstar
```

Review the PR carefully:

- `.cursor/` rules, Skills, agents, hooks
- Root memory templates (`AGENTS.md`, `PROJECT_CONTEXT.md`, …) — only created if missing
- `.agent/COMPASS_VERSION` and `.agent/evidence/`
- Optional `docs/INDEX.md` (operator map) when newly added

Merge only after the Captain is satisfied.

## Update an existing install

From the control repo (does **not** overwrite existing product memory docs):

```bash
/path/to/captains-compass-cursor/scripts/update.sh /path/to/product-repo
```

Details: [`UPGRADING.md`](UPGRADING.md).

## Uninstall

Removes Compass/NorthStar control files; preserves product memory docs by default:

```bash
/path/to/captains-compass-cursor/scripts/uninstall.sh --yes /path/to/product-repo
```

## Verify

```bash
/path/to/captains-compass-cursor/scripts/doctor.sh /path/to/product-repo
```

Doctor reads `.agent/COMPASS_VERSION` in product repos (there is no product `VERSION` file).

## What gets installed

| Asset | Behavior on re-install / update |
|---|---|
| `.cursor/rules`, `skills`, `agents`, hooks | Refreshed |
| Doc templates at repo root | Created if missing; **not** overwritten |
| `docs/INDEX.md` (product-scoped operator map) | Created if missing from `templates/docs/INDEX.md`; **not** overwritten |
| `.agent/COMPASS_VERSION` | Updated to the control-repo version |
| Control-repo `scripts/` | **Not** copied into the product repo — run them from the control repo |

## From product planning to review

Run these commands from the trusted NorthStar control checkout. Set
`PRODUCT` to the physical root of an installed product or its linked worktree.
Use a dedicated feature branch and keep the checkout quiet during approval.

### Plan with the product's context

```sh
./scripts/capability-plan.sh --repo "$PRODUCT" --plan-id setup-1 "Guide initial setup"
```

NorthStar reads the product's regular UTF-8 `PROJECT_CONTEXT.md` (up to
256 KiB) and uses trusted control profiles in a private workspace. Review
the three artifacts under `.agent/plans/setup-1/`. Use a new ID on each
run. The planner refuses existing destinations. Incorporate the relevant
sections into the product's root `IMPLEMENTATION_PLAN.md`. Give it one
Plan ID, one pending Status (DRAFT or AWAITING APPROVAL), Approved by and
Approval date fields. Review and commit the draft and intended planning
artifacts so that the checkout is clean. Planning alone grants no authority.

### Captain-only approval and commit

Use a trusted checkout with reviewed Git hooks and working Git identity
and signing settings. Inspect the pending plan and obtain its revision.

```sh
git -C "$PRODUCT" --no-pager show HEAD:IMPLEMENTATION_PLAN.md
REV=$(shasum -a 256 "$PRODUCT/IMPLEMENTATION_PLAN.md" | cut -c1-16)
printf '%s\n' "$REV"
```

Keep that revision fixed after review. Only the Captain runs the following
command. Never export the Captain flag for an agent or shared session.

```sh
COMPASS_CAPTAIN_APPROVE=1 ./scripts/northstar ui approve --enable-gates \
  --repo "$PRODUCT" --commit --expected-revision "$REV"
```

The command requires the tracked file to match HEAD and the reviewed
revision. It refuses protected or detached branches, unrelated edits and
in-progress operations. It commits only the plan and verifies the branch,
parent, changed paths and approved contents before reporting the commit.
It never pushes. Without `--commit`, the existing writer only edits the file.

If a hook rejects the commit, read the reported HEAD and inspect
`git status` and `git diff` in the product. When the original pending plan
was restored, resolve the Git problem and retry the reviewed revision.
If HEAD moved or edits remain, inspect the commit and the plan before
taking any further action. Never force a retry or bypass Git hooks.

### Review the committed feature

Set `BASE` to the approved pre-feature commit. After committing the feature,
run the local reviewer.

```sh
./scripts/northstar review --repo "$PRODUCT" --base "$BASE" --head HEAD
```

The boundary check builds a temporary index of Python and TypeScript sources
from the selected Git commit. It leaves product indexes untouched and reports
the revision, checked paths and gaps. Other review stages can still use
working checkout context. Review `boundary.coverage` alongside findings.
`incomplete` includes unverified diff-file inputs and missing sources.
`no-indexable-changes` means no supported source changed. Preparation errors
fail the command. The explicit `--no-boundary-check` option skips this layer.
Evidence remains local under `.agent/evidence/code-review/` by default.

## Next steps after install

1. Customize `PROJECT_CONTEXT.md`, `TESTING.md`, and `DECISIONS.md`.
2. Use the approval gate for every product-behavior change.
3. Store evidence under `.agent/evidence/` before opening PRs (PR evidence hook).
4. Prefer `northstar …` from the control repo for skills / review / outcomes / repair / precision.

### Agent-ready prompts

For copy-paste Cursor agent instructions (install + activate / fill `PROJECT_CONTEXT.md`), see [`AGENT_INSTALL_PROMPT.md`](AGENT_INSTALL_PROMPT.md).

Recommended sequence: install (Prompt 1) → open the product repo alone → activate with Prompt 2 so the First Mate interviews the Captain and fills project memory before the first feature plan.
