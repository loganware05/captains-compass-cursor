# Captain Briefing & Socratic Learning Loop

`orchestrator/briefing/` provides a read-only briefing composer with deterministic Socratic learning prompts and an opt-in dictation note importer. Every output carries non-authoritative framing locks:

- `non_authoritative_reference: true`
- `approved_for_execution: false`
- `authority_mutation: false`

## Briefing Composition

`build_captain_briefing(repo_root, ...)` composes:

1. **Captain's Bridge Snapshot** (`orchestrator.bridge.snapshot.build_bridge_snapshot`): Kernel K1 plan state, runtime execution counts, alerts, audit summary, and inventory.
2. **Keyword-Only Brain Context** (`orchestrator.cognitive.context.build_context(..., mode="keyword")`): included only when `COMPASS_BRAIN_ENABLED=1`. Never calls hosted vector or embedding backends.
3. **Recent ADRs** (`orchestrator.cognitive.decisions.load_decision_entries`): sorted numerically descending so `## ADR-132 · ...`, `## ADR-131 · ...`, and colon-separated headings appear newest-first.
4. **Recent Attempts** (`orchestrator.attempts.store.list_attempts`): read-only listing of `.agent/attempts/*.json`.
5. **Session Observations** (`orchestrator.cognitive.session_memory.timeline_observations`): included only when both `COMPASS_BRAIN_ENABLED=1` and `COMPASS_SESSION_MEMORY_ENABLED=1`.

If an optional store is missing, disabled, or unsafe (for example, symlinked), the builder returns a sanitized status/error field instead of leaking external target paths.

Markdown output escapes HTML tags, pipes, brackets, and backticks, and includes zero external assets or scripts.

## Socratic Learning Loop

Inspired by the `rederive` pattern, `learning_prompts[]` generates deterministic questions strictly from cited repository facts:

- active bridge alerts (`alert_check`)
- active plan gate state (`plan_gate`)
- top recent ADRs (`adr_tradeoff`)
- most recent attempts (`attempt_prediction`)

Prompts never call an LLM, never invent answers, and are generated only for facts actually present in the repository (for example, a repository missing `IMPLEMENTATION_PLAN.md` emits only the `plan_unsafe_or_conflicting` alert prompt).

## Handy Export Privacy Boundary

`import_dictation_note(...)` accepts only an explicit exported UTF-8 text/Markdown file (`--path`) or stdin (`--stdin`).

- **Dry-run by default:** `apply=False` writes zero files and requires no env gates.
- **Refuses private app databases and recordings (case-insensitive):** rejects `*.db`, `*.sqlite`, `*.sqlite3`, and path components named `recordings`, `history.db`, or `com.pais.handy`.
- **Refuses symlinks and traversal:** checks `lstat` on path components, forbids `..`, and reads files with `O_NOFOLLOW`.
- **Rejects secret-like text** in both note body and title (`api_key`, `token`, `password`, `secret`, `authorization`, `cookie`, `sk-...`, `gho_...`, `bearer ...`, private key headers, JWTs, URL credentials).
- **Non-overwriting opt-in persistence:** with `--apply`, both `COMPASS_BRAIN_ENABLED=1` and `COMPASS_SESSION_MEMORY_ENABLED=1` must be set. Notes are persisted through `session_memory.ingest_observation()` using fresh `obs-<uuid>` IDs so repeated imports never overwrite prior notes.

## CLI Usage

Run directly via Python until Track D wires `./scripts/northstar`:

```bash
# Read-only Markdown or JSON briefing
PYTHONPATH=. python3 -B -m orchestrator.briefing.cli show --repo . --format markdown
PYTHONPATH=. python3 -B -m orchestrator.briefing.cli show --repo . --objective "Verify Batch 6" --format json

# Dictation dry-run preview (writes zero files)
PYTHONPATH=. python3 -B -m orchestrator.briefing.cli import-dictation --repo . --path exported-note.md --json
printf "Verify rollback tag before merge.\n" | PYTHONPATH=. python3 -B -m orchestrator.briefing.cli import-dictation --repo . --stdin

# Opt-in persistence (requires both gates)
COMPASS_BRAIN_ENABLED=1 COMPASS_SESSION_MEMORY_ENABLED=1 \
  PYTHONPATH=. python3 -B -m orchestrator.briefing.cli import-dictation \
  --repo . --path exported-note.md --title "Evening note" --apply --json
```

Invalid arguments, disabled gates on `--apply`, refused paths, and detected secrets fail closed with exit code `2`.

## Rollback

1. Revert the PR commit for issue #473.
2. No schema migration or existing file format is changed.
3. Any notes imported with `--apply` remain standard `.agent/session-memory/observations/obs-*.json` files and continue to work with `northstar brain memory`.
