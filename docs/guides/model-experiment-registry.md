# Model Experiment Registry

**Status:** Read-only, proposal-only (`#466`, `northstar-2027-batch-5`)
**Schema:** `northstar.model_registry.v1` / `northstar.model_comparison.v1`

## Purpose

NorthStar's governance, Kernel authority, Skills, and validation contracts are
model-agnostic. `orchestrator.model_registry` lets the Captain catalog and
benchmark newly released models without mutating routing defaults or changing
NorthStar's identity.

All registry and comparison outputs enforce locked governance fields:

- `auto_promote`: `false`
- `authority_mutation`: `false`
- `auto_substituted_provider`: `false`

## Role Lifecycle

| Role | Meaning | Coexists with `primary`? |
| --- | --- | --- |
| `primary` | Current ADR-approved default for a `(provider, task_class)` pair | Unique per `(provider, task_class)` |
| `challenger` | Active candidate being compared on measured outcomes | Yes |
| `shadow` | Non-blocking evaluation model observed alongside normal work | Yes |
| `retired` | Historical entry retained for auditability | Yes |

### ADR-126 Seed Catalog

`default_catalog()` seeds the ADR-126 defaults (read-only reference):

- `cursor` / `claude-opus-5-6` (`primary`, `coding`, `review`)
- `antigravity` / `gemini-helium` (`primary`, `execution`)
- `codex` / `gpt-6.3-astra` (`primary`, `decision`, `max_quota_pct: 78.0` to preserve the 20% protected reserve plus 2% early stop)

## Write-Only Credential Posture

- `env_key_names` stores **environment variable names only** matching `^[A-Z][A-Z0-9_]*$` (for example, `OPENAI_API_KEY`).
- Secret-like values (for example `sk-...`, `gho_...`, `api_key=...`, `token=...`, `bearer ...`, PEM headers) are rejected in `notes` and every other field.
- Credential-like JSON object keys (`api_key`, `token`, `secret`, `password`, etc.) are rejected recursively.
- `credential_presence(entry, env=None)` returns **booleans only** (`{"ENV_NAME": true/false}`), never values, lengths, prefixes, or hashes.

## Catalog Validation Rules

- Allowed `provider`: `cursor`, `antigravity`, `codex`, `local`.
- Allowed `role`: `primary`, `challenger`, `shadow`, `retired`.
- Allowed `task_classes`: `coding`, `review`, `execution`, `decision`, `helper`.
- `max_quota_pct`: finite number in `(0, 100]`, or `null` when unspecified (such as `local` models).
- Duplicate `(provider, model_id)` entries are rejected.
- Duplicate active `primary` entries for the same `(provider, task_class)` pair are rejected.
- `load_catalog(path)` refuses symlinked files and parent directories, non-regular files, duplicate JSON keys, and non-finite JSON constants (`NaN`, `Infinity`).

## Trialing Newly Released Models

1. Add the candidate in a local catalog JSON with `role: "challenger"` or `"shadow"` alongside the existing `primary`.
2. Record real execution outcomes in a calibration ledger (`orchestrator.calibration`).
3. Run `compare` against the ledger using `min_samples >= 3`.
4. Read the recommendation (`promote_candidate`, `continue_trial`, `hold`, or `insufficient_data`) and `reasons[]`.
   - Unmeasured metrics stay `null` (`n/a` in text output) — NorthStar never invents numbers.
   - `promote_candidate` never flips routing automatically; the Captain must approve any change via an ADR update.

## CLI Examples

```bash
# List ADR-126 defaults
python3 -m orchestrator.model_registry.cli list

# Filter a custom catalog as JSON
python3 -m orchestrator.model_registry.cli list \
  --catalog path/to/catalog.json \
  --provider cursor \
  --task-class coding \
  --json

# Compare models on the factual Batch 1-3 calibration fixture
python3 -m orchestrator.model_registry.cli compare \
  --ledger tests/fixtures/calibration/northstar-2027-batches.json \
  --task-class execution-registry \
  --primary claude-opus-5-6 \
  --challenger gemini-helium \
  --json
```

All invalid arguments, symlinked paths, duplicate JSON keys, or validation
errors fail closed with exit code `2`.

*(Thin `scripts/northstar` CLI wiring and ADR-132 documentation are handled in Track D.)*

## Rollback

Revert to `rollback/pre-northstar-2027-batch-5` (`5095d74`). Removing
`orchestrator/model_registry/`, `tests/orchestrator/test_model_registry.py`, and
this guide leaves all existing routing and governance modules untouched.
