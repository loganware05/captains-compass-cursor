# K1 verification · December 21, 2026

Base and rollback checkpoint at `71ee0a7` on `rollback/pre-kernel-plan-authority`. The [budget ledger](../../budgets/kernel-plan-authority.md) records the pre-implementation matrix digest. Its contents remained unchanged through review.

## Adversarial review

- Inspected the T3 CLI and service, including explicit and environment-selected live mode. Both require the current plan before adapter construction. A fixture flag cannot supersede a present plan or simulate a missing one at a checkout root. The isolated I6 probe uses a temporary directory.
- Inspected wave CLI and service calls. Alternate source paths cannot replace the active document. Path components reject symlinks and IDs exclude traversal. Denials report policy reasons without quoting plan contents.
- Verified stale ledgers survive forced initialization unchanged and remain inspectable. The service checks plan and ledger again after merge lookup. The initial ledger stays in memory until merge verification succeeds. A paused ledger cannot be reset by force.
- Tested malformed and conflicting declarations, comments, code fences, negation, mismatched identity, paused and revoked execution, merge retries and changed documents. Mocks check provider calls and disposable roots capture local effects.
- This gate trusts the repository owner and filesystem. It does not authenticate the Captain or lock concurrent writers. The second read narrows the race during merge verification. There is still a window between checks and I/O. Approval writers, hooks and direct use of lower-level transports are outside K1.

## Validation

The focused run covered 55 Kernel, T3, wave, I6 and sprint tests. All passed. Compiled the ten changed Python files, checked shell syntax and inspected the staged diff. No user interface, browser, deployment or production build target changed. No real provider start or paid inference was used for validation.

See [rollback and worked examples](../../../docs/guides/kernel-plan-authority.md).

Final doctor run reported zero errors and zero warnings. The repository runner passed 140 checks including approval hooks and 44 evaluations. Its orchestrator suite ran 1,108 tests with 11 skips and no failures. The runner also printed existing Python warnings from the review boundary and dateutil.
