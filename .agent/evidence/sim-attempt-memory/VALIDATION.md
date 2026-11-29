# Validation — sim-attempt-memory (#328)

| Check | Result |
|---|---|
| Unit tests `test_sim_attempt_memory.py` | **9 passed** |
| Doctor | **0 errors** (skill inode carry-over approved for edited Skills) |
| `./tests/run.sh` | **138 passed, 0 failed** |
| Append fail-closed without `COMPASS_ATTEMPTS_ENABLED` | exit 2 |
| List ungated | ok |
| Fixture `attempt-bitcoin-phase1-intake-card` | disposition=reject; locks false |
| VERSION | 1.99.0 |

## Commands

```bash
PYTHONPATH=. python3 -m unittest discover -s tests/orchestrator -p 'test_sim_attempt_memory.py' -v
./scripts/doctor.sh
./tests/run.sh
./scripts/northstar attempts list --repo .
./scripts/northstar attempts show --attempt-id attempt-bitcoin-phase1-intake-card --repo .
```
