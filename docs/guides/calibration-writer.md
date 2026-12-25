# Dry-Run-First Calibration Outcome Ledger Writer

**Status:** Dry-run by default, symlink-safe, atomic apply (Milestone 7 — Issue #448)
**Schema:** `northstar.outcome_calibration_write.v1`

## Overview

`orchestrator.calibration.writer` validates a single measured execution outcome record against the exact grammar of [`orchestrator/calibration/ledger.py`](../../orchestrator/calibration/ledger.py) and optionally appends it atomically to a JSON outcome ledger.

By default (`apply=False`, CLI without `--apply`), it performs **zero filesystem writes** and creates **no parent directories**.

Every response enforces authority lock invariants:

- `auto_applied`: `false`
- `routing_mutated`: `false`
- `scores_invented`: `false`
- `authority_mutation`: `false`

## API Usage

```python
from pathlib import Path
from orchestrator.calibration.writer import append_outcome_record

result = append_outcome_record(
    Path("path/to/ledger.json"),
    {
        "record_id": "run-001",
        "provider": "antigravity",
        "model": "gemini-helium",
        "task": "calibration-writer",
        "merged": True,
        "conflict_free": True,
        "first_pass_ci": True,
        "quota_pts_delta": None,
        "duration_minutes": None,
        "human_edits": None,
        "tests_added": 14,
    },
    apply=False,  # default: dry-run
)
```

Pass `apply=True` to persist atomically. Existing records are preserved intact and missing optional measurements stay `null` (never invented as `0`).

## CLI Usage

Read a single record JSON object from stdin (up to 64 KiB) in dry-run mode:

```bash
python3 -m orchestrator.calibration.writer \
  --ledger path/to/ledger.json < record.json
```

Read from a symlink-guarded file and apply atomically:

```bash
python3 -m orchestrator.calibration.writer \
  --ledger path/to/ledger.json \
  --record-json record.json \
  --apply \
  --format json
```

Flags:

- `--ledger PATH` (required): Target outcome calibration ledger JSON path.
- `--record-json PATH` (optional): Single record JSON file (symlink-guarded, 64 KiB limit). When omitted, reads from stdin (64 KiB limit).
- `--apply` (optional, default `False`): Atomically persist the appended record.
- `--format json` (optional, default `json`): Structured JSON result on stdout.

Exit code `0` on success; exit code `2` with safe stderr on validation, symlink, duplicate, size, or JSON parsing errors.

## Safety & Validation Rules

- **Dry-run default:** `apply=False` performs zero writes and creates no parent directories.
- **Symlink guards:** Refuses symlinked ledger paths, dangling symlinks, symlinked `--record-json` files, and symlinked parent directory components (including `symlink/../sibling` traversal). Allows only macOS system symlinks (`/var`, `/tmp`, `/etc`) on `darwin`. Error messages never leak symlink target paths.
- **Strict JSON parsing:** Rejects `NaN`, `Infinity`, `-Infinity` via `parse_constant`, rejects duplicate JSON object keys, rejects non-object roots, and caps input at 64 KiB.
- **Credential-key rejection:** Recursively rejects credential-like keys (`token`, `api_key`, `secret`, `password`, `authorization`, `private_key`, `bearer`, `credential`, `auth`, `pwd`, etc.) without echoing values.
- **Schema parity:** Enforces the safe identifier pattern (`^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$`) for `record_id`, `provider`, `model`, and `task`; exact booleans for `merged`, `conflict_free`, `first_pass_ci`; optional non-negative finite floats (no booleans, no integer-to-float overflow) for `quota_pts_delta`/`duration_minutes`; optional non-negative integers (no booleans) for `human_edits`/`tests_added`. Rejects unexpected keys and duplicate `record_id`.
- **Atomic writes:** On `apply=True`, creates missing parent directories component-by-component without following symlinks, writes deterministic `{"records": [...]}` JSON via `tempfile.mkstemp(dir=path.parent)` + `os.fsync` + `os.replace`, fsyncs the parent directory, and re-validates via `load_outcome_ledger(path)`.

## Rollback

Revert to `rollback/pre-northstar-2027-batch-4` (`64ec80d143b08489c5386ab8793d0228e5a6bbf7`). Removing `orchestrator/calibration/writer.py` leaves the existing loader, scorer, renderer, and routing modules untouched.
