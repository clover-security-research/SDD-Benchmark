# Actions Environment Contracts

This document defines the workflow, web/API, and external-gate interfaces planned for the feature. API request and response structs will be added to `modules/structs` and registered in Gitea's Swagger generation when implemented. List endpoints use Gitea pagination and `X-Total-Count`.

## Workflow YAML

A job can target a configured environment by name. An optional URL is displayed with the deployment.

```yaml
jobs:
  deploy:
    environment:
      name: production
      url: https://example.invalid/releases
    runs-on: ubuntu-latest
    steps:
      - run: ./deploy.sh
```

The scalar form `environment: production` is also accepted. The environment must already exist and be available to the repository. Unknown or deleted environments fail the job before runner assignment. A job receives its target environment's secrets and variables only after all protection rules pass. Jobs without an environment do not receive environment-scoped values.

## Environment Management API

These routes use GitHub-compatible route shapes, adapted to Gitea's API conventions. Repository environment CRUD and values are in the initial capability set. Organization environments are added in the later rollout.

| Method and path | Behavior |
|---|---|
| `GET /repos/{owner}/{repo}/environments` | List repository environments visible to the caller. |
| `GET /repos/{owner}/{repo}/environments/{environment_name}` | Get environment configuration, protection rules, and value names. Secret values are omitted. |
| `PUT /repos/{owner}/{repo}/environments/{environment_name}` | Create or update the environment and protection configuration. Requires repository administration permission. |
| `DELETE /repos/{owner}/{repo}/environments/{environment_name}` | Delete configuration, remove scoped values, fail pending deployments closed, and retain deployment/event history. |
| `GET /repos/{owner}/{repo}/environments/{environment_name}/secrets` | List secret names and metadata, never values. |
| `PUT /repos/{owner}/{repo}/environments/{environment_name}/secrets/{secret_name}` | Create or replace a secret value; response never returns the saved value. |
| `DELETE /repos/{owner}/{repo}/environments/{environment_name}/secrets/{secret_name}` | Remove the named secret. |
| `GET /repos/{owner}/{repo}/environments/{environment_name}/variables` | List environment variables. |
| `POST /repos/{owner}/{repo}/environments/{environment_name}/variables` | Create an environment variable. |
| `PATCH /repos/{owner}/{repo}/environments/{environment_name}/variables/{variable_name}` | Update a variable. |
| `DELETE /repos/{owner}/{repo}/environments/{environment_name}/variables/{variable_name}` | Remove a variable. |

The environment configuration accepts an optional URL and a `protection_rules` object with `reviewers`, `required_approvals`, `wait_timer`, and `branch_policies`. A reviewer entry identifies a user or team. Ref patterns use explicit `refs/heads/` or `refs/tags/` prefixes. External gate configuration is added in the later rollout. An approval count larger than the eligible reviewer set is rejected. A caller must have the same repository/organization permission required by the corresponding web action.

Example create/update body:

```json
{
  "url": "https://example.invalid/releases",
  "protection_rules": {
    "reviewers": [{"type": "user", "id": 17}],
    "required_approvals": 1,
    "wait_timer": 0,
    "branch_policies": ["refs/heads/main"]
  }
}
```

The later rollout adds organization-scoped equivalents under `/orgs/{org}/actions/environments` and nested value routes. When the repository and organization both define the same normalized name, repository configuration is used.

## Pending Deployment Review

The UI displays a pending deployment's environment, commit, workflow, current gate status, and compare link against the last successful deployment (or the repository default branch when none exists).

| Method and path | Behavior |
|---|---|
| `GET /repos/{owner}/{repo}/actions/runs/{run_id}/pending_deployments` | List held deployment attempts for the run and their environment/gate state. |
| `POST /repos/{owner}/{repo}/actions/deployments/reviews` | Batch review selected deployment IDs, recording one independent decision for each. |
| `GET /repos/{owner}/{repo}/actions/deployments?environment={name}` | Later rollout: paginated deployment history, including result, commit, approvers, gate outcomes, and timestamps. |
| `GET /repos/{owner}/{repo}/actions/environment-events?environment={name}&action=actions:environment` | Later rollout: paginated append-only event history filterable by the `actions:environment` family. |

Batch review body:

```json
{
  "deployment_ids": [41, 42],
  "state": "approved",
  "comment": "Release reviewed"
}
```

`state` is `approved` or `rejected`. The response reports a result for every deployment ID so each decision can be audited independently. A user can decide only for configured reviewer identities with current repository write permission. The initiator cannot approve their own attempt. Rejection is terminal for that attempt.

The external-client API and web form use the same permission checks and service methods. Missing/inaccessible records return the repository's standard not-found/permission errors; invalid state changes return a conflict or validation error.

## External Approval Gate (Later Rollout)

When a pending deployment reaches an external gate, Gitea sends an HTTPS `POST` to the configured service. The payload contains the request ID, deployment ID, repository, environment, workflow run/job, source commit and ref, initiating actor, and the absolute callback URL. It contains no secrets or variables.

```json
{
  "request_id": "opaque-per-attempt-id",
  "deployment_id": 41,
  "repository": "owner/repo",
  "environment": "production",
  "run_id": 123,
  "job_id": "deploy",
  "commit_sha": "0123456789abcdef",
  "ref": "refs/heads/main",
  "initiator": "ravi",
  "callback_url": "https://gitea.example/api/v1/repos/owner/repo/actions/deployments/41/gate-decision"
}
```

Gitea signs the exact request body with HMAC-SHA256 using the environment's configured gate secret and sends it in `X-Gitea-Gate-Signature`. The service posts a JSON decision to the callback URL and signs the exact callback body with the same secret and header. The body is:

```json
{
  "request_id": "opaque-per-attempt-id",
  "state": "approved",
  "comment": "Change request CR-123 approved"
}
```

The callback is accepted only when its signature is valid, request ID matches the active attempt, and the attempt remains pending. Duplicate or terminal-state callbacks have no effect. `state` is `approved` or `rejected`. Invalid signatures, IDs, state, or destination do not release the job. The service must not follow redirects to a different host or connect to local/sensitive instance destinations.

## Emergency Override (Later Rollout)

An instance administrator can use the admin UI or `POST /admin/actions/deployments/{deployment_id}/override` with a non-empty `reason`. The operation clears remaining gates, releases the job, and records the administrator, repository, environment, commit, timestamp, reason, and override outcome. The route is unavailable to repository and organization administrators.
