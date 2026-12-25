# Budget ledger — batch1-bridge-watch (#423)

- **Plan:** `northstar-2027-batch-1` (Track A — Milestone 4, Captain's Bridge PR 2)
- **Approved:** 2026-12-24
- **Limits:** 3 iterations · 2 failed validation cycles · 60 active minutes · $5 estimated coordination · $0 paid inference
- **Rollback tag:** `rollback/pre-northstar-2027-batch-1` @ `087009d567851f98bd37c2caa2ca5748fb273ae8`

## Entries

- Start · Branch `feature/423-bridge-watch` created from `origin/main` (`087009d`). Used 0/3 iterations, 0/2 failed cycles, $0 paid inference.
- Validation cycle 1 · 1 assertion mismatch in `test_hostile_inputs_escaped_and_shell_injection_rejected` because parentheses in `onerror=alert(1)` were escaped to `&#40;1&#41;` (stricter than expected). Updated assertion and added ASCII control-char stripping in `_esc_md` plus symlinked parent directory refusal test. Used 1/3 iterations, 1/2 failed cycles.
- Closeout · Iteration 1 passed `test_bridge_watch` (8/8), `test_captains_bridge` (5/5), `./scripts/doctor.sh` (0 errors, 0 warnings), and `git diff --check`. Used 1/3 iterations, 1/2 failed cycles, ~3 active minutes, $0 paid inference. Ready for Track D/First Mate review and CI full-suite validation.
