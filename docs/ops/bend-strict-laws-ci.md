# Bend strict-laws CI enablement

Opt-in job: **`bend-law-integrity`** in `.github/workflows/ci.yml`.  
Gate: repository variable **`COMPASS_BEND_STRICT_LAWS_CI`** must equal `1`.

When the variable is unset or any other value, the job is **SKIPPED** and default CI stays green.

## Enable (Captain / ops)

```bash
# GitHub CLI (requires admin: repo variables)
gh variable set COMPASS_BEND_STRICT_LAWS_CI --body "1" \
  --repo loganware05/captains-compass-cursor

# Or: GitHub → Settings → Secrets and variables → Actions → Variables
# Name: COMPASS_BEND_STRICT_LAWS_CI
# Value: 1
```

Then push or re-run CI on `main` / a PR and confirm **Bend law integrity (opt-in)** is not SKIPPED.

## Verify (local)

```bash
./scripts/verify-bend-ci-var.sh
./scripts/verify-bend-ci-var.sh --expect-enabled   # fails if var != 1
./scripts/verify-bend-ci-var.sh --expect-skipped   # fails if var == 1
```

Doctor also reports the verify script presence and workflow `if:` condition.

## Rollback (unset)

```bash
gh variable delete COMPASS_BEND_STRICT_LAWS_CI \
  --repo loganware05/captains-compass-cursor
```

Or delete the variable in the GitHub UI. Next CI run: job **SKIPPED** again.

## Notes

- Does **not** change Bend laws, Lean proofs, or default required checks.
- Job still needs `COMPASS_BEND_PROOF_ENABLED=1` inside the workflow step (already set).
- Without Bend/Lean on the runner, the check fails closed on LAWS/SPEC drift vs `origin/main`.
- Related: `docs/integrations/bend-policy-proof.md`, plan `bend-ci-enable` / #322.
