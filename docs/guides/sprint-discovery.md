# Discover sprint candidates

Start with an objective ID and a trusted, stable Git checkout. Run the control repository launcher from its root. The default reads local records only. The second command explicitly asks the authenticated GitHub CLI to list open issues.

```bash
./scripts/northstar sprint discover --objective first-mate
./scripts/northstar sprint discover --objective first-mate --github loganware05/captains-compass-cursor --format json
```

Use `--repo DIR` to inspect another checkout. This preview writes only to stdout. It never starts agents, refreshes provider quotas, grants approval, edits the tracker or advances an execution ledger. A valid empty sprint exits 0. Invalid or incomplete input exits 2. Review the decision before requesting a separate implementation plan.

## Where work comes from

- Tracked root PROGRESS.md and IMPLEMENTATION_PLAN.md support one JSON object per line beginning with the literal prefix `Sprint: ` at column one outside fenced examples. The plan header also recognizes a standalone `- Issue: #123` line and a plain `- Status: paused`, deferred, stopped, unauthorized or completed line before the first level-two heading. Stopped maps to paused. Approval alone confers no sprint eligibility.
- The tracked N1 closeout ledger supplies IDs and dispositions. Use canonical issue IDs such as `issue-17`. Other IDs stay separate. History, links in prose, comments and issue titles do not define work. No inference fills missing priority, risk, dependencies or acceptance checks.
- Optional GitHub observations supply only canonical issue identity, state and update time. The fixed GraphQL query excludes pull requests, bodies, comments and titles. It reads at most four pages of 50 open issues, with a 15-second timeout per page. A changing count, missing page, duplicate, authentication failure or wrong origin stops the command. No automatic fallback. The list is a point-in-time observation and concurrent changes can require a refresh.
- GitHub and annotations require a matching github.com origin over HTTPS or SSH. The CLI uses the existing gh login only for `--github`. Keep input paths relative to the target root. Use tracked evidence, no symlinks, and non-sensitive summaries. Sensitive-looking assignments and token patterns are rejected. This check cannot recognize every secret.

## Reproduce a decision change offline

This example creates a disposable repository with a synthetic origin. No network access is needed. A tracked progress record supplies planning fields. There is no hand-authored candidate file.

```bash
demo=$(mktemp -d)
git -C "$demo" init -q
git -C "$demo" remote add origin https://github.com/example/demo.git
cat > "$demo/PROGRESS.md" <<'RECORD'
Sprint: {"id":"issue-17","objective":"keyboard","outcome":"Fix focus order","acceptance":"Tab reaches every field once","priority":1,"risk":"low","effort":"small","dependencies":[],"evidence":["PROGRESS.md"]}
RECORD
git -C "$demo" add PROGRESS.md
git -C "$demo" -c user.name=Example -c user.email=test@example.invalid commit -qm facts
sha=$(git -C "$demo" rev-parse HEAD)
now=$(date -u +%Y-%m-%dT%H:%M:%SZ)
for state in open closed; do
  cat > "$demo/$state.json" <<JSON
{"version":"1","repository":"example/demo","revision":"$sha","observed_at":"$now","complete":true,"issues":[{"number":17,"state":"$state","updated_at":"$now"}]}
JSON
  ./scripts/northstar sprint discover --repo "$demo" --objective keyboard --snapshot "$state.json"
done
```

The open snapshot supplies the last missing field. The closed snapshot marks the same item completed, leaving no ready work. Both observations use the original timestamp. For real inputs, save the actual observation time and full SHA. Do not refresh stale records by editing timestamps. A snapshot is a trusted operator export with complete coverage, not authenticated proof of GitHub state.

## Add Captain decisions

Supply `--annotations decisions.json` to fill gaps or place holds on already discovered items. For the example above, prepare the following file in the disposable repository.

```bash
cat > "$demo/decisions.json" <<JSON
{"version":"1","repository":"example/demo","revision":"$sha","items":{"issue-17":{"status":"paused"}}}
JSON
./scripts/northstar sprint discover --repo "$demo" --objective keyboard --snapshot open.json --annotations decisions.json
```

A hold always wins, including over an open issue. A disagreement between other fields withholds the record for clarification. A missing dependency blocks its descendants. A closed issue needs complete, verified prerequisite metadata before dependent work can rely on it. An active local issue absent from a requested issue list is withheld. Absence never proves completion. An unavailable, future or older-than-24-hours observation, invalid update time or snapshot revision mismatch withholds ranking. Dirty plan or progress inputs must be reconciled first.

## Read and export

Markdown is the default. JSON v1 includes coverage, local observation time, source revision, per-field provenance, issue observations, findings, the proposal and a v1 export. Check coverage before acting. Local mode makes no claim about remote freshness. The proposal uses the [existing ranking and candidate rules](first-mate-sprint.md). Use `--size` for 1–20 slots, default 3. Limit inputs to 256 KiB per JSON file or source document, 500 discovered records and 100 fully specified candidates. A record must meet the existing schema before ranking.

Use `--format candidates` to emit selected ready items and their completed prerequisites only. This projection omits remote provenance. Keep the full report and repeat discovery before acting. The existing `sprint propose` command checks local evidence only. Revert the discovery commit to roll back. No services or stored runtime state need cleanup.
