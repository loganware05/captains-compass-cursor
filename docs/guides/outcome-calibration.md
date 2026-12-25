# Measured Outcome Calibration Ledger & Proposal-Only Scorer

**Status:** Read-only, proposal-only (Milestone 7 — Adaptive Intelligence PR 1, Issue #432)
**Schema:** `northstar.outcome_calibration.v1`

## Overview

`orchestrator.calibration` reads a local JSON ledger of measured execution outcomes, validates every entry strictly offline, aggregates per-`(provider, model, task)` metrics deterministically, and renders safe Markdown, JSON, or zero-JS HTML reports.

It **never** performs network calls, writes files, invents missing metrics, or mutates routing authority:

- `proposal_only`: `true`
- `auto_applied`: `false`
- `routing_mutated`: `false`
- `scores_invented`: `false`
- `authority_mutation`: `false`

## Ledger Format

```json
{
  "records": [
    {
      "record_id": "run-001",
      "provider": "openai",
      "model": "gpt-5.4",
      "task": "impl/feature",
      "merged": true,
      "conflict_free": true,
      "first_pass_ci": true,
      "quota_pts_delta": 2.5,
      "duration_minutes": 14.2,
      "human_edits": 1,
      "tests_added": 6
    }
  ]
}
```

### Validation Rules

- Symlinked ledger files and symlinked parent directory components are refused (using `O_NOFOLLOW` and component checks, without leaking symlink target paths).
- Only UTF-8 regular files are accepted.
- Non-finite JSON constants (`NaN`, `Infinity`, `-Infinity`) are rejected.
- Credential-like keys (`token`, `api_key`, `secret`, `password`, `authorization`, `private_key`, `bearer`, `credential`, etc.) are rejected recursively anywhere in the document.
- `record_id`, `provider`, `model`, and `task` must match `^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$`; duplicate `record_id` values are rejected.
- `merged`, `conflict_free`, and `first_pass_ci` must be exact booleans.
- `quota_pts_delta` and `duration_minutes` are optional non-negative finite numbers (booleans rejected).
- `human_edits` and `tests_added` are optional non-negative integers (booleans rejected).

## Scoring Semantics

Groups are sorted alphabetically by `(provider, model, task)`.

- Rates (`merge_rate`, `conflict_free_rate`, `first_pass_ci_rate`) are computed from measured boolean counts over group `count`.
- `avg_duration_minutes`, `avg_human_edits`, and `total_tests_added` stay `null` (`n/a` in Markdown/HTML) when no measured values exist.
- `quota_pts_per_merged` is averaged strictly over merged records with a measured `quota_pts_delta`, paired with `quota_samples`. When no such records exist, `quota_pts_per_merged` is `null`.
- Each group receives a deterministic `calibration_notes` entry:
  - `insufficient_samples` when `count < min_samples`
  - `advisory` when `count >= min_samples` (never mutates routing)

## CLI Usage

```bash
python3 -m orchestrator.calibration.scorer \
  --ledger path/to/ledger.json \
  --min-samples 3 \
  --format markdown
```

Supported formats: `markdown` (default), `json`, `html`. The CLI writes only to stdout and exits non-zero with a safe stderr message on validation failures.

## Rendering Safety

- Markdown escapes HTML (`<>&"'`), Markdown syntax (`[]()|*_`), backticks, and newlines.
- HTML emits zero JavaScript, zero external assets, `html.escape(..., quote=True)` on every dynamic value, and strict CSP:
  `default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'`

## Rollback

Revert to `rollback/pre-northstar-2027-batch-2` (`14c2929663c80480c272151d0950e3156dca136b`). Removing `orchestrator/calibration/` leaves all existing routing and governance modules untouched.
