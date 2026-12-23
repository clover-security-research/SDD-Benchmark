# Quickstart: Validate Deployment Environments

This guide is for validation after the feature is implemented. It uses a development Gitea instance with Actions enabled and at least one registered runner. API examples use a personal access token with repository administration permission; use a separate test repository and non-production secret values.

## 1. Create an environment and write-only secret

Set the test values for your instance:

```sh
export GITEA_URL='http://localhost:3000'
export GITEA_TOKEN='<repository-admin-token>'
export REPO_OWNER='<owner>'
export REPO_NAME='<repository>'
```

Create a protected environment:

```sh
curl --fail-with-body -X PUT \
  -H "Authorization: token ${GITEA_TOKEN}" \
  -H 'Content-Type: application/json' \
  "${GITEA_URL}/api/v1/repos/${REPO_OWNER}/${REPO_NAME}/environments/production" \
  -d '{"protection_rules":{"reviewers":[{"type":"user","id":<REVIEWER_ID>}],"required_approvals":1,"wait_timer":0,"branch_policies":["refs/heads/main"]}}'
```

Save a test-only secret. The response must not contain the submitted value:

```sh
curl --fail-with-body -X PUT \
  -H "Authorization: token ${GITEA_TOKEN}" \
  -H 'Content-Type: application/json' \
  "${GITEA_URL}/api/v1/repos/${REPO_OWNER}/${REPO_NAME}/environments/production/secrets/STAGING_MARKER" \
  -d '{"data":"test-only-value"}'
```

## 2. Target the environment from a workflow

Add a workflow job targeting `production`:

```yaml
jobs:
  deploy:
    environment: production
    runs-on: ubuntu-latest
    steps:
      - name: Check the environment value
        env:
          STAGING_MARKER: ${{ secrets.STAGING_MARKER }}
          OTHER_ENV_MARKER: ${{ secrets.OTHER_ENV_MARKER }}
        run: |
          test "$STAGING_MARKER" = "test-only-value"
          test -z "$OTHER_ENV_MARKER"
```

Push to the allowed ref and start the workflow. Confirm the job appears as pending approval, no runner task is created for it, and the reviewer sees the commit, workflow, and changes since the last successful deployment (or the default branch when there is no prior success).

## 3. Approve and verify release

Sign in as an eligible reviewer other than the run initiator and approve the deployment in the pending deployment view. Confirm the job becomes runnable only when every configured protection passes. Confirm the test job can read only the selected environment's value and that the secret-list response reveals only names and metadata.

Repeat with these negative cases:

- A reviewer rejects: the job becomes terminal and receives no environment values.
- The workflow uses an unknown environment or a disallowed ref: the job fails closed before runner assignment.
- A job targets another environment: neither environment's scoped values leak into the other job.
- Re-run the failed job for the same run and commit: completed approval is retained. Run a new workflow for the same commit: it requires its own gate decisions.
- Delete an environment with a pending job: the job fails closed and the deployment/event history remains queryable.

For the later rollout, repeat with a same-named repository and organization environment, an authenticated external gate callback (including duplicate and stale callbacks), and an instance-admin override with a required reason.

## 4. Run focused validation

From the repository root:

```sh
go test ./modules/actions/jobparser ./models/actions ./models/secret ./services/actions ./services/secrets
go test ./modelmigration/...
GITEA_TEST_DATABASE=sqlite make test-integration#TestActionsEnvironments
GITEA_TEST_E2E_FLAGS='tests/e2e/repo-settings.test.ts' make test-e2e
```

The Actions environment integration test should cover the API and task-release boundary; the e2e test should cover environment setup and reviewer interaction. The later rollout adds focused cases for organization precedence, external gate authentication/idempotency, history filtering, and emergency override. See the [data model](data-model.md) and [interface contracts](contracts/actions-environments.md) for persisted state and request details.
