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

Add an environment variable. Variables are readable in the environment settings page and API:

```sh
curl --fail-with-body -X POST \
  -H "Authorization: token ${GITEA_TOKEN}" \
  -H 'Content-Type: application/json' \
  "${GITEA_URL}/api/v1/repos/${REPO_OWNER}/${REPO_NAME}/environments/production/variables" \
  -d '{"name":"RELEASE_CHANNEL","value":"stable"}'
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

Sign in as an eligible reviewer other than the run initiator and open `/<owner>/<repo>/actions/deployments`. Review one or more pending deployments. The API equivalents are `GET /repos/{owner}/{repo}/actions/runs/{run_id}/pending_deployments` and `POST /repos/{owner}/{repo}/actions/deployments/reviews`. Confirm the job becomes runnable only when every configured protection passes. Confirm the test job can read only the selected environment's values and that the secret-list response reveals only names and metadata.

Repeat with these negative cases:

- A reviewer rejects: the job becomes terminal and receives no environment values.
- The workflow uses an unknown environment or a disallowed ref: the job fails closed before runner assignment.
- A job targets another environment: neither environment's scoped values leak into the other job.
- Re-run the failed job for the same run and commit: completed approval is retained. Run a new workflow for the same commit: it requires its own gate decisions.
- Delete an environment with a pending job: the job fails closed and the deployment/event history remains queryable.

For organization precedence, create an organization environment at `/api/v1/orgs/{org}/actions/environments/{name}` and a same-named repository environment. Verify the repository environment supplies the values. Organization events are available from `/api/v1/orgs/{org}/actions/environments/events`; repository deployment history and events are available from `/api/v1/repos/{owner}/{repo}/actions/deployments` and `/api/v1/repos/{owner}/{repo}/actions/environment_events`.

For an external gate, set `protection_rules.external_gate` to an HTTPS URL and a shared secret. Verify the request's `X-Gitea-Gate-Signature`, then POST the same request ID, state, and comment to the supplied callback URL with an HMAC-SHA256 signature over the exact JSON body. Repeat the callback to confirm it is idempotent. An instance administrator can release a pending deployment from `/-/admin/actions/deployments` or `POST /api/v1/admin/actions/deployments/{deployment_id}/override`; both require a reason.

## 4. Run focused validation

From the repository root:

```sh
go test ./modules/actions/jobparser ./models/actions ./models/secret ./services/actions ./services/secrets
go test ./modelmigration/v29 -run '^TestAddActionsEnvironments$'
GITEA_TEST_DATABASE=sqlite go test ./tests/integration -run '^TestActions(EnvironmentAPI|DeploymentReviewAPI)$'
GITEA_TEST_E2E_FLAGS='tests/e2e/actions-environments.test.ts' make test-e2e
```

The focused integration test covers repository CRUD, write-only secrets, event filtering, pending review, and release. The browser test covers the repository settings view. See the [data model](data-model.md) and [interface contracts](contracts/actions-environments.md) for persisted state and request details.
