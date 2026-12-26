# Quickstart: Validating Deployment Environments & Approval Gates

**Plan**: [plan.md](plan.md) | **Contracts**: [contracts/](contracts/) | **Data model**: [data-model.md](data-model.md)

This guide proves the feature works end to end. It contains no implementation; test names are the ones the tasks are expected to create.

## Prerequisites

- A build of this branch: `make build` (see `docs/development.md`).
- `custom/conf/app.ini` with:

  ```ini
  [actions]
  ENABLED = true
  ENVIRONMENTS_ENABLED = true

  [audit]
  RECORD_OUTPUT = database
  ```

- An Actions runner registered to the test repository.
- Users: `ravi` (repository admin), `dana` (write access), `sofia` (write access, reviewer), `eli` (no write access, owns a fork), `admin` (instance administrator).
- A repository `acme/shop` in an organisation `acme`, with this workflow on `main`:

  ```yaml
  on: [push, workflow_dispatch]
  jobs:
    staging:
      runs-on: ubuntu-latest
      environment: staging
      steps: [{run: 'echo "key=${{ secrets.API_KEY }}"'}]
    production:
      runs-on: ubuntu-latest
      environment: production
      steps: [{run: 'echo "key=${{ secrets.API_KEY }} db=${{ secrets.DB_PASSWORD }}"'}]
  ```

## Automated checks

```bash
# unit tests for models and the gate
go test -run 'Environment|Deployment' ./models/actions/ ./models/secret/ ./services/actions/ ./services/audit/

# integration tests (SQLite by default)
make test-integration#TestActionsEnvironment
make test-integration#TestAPIActionsEnvironment

# migration, lint, API spec
make test-backend#Test_AddActionEnvironments
make lint-go lint-templates lint-js
make generate-swagger && make swagger-check
```

Expected: all pass. The integration tests drive a mock runner, so they need no real runner.

## Manual scenarios

Each scenario lists the expected outcome; details of requests and responses are in the contracts.

### 1. Secret isolation (Story 1)

1. As `ravi`, create `staging` and `production` under Settings → Actions → Environments. Add `API_KEY` with different values to each and `DB_PASSWORD` to `production` only. Add a repository secret `API_KEY` as well.
2. As `dana`, run the workflow.

Expected: both jobs run. Each log shows its own masked `API_KEY`; the `staging` job's `DB_PASSWORD` is empty. The environment list warns that both environments hold secrets without protection rules. `dana` cannot open the environment settings. Editing a secret never shows its value.

Rename `production` in the workflow to `prodution` and run again: that job fails with "Environment `prodution` is not defined" and no environment appears.

### 2. Required reviewers (Story 2)

1. As `ravi`, add `sofia` and `dana` as reviewers of `production` with 1 required approval.
2. As `dana`, run the workflow.

Expected: `staging` runs; `production` shows "Awaiting approval"; `sofia` is notified and `dana` is not. `dana` cannot approve (self-review). A third writer who is not a reviewer cannot approve. `sofia` opens the deployment review, sees commit, branch, trigger, workflow and the comparison link, approves, and the job runs with its secrets. Repeat and reject: the job fails and its log never contains the secret.

Call the review route with the job's own token from inside a workflow step: 403.

### 3. Audit trail (Story 3)

As `admin`, open the audit log and choose the action filter `actions:environment`.

Expected: for the deployment approved above there are entries for start, approve, release and complete sharing one deployment ID, each with actor, repository, environment and commit; the refused approval attempts are present with their reason; secret entries name the secret and contain no value. Delete `staging`: its earlier entries and its deployment history remain.

### 4. Branch policy and wait timer (Story 4)

1. Restrict `production` to branch patterns `main` and `release/*` and set a 2-minute timer.
2. Push the workflow to `feature/x`, then run it on `main`.

Expected: on `feature/x` the `production` job fails at once and no reviewer is notified. On `main` it is held; approving immediately does not start it until 2 minutes after it was held. Cancelling the run while held ends the deployment as cancelled.

### 5. Re-run (Story 5)

1. Make the `production` job fail (`run: exit 1`), run on `main`, approve, let it fail.
2. Re-run the failed job.

Expected: it proceeds without approval and the audit log has an approval-reuse entry naming the original approvers. Then change the timer and re-run again: it is held. Re-running a successful deployment is also held.

### 6. External gate (Story 6)

1. Start a local receiver that prints request headers and body, and permit its host in `[security] ALLOWED_HOST_LIST`.
2. As `ravi`, set the gate address on `production`. Trying `http://127.0.0.1:…` without the allow-list entry is refused when saving.
3. Run the workflow on `main` and approve as `sofia`.

Expected: the receiver gets one signed request as in [contracts/external-gate.md](contracts/external-gate.md); the job stays held. Posting a decision without the token, with a token from another deployment, or opening the callback address in a signed-in browser changes nothing and is audited. Posting `approved` with the token releases the job; posting again returns 403.

### 7. Organisation environment (Story 7)

As an owner of `acme`, create organisation environment `eu-prod` with a secret and a reviewer. Target it from `acme/shop`.

Expected: the rule is enforced and the secret delivered after approval. `ravi` sees `eu-prod` as inherited and read-only. After `ravi` creates a repository `eu-prod`, jobs use it and never receive the organisation's secret.

### 8. Break-glass (Story 8)

With deployments held for two environments in one run, as `admin` force one with a reason.

Expected: only that job proceeds; history shows "released by break-glass" with no approvers; the audit log has a break-glass entry with reason and bypassed rules; reviewers and repository admins are notified. `ravi` attempting the same is refused and audited. An empty reason is refused.

### 9. Feature switch (FR-001, SC-010)

Set `ENVIRONMENTS_ENABLED = false` and restart.

Expected: environment pages and API routes return 404, the workflow runs as before the feature existed, and no environment secret appears in any job. Definitions and history are intact when the switch is turned on again.
