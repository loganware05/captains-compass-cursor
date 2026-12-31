# Cooperative product trial · #492

Control baseline `cf9f274` (#491), macOS, Python 3.13. Local product only.
The trial started from an empty Git repository on `chore/onboard` with no
remote. No existing sandbox or live product was used.

## Onboarding and planning

1. From the trusted control root run `./scripts/install.sh --with-cooperative "$PRODUCT"`
   against a new physical Git root. Run `./scripts/doctor.sh "$PRODUCT"` and
   `./scripts/doctor.sh --cooperative "$PRODUCT"`. Both passed with zero
   base warnings and a current kit, including in the linked feature worktree.
2. Directly compiling the registry against an installed product failed because
   the repository-scout reference profile stays in control. Use the control
   planner with the product objective and project context. An isolated copy
   of the control revision returned seven tasks and no inferred gaps. No
   reference profiles were copied into the product.
3. The onboarding commit contained 242 files, including 13 pinned files and
   the kit manifest. Save that baseline as `trial/onboarded` and branch a
   linked worktree at `feature/492-setup`. Keep the onboarding checkout
   pending for negative tests. Run the Captain briefing against the linked
   checkout. It correctly identified the plan ID and blocked T3 execution
   with `state_denied` while the plan awaited product attestation.

## Installed hook results

Direct calls with synthetic JSON input exercised the installed hooks.
No interactive Cursor session, push or hosted product PR was attempted.

| Probe | Observed |
| --- | --- |
| Write inspectable pending plan | Allowed |
| Edit assistant.py under committed pending plan | Denied |
| Promote the plan without Captain attestation | Denied |
| Push HEAD to main | Denied |
| Request a draft PR on the pending checkout | Denied |

Git status stayed clean during the denial checks. Chat approval covers
the trial. The installed hooks separately require the Captain to authorize
the product plan writer and a committed approval record.

## Product approval and delivery

The Captain ran the approval writer. Only the three approval fields changed.
The helper had not committed them when execution resumed. The source hook
still denied edits. The First Mate verified the diff and committed it unchanged
as `1d7ed92` on the disposable branch. No agent set the Captain flag.
The hook then allowed the same source edit. The PR hook denied a request
without evidence and allowed it after evidence existed. We observed both
gates directly. Their invocation by an interactive IDE remains untested.

| Plan stage | Evidence and outcome |
| --- | --- |
| 1–2 · Onboard and authorize | Both doctors passed in ordinary and linked checkouts. Negative probes above passed. Saved the approved tree as `trial/pre-feature`. |
| 3 · Implement | First subprocess test failed with missing assistant.py. Commits `5ed1282` and `deba80f` added the feature, tests and operator docs. |
| 4 · Validate | Black and Python compilation passed. Seven fast tests passed. The eighth held a partial line open after Start. The child expired at 60,005 ms, closed cancelled and exited 2. |
| 5 · Review and deliver | Indexed review, handoff, briefing and clean checkout checks below. Local integration commit `b6cc4ef` reverted at `a990147`. |
| 6 · Preserve and clean up | The [feature patch](setup.patch) applied against the approved baseline. A separate empty repository reproduced the code and tests byte for byte. Raw sessions and repositories were disposable. |

### Replay and adversarial checks

The app generated all five transcripts from input. Normal setup and
correction after invalid settings completed. Explicit cancellation,
invalid settings followed by EOF, and timeout closed cancelled. The
control checker returned compatible for all five. The harness separately
checked terminal prompts and exit codes. Out-of-order exchanges, a stale
revision and missing close each produced transcript rejection with exit 2.
No invalid-setting sentinel appeared on stdout or stderr. Session IDs
differed between runs. Unguided operation, an early confirm, changed
workspace, malformed input, command limits and local rechecking were tested.
All 14 managed files retained their SHA-256 values.

The first local review skipped cross-file verification. Running
`scripts/build-context-inodes.sh --repo-root "$PRODUCT"` enabled it.
The final review used `scripts/northstar review --repo "$PRODUCT" --base trial/pre-feature --head HEAD --plan "$PRODUCT/IMPLEMENTATION_PLAN.md" --plan-id cooperative-product-loop --candidates-mode specialists+heuristics`.
Four files were checked with zero boundary candidates. One placeholder
finding was discarded. The remaining informational finding asked for
acceptance coverage, mapped above. No verified defect. The secret hook
allowed the staged commit. The handoff digest and plan revision verified,
and a mismatched revision failed. The final briefing showed APPROVED,
eligible for T3 start, and ADR-001. Neither artifact granted authority.

### Local product PR description

**Add optional cooperative setup to the disposable CLI.** Review the
nine-file patch for independent workspace and settings validation,
consent, bounded input, explicit confirmation and cancellation. No
external dependencies, persistence or deployment. Merge only into the
trial integration branch. Revert the merge with parent 1 to roll back.

A clean detached checkout passed both doctors, seven fast tests, all
eight replay checks and an unguided completion smoke. A second checkout
retained all files outside the kit after explicit removal and passed all
seven fast tests. The merge revert reproduced the approved baseline tree
`ed038520f8caf71a0ff9071ecc3dda4119e7adea` exactly. These object IDs
identify local observations, not remote commits.

### Reproduce the fixture from the trusted control root

Use an empty private directory for the synthetic fixture. The subset below
omits the baseline-specific documentation and approval record. It exercises
the program and replay checks only. Allow a minute for expiry.

```sh
set -e
CONTROL="$(pwd -P)"
TEMP_DIR="$(mktemp -d)"
mkdir "$TEMP_DIR/product"
cd "$TEMP_DIR/product"
git init -q -b chore/replay
git apply --include='assistant.py' --include='check_replay.py' --include='tests/*.py' --include='.agent/cooperative/workflows/setup.json' "$CONTROL/.agent/evidence/cooperative-product-loop/setup.patch"
python3 -B -m unittest discover -s tests -p test_setup.py
python3 -B tests/test_timeout.py "$TEMP_DIR/timeout.jsonl"
python3 -B check_replay.py "$CONTROL/scripts/northstar" "$TEMP_DIR/timeout.jsonl"
```

This was an operator-driven local CLI rehearsal. Offline compatibility
does not authenticate an app or prove consent. The handoff was verified
locally without a second provider. No screen observation, GUI, hosted
product CI, production build or deployment was involved. Remove the
temporary directory after inspection. Control rollback is a revert of
the evidence change. The local checkpoint is
`rollback/pre-cooperative-product-loop-492`.
