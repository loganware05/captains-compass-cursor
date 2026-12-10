# Capture a selected session closeout note in C2 memory

**Approved by the Captain for issue #377.** Plan ID `c2-closeout-note-capture`. Baseline `50b994f`, the merge of PR #376. This proposes the opt-in closeout step identified in audit finding UF-10.

## Current behavior and proposed interface

NorthStar already stores and retrieves local session observations. The public ingest command takes structured JSON, while the existing closeout template and session records are Markdown. With both feature gates enabled, invoking `northstar brain memory capture` on a disposable repository returned exit 2 (unknown memory subcommand) and created no files.

Add an explicit `northstar brain memory capture --path .agent/sessions/<note>.md --repo <checkout>` closeout command. The operator selects one completed note. Capture should work with both the session-note template and short historical notes. No automatic ingestion, directory scanning or model call is proposed.

## Work after approval

1. Create the issue, rollback checkpoint, branch, worktree and budget ledger from the verified baseline.
2. Read the selected Markdown note relative to the target repository. Accept a regular note within its .agent/sessions tree; reject missing, empty or escaping paths. Build a schema-valid observation using its heading or filename, a short summary and the note body. Record the repository-relative source reference. Respect schema bounds and fail clearly on unsupported input rather than silently dropping evidence.
3. Reuse the existing ingest validation, secret rejection, feature gates and authority locks. Keep writes confined to local session memory. Repeating capture for the same note and content should return the same observation without adding another timeline entry. Preserve the original note and existing JSON ingest behavior.
4. Exercise the public CLI in temporary repositories: capture template-style and short notes, repeat capture, retrieve via search and show, verify source provenance and false authority flags. Verify rejection with either gate disabled, a synthetic secret-bearing note, empty content and an outside-tree target including a symlink. Check for partial writes on rejected inputs.
5. Update CLI help and the Captain handbook with a closeout example. Run targeted tests, doctor, the full suite, standalone evals and both CI integrity guards. Record validation and rollback; open a PR for Captain review.

Proposed budget: two iterations, one failed validation cycle, 45 minutes and zero paid external calls. Roll back the command through a reviewed revert; preserve existing observations and source notes.

## Outcome

Implemented for Captain review. All acceptance checks passed on the public CLI, including concurrent repeat capture, retrieval and rejected inputs. The [validation record](.agent/evidence/c2-closeout-note-capture/VALIDATION.md) contains the local suite results, storage review and rollback procedure.
