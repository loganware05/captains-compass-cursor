# Crew handoff

Use a packet to carry a task between providers. The receiving crew should check
the plan against its own checkout, inspect the referenced evidence and confirm
the next action with the Captain. A digest detects edits. Anyone can recompute
it, so verify provenance separately. No provider is selected or invoked.

## Standalone CLI

Run from the repository root with Python 3.11+ on POSIX. Track D adds the
NorthStar launcher integration and ADR-133.

```sh
python3 -B -m orchestrator.handoff.cli create \
  --plan IMPLEMENTATION_PLAN.md \
  --from-provider cursor --from-model model-a \
  --to-provider codex --to-model model-b --task-class review \
  --objective 'Review the parser' --check 'Unit tests passed' \
  --risk 'Integration tests pending' --memory-ref notes/parser \
  --attempt-ref attempt-3 --next-action 'Run integration tests' \
  --output crew.json --json
```

Review the dry run, then repeat with `--apply` to atomically replace the output
in an existing directory. Omit `--output` to print the packet alone. All file
operations refuse symlinks, including parent components.

```sh
python3 -B -m orchestrator.handoff.cli verify --path crew.json --json
python3 -B -m orchestrator.handoff.cli check-mcp --host cursor --path .cursor/mcp.json
python3 -B -m orchestrator.handoff.cli check-mcp --host codex --path ~/.codex/config.toml
```

K1 reads the plan ID and hashes the document. Alternatively supply
`--plan-id` and optionally `--plan-revision`. Pin independently known values
with `verify --expected-plan-id ID --expected-revision REV`.

## Packet format

Version `1` contains `schema_version`, UTC `created_at`, `plan_id`, nullable
`plan_revision`, `from_provider`, `from_model`, `to_provider`, `to_model`,
`task_class`, `objective` and `next_action`. Repeat the four evidence flags to
populate string lists `completed_checks`, `open_risks`, `memory_refs` and
`attempt_refs`. Keep credentials out of every field. Unknown fields, nested
objects, control characters and recognized secret patterns fail validation.

`approved_for_execution`, `authority_mutation` and `auto_substituted_provider`
must be false. `non_authoritative_reference` must be true. `packet_digest`
is SHA-256 hex over compact, sorted-key, ASCII-escaped JSON excluding itself.

## Host checks and rollback

Cursor and Antigravity use JSON `mcpServers`. Codex uses TOML `mcp_servers`.
The checker reads entries without executing commands or changing settings.
Register an enabled `northstar` command with arguments `memory-mcp`, `serve`.
An unexpected optional `deskdive mcp` registration generates a warning.
Missing memory registration, unattended review, detected shell wrappers,
non-loopback endpoints and plaintext credentials in environment variables
or headers produce errors. Use placeholders such as `${env:API_KEY}`.
Findings omit values. Invalid input and errors exit 2.

To roll back, remove the generated packet or restore the previous output
from backup. Revert the Track B commit to remove the standalone feature.
The Batch 6 baseline is `rollback/pre-northstar-2027-batch-6`.
