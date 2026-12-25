# NorthStar mission control

Run from the NorthStar checkout. The default Markdown briefing shows alerts,
plan eligibility, runtime counts and a read-only checklist. Commands are
suggestions. The briefing never runs them or changes routing.

```sh
python3 -B -m orchestrator.bridge.mission_control --repo .
python3 -B -m orchestrator.bridge.mission_control --repo . --format json --out baseline.json
python3 -B -m orchestrator.bridge.mission_control --repo . --previous baseline.json \
  --portfolio-manifest portfolio.json --allowed-root "$HOME/projects" \
  --calibration-ledger outcomes.json --min-samples 3 \
  --codex-weekly-remaining 40 --format html --out briefing.html
```

Each input is optional. Use a Bridge snapshot or previous JSON briefing for
the comparison. The portfolio manifest lists repositories under `repos`.
Use `--allowed-root` to constrain their locations. Calibration reads measured
`records` and defaults to three samples per group. Runtime inspection defaults
to `--stale-minutes 30 --log-limit 10`.

JSON schema `northstar.mission_control.v1` includes the full snapshot and
checklist. Missing or failed optional sections are null. Check `alerts` for
`previous_snapshot_error`, `portfolio_error` or `calibration_error` even when
the process succeeds. Any alert sets `attention_required`.

Output goes to stdout unless you specify `--out`, which atomically replaces
the named file. Choose a separate destination from the inputs. Symlinked
output paths and invalid arguments cause a nonzero exit. HTML works offline.

To roll back, revert the feature commit and remove any reports you saved.
