# Contract: REST API (`/api/v1`)

Paths and field names follow GitHub where the behaviour is the same
(<https://docs.github.com/en/rest/deployments/environments>,
<https://docs.github.com/en/rest/actions/workflow-runs>); differences are marked **Gitea**.
Every route answers 404 while `[actions] ENVIRONMENTS` is off. List endpoints take `page` and `limit` and set `X-Total-Count`. Errors use the standard error response.

## Permissions

| Label | Meaning |
|-------|---------|
| admin | repository admin; for `/orgs/...` routes, organisation owner (FR-003) |
| reader | may read the repository's Actions unit (FR-041) |
| reviewer | passes the eligibility rules in [data-model.md](../data-model.md#eligibility-to-review-fr-015-fr-016) |
| site admin | instance administrator (FR-037) |

Every route except the plain `GET`s refuses a request authenticated with a workflow job token with 403, whatever permissions the job declared (FR-040).

## Environments

Token scope: `repository` (`organization` for `/orgs/...`).

| Method | Path | Who | Result |
|--------|------|-----|--------|
| GET | `/repos/{owner}/{repo}/environments` | reader | 200 `Environment[]`; includes organisation environments that apply, marked by `level` |
| GET | `/repos/{owner}/{repo}/environments/{environment_name}` | reader | 200 `Environment` |
| PUT | `/repos/{owner}/{repo}/environments/{environment_name}` | admin | 200 `Environment`; creates or updates |
| DELETE | `/repos/{owner}/{repo}/environments/{environment_name}` | admin | 204 |
| GET | `.../environments/{environment_name}/deployment-branch-policies` | reader | 200 `DeploymentBranchPolicy[]` |
| POST | `.../environments/{environment_name}/deployment-branch-policies` | admin | 201 `DeploymentBranchPolicy` |
| DELETE | `.../environments/{environment_name}/deployment-branch-policies/{id}` | admin | 204 |
| GET | `.../environments/{environment_name}/secrets` | admin | 200 `Secret[]` (name, description, created; never the value) |
| PUT | `.../environments/{environment_name}/secrets/{secretname}` | admin | 201 created, 204 updated; body `CreateOrUpdateSecretOption` |
| DELETE | `.../environments/{environment_name}/secrets/{secretname}` | admin | 204 |
| GET | `.../environments/{environment_name}/variables` | admin | 200 `ActionVariable[]` |
| GET | `.../environments/{environment_name}/variables/{variablename}` | admin | 200 `ActionVariable` |
| POST | `.../environments/{environment_name}/variables/{variablename}` | admin | 201; body `CreateVariableOption` |
| PUT | `.../environments/{environment_name}/variables/{variablename}` | admin | 204; body `UpdateVariableOption` |
| DELETE | `.../environments/{environment_name}/variables/{variablename}` | admin | 204 |

The same routes exist under `/orgs/{org}/actions/environments/...` for organisation environments (**Gitea**, second delivery phase). Through a repository route an organisation environment is read-only: changing it answers 403.

### `CreateOrUpdateEnvironmentOption` (PUT body, all fields optional)

```json
{
  "name": "production",
  "url": "https://example.com",
  "wait_timer": 10,
  "reviewers": [{"type": "User", "id": 4}, {"type": "Team", "id": 7}],
  "required_approvals": 1,
  "gate_url": "https://change.example.com/gitea",
  "gate_secret": "..."
}
```

- `name`: renames the environment (**Gitea**).
- `wait_timer`: minutes, 0 to 43200.
- `reviewers`: replaces the list; `null` or `[]` removes the rule.
- `required_approvals` (**Gitea**): at least 1 when reviewers are set, default 1.
- `gate_url`, `gate_secret` (**Gitea**, second phase): empty `gate_url` removes the gate; `gate_secret` is write-only.
- 422 for an invalid name, timer, reviewer, or a `gate_url` the outbound restrictions do not allow.

### `Environment`

```json
{
  "id": 12,
  "name": "production",
  "level": "repository",
  "url": "https://example.com",
  "html_url": "https://gitea.example/org/repo/actions/environments/production",
  "created_at": "2026-12-24T10:00:00Z",
  "updated_at": "2026-12-24T10:00:00Z",
  "protection_rules": [
    {"type": "required_reviewers", "required_approvals": 1,
     "reviewers": [{"type": "User", "reviewer": {"id": 4, "login": "sofia"}}]},
    {"type": "wait_timer", "wait_timer": 10},
    {"type": "branch_policy"},
    {"type": "external_gate", "url": "https://change.example.com/gitea"}
  ]
}
```

`level` is `repository` or `organization` (**Gitea**, FR-012).

### `DeploymentBranchPolicy`

```json
{"id": 3, "name": "release/*", "type": "branch"}
```

`type` is `branch` or `tag`.

## Deployments

Token scope: `repository`.

| Method | Path | Who | Result |
|--------|------|-----|--------|
| GET | `/repos/{owner}/{repo}/actions/runs/{run}/pending_deployments` | reader | 200 `PendingDeployment[]` |
| POST | `/repos/{owner}/{repo}/actions/runs/{run}/pending_deployments` | reviewer | 200 `DeploymentReviewResult[]` |
| GET | `/repos/{owner}/{repo}/actions/runs/{run}/approvals` | reader | 200 `DeploymentReview[]` |
| GET | `/repos/{owner}/{repo}/environments/{environment_name}/deployments` | reader | 200 `Deployment[]`; query `status` (**Gitea**) |
| POST | `/repos/{owner}/{repo}/environments/{environment_name}/deployments/review` | reviewer | 200 `DeploymentReviewResult[]` (**Gitea**, FR-022) |
| POST | `/repos/{owner}/{repo}/actions/deployments/{deployment_id}/break-glass` | site admin | 200 `Deployment` (**Gitea**, second phase) |

### Review bodies

`POST .../runs/{run}/pending_deployments`:

```json
{"environment_ids": [12], "state": "approved", "comment": "ok"}
```

`POST .../environments/{environment_name}/deployments/review`:

```json
{"deployment_ids": [301, 305], "state": "approved", "comment": "ok"}
```

`state` is `approved` or `rejected`; `comment` is optional (**Gitea**; GitHub requires it). The decision is attributed to the authenticated user. Each item is checked and recorded on its own; the call answers 200 even when some items are refused:

```json
[
  {"deployment_id": 301, "result": "approved"},
  {"deployment_id": 305, "result": "skipped", "reason": "triggered_by_you"}
]
```

`reason` is one of `not_reviewer`, `no_write_access`, `triggered_by_you`, `not_pending`, `already_reviewed`.

Break-glass body: `{"reason": "..."}`; 422 when empty, 403 unless site admin, 409 when the deployment is not waiting.

### `PendingDeployment`

```json
{
  "deployment_id": 301,
  "environment": {"id": 12, "name": "production", "level": "repository", "html_url": "..."},
  "wait_timer": 10,
  "wait_timer_started_at": "2026-12-24T10:00:00Z",
  "current_user_can_approve": false,
  "current_user_cannot_approve_reason": "triggered_by_you",
  "reviewers": [{"type": "User", "reviewer": {"id": 4, "login": "sofia"}}],
  "rules": [
    {"type": "required_reviewers", "satisfied": false, "approvals": 0, "required_approvals": 1},
    {"type": "wait_timer", "satisfied": false, "ends_at": "2026-12-24T10:10:00Z"},
    {"type": "external_gate", "satisfied": false, "delivery": "delivered"}
  ]
}
```

`deployment_id`, `current_user_cannot_approve_reason` and `rules` are **Gitea** (FR-025).

### `Deployment` (FR-041)

```json
{
  "id": 301,
  "run_id": 77,
  "run_attempt": 1,
  "environment": "production",
  "environment_level": "repository",
  "sha": "0123abcd...",
  "ref": "refs/heads/main",
  "status": "succeeded",
  "trigger_user": {"id": 2, "login": "dana"},
  "release_reason": "approved",
  "approvers": [{"id": 4, "login": "sofia"}],
  "released_by": null,
  "release_note": "",
  "created_at": "...", "released_at": "...", "finished_at": "..."
}
```

`status`: `waiting`, `released`, `succeeded`, `failed`, `rejected`, `refused`, `cancelled`, `expired`.
`release_reason`: `none`, `no_rules`, `approved`, `carried_over`, `break_glass`. For `carried_over`, `approvers` are the original approvers and `released_by` is the user who re-ran; for `break_glass`, `released_by` is the administrator and `release_note` the reason.

### `DeploymentReview`

```json
{"environments": [{"id": 12, "name": "production"}], "state": "approved",
 "user": {"id": 4, "login": "sofia"}, "comment": "ok"}
```

## External gate callback

See [external-gate.md](external-gate.md).

## Swagger

All request and response types above are structs in `modules/structs`, registered under `routers/api/v1/swagger`; `make generate-swagger` regenerates the spec.
