# Optional cooperative onboarding validation · #490 · 2026-12-31

Local macOS, Python 3.13, disposable Git roots and linked worktrees.
No real product installs, GUI sessions, permission changes or deployments.
The base rollback checkpoint is `rollback/pre-cooperative-onboarding-490`
at `f28fd61`. See [operator instructions](../../../docs/PRODUCT_ONBOARDING.md#optional-cooperative-guidance)
for verified removal and recovery.

## Reproduce from the trusted control worktree

```sh
python3 -B -m unittest discover -s tests/orchestrator -p 'test_cooperative_onboarding.py'
python3 -B -m unittest discover -s tests/orchestrator -p 'test_deskdive*.py'
python3 -B -m unittest discover -s tests/orchestrator -p 'test_m34_c1_single_launcher_ux.py'
./scripts/doctor.sh
bash tests/run.sh
```

- Ten onboarding tests passed. Clean-copy conformance passed seven checks.
  Both example transcripts returned compatible through the trusted CLI.
  All thirteen SHA-256 pins matched the committed source blobs.
- All 27 DeskDive and six launcher tests passed. Control doctor reported
  zero errors and warnings. Bash syntax and Black checks passed.
- The first background run timed out waiting for the quota watcher's
  SIGINT handling. All thirteen provider monitoring tests passed alone.
  The foreground rerun passed all 150 checks. The nested Python suite
  ran 1,498 tests with 11 skips and no failures.

## Adversarial and rollback review

- A default install and update left the kit absent. Update and purge
  preserved a modified kit and an independent product workflow. Kit-only
  removal after base uninstall succeeded for a restored kit.
- Compared contents, inodes and modification times for unchanged files.
  Rejected unrecognized directories, extra files, unsupported revisions,
  forged metadata, hard links, symbolic links and FIFOs. A mismatched
  source stopped combined onboarding before the base marker appeared.
- A competing lock and stale transaction blocked mutation. A simulated
  swap failure restored the synthetic prior release. A simulated optional
  failure after base installation reported partial success and the
  kit-only retry succeeded. The only real release is the initial pin.
- The lock coordinates cooperating commands. It cannot prevent an
  unrelated writer from racing filesystem operations. Use a quiet
  checkout. Inspect interrupted transactions manually and preserve
  unknown files. There is no automatic crash recovery or runtime trust.
