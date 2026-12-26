# Deployment environment validation

Run after implementation in an isolated checkout with the Go toolchain from go.mod, Node and pnpm from package.json, Git, SQLite build dependencies, browser test dependencies and a registered disposable Actions runner labelled ubuntu-latest. Follow docs/development.md and docs/testing.md.

```sh
pnpm install --frozen-lockfile
TAGS="sqlite sqlite_unlock_notify" make build
./gitea web
```

Complete local setup, enable Actions and audit, provision the independent checkpoint destination and signing key, and create a private test repository. Use separate accounts for admin, writer, two independent reviewers with write access (one also on a designated team), unrelated writer and read-only auditor. Commit this file as .gitea/workflows/deploy.yml on release/v1. Use synthetic values only.

```yaml
name: deployment-check
on: push
jobs:
  staging:
    runs-on: ubuntu-latest
    environment: staging
    steps:
      - run: test "$KEY" = stage-test
        env:
          KEY: ${{ secrets.DEPLOY_KEY }}
  production:
    runs-on: ubuntu-latest
    environment: production
    steps:
      - run: test "$KEY" = prod-test
        env:
          KEY: ${{ secrets.DEPLOY_KEY }}
  ordinary:
    runs-on: ubuntu-latest
    steps:
      - run: test -z "$KEY"
        env:
          KEY: ${{ secrets.DEPLOY_KEY }}
```

1. With the default setting push once. Only ordinary runs. Enable ENVIRONMENTS under [actions] in custom/conf/app.ini and restart. Unknown targets still fail. Create both targets and set DEPLOY_KEY to the corresponding test strings. Configure production with the [example policy](contracts/environments.md), substituting real IDs.
2. Push again. Staging and ordinary pass. Inspect the first deployment view. Try self and unrelated votes, then both eligible voters. Check one person counts once. Restart during the ten-minute hold. Verify no early runner task, automatic release and masked logs. Repeat with a matching tag and feature branch. Both fail before notification. Test a fork PR using a pull_request trigger and ordinary run approval. Verify no deployment payload.
3. Repeat with repository and organisation fallback values and variables, updating assertions for ordinary jobs. Rotate a secret and verify metadata only. Inspect synthetic runner payloads for held, downstream, reusable and matrix cases. Disable during a hold and confirm no delivery. Require zero unintended deliveries (SC-001).
4. Batch two reviewed releases after cancelling one. Verify individual results. Remove a voter, change policy, move a ref, delete and recreate a target and simulate comparison failure in separate holds. Check [expected transitions](data-model.md). Reject one attempt, fail another after approval and retry. Repeat a success. Verify fresh waits and votes. Race final votes with timer and cancellation. Confirm at most one start and no start after accepted cancellation. Interrupt audit writes and verify no release.
5. For 1.29 use two repositories in one organisation. Check owner-only edits, conflicts and history isolation. With a test gate exercise blocked destination, redirect, outage, invalid signature, cross-attempt replay, rejection and valid approval. Confirm only instance admin can override one hold with reason and that an invalid ref remains denied.
6. Export actions:environment events. Divide production starts passing configured gates without override by all production starts, case-insensitive, targeting ≥99%. Report ungated and emergency counts over the same total. Reconcile every start with passes, explicit exceptions or no rules and compare timestamps against deadlines (SC-002–003). Group by environment and UTC week of hold exit. Compute median and p95 from entry to exit separately for released, rejected and cancelled holds (SC-004).
7. Give an auditor 20 sampled attempts and 30 minutes to reconstruct all revisions, people, times and outcomes. Verify altered, missing and truncated copies against trusted checkpoints. Have five reviewers independently explain and decide a change. At least four must succeed within five minutes (SC-005–006).

Run repository checks after implementation, including integration tests across the database matrix in docs/testing.md.

```sh
make fmt
make generate-swagger
make lint-go lint-js lint-css lint-templates
make test-backend
make test-frontend
make test-integration
make test-e2e
```

Run make tidy if go.mod changed. Capture dark-theme before/after screenshots for UI review.
