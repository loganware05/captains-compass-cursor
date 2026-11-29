# Evidence — bend-ci-enable (#322)

- Docs: `docs/ops/bend-strict-laws-ci.md`
- Verify: `./scripts/verify-bend-ci-var.sh` (workflow gate ok; var absent at ship)
- Captain/ops: `gh variable set COMPASS_BEND_STRICT_LAWS_CI --body 1`
- Rollback: `gh variable delete COMPASS_BEND_STRICT_LAWS_CI`
