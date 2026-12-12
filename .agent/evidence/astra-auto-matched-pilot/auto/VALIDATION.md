# Auto arm validation — #381

| Check | Result |
|---|---|
| Starting SHA | `a291f0ea92ed72152de6a8b894fa723f77afb99f` |
| Model | Cursor Auto |
| `test_c2_capture_search_fields` + closeout + session memory | 11 tests, OK |
| Body-only Astra search | pass |
| Issue/PR search | pass |
| Legacy observation without new fields | pass |
| Doctor | 0 errors, 0 warnings |
| Isolation | Astra worktree not read |

Commands:

```bash
PYTHONPATH=. python3 -m unittest \
  tests.orchestrator.test_c2_capture_search_fields \
  tests.orchestrator.test_c2_closeout_note_capture \
  tests.orchestrator.test_c2_session_memory -v
./scripts/doctor.sh
```
