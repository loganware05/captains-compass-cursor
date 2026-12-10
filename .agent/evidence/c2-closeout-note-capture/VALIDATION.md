# C2 closeout note capture verification

Issue #377. Implementation commit `5eb4a3b` on baseline `50b994f`.

## Public CLI and storage review

- Eight focused tests passed across the capture and existing JSON ingest suites. Three simultaneous captures of a template note produced one timeline entry. Search and show returned the note with its Intent summary, complete body, relative source and both authority flags false. Editing and recapturing the note created a second entry.
- Disabling either feature gate blocked capture. Tests also covered a missing note, a directory, outside-tree paths, a symlink escape, empty content, invalid UTF-8, NUL bytes and a synthetic secret. The rejected inputs created no observation store, and stderr omitted the synthetic secret.
- In a temporary repository, a CRLF note round-tripped byte for byte. A repeated capture with a different clock value preserved the stored record and timestamp. An existing symlink at the observation filename was refused. A simulated publication failure left the observations directory empty.
- Reviewed the feature gates, destination resolution, secret checks, schema validation and atomic publication path. The public command runs locally and keeps both execution authority fields false.

## Integration and integrity

- Doctor reported zero errors and warnings. The full harness reported 140 passes and zero failures. Its orchestrator suite ran 1,015 tests with 11 skips. The standalone eval suite reported 44 passes and zero failures.
- The source inventory matched all 1,405 baseline entries. Tracked test fixtures and the disposable validation checkout were clean afterward. Shell syntax and diff whitespace checks passed.
- Captured the branch's own session note in a disposable product repository. An initial smoke assertion incorrectly expected a match on a body-only word (`Astra`). C2 searches title, summary and keywords. Searching for `closeout` returned the record, and showing its ID returned the full note with the model attribution. Documented the search boundary in the handbook.

## Rollback

Revert the merged change in a reviewed PR. The checkpoint `rollback/pre-c2-closeout-note-capture` identifies the previous code at `50b994f`. Existing JSON observations remain readable through the previous search and show commands. Leave captured observations and source notes in place.
