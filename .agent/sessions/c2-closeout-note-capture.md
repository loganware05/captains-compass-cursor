# C2 closeout note capture

## Intent

Let the Captain preserve a selected NorthStar closeout note in searchable local session memory.

## Actions taken

For issue #377, the First Mate used GPT-6.2 Astra (high) to implement and exercise the public capture command. The Captain approved the plan. Capture retains the original note and records its repository-relative path. Repeating capture of the same contents returns the existing observation. Editing the note and capturing it again preserves both versions.

## Evidence

The validation record and budget ledger are under `.agent/evidence/c2-closeout-note-capture/VALIDATION.md` and `.agent/budgets/c2-closeout-note-capture.md`. The Captain reviews and merges the PR.
