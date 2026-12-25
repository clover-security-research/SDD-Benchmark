# Validation after implementation

Use an isolated development instance with repository toolchain dependencies, SQLite, a registered runner labelled ubuntu-latest and disposable credentials. From the checkout build and start Gitea.

```sh
make help
TAGS="sqlite sqlite_unlock_notify" make build
./gitea web
```

Finish local installation. Enable Actions for a test repository. Create an admin, a writer who pushes the workflow, two independent writers, a reader and an authorized auditor. Put both independent writers on a team. Initially leave ENVIRONMENTS unset. Commit this job to .gitea/workflows/deploy.yml on release/test.

```yaml
name: deployment-check
on: [push]
jobs:
  staging:
    runs-on: ubuntu-latest
    environment: staging
    steps:
      - env:
          TARGET: ${{ vars.TARGET }}
          KEY: ${{ secrets.DEPLOY_KEY }}
        run: test "$TARGET" = staging && test "$KEY" = staging-canary
```

Use only synthetic canaries. Add sibling jobs with unique IDs for production and ordinary scope, changing expected strings and omitting environment on the ordinary job. Set ordinary repository values and distinct organization defaults. Use the [contracts](contracts/interfaces.md) for API checks.

1. **Isolation** — Push while off. Only the ordinary job runs. Set ENVIRONMENTS = true under [actions] in custom/conf/app.ini and restart. Create staging and production with matching values. Confirm case duplicates fail, writer edits fail and secrets cannot be read. Push again and check all three exit codes. Exercise masking with a disposable secret printed in a test step and inspect downloaded logs. Repeat with unknown target and a fork PR workflow after ordinary approval. Verify no targeted task or scoped value reaches a runner for denied jobs.
2. **Review and scheduling** — Configure production as in the contract using actual IDs. Push twice. Verify held status, notifications, comparison and running siblings. Approve both selected proposals as the overlapping team member. Expect one vote each. Test reader, author and repeated votes. Approve only one with the second writer. Restart before minute ten and confirm no early dispatch. Leave the other past minute ten, then reject it. Test a same-name tag and unmatched branch, expecting denial before notification.
3. **Freshness** — Rerun a success and a failed job. Check fresh votes and retained evidence. Remove a voter’s access before release. Change a variable, recreate the target, disable the setting and cancel in separate pending runs. Verify stale decisions fail. Race final approval with rejection and two runner claims in integration tests. Assert one outcome and at most one task. Inject an audit insert failure and verify no release.
4. **Audit** — Delete the target and filter actions:environment. Reconstruct approvals, denial, unrestricted release and terminal outcomes. Verify an intact export, edit a decision and separately remove the last row. Both altered copies must fail verification. Check [required fields](data-model.md) without workflow output.
5. **1.29** — Grant two owned repositories the same target. Try local shadowing and revoke a grant during review. Use an allowed HTTPS test service, then a blocked redirect and timeout. Verify pending state. Approve one request twice and reject another. Try mismatched credentials and late decisions. Confirm only an independent site admin can override with confirmation and reason. Check history isolation and every bypass in audit.

## Automated checks

Run after implementation. The integration test name and e2e path below are proposed coverage.

```sh
make fmt
make tidy
make generate-swagger
make lint-go lint-js lint-css lint-templates
make test-migration
go test ./models/actions/ ./services/actions/ ./services/audit/
make test-integration#TestActionsDeploymentEnvironments
pnpm exec vitest ActionRunView
GITEA_TEST_E2E_FLAGS='actions-deployment-environments.test.ts' make test-e2e
```

Repeat integration and migration checks on supported databases per docs/testing.md. Use a controlled clock for timer ordering and deterministic status assertions for browser tests.

## Pilot acceptance

Require zero isolation failures and complete authorization evidence for every sampled start. For production starts in pilot repositories divide starts passing configured protection by all production starts, targeting ≥99%. Report unrestricted starts and exceptions separately. Compute median and p95 from paired hold entry and exit times including cancellations. Give five auditors five minutes each to identify SHA, authorizers, decision times and result from audit alone. Require at least four successes and complete sampled evidence.
