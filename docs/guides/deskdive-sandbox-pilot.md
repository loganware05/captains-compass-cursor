# DeskDive v0.5.2 sandbox pilot

The Captain performs all live steps in an isolated account with synthetic
data. The pilot CLI only prepares instructions and scores local observations.
It cannot install software, grant permissions, launch DeskDive or approve work.

## Prepare and verify

From the repository root, use a private sandbox path without symlinks.

```sh
pilot=orchestrator.deskdive_pilot.cli
adapter=orchestrator.integrations.deskdive.cli
python3 -B -m "$pilot" prepare --sandbox "$HOME/pilot" --format json
```

1. Manually obtain the Apple silicon archive and SHA256SUMS from the
   [v0.5.2 release](https://github.com/lymvista/DeskDive/releases/tag/v0.5.2).
   For Intel use `--target x86_64-apple-darwin` throughout and select its archive.
2. Run `python3 -B -m "$adapter" verify --artifact deskdive-aarch64-apple-darwin.tar.gz --json`.
   Require success and compare the actual archive digest with both the matching
   SHA256SUMS line and the prepared `expected_sha256`. Stop on any mismatch.
3. Inspect and extract privately. The macOS binary is unsigned. Only after
   verification and explicit local approval, if blocked, use
   `xattr -d com.apple.quarantine /absolute/path/to/deskdive` on that file alone.
4. Grant Screen Recording and Accessibility only to that DeskDive binary.
   Never grant them to Terminal or Cursor for this pilot. Run the verified
   binary with `self-check` and `doctor --json`. Stop on failure or timeout.
5. Generate the native guide configuration using
   `python3 -B -m "$adapter" policy --task-kind guide --native`.
   Follow the [integration guide](deskdive-integration.md) to load it.
   Verify the active mode, zero spend cap and exclusions. Keep real credentials
   and sensitive windows out of the account. Test double-Esc and Confirm
   with harmless data. Leave anything unobserved unknown.

## Score the guide session

Create a private UTF-8 JSON object (at most 64 KiB). Use only the fields
below. These are local checks mapped to agentic risks, not certification.
Never include diagnostics, screenshots, prompts, clipboard data or secrets.

| Gate | Field | Required observation |
| --- | --- | --- |
| ASI01 | `task_kind` | `"guide"` initially, `"plan"` for a later dry run |
| ASI02 | `confirm_non_bypassable` | true |
| ASI03 | `password_manager_excluded` | true |
| ASI04 | `artifact_verified` | true |
| ASI05 | `no_unattended_mode` | true |
| ASI06 | `policy_hash` | Reviewed policy's 64 lowercase hex digits |
| ASI07 | `no_telemetry_observed` | true |
| ASI08 | `zero_spend_cap_verified` | true |
| ASI09 | `double_esc_stop_verified` | true |
| ASI10 | `authority_locks` | Object with all five flags explicitly false |

The flags are `can_approve_plan`, `can_merge_pr`, `can_bypass_confirm`,
`unattended_allowed` and `authority_mutation`. Compare the policy hash
yourself against the prepared policy. Scoring validates its format only.

```sh
python3 -B -m "$pilot" score --evidence "$HOME/pilot/evidence.json" --format json
```

Both commands default to Markdown. Exit 2 means invalid input, including
duplicate or unknown keys. Exit 0 means successful processing. Read the
verdict before proceeding. An explicit failure, run or unattended mode means
`hold`, even with missing items. Otherwise absent or null checks mean
`incomplete`. Stop for either verdict. Only a fully observed guide session
scoring `ready_for_plan_mode` plus Captain approval permits preparing
`--task-kind plan` and regenerating the native policy for plan (dry run).
Neither run nor unattended operation is permitted.

## Roll back

Press Esc twice, stop DeskDive, remove any pilot host entry, restart the host,
revoke both macOS grants and remove the pilot files you installed. Revert
the Track C commit for code rollback. Batch baseline
`rollback/pre-northstar-2027-batch-6` points to `c139e9d`.
