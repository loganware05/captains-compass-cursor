# Provider monitoring · #401

## Local smoke test

On December 18, 2026 at 08:09 UTC, a foreground watcher ran for two one-second intervals. A separate one-shot read matched all five remaining percentages and resets in the two T3 provider status snapshots. SIGINT stopped the watcher with exit code 0. No process was installed. No manual inputs were used.

| Provider and scope | Last observed remaining | Reset in Central time |
| --- | --- | --- |
| Cursor overall | 74.66% | Jan 12 2027 03:06:30 |
| Cursor Models | 74.02% | Jan 12 2027 03:06:30 |
| Other Models | 100% | Jan 12 2027 03:06:30 |
| Gemini 5-hour | 98.63% | Dec 18 2026 06:41:35 |
| Gemini weekly | 98.91% | Dec 25 2026 01:41:35 |

Both provider observations were stale, dated 07:51 UTC. The real coding recommendation held for refresh. Fresh recovery and reset transitions were exercised with fixtures. The live check compared T3's local records, without visual UI verification or forcing provider requests. No current balance can be inferred from stale records.

## Review and rollback

The reader uses fixed status filenames, bounded reads, nonblocking opens, symlink and hard-link checks and a five-second CLI deadline. It emits normalized fields only. It requires a trusted local T3 home. A forged status snapshot written by its owner cannot be distinguished from a genuine one. Explicit ambiguous account data is rejected. A cached status cannot establish continuity following an account switch.

Window labels, status, remaining, age and reset are available as text without color or browser interaction. CLI-only change, with no deployment, UI build or database migration. Interrupt the watcher, use --no-provider-status for the prior manual workflow, or revert the feature commit. Local rollback tag rollback/pre-provider-monitoring points to 5e5e158.

## Results

41 focused provider tests passed. The repository runner passed 140 checks including 1,078 orchestrator tests and 44 evaluations. Doctor reported zero errors and warnings. Shell syntax and staged whitespace checks passed. The existing escape-sequence warning in orchestrator/review/boundary.py remains.
