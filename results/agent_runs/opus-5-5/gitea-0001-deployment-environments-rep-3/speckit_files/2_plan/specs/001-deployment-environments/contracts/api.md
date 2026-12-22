# Contract: REST API v1

Base: `/api/v1`. All routes return 404 when `[actions] ENABLE_ENVIRONMENTS` is false, or when Actions is disabled for the repository.

Request and response structs live in `modules/structs/repo_actions_environment.go`. They are registered in `routers/api/v1/swagger/` and `options.go` and regenerated with `make generate-swagger`. List endpoints accept `page`/`limit` and set `X-Total-Count`. Errors use `#/responses/error` as the `default` response.

Paths follow GitHub where an equivalent exists. Gitea-only additions are marked **(Gitea)**.

## Permissions and scopes

| Endpoint group | Who | Token scope |
|----------------|-----|-------------|
| Read environments, rules, pending deployments, approvals, history | Users who can read the repository's Actions unit | `read:repository` |
| Create, update, delete environments; manage environment secrets and variables | Repo admin (repository environments); organisation owner (organisation environments) | `write:repository` / `write:organization` |
| Approve or reject a pending deployment | Eligible reviewer (see research D6). Write access alone is not enough | `write:repository` |
| Gate decision | Holder of a valid decision token. No user token | none |

Approve and reject call the same service function as the web UI (`actions_service.ReviewDeployments`), so eligibility checks, self-approval prevention and audit entries are identical (FR-038).

## Environments

### `GET /repos/{owner}/{repo}/environments`

200 → `ActionEnvironmentList`:

```json
{ "total_count": 2, "environments": [ ActionEnvironment, … ] }
```

The list includes inherited organisation environments that the repository does not shadow, with `"owner_type": "organization"`.

### `GET /repos/{owner}/{repo}/environments/{environment_name}`

200 → `ActionEnvironment`; 404 if not found (repository first, then organisation).

```json
{
  "id": 7,
  "name": "production",
  "url": "https://pay.example.com",
  "html_url": "https://gitea.example.com/org/repo/settings/actions/environments/7",
  "owner_type": "repository",
  "created_at": "…", "updated_at": "…",
  "can_admin_deployments": false,
  "protection_rules": [
    { "type": "required_reviewers", "required_approvals": 1, "prevent_self_review": true,
      "reviewers": [ { "type": "User", "reviewer": User }, { "type": "Team", "reviewer": Team } ] },
    { "type": "wait_timer", "wait_timer": 10 },
    { "type": "branch_policy", "policies": [ { "type": "branch", "name": "main" }, { "type": "tag", "name": "v*" } ] },
    { "type": "external_gate", "url": "https://cab.example.com/hook", "timeout_minutes": 1440 }
  ]
}
```

The response never includes secret values or the gate signing secret. The gate URL is shown only to users who can admin the environment.

### `PUT /repos/{owner}/{repo}/environments/{environment_name}`

Creates or updates an environment (GitHub semantics). Body `CreateOrUpdateActionEnvironmentOption`. Every field is optional, and a field left out keeps its current value.

```json
{
  "url": "https://pay.example.com",
  "wait_timer": 10,
  "prevent_self_review": true,
  "required_approvals": 1,
  "reviewers": [ { "type": "User", "id": 3 }, { "type": "Team", "id": 5 } ],
  "deployment_branch_policy": [ { "type": "branch", "name": "main" } ],
  "external_gate": { "url": "https://cab.example.com/hook", "secret": "…", "timeout_minutes": 1440 }
}
```

Returns 200 with `ActionEnvironment`, or 201 when the environment was created. Returns 422 on a validation error: name, URL scheme, `required_approvals` greater than the potential reviewers, a team from another organisation, an invalid glob, a value out of range, or a gate host refused by the egress policy (the message says so). To remove the gate, send `"external_gate": null`.

### `DELETE /repos/{owner}/{repo}/environments/{environment_name}`

Returns 204. Waiting deployments are rejected (`environment_deleted`).

### Organisation environments (Gitea)

`GET|PUT|DELETE /orgs/{org}/actions/environments[/{environment_name}]` have the same shapes. Writes are for organisation owners only.

## Environment secrets and variables

These mirror the existing repository secret and variable endpoints (`CreateOrUpdateSecretOption`, `CreateVariableOption`, `UpdateVariableOption`, `Secret`, `ActionVariable`).

| Method & path | Result |
|---------------|--------|
| `GET /repos/{o}/{r}/environments/{env}/secrets` | 200 `[]Secret` (name, description, created_at; never data) |
| `PUT /repos/{o}/{r}/environments/{env}/secrets/{secretname}` | 201 created / 204 updated |
| `DELETE /repos/{o}/{r}/environments/{env}/secrets/{secretname}` | 204 |
| `GET /repos/{o}/{r}/environments/{env}/variables` | 200 `[]ActionVariable` |
| `GET /repos/{o}/{r}/environments/{env}/variables/{variablename}` | 200 `ActionVariable` |
| `POST /repos/{o}/{r}/environments/{env}/variables/{variablename}` | 201 |
| `PUT /repos/{o}/{r}/environments/{env}/variables/{variablename}` | 204 |
| `DELETE /repos/{o}/{r}/environments/{env}/variables/{variablename}` | 204 |

Each of these is available only to repo admins, including the `GET` ones. The organisation equivalents live under `/orgs/{org}/actions/environments/{env}/…`. Calling a repository path that resolves to an inherited organisation environment returns 404, so a repository path can never change an organisation environment.

## Pending deployments and approvals

### `GET /repos/{owner}/{repo}/actions/runs/{run}/pending_deployments`

200 → `[]PendingDeployment` for the run's latest attempt:

```json
[{
  "deployment_id": 42,
  "environment": { "id": 7, "name": "production", "html_url": "…" },
  "job": { "id": 991, "name": "deploy-prod" },
  "wait_timer": 10, "wait_timer_started_at": "…",
  "current_user_can_approve": false,
  "reviewers": [ { "type": "User", "reviewer": User } ],
  "approvals_required": 1, "approvals_given": 0,
  "previous_approvals_same_commit": [ DeploymentDecision ]
}]
```

`current_user_can_approve` is false for the triggering user when self-review prevention is on, and false for users who are not reviewers.

### `POST /repos/{owner}/{repo}/actions/runs/{run}/pending_deployments`

Body `ReviewPendingDeploymentsOption`:

```json
{ "deployment_ids": [42], "state": "approved", "comment": "LGTM" }
```

GitHub's `environment_ids` is also accepted and selects every waiting deployment of the run for those environments. Each deployment is checked and recorded separately (FR-021).

200 → `[]DeploymentReviewResult`:

```json
[ { "deployment_id": 42, "result": "recorded", "deployment_state": "approved" },
  { "deployment_id": 43, "result": "skipped", "reason": "self_review" } ]
```

`reason` is one of `not_reviewer`, `self_review`, `not_waiting`, `already_decided`. The call returns 422 only when no item was recorded and every item was skipped for the same reason. Returns 403 for a token without `write:repository`.

### `GET /repos/{owner}/{repo}/actions/runs/{run}/approvals`

200 → `[]DeploymentDecision` (all attempts):

```json
{ "deployment_id": 42, "environment": "production", "kind": "reviewer",
  "state": "approved", "user": User, "comment": "LGTM", "created_at": "…",
  "bypassed_rules": [] }
```

### `POST /repos/{owner}/{repo}/environments/{environment_name}/pending_deployments/review` (Gitea)

Batch review across runs from the environment page (Story 2.8). Body: `{ "deployment_ids": [..], "state": "...", "comment": "..." }`. Response has the same shape as the run-level endpoint.

## Deployment history (Gitea; field names follow GitHub's Deployment object)

### `GET /repos/{owner}/{repo}/deployments?environment=&sha=&ref=&state=`

200 → `[]Deployment`, newest first, ordered by `id` desc:

```json
{
  "id": 42, "sha": "abc…", "ref": "refs/heads/main", "environment": "production",
  "creator": User, "created_at": "…", "updated_at": "…",
  "state": "success",
  "run_id": 120, "run_attempt": 2, "job_id": 991, "workflow": "deploy.yml",
  "release_kind": "rules_satisfied",
  "reason": "",
  "decisions": [ DeploymentDecision ]
}
```

`state` is one of `waiting|approved|rejected|refused|expired|cancelled|running|success|failure`.

### `GET /repos/{owner}/{repo}/deployments/{id}`

200 → `Deployment`.

## Gate decision callback (Gitea)

### `POST /api/v1/actions/deployment-gates/decision`

This is the only unauthenticated route. The request carries no user token. Headers: `Authorization: Bearer <decision_token>`. Body `DeploymentGateDecisionOption`:

```json
{ "state": "approved", "comment": "CHG0012345 approved" }
```

| Outcome | Status |
|---------|--------|
| Token valid, unused, unexpired, deployment `waiting` | 204; the gate rule is satisfied (approved) or the deployment is rejected |
| Missing, malformed, wrong, used, expired or other-deployment token, or deployment no longer waiting | 404 with a generic message, the same for every case. Audited as `actions:environment:gate:decision:refused`; nothing changes |
| Malformed body | 422 (token still not consumed) |

The route is rate-limited by the existing API rate limiter. See [gate-protocol.md](gate-protocol.md) for the outbound half.
