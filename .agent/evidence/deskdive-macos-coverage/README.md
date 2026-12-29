# macOS 26.5 arm64 diagnostic evidence for #481

2026-12-29. Stock login doctor granted capture and Accessibility but failed
Desktop. Self-check exited 4. The unmodified source built offline after locked
dependency fetch. Source commit 629a2292328dca6d7052e32d193662d581e40d87.
Cargo.lock SHA-256 9e231ec9fd58bdb49a9ae6835a03ed02a7c74d35dbdccb4676a3ab5be6756c06.
Local unmodified debug build SHA-256 27a1f7525cff79427e3602348ebdd06833fc8c33e928740e43a8dbd361252c57.
The release binary, launcher, login helper, policy and evidence matched their
private pre-test hashes. No release evidence is attributed to a local build.

One stock classifier test, four capture fixtures and the added metadata
reproduction test passed. The latter classified three intersecting windows
without bundle identity as uncertain. The count varied between two and three
during discovery. A dynamic Apple WindowServer signature check succeeded,
but the helper correctly rejected the unexpected third window. Neither a
fixed window count nor an Apple signature establishes safe pixels.

NorthStar adapter and pilot suites passed 20 tests. No live capture exception,
filter proof, permission inheritance or scorecard advancement is claimed.

Cargo fmt and Clippy passed. The test patch applies cleanly to a pristine
copy and reproduces the tested source byte for byte. The Swift metadata
probe compiled with warnings treated as errors. No login job remained.
