# Batch 3 Track C · #441

Added `orchestrator/domain_sdk/manifest.py` under approved plan `northstar-2027-batch-3`, starting from `228093c` (`rollback/pre-northstar-2027-batch-3`). It provides a symlink-safe, offline, read-only domain manifest loader, policy auditor, escaped Markdown renderer, and CLI (`python3 -m orchestrator.domain_sdk.manifest`).

See the [guide](../../docs/guides/domain-manifest.md), [validation](../evidence/batch3-domain-manifest/review.md), and [budget](../budgets/batch3-domain-manifest.md).

## Key choices

- Followed `orchestrator/calibration/ledger.py` conventions for symlink-safe JSON loading (allowing macOS `/var`, `/tmp`, `/etc` prefixes only on `darwin`, walking every parent component prior to `..`, opening with `O_RDONLY | O_NOFOLLOW | O_NONBLOCK`, checking `S_ISREG`, and never leaking target paths).
- Added duplicate-key rejection (`object_pairs_hook`), 2 MiB size cap, and strict top-level/entry key allow-lists to prevent key shadowing and sneaking forbidden authority flags outside `capabilities`.
- Shared `_load_domain_manifest_raw()` between `load_domain_manifest()` (raises on `enabled_by_default=true` for `high`/`critical` or external-effect entries) and `audit_domain_manifest()` (still rejects symlinks/JSON/credentials/contract violations, while reporting unsafe default enablement as structured `error` findings).
- Matched `orchestrator/calibration/render.py` escaping rules in `render_domain_audit_markdown()` and `orchestrator/calibration/scorer.py` CLI conventions in `main(argv=None)`.

The Captain retains merge authority.
