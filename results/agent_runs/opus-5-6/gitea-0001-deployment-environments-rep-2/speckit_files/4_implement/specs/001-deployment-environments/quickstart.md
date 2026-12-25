# Quickstart: Validating Deployment Environments

How to prove the feature works end to end. Shapes and rules are in [contracts/](contracts/) and [data-model.md](data-model.md).

## Prerequisites

- A development build: `make build`.
- A registered Gitea Runner with label `ubuntu-latest`, for the manual scenarios. Integration tests use the mock runner in `tests/integration/actions_runner_test.go`.
- In `app.ini`:

```ini
[actions]
ENABLED = true
ENVIRONMENTS_ENABLED = true

[audit]
RECORD_OUTPUT = database
```

- Users: `ravi` (repository admin), `dana` and `sofia` (write access), `eli` (no access). One repository with this workflow in `.gitea/workflows/deploy.yml`:

```yaml
on: [push, workflow_dispatch, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - run: test -z "${{ secrets.DB_PASSWORD }}"
  deploy:
    needs: test
    runs-on: ubuntu-latest
    environment: production
    steps:
      - run: test "${{ secrets.DB_PASSWORD }}" = "prod-value"
```

## Automated checks

```bash
go test ./models/actions/ ./models/audit/ ./services/actions/ ./services/audit/ ./modules/actions/jobparser/ ./modules/setting/
make test-integration#TestActionsEnvironment
make test-integration#TestAPIEnvironment
make test-migration
GITEA_TEST_E2E_FLAGS='tests/e2e/actions-environment.test.ts' make test-e2e
make lint-go lint-js lint-templates swagger-check
```

Run the integration tests on MySQL, PostgreSQL and MSSQL as well, because release and cancellation depend on row locking.

## Scenarios

### 0. Safe defaults

1. Remove both settings and start. The workflow above runs as before, `environment:` is ignored, and the new pages return 404.
2. Set only `ENVIRONMENTS_ENABLED = true`. Gitea refuses to start and names both settings.

### 1. Secret isolation (Story 1)

1. As `ravi`, create `production` with secret `DB_PASSWORD = prod-value` and no rules. The page warns that the secret is unprotected.
2. Push. Both jobs succeed: `test` does not see the secret, and `deploy` does.
3. Change the workflow to `environment: prodution`. The job fails with "environment does not exist", and none is created.

### 2. Independent approval (Story 2)

1. Require one approval, with reviewers `sofia` and `dana`.
2. As `dana`, push. The run shows `awaiting_approval`, no runner takes the job, and `sofia` is notified.
3. As `dana`, approve. It is refused because `dana` triggered the run.
4. As `sofia`, open the review page, check the commit and changes, and approve. The job starts within 30 seconds.
5. Repeat and reject. The job fails and never reaches a runner.

### 3. Fork (Stories 1 and 4)

As `eli`, open a pull request from a fork that prints the secret. Approve the fork run as `ravi`. The `deploy` job is refused.

### 4. Branches and timer (Story 4)

1. Allow only branch `main`, with a 2-minute wait.
2. Dispatch from `feature/x`. It is refused at once, and nobody is notified.
3. Push to `main` and approve immediately. The job starts no earlier than 2 minutes after it was held, even if Gitea is restarted in between.

### 5. Re-run (Story 5)

1. Let an approved deployment fail, then re-run it as `dana`. It starts without a new approval, and the audit log links to the original.
2. Change any rule and re-run. A new approval is required.

### 6. Batch (Story 6)

Hold three deployments, one of them triggered by `sofia`. As `sofia`, select all three and approve. Two are accepted, and one is refused with a reason.

### 7. API (Story 7)

```bash
curl -X PUT -H "Authorization: token $RAVI" -H "Content-Type: application/json" \
  -d '{"required_approvals":1,"reviewers":[{"type":"User","id":12}]}' \
  "$GITEA/api/v1/repos/acme/shop/environments/staging"
curl -H "Authorization: token $SOFIA" "$GITEA/api/v1/repos/acme/shop/actions/runs/$RUN/pending_deployments"
curl -X POST -H "Authorization: token $SOFIA" -H "Content-Type: application/json" \
  -d '{"deployment_ids":[91],"state":"approved"}' \
  "$GITEA/api/v1/repos/acme/shop/actions/runs/$RUN/pending_deployments"
```

The last call returns `accepted`. The same call with `$DANA`, with a job token, or with `?sudo=sofia` as an administrator returns 403.

### 8. Audit (Story 3)

1. Filter the audit log by `actions:environment`. One deployment shows start, hold, approve, release and complete. Delete the run, and the entries remain.
2. `gitea admin audit verify` exits 0.
3. In a test database, change one entry's `message`. Verification exits 1 and names that entry. Restore it, delete the newest entry, and verification fails again.
4. Make audit inserts fail (test hook) and approve. The approval is refused and the deployment stays held.

### 9. Second increment [1.29]

- Gate: a stub service gets a signed request. Its valid callback satisfies only the gate. Forged, replayed and mismatched callbacks all return the same 404. A gate address on `127.0.0.1` is not called.
- Break-glass: works only for an instance administrator with a reason. The deployment is labelled "Bypassed", and reviewers are notified. It is not available for refused deployments.
- Organisation environment: usable only by the selected repository.
