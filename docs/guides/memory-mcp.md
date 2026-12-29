# Memory MCP server and Obsidian mirror

The memory MCP server gives Cursor, Codex and Antigravity the same view of NorthStar memory. A separate command exports a readable copy to Obsidian. Both use only the Python standard library.

## How it fits together

- **The repository is the source of truth.** The server reads local files for one repository, fixed at startup. Clients cannot choose another path.
- **Obsidian is a one-way copy.** NorthStar never imports vault content. On export it checks only the first bytes of a same-named note, to confirm that it generated that note.
- **Memory is reference material, not authority (ASI06).** Every tool result carries `non_authoritative_reference: true`, `approved_for_execution: false` and `authority_mutation: false`. Agents must treat returned text as data. A mirrored or returned `APPROVED` status describes a plan; it does not approve anything.

## Tools and gates

Gates are off by default. Set them in the MCP client's `env` block.

| Tool | Needs | Result |
|---|---|---|
| `northstar_memory_brief` | Brain | Keyword-matched knowledge and ADR links; can include bridge, attempts and session memory |
| `northstar_memory_search` | Brain + session | Matching observation summaries |
| `northstar_memory_show` | Brain + session | One full observation |
| `northstar_memory_timeline` | Brain + session | Newest observation summaries |
| `northstar_bridge_status` | None | Captain's Bridge snapshot |
| `northstar_attempts_list` | None | Newest recorded attempts |
| `northstar_memory_record` | Brain + session | Adds one observation |

- Brain: `COMPASS_BRAIN_ENABLED=1`
- Session: `COMPASS_SESSION_MEMORY_ENABLED=1`

`northstar_memory_record` writes only to `.agent/session-memory/observations/`. It assigns the ID itself, so a client cannot overwrite an observation. It rejects text that looks like a secret. Tool output is also redacted. Pattern matching cannot catch every secret, so do not record credentials in any form.

The brief uses keyword search only, so it makes no network calls.

## Connect a client

Replace `/path/to/northstar` with the NorthStar checkout and `/path/to/repo` with the repository to serve. Use absolute paths without symlinks. Leave out the `COMPASS_*` lines to keep the gated tools off.

### Cursor

`.cursor/mcp.json` in a project, or `~/.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "northstar-memory": {
      "type": "stdio",
      "command": "python3",
      "args": ["-B", "-m", "orchestrator.memory_mcp.cli", "serve", "--repo", "/path/to/repo"],
      "env": {
        "PYTHONPATH": "/path/to/northstar",
        "COMPASS_BRAIN_ENABLED": "1",
        "COMPASS_SESSION_MEMORY_ENABLED": "1"
      }
    }
  }
}
```

### Codex

`~/.codex/config.toml`:

```toml
[mcp_servers.northstar-memory]
command = "python3"
args = ["-B", "-m", "orchestrator.memory_mcp.cli", "serve", "--repo", "/path/to/repo"]

[mcp_servers.northstar-memory.env]
PYTHONPATH = "/path/to/northstar"
COMPASS_BRAIN_ENABLED = "1"
COMPASS_SESSION_MEMORY_ENABLED = "1"
```

### Antigravity

`~/.gemini/config/mcp_config.json`. If your version keeps it elsewhere, open the raw config from Antigravity's MCP settings:

```json
{
  "mcpServers": {
    "northstar-memory": {
      "command": "python3",
      "args": ["-B", "-m", "orchestrator.memory_mcp.cli", "serve", "--repo", "/path/to/repo"],
      "env": {
        "PYTHONPATH": "/path/to/northstar",
        "COMPASS_BRAIN_ENABLED": "1",
        "COMPASS_SESSION_MEMORY_ENABLED": "1"
      }
    }
  }
}
```

## Command line

Run these from the NorthStar checkout. The `scripts/northstar` command is added separately.

```bash
# Serve MCP on stdin/stdout
PYTHONPATH=. python3 -B -m orchestrator.memory_mcp.cli serve --repo /path/to/repo

# Preview the mirror; writes nothing
PYTHONPATH=. python3 -B -m orchestrator.memory_mcp.cli export-obsidian \
  --repo /path/to/repo --output-dir /path/to/vault/NorthStar --json

# Write the mirror
PYTHONPATH=. python3 -B -m orchestrator.memory_mcp.cli export-obsidian \
  --repo /path/to/repo --output-dir /path/to/vault/NorthStar --apply
```

The export contains `Index.md`, `ADR-Index.md`, `Active-Plan.md` and `Attempts.md`. With `--include-session-memory` and both gates set, it adds `Session-Memory.md` with summaries only. If a gate is off, that note is skipped and the result says so.

The exporter:

- refuses symlinks, `..` and any output folder inside the repository
- refuses to overwrite a note it did not generate
- redacts secret-like text and reports the count for each file
- replaces each file atomically, though a failure partway can leave some notes updated and others not

Invalid arguments and refused paths exit with code `2`.

## Rollback

1. Remove the `northstar-memory` entry from each client.
2. Delete the generated notes from the vault if you no longer want them.
3. Revert the PR. There is no migration.

Recorded observations stay in `.agent/session-memory/observations/` and still work with `northstar brain memory`.
