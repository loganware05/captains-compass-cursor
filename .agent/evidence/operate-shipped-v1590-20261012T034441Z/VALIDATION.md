# Operate shipped Behavior Loop (v1.59.0)

- **When:** 2026-10-12T03:44Z–03:45Z
- **HEAD:** `c2db26b` (v1.59.0 / #197)
- **Mode:** hermetic / stub / file DecisionProvider — no authority mutation

## Results

| Surface | Result |
|---|---|
| doctor | PASS (0 errors) |
| status snapshot/explain/reconcile | OK; map refreshed to 1.59.0 @ c2db26b |
| status compare `--since 47f3241` | OK (M53→M54) |
| evaluate `run-fixture-contact-counter` | written `beval-539e9c86c576` + provenance |
| learn scan | 0 patterns (praise-only fixture; no negative cluster) |
| instructions compose + provenance | `pbundle-c0f88c1e8cd8` / `prov-a07d4b84a321` |
| prompt-eval + INCLUDE_EXEMPLARS | 3/3 pass; `exemplar_case_count=0` (no curated exemplars yet) |
| policy list | 0 policies |
| provenance list | 4 records |
| examples list | 0 exemplars |
| status provenance_refs | 4 refs visible |

## Authority

- `approved_for_execution: false`
- `authority_mutation: false`
- Canonical memory not auto-rewritten by Overseer
