# DeskDive macOS exclusion diagnostics (#481)

**Hold the live pilot.** The initial reproduction patch adds a test only. It cannot
authorize capture. Keep the six exclusions, Guide mode, disabled speech and
brain, and zero spend. Never grant T3 or Terminal extra privileges.

## Reproduce without reading pixels

Use a private build directory, macOS arm64, Xcode and an isolated Rust toolchain
(tested with Rust 1.101.0). Set NS to the absolute NorthStar worktree path.
Use a clean checkout of https://github.com/lymvista/DeskDive at tag v0.5.2.
Check the source and locked build before applying the diagnostic.

```sh
set -e
test "$(git rev-parse HEAD)" = 629a2292328dca6d7052e32d193662d581e40d87
P="$NS/patches/deskdive/v0.5.2"
export CARGO_PROFILE_DEV_DEBUG=0
cargo fetch --locked --target aarch64-apple-darwin
cargo build --frozen
git apply --check "$P/reproduce.patch"
git apply "$P/reproduce.patch"
cargo fmt --check
cargo clippy --frozen --lib --tests
cargo test --frozen --lib coverage_uses_native_ids_for_every_intersecting_window
cargo test --frozen --lib capture_fixture
cargo test --frozen --lib northstar_reproduce_unknown_window -- --ignored --nocapture
```

Run the last test only on an affected single-display login session. It reads
Quartz geometry and bundle identity, then exercises the stock classifier.
Passing means an unidentified window reproduced the denial. It does not prove
that any such window is safe. The test makes no change to the installed policy.

## Test whether native filtering is even possible

Build the helper outside both repositories in a private directory. Set PROBE
to its absolute executable path ending in FilterProbe.

```sh
swiftc -warnings-as-errors -parse-as-library "$P/FilterProbe.swift" -o "$PROBE"
python3 -B "$P/probe.py" "$PROBE"
```

The Captain must grant only the helper Screen Recording to query the native
window list. Close Settings before testing. Revoke the grant immediately after.
The temporary login job blocks outbound IP and unloads on exit. It requests
window metadata only. It does not call a frame capture API.

Exit 2 means the initial owner set was unexpected, 3 means missing permission,
4 means unstable IDs or display count, 5 means missing native filter targets,
and 6 means the list was unavailable. Exit 0 indicates two matching IDs only.
ID equality does not establish process continuity, geometry, pixel masking or
filter enforcement. Never use this probe as an authorization decision.

## Rollback

Remove the helper grant in Privacy & Security. Check for residual jobs with
`launchctl list | grep local.northstar.probe`. If interrupted, boot out only
the specific probe label from the current GUI domain. Reverse the test addition
with `git apply -R "$P/reproduce.patch"` from the isolated source checkout.
The stock installation, its permissions and its evidence remain separate.
NorthStar rollback tag is `rollback/pre-deskdive-macos-481`.

## Isolated Guide candidate

Use a second pristine checkout of the exact release above. The reproduction
patch is a separate experiment. Do not stack the patches. Keep the stock
installation and its grants separate. Use a private, newly created directory
for CANDIDATE and the same P, NS and Rust environment as above.

```sh
set -e
umask 077
test "$(git rev-parse HEAD)" = 629a2292328dca6d7052e32d193662d581e40d87
git apply --check "$P/guide.patch"
git apply "$P/guide.patch"
(cd "$NS" && ./scripts/northstar deskdive policy --task-kind guide --native) | cmp - src/guide.toml
cargo fmt --check
cargo build --frozen
cargo clippy --frozen --lib --bin deskdive --tests
cargo test --frozen --lib desktop::macos::screen::tests
clang -fobjc-arc -Wall -Werror -I src/desktop/macos -framework Security \
  -framework ScreenCaptureKit -framework AppKit -framework CoreGraphics \
  "$P/SurfaceTests.m" -o "$CANDIDATE/SurfaceTests"
"$CANDIDATE/SurfaceTests"
binary="$CANDIDATE/DeskDiveGuide"
install -m 700 target/debug/deskdive "$binary"
codesign -f -s - --identifier local.northstar.DeskDiveGuide481 "$binary"
codesign --verify --strict "$binary"
shasum -a 256 "$binary"
```

The candidate is locally ad hoc signed. Record and independently compare
the digest of that build before supplying it as DIGEST. The release checksum
cannot validate a custom build. Never register this executable with an MCP
host. It only accepts doctor and self-check with JSON output. Both use a
compiled copy of the Guide policy. No recording, IPC server or interactive
run command is available from the candidate CLI.

The single built-in 2× display must have a visible top menu and a stable
window set. Unknown windows are denied except for the exact menu and
below-desktop pair owned by the verified system process. The pilot checks
the live Apple signing requirement, executable path, effective UID, PID,
process birth time, display, geometry and layers. It requests fresh native
window filters in addition to the HUD exclusions and rejects incomplete
coverage. It rechecks the proof before returning pixels and blacks out the
menu strip at native resolution before scaling. The stream, warm filter
cache and Quartz fallback are unavailable on this path. Extra anonymous
cursor or overlay windows can still cause a deliberate refusal. A before
and after check cannot prove that a transient window never appeared.

In an isolated login session containing only synthetic data, the Captain
must grant Screen Recording and Accessibility to DeskDiveGuide alone.
Close Settings. Run each trial through the temporary login job.

```sh
python3 -B "$P/trial.py" "$binary" "$DIGEST" doctor
python3 -B "$P/trial.py" "$binary" "$DIGEST" self-check
```

Require both commands to pass on three consecutive trials. The runner
checks the actual Desktop and HUD results as well as the exit codes. Stop
on any unexpected failure. For a negative test use a nonsensitive Settings
window in the isolated account. Require Desktop refusal with both grants
still present, then close Settings and verify recovery. Do not use real
vaults. This is separate from the stock scorecard and does not prove
Confirm, double-Esc or telemetry behavior.

For rollback, unload any residual local.northstar.guide job by its exact
label, revoke only the new grants, and retire the isolated build. No service
is installed at login. Check the original file hashes against the private
pre-test manifest. Never replace the release executable with this build.

## Revision 2 diagnostic build

This stage attributes failures. It grants no exception for cursor windows.
Use a fresh source checkout, the pinned commit and private build environment
above. Apply guide.patch and then diagnostics.patch. Do not apply reproduce.patch.
Use a new empty directory for REV2. Keep the previous binaries unchanged.

```sh
set -e
umask 077
test "$(git rev-parse HEAD)" = 629a2292328dca6d7052e32d193662d581e40d87
git apply "$P/guide.patch"
git apply "$P/diagnostics.patch"
cargo fmt --check
cargo build --frozen
cargo test --frozen --lib desktop::macos::screen::tests
cargo clippy --frozen --lib --bin deskdive --tests
python3 -B "$P/test_trial.py"
for name in SurfaceTests CursorDiagnosticTests; do
  clang -fobjc-arc -Wall -Werror -I src/desktop/macos -framework Security \
    -framework ScreenCaptureKit -framework AppKit -framework CoreGraphics \
    "$P/$name.m" -o "$REV2/$name"
  "$REV2/$name"
done
binary="$REV2/GuideProbe481"
install -m 700 target/debug/deskdive "$binary"
codesign -f -s - --identifier local.northstar.GuideProbe481 "$binary"
codesign --verify --strict "$binary"
shasum -a 256 "$binary"
```

Review and record the new binary digest as DIGEST. The Captain controls
Screen Recording and Accessibility for this separate executable. Use only
synthetic data. Close Settings, then run the temporary login job with
`python3 -B "$P/trial.py" "$binary" "$DIGEST" doctor`. Stop on refusal.
An ordinary desktop check can request local pixels if the baseline passes.
An additional cursor-layer surface still blocks frame delivery.

The phase distinguishes initial coverage, pre-capture, native filter or
capture, frame geometry, post-capture, frame validation and final coverage.
The runner prints allowlisted categories and discards other details.

| Reason | Interpretation |
| --- | --- |
| excluded_app | An excluded application intersects the display. |
| metadata | A required display, base-pair or window check failed. |
| other_overlay / mixed_overlays | An unrelated unidentified surface is present. Stop. |
| cursor_ambiguous | The cursor-layer ID set is unsupported or duplicated. |
| cursor_unavailable | The metadata comparison could not complete. |
| cursor_unmatched | Native enumeration did not match each observed ID exactly once. |
| cursor_listed | The observed IDs matched once each. Identity and geometry still need proof. |

The second enumeration is asynchronous. A transient window may have already
changed. No result here authorizes accepting or retrying a frame. Revoke the
diagnostic grants when finished. Use the existing cleanup steps and preserve
the private hashes. The revision 1 rollback tag is
`rollback/pre-deskdive-cursor-481` at 094ec3c.
