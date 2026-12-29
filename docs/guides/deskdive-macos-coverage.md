# DeskDive macOS exclusion diagnostics (#481)

**Hold the live pilot.** This diagnostic patch adds a test only. It cannot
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
