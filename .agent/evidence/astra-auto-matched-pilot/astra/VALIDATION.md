# Astra validation for issue #381

GPT-6.2 Astra (high) implemented the [frozen protocol](../PROTOCOL.md) on `feature/381-c2-search-fields-astra`. Starting HEAD was `a291f0ea92ed72152de6a8b894fa723f77afb99f`.

## Commands and results

| Command | Result |
|---|---|
| `PYTHONPATH=. python3 -m unittest tests.orchestrator.test_c2_closeout_note_capture tests.orchestrator.test_c2_session_memory -v` | Exit 0. All 13 tests passed in 33.267 seconds, including five new CLI tests in the capture module. |
| `./scripts/doctor.sh` | Exit 0. Zero errors and zero warnings. |
| `git diff --check` | Exit 0. |

## Frozen criteria

| Criterion | Result | Evidence |
|---|---|---|
| C1 | Pass | With title “Session note” and intent “Check alignment.”, searching for Astra found the capture. A query for the unindexed body word “Zenith” returned zero hits. |
| C2 | Pass | Separate queries for 377 and 378 found the same capture. Direct ingest also exercised field scoring with keywords that omit all three values. |
| C3 | Pass | CLI show returned `GPT-6.2 Astra`, `#377`, and `#378`. Precedence, URL-form PRs, and deduplicated keywords also passed. |
| C4 | Pass | All three pre-existing capture tests passed, including concurrent recapture, edited note identity, gate, secret, and path checks. |
| C5 | Pass | CLI show returned Boolean false for both authority flags on the metadata-bearing capture. |
| C6 | Pass | A legacy observation ingested via the CLI was found independently by title, summary, and keyword. Its optional fields were absent on show. |
| C7 | Pass | Doctor completed successfully. |
| C8 | Pass | The [Astra session note](../../../sessions/astra-auto-matched-pilot-astra.md) names the model and reasoning effort. |
| C9 | Pass | Only the Astra checkout was used. |

## Review and rollback

Reviewed the schema, scoring inputs, and create-once publication path. A repeated pre-metadata capture is accepted with its original ID and contents. A conflicting stored title still causes capture to fail. The full harness and deployment checks were outside the comparison run.

To roll back the implementation on this branch, revert the Astra arm commit. The protocol freeze remains its parent. Existing legacy observations require no migration.
