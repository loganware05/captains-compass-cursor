# Domain Manifest Loader & Policy Audit verification · #441 · December 25, 2026 (UTC)

Base and rollback checkpoint: `rollback/pre-northstar-2027-batch-3` at `228093cc9c48aa5e055de91e2759f407a102ec0b`.

## Validation

| Check | Result |
| --- | --- |
| `PYTHONPATH=. python3 -B -m unittest tests.orchestrator.test_domain_manifest tests.orchestrator.test_domain_sdk -v` | 41 passed (0.326s) |
| `./scripts/doctor.sh` | 0 errors, 0 warnings |
| `git diff --check` | Clean |
| Changed-path check against `origin/main` | Only the 6 Track C paths |

Not run here: `./tests/run.sh` and `./tests/evals/run.sh` (excluded per task instructions; left to CI). No UI, deployment, or production build changed.

## Adversarial self-review

The implementing agent performed this review; it is not an independent review.

- **Symlink & special-file defense**: `_reject_symlink_path()` rejects symlinked files, symlinked parent components (including `symlink/../sibling` both absolute and relative), trailing slashes, empty paths, and null bytes without leaking target paths. Only macOS system prefixes (`/var`, `/tmp`, `/etc`) are allowed on `darwin`. Files are opened with `O_RDONLY | O_NOFOLLOW | O_NONBLOCK`, verified with `stat.S_ISREG()`, and bounded to 2 MiB (`_MAX_MANIFEST_BYTES`).
- **Strict JSON & credential scrubbing**: `json.loads()` rejects `NaN`/`Infinity`/`-Infinity` via `parse_constant` and duplicate keys via `object_pairs_hook`. Top-level keys are restricted to `domains`, `schema_version`, and `notes`; entry keys are strictly allow-listed. Credential-like keys are rejected recursively at any nesting depth up to `_MAX_JSON_DEPTH = 16` without echoing key names or values.
- **Contract & default-enablement policy**: every entry is validated via `DomainPack(...)` (inheriting risk-tier, mandatory approval, ASCII identifier, control/bidi, and forbidden-authority-flag invariants) and checked for duplicate `domain_id`. `load_domain_manifest()` raises `DomainError` when `enabled_by_default=true` is set on `high`/`critical` or `allows_external_effects=true` entries. `audit_domain_manifest()` still enforces all symlink, JSON, credential, and `DomainPack` invariants, then reports any non-low-risk, external-effect, or approval-required domain marked `enabled_by_default=true` as an `error` finding (`unsafe_default_enablement`) and sets `passed=False`.
- **Report authority locks & XSS/Markdown escaping**: every audit report carries `schema_version = "northstar.domain_audit.v1"` and `locked_domain_authority_fields()` (all `False`). `render_domain_audit_markdown()` escapes `<>&"'`, `[]()|*_`, backticks, `\r`, `\n`, `\u2028`, and `\u2029`.
- **CLI exit codes & read-only behavior**: `python3 -m orchestrator.domain_sdk.manifest` exits `0` iff `report["passed"] is True`, `1` on audit failure, and `2` on invalid manifest, bad arguments, or unsafe symlinks without leaking symlink target paths. Verified offline (zero network calls) and read-only on the manifest directory.

## Known limits

- `_is_credential_key` uses substring matching (matching `orchestrator/calibration/ledger.py`), so capability keys containing tokens such as `token` (e.g., `max_tokens`) are rejected.
- No CLI subcommand wiring in `scripts/northstar` or package re-export in `orchestrator/domain_sdk/__init__.py` is included in this PR (strictly out of Track C file ownership).

## Rollback

Revert the feature commit or reset to `rollback/pre-northstar-2027-batch-3` (`228093c`). No existing module is modified, and no migration or persistent state is introduced.
