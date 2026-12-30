# DeskDive window Guide on macOS

Use the NorthStar checkout containing #483 on Apple Silicon macOS 15.2 or
later. This workflow is opt-in. The original DeskDive commands, MCP config
and pilot scoring remain separate. Neither display experiment is enabled.

## Check the installation

```sh
./scripts/northstar deskdive window status
./scripts/northstar deskdive window doctor
./scripts/northstar deskdive window self-check
```

Status verifies the fixture executable offline. It does not test TCC.
`guide_present` reports file presence only. The other commands briefly
activate a signed synthetic target. Expect one accepted frame for doctor,
two and a visible panel for self-check. Exit 2 means rejected or failed.
Results use version 1. Check stage, reason and counts before interpreting
success. No CLI option accepts a path, bundle, prompt or window ID.

## Build and review

Follow [the pilot build](deskdive-macos-coverage.md) from clean pinned
source. Keep the reviewed fixture and its two bundles together. For a
separate Guide build, apply the additional patch **after** window.patch
in a fresh source tree. Use an empty private Cargo target and the pilot
toolchain, frozen dependencies and policy comparison.

```sh
P="$NS/patches/deskdive/v0.5.2/window"
git apply --check "$P/guide/policy.patch"
git apply "$P/guide/policy.patch"
cargo fmt --check
cargo rustc --frozen --lib --crate-type staticlib
cargo test --frozen --lib window_pilot
cargo clippy --frozen --lib --tests
bash "$P/guide/build.sh" "$OUT" test
"$OUT/GuideTests"
bash "$P/guide/build.sh" "$OUT"
shasum -a 256 "$OUT/TextGuide483"
```

Use a physical absolute output path with mode 0700. Keep the reviewed
install in `~/.local/share/northstar-deskdive-481/window-pilot`. Its parent
and the install directory must be owner-only, executables 0700, private
`reviewed.json` 0600. The manifest maps `WindowGuide481` to the independently
reviewed lowercase SHA-256 of that local executable. Add `TextGuide483`
only for an isolated trial after independently reviewing that build and
account. Never repin a changed binary automatically. Ad hoc signatures and
a private manifest assume a trusted account and host. They cannot defend
against another process controlling that account. The sandbox denies direct
outbound IP sockets. It does not isolate every local IPC service.

## Isolated exercise only

The live trial is pending. Use a dedicated disposable standard macOS
account named `nswindowtest` without user documents, cloud sync or personal
accounts. Verify that isolation manually before installing Guide. The name
check alone cannot establish it. Grant Screen Recording to the fixture.
The Guide requires its own Screen Recording and Accessibility grants for
single-window sampling, metadata and keyboard monitoring. Verify the
responsible helper in System Settings. Stop if a host-wide grant would be
needed. Never grant a terminal or IDE access for this exercise.

1. Use one display and one English-language Apple TextEdit instance.
   Close other documents and sheets. Create a blank, unsaved plain-text
   document named Untitled. Confirm plain-text mode manually. Leave space
   for the panel at top left.
2. Run `./scripts/northstar deskdive window guide --exercise textedit`.
   The CLI checks isolation and pins, repeats the fixture self-check and
   starts a separate temporary job. Focus the empty document when prompted.
3. Press Escape twice within 350 ms to test the stop route before Start.
   The first pair enables Start. After that, double Escape or Stop ends
   Guide. Start confirms this single target. Wait for the typing prompt.
4. Type NORTHSTAR without Return and select all nine characters. Confirm
   completion using the button or Control-Option-Command-G, which also
   activates Start. Only selection length, visible change and your
   confirmation are checked. No text is read for spelling verification.
5. Discard the document manually. Guide leaves TextEdit open. Check the
   result and verify no lingering job with
   `launchctl list | grep local.northstar.window`.

Stop on ambiguity, inaccessible controls or unsupported metadata. Never
work around a refusal by selecting a display. On permission loss, stop,
review the helper grants and rerun the synthetic checks. A session expires
within 60 seconds. On abrupt launcher death the helper checks the launcher
PID and exits. Inspect any residual job before removing only that exact
label with `launchctl bootout "gui/$(id -u)/$LABEL"`.

## Rollback

Stop the session. Revoke only the new helper grants, remove its entry
from the private manifest and remove the new helper. Preserve the fixture
and its original grants. Revert the integration commit using the pilot
checkpoint `rollback/pre-window-guide-483` for comparison. Recheck stock
policy and pilot diagnostics. Keep all hashes and launch files local.

## Selection diagnostics

After a rebuild, refresh the test account's exact TextGuide483 entry in
both permission panes if a stale ad hoc signature blocks preflight. Remove
that entry with the minus button and add the reviewed file again. Leave
the fixture and unrelated entries alone.

Only one on-screen TextEdit surface may be selected. Off-screen surfaces
cannot be candidates. Accessibility must independently expose exactly one
window whose bounds match the candidate and whose editor has focus.
These checks repeat after every sample. The previous build reported
`window_hidden_extra` when one visible surface had hidden siblings.

- `window_multiple` or `ax_windows` means the single-window requirement
  failed. Close other documents, including minimized ones.
- Earlier builds reported `ax_binding` for either editor ownership or
  window geometry. Current builds distinguish `ax_bounds_unreadable`,
  `ax_bounds_mismatch`, `ax_owner_unreadable` and `ax_owner_mismatch`.
- `window_title`, `ax_document_saved` and `ax_document_unknown` stop the
  trial when an unsaved Untitled document cannot be verified.
- `ax_not_empty`, `ax_length` and `ax_range` indicate failed checks of
  document length or selection metadata. Never paste document contents
  into a report.

Wait for **Document ready** before pressing Escape twice. After Start,
wait for the typing prompt. Select all nine letters with Command-A.
The panel indicates when Confirm completion becomes available.

## Testing the first frame

The screenshot path rejected the first live sample with
`frame_attachments`. This means the sample lacked exactly one usable
attachment dictionary. No pixels from that request were accepted. There
is no automatic retry or display fallback.

For a separate attended trial, discard the previous sample without saving
and create one new empty Untitled plain-text document. Focus it after
the fixture closes. Leave **Use one-frame stream** checked (the default) before Start. The
choice locks at Start. Each request uses the same single-window filter
and inspects only the first stream sample. The stream must stop before
the result can be delivered. Both paths require fresh timestamps, complete
status, valid image dimensions and readable BGRA pixels. The local activity
digest excludes row padding.

Leave the document blank until the panel explicitly asks you to type.
Typing early triggers `ax_not_empty`. After typing NORTHSTAR, press
Command-A. **Confirm completion** replaces Start in the existing floating
panel. It becomes available after two accepted samples, visible change
and selection of all nine characters. Control-Option-Command-G also
confirms when enabled. A closed panel means the trial ended. Check the
redacted result in Terminal before doing anything else.

## Sampling while typing

Guide requests an empty baseline after Start. It continues to check the
window binding, focus, document metadata and permissions while you type.
It requests the second and final frame only after all nine characters
are selected. Keep that selection until you confirm. Both samples must
be validated and the visible pixels must differ. The session deadline
remains 60 seconds from helper launch.

For each one-frame stream, delivery waits for both startup and sample
callbacks, then successful shutdown. The frame freshness limit is one
second. Shutdown has a separate three-second deadline. A stop error or
timeout discards the result and ends the trial.

After each stream stops, the hardened build takes a full inventory
immediately and four more times with a 100 ms pause between checks.
Each observation checks the target binding, window inventory, protected
overlaps, focus, process identity and accessible document. An observed
mismatch ends the trial immediately, even if a later check would pass.
No additional frames are requested during verification. This is discrete
sampling. A surface that appears and disappears entirely between checks
may go undetected. The single-window capture filter remains mandatory.

Guide success requires exactly two requested and accepted frames and
explicit confirmation. Any other successful count is invalid. A missing
or empty output file produces `missing_report`. A reported terminating
signal produces `helper_signaled`.

The launcher checks the exact private plist path before unloading a job
and checks for absence afterward. If cleanup cannot be verified, the
result is `cleanup_failed`, even when the session itself succeeded.
`session_reason` preserves the underlying outcome. Stop testing and inspect
the exact launchd job before manual cleanup. Never remove a job based on
a matching name prefix alone.

The previously provisioned build has the older inventory schedule and
launcher. Rebuild and verify the changed helper and adapter before using
the new behavior in a live trial. Keep the installed copy separate until
the new build is reviewed and ready for supervised retesting.

On the provisioned test account, use Stream Trial.command for another
attended run of the unchanged signed build. Test Guide.command includes
the permission refresh steps for a changed binary. The successful result
is a Guide record with reason ok, requested 2, accepted 2 and confirmed
true. Terminal prints Confirmed. Discard the disposable document without
saving. Do not treat a Terminal session-save message as confirmation.
