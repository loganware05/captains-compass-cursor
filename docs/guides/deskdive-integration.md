# DeskDive v0.5.2 with NorthStar

Use the Python module from the repository root. It never downloads, installs,
registers a server, or grants desktop permissions. CI uses injected diagnostics.
Live macOS permission, MCP, Confirm, stop and takeover checks remain pending.

## Verify before extracting

Manually obtain the target archive and `SHA256SUMS` from the
[pinned release](https://github.com/lymvista/DeskDive/releases/tag/v0.5.2).
Compare the matching entry with both digests printed below. Stop on any
discrepancy or nonzero exit. The default is Apple silicon.

```sh
adapter=orchestrator.integrations.deskdive.cli
python3 -B -m "$adapter" verify --artifact deskdive-aarch64-apple-darwin.tar.gz --json
```

Use `--target` with the archive's target triple for Intel macOS, GNU Linux
(arm64 or x86_64), or Windows x86_64 (ZIP). Verify on a POSIX host supporting
descriptor-relative opens. Use real paths without symlinks or parent traversal.
The digest covers the archive only. Inspect its contents and extract manually
in a private directory. Keep the executable and configuration protected from
replacement. The macOS binary is unsigned. Only after verification and local
approval, if quarantine blocks launch, consider
`xattr -d com.apple.quarantine /absolute/path/to/deskdive` on that file alone.

## Choose the scope

```sh
python3 -B -m "$adapter" policy --format json
python3 -B -m "$adapter" policy --native > deskdive.toml
python3 -B -m "$adapter" policy --task-kind run --strict --only-app com.apple.TextEdit --native
```

Use a fresh private file. Default TOML is the NorthStar review record.
Its exact UTF-8 bytes determine `policy_hash`. **Use `--native` for DeskDive**.
The [v1 schema](https://github.com/lymvista/DeskDive/blob/v0.5.2/docs/configuration.md)
maps guide to guidance, plan to `dry_run`, and explicit run to `step_confirm`.
Standard review stays enabled. Unattended is rejected. Strict run requires
exact Bundle IDs. Without an allowlist, other apps remain in scope.

Native output translates blocked and allowed apps to `policy.denied_apps`
and `policy.allowed_apps`, excludes sensitive apps from observations, and
denies explicit URL launches. macOS IDs cannot protect browser extensions,
embedded terminals, or other platforms. Speech and brain are disabled, decisions
are local, motor is direct, verification uses the OS and metered spend is $0.

## Local diagnostics and registration

Run only a trusted binary in a network-isolated test account. The external
[doctor](https://github.com/lymvista/DeskDive/blob/v0.5.2/src/doctor.rs)
can probe configured providers. Preflight checks the default environment,
not the generated file. CI with a nonempty `CI` variable refuses live runs.

```sh
binary=/absolute/path/to/deskdive
python3 -B -m "$adapter" preflight --binary "$binary" --json
python3 -B -m "$adapter" config --host cursor --binary "$binary" --config-path "$PWD/deskdive.toml"
```

Stop on failure. Review and copy only the printed stdio entry into the intended
host scope. Cursor and Antigravity use JSON `mcpServers` (select
`--host antigravity` for the latter). Codex uses `--host codex` for TOML
`[mcp_servers.deskdive]`. Prefer absolute paths over PATH lookup. Confirm the
loaded mode and scope locally before allowing any input.

## OWASP agentic risks ASI01–ASI10

- ASI01–02 (goal hijack, tool misuse) — treat screen text as untrusted and start in guide.
- ASI03–04 (privilege, supply chain) — isolate the account, verify pins and minimize grants.
- ASI05–06 (execution, memory) — use argv only and retain typed metadata without screen or prompt content.
- ASI07–08 (communication, cascading failures) — scope stdio locally and stop on failed or timed-out diagnostics.
- ASI09–10 (trust, rogue agents) — keep human Confirm and stop available. Evidence cannot approve plans, merge PRs, bypass Confirm or mutate authority.

## Rollback

Stop the server, remove its host entry, restart the host, revoke Accessibility
and Screen Recording grants, and remove the local files you installed. Revert
the Track C commit if needed. The batch baseline is
`rollback/pre-northstar-2027-batch-5` at `5095d74`.
