# Budget ledger — batch4-calibration-writer (#448)

- **Approved:** 2026-12-25 (`northstar-2027-batch-4`)
- **Rollback tag:** `rollback/pre-northstar-2027-batch-4` @ `64ec80d143b08489c5386ab8793d0228e5a6bbf7`
- **Limits:** 3 iterations · 2 failed validation cycles · 60 active minutes · $0 paid inference

## Entries

- Start · Issue #448 (Batch 4 Track B, M7 outcome ledger writer); branched `feature/448-calibration-writer` from `origin/main` (`64ec80d`). Used 0/3 iterations, 0/2 failed cycles, $0 paid inference.
- Validation 1 · Trailing-slash test caught `Path()` normalizing trailing `/` before `_guard_path()`; fixed `_guard_path()` to inspect raw `os.fspath(path)`. Used 1/3 iterations, 1/2 failed cycles, $0 paid inference.
- Closeout · Iteration 2 passed `test_calibration_writer` + `test_outcome_calibration` (37/37), `./scripts/doctor.sh` (0 errors, 0 warnings), and `git diff --check`. Used 2/3 iterations, 1/2 failed cycles, $0 paid inference.
