# Temporary repository cleanup for issue #360

Before this change, 27 passing tests left 59 ignored paths under three directories in the source checkout. A clean Git status concealed all 11 fixture repositories.

| Test module | Fixture repositories per pass | Original assertion calls |
| --- | ---: | ---: |
| C3 difficulty assessment | 1 | 29 |
| C2 session memory | 3 | 18 |
| Plan waves | 7 | 36 |

## Implementation review

Each case that allocates a directory registers its cleanup with unittest before seeding files or calling a service. Teardown owns only the newly allocated directory. The C3 fixture still links to the control checkout's skills and sets the control root. The session memory and wave tests still invoke their original services and CLI commands. Comparing assertion call syntax trees against baseline `af12f41` found all 83 identical and in the same order within each module.

Review of the first implementation identified a shared import that depended on unittest discovery. The final implementation at `1b858c0` keeps allocation local to each module, including for dotted-module invocation.

## Verification method

A clean clone supplied the baseline. A Python audit hook observed each matching `tempfile.mkdtemp` event under a controlled external `TMPDIR`. After each targeted run the verifier checked allocation counts, resolved paths, removal of every root and an empty temporary parent. It compared the recursive source `.agent` inventory (names, modes, modification times, hashes and symlink targets) and Git status including untracked files with the baseline.

The failure probe ran one existing case per module and interrupted initialization immediately after cleanup registration. It wrote a partial fixture, raised a distinctive exception, and verified that unittest reported the exception and removed the fixture.

## Rollback

Revert the merged PR through review. The local rollback checkpoint `rollback/pre-temporary-test-roots` points to `af12f41`.

## Repeat the targeted cases

From the repository root, use a fresh checkout and an external temporary directory.

```sh
(
  set -eu
  TMPDIR=$(mktemp -d)
  export TMPDIR
  trap 'rmdir "$TMPDIR"' EXIT
  for pass in 1 2; do
    for module in test_c3_cognitive_core_difficulty_fit test_c2_session_memory test_plan_waves; do
      PYTHONPATH=. python3 -m unittest discover -s tests/orchestrator -p "$module.py"
    done
    for name in tmp-c3-tests tmp-session-memory-tests tmp-plan-waves-tests; do
      test ! -e ".agent/$name"
    done
    test -z "$(ls -A "$TMPDIR")"
  done
)
```

## Observed results

Both targeted passes completed all 27 cases without skips or errors and removed all 11 fixture roots. All three interrupted cases released their partially initialized directories. The separate dotted-module invocation under Python 3.12 passed all nine plan-wave cases. Each run left Git status empty. All five inventories (baseline and four subsequent snapshots) contained 1,365 paths and had SHA-256 `5a2aac39d8d2a3f78bb1eeba440d7e4fdf6389f1430112e2d6d3700bd74a8def`.

Doctor passed with zero errors and zero warnings in both the clean implementation clone and the issue worktree.

The full suite passed all 139 checks, including the orchestrator suite (1,012 cases, 11 skipped) and all 43 evaluations. The three targeted source directories were absent at completion and Git status was clean.

The full suite added 32 unrelated paths under `.agent`: capabilities (1), experience (2), runs (3), specialized datasets (4), specialized GPU jobs (4), training exports (1), UI (2), C1 temporary fixtures (1), C4 temporary fixtures (2), specialized dry-run fixtures (7), and specialized model fixtures (5). Eight existing entries also changed metadata. All baseline paths remained present.
