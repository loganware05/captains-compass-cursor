# Review & validation — captains-bridge-snapshot (#421)

- **Base:** `cf2f30019e7847b941b3c7878660411e96103410` (`origin/main`, PR #420 merged)
- **Rollback tag:** `rollback/pre-captains-bridge-snapshot` @ `cf2f300`
- **Branch:** `feature/421-captains-bridge-snapshot`

## Security & boundary review

- **XSS & Markdown safety:** HTML renderer emits strict CSP (`default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'`), zero JS, zero external assets, and applies `html.escape(..., quote=True)` to every dynamic field. Markdown renderer escapes HTML, pipes, brackets, backticks, and newlines.
- **Symlink safety:** Bridge snapshot refuses symlinked `IMPLEMENTATION_PLAN.md` and symlinked/corrupt audit logs without leaking external target paths. Inventory counts skip symlinks. `emit_plan_approval()` refuses symlinked plans and reports `UNSAFE_PLAN_PATH`.
- **K1 alignment:** `orchestrator/openui/emitters.py::_parse_plan_meta()` now delegates directly to `orchestrator.kernel.authority.parse_plan_document()`.
- **Pure read-only:** CLI verified byte-for-byte non-mutating across `json`, `markdown`, and `html` formats. Safety locks (`read_only: true`, `authority_mutation: false`, `auto_resumed: false`, `auto_cancelled: false`) enforced.

## Full validation results

- Focused suite (`test_captains_bridge`, `test_openui_control_plane`, `test_openui_preview`, `test_runtime_recovery`, `test_runtime_reconcile`, `test_kernel_authority`): **43/43 passed**
- `./scripts/doctor.sh`: passed (0 errors, 0 warnings)
- `./tests/run.sh`: 140 passed, 0 failed
- Orchestrator suite: 1,143 tests run, OK (11 skipped)
- `./tests/evals/run.sh`: 44 passed, 0 failed
- `.agent` inventory guard: matched for 1,523 entries
- Tracked `tests/fixtures` & `git diff --check`: clean
