# First Mate sprint review · #394

The command only proposes work. The seven original acceptance tests remain unchanged at SHA-256 `862cba8f805e7aafa79fa5e1f786ec160616856a9255509c89a2d2b355793e87`. See the [first cycle stop](BUDGET_STOP_REPORT.md). The Captain authorized a second cycle on December 17.

## Checks

- The focused suite passed 10/10. Cycle 2 first passed the frozen cases. A supplemental punctuation test caught the hash marker in numeric references. Named references for the tested Markdown delimiters fixed it. The display round-trip, hostile text and original assertions all pass together.
- Shell syntax, Python compilation, schema JSON parsing and doctor passed. Doctor reported zero warnings.
- The documented disposable-repository example produced [a proposal](proposal.md) and matching JSON. Editing the evidence without committing produced [an empty sprint](withheld.md). Each run used the same input revision.
- The focused CLI cases check byte equality across tracked files, untracked inputs and Git files after each invocation. The supplemental test verifies local Git-only subprocess calls, no Python socket connection and no execution of a configured clean filter. The CLI bypasses profile expansion and ignores ambient Python import paths.
- No UI, browser, deployment or build artifacts change in this CLI-only slice. The rollback is a revert of the feature commit. No daemon, data migration or active plan is created by the command.

## Review findings and limits

- Input is treated as data. Duplicate keys, unauthorized fields, invalid graphs, oversized JSON, absolute paths, traversal and symlinks are rejected. A hold takes precedence over priority. Dirty files and conflicting closeout decisions withhold the affected work. The proposal carries no execution authority.
- Evidence comparisons use the checked-out revision and raw file bytes. They do not prove the semantic truth of a supplied outcome. Review a stable, trusted local checkout. This is not a sandbox for malicious repositories or concurrent filesystem mutation.
- The output includes supplied summaries and references. The command never prints the referenced source files. Use non-sensitive candidate descriptions and review output before sharing.

## Regression result

`./tests/run.sh` passed 140 checks with zero failures. The nested Python suite ran 1,038 tests with 11 skipped, including the planner, status, wave and sprint suites. Existing warnings appeared in the review boundary docstring and dateutil. The staged diff passed whitespace and targeted secret checks.
