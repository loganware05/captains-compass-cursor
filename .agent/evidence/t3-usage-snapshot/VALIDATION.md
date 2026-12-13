# T3 usage snapshot validation — #384

Date: 2026-12-12. Baseline `b75b321`. Rollback `rollback/pre-t3-usage-snapshot`.

## Commands

```bash
PYTHONPATH=. python3 -m unittest tests.orchestrator.test_t3_usage_snapshot -v
./scripts/doctor.sh
./tests/run.sh
COMPASS_T3_USAGE_ENABLED=1 ./scripts/northstar usage snapshot --t3-home "$HOME/.t3" --day 2026-12-12
COMPASS_T3_USAGE_ENABLED=1 ./scripts/northstar usage snapshot --t3-home "$HOME/.t3" --thread 5465d230-f117-41c5-80c9-a7705e76123b --run run-f5ef896a-5ebf-44bd-be0e-e91a0ebfb7c7
COMPASS_T3_USAGE_ENABLED=1 ./scripts/northstar usage snapshot --t3-home "$HOME/.t3" --thread mcp:launch:76d9d2ad4dfb3926b628b45020a125612affb07388221db8983adc105f13202e
```

## Results

- Focused tests: 5 passed.
- Doctor: 0 errors, 0 warnings.
- Full harness: 140 passed, 0 failed. Orchestrator suite: 1,028 tests, 11 skips. Evals: 44 passed.
- Unset `COMPASS_T3_USAGE_ENABLED` exits 2.
- Account-cache contents and Cursor account hashes are absent from snapshots.

## Live sourced units

T3 summary cache `readAt` 2026-12-13T02:15:24.673Z. Day cost for 2026-12-12 is a T3 estimate of 80.6957 USD, not an invoice.

Cursor Auto arm `run-f5ef896a-5ebf-44bd-be0e-e91a0ebfb7c7`: 21 calls; uncached input 51148; cached input 3781376; output 17111; reasoning 3812.

GPT-6.2 Astra arm Codex totals: total 784116; uncached input 34191; cached input 744832; output 5093; reasoning 383.

This pair remains one C2 task, not a model ranking.

## Rollback

Reset the feature branch to `rollback/pre-t3-usage-snapshot` @ `b75b321`.
