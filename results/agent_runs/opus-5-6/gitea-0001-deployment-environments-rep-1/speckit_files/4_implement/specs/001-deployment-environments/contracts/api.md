# Contract: REST API

Base path `/api/v1`. JSON types go to `modules/structs`, and Swagger is regenerated. Errors use the existing `default` error response.

All routes return `404` while the feature is off, or if the caller cannot read the repository's Actions. Tokens need the repository scope, with write for changes.

`{environment_name}` must be URL-encoded (`/` as `%2F`) and ignores letter case.

## Environments [1.28]

| Method and path | Access | Success |
|---|---|---|
| `GET /repos/{owner}/{repo}/environments` | read Actions | 200, paged |
| `GET /repos/{owner}/{repo}/environments/{environment_name}` | read Actions | 200 |
| `PUT /repos/{owner}/{repo}/environments/{environment_name}` | repository admin | 200 |
| `DELETE /repos/{owner}/{repo}/environments/{environment_name}` | repository admin | 204 |

`PUT` creates or updates. Omitted fields keep their value on update.

```json
{
  "url": "https://example.com",
  "wait_timer": 10,
  "reviewers": [{"type": "Team", "id": 3}, {"type": "User", "id": 7}],
  "required_approvals": 1,
  "prevent_self_review": true,
  "deployment_branch_policy": {
    "protected_branches": false,
    "custom_branch_policies": true,
    "branch_patterns": ["main"],
    "tag_patterns": ["v*"]
  }
}
```

- `reviewers: null` or `[]` removes the reviewer rule. `deployment_branch_policy: null` allows every ref.
- `prevent_self_review: false` is refused with `422`, because self-approval is never possible.
- Exactly one of `protected_branches` and `custom_branch_policies` must be true.
- Validation errors return `422`, including a `required_approvals` that cannot be reached.

Response:

```json
{
  "id": 12,
  "name": "production",
  "url": "https://gitea.example.com/api/v1/repos/o/r/environments/production",
  "html_url": "https://gitea.example.com/o/r/actions/environments/12",
  "environment_url": "https://example.com",
  "protection_rules": [
    {"type": "wait_timer", "wait_timer": 10},
    {"type": "required_reviewers", "required_approvals": 1, "prevent_self_review": true,
     "reviewers": [{"type": "Team", "reviewer": {}}]},
    {"type": "branch_policy"}
  ],
  "deployment_branch_policy": {},
  "warnings": ["secrets_without_protection"],
  "inherited": false,
  "created_at": "", "updated_at": ""
}
```

`warnings` appears only for callers who can manage the environment. `inherited` is true for an environment of the organisation. Team reviewers contain only `id` and `login` (the team name), user reviewers are full user objects.

## Secrets and variables [1.28]

Repository admin only. Bodies match the existing repository secret and variable endpoints. Secret values are never returned.

| Method and path below `/repos/{owner}/{repo}/environments/{environment_name}` | Success |
|---|---|
| `GET /secrets` | 200, paged |
| `PUT /secrets/{secretname}` | 201 created, 204 updated |
| `DELETE /secrets/{secretname}` | 204 |
| `GET /variables`, `GET /variables/{variablename}` | 200 |
| `POST /variables/{variablename}` | 201 |
| `PUT /variables/{variablename}`, `DELETE /variables/{variablename}` | 204 |

## Pending deployments [1.28]

### `GET /repos/{owner}/{repo}/actions/runs/{run}/pending_deployments`

One item per held deployment, so matrix jobs appear separately.

```json
[{
  "deployment_id": 91,
  "environment": {"id": 12, "name": "production", "url": "", "html_url": ""},
  "run_id": 44,
  "job_id": 501,
  "sha": "ffac537e", "ref": "refs/heads/main",
  "initiators": [{}],
  "wait_timer": 10,
  "wait_timer_started_at": "2026-12-24T10:00:00Z",
  "required_approvals": 2,
  "approvals": [{"user": {}, "comment": "", "created_at": ""}],
  "approvals_reachable": true,
  "current_user_can_approve": false,
  "current_user_can_reject": true,
  "open_rules": ["required_reviewers", "wait_timer"],
  "reviewers": [{"type": "Team", "reviewer": {}}]
}]
```

### `POST /repos/{owner}/{repo}/actions/runs/{run}/pending_deployments`

```json
{"deployment_ids": [91], "state": "approved", "comment": "checked"}
```

- `state` is `approved` or `rejected`. `comment` is optional.
- `environment_ids` is accepted for GitHub compatibility, but only if each names an environment with exactly one held deployment in the run. Otherwise the answer is `422` and asks for `deployment_ids`, so nobody approves something they did not see.

### `GET /repos/{owner}/{repo}/environments/{environment_name}/deployments?state=held`

Paged list. In [1.28] only `state=held` is accepted.

### `POST /repos/{owner}/{repo}/environments/{environment_name}/deployments/review`

Same body with `deployment_ids` only, across runs, at most 50.

### Decision result

Both `POST` endpoints return `200` with one result per requested deployment, in request order.

```json
[
  {"deployment_id": 91, "result": "released"},
  {"deployment_id": 92, "result": "recorded", "approvals_missing": 1},
  {"deployment_id": 93, "result": "refused", "reason": "initiator", "message": "You started this deployment and cannot approve it."}
]
```

| `reason` | Meaning |
|---|---|
| `initiator` | approving one's own deployment |
| `not_reviewer` | not a configured reviewer, or no write access to Actions |
| `not_allowed` | job credential, bot, or acting as another user |
| `not_held` | already decided, cancelled or expired |
| `not_found` | not in this repository, run or environment |
| `audit_unavailable` | the audit entry could not be stored, so nothing changed |
| `internal_error` | an unexpected error, which is in the server log; nothing changed |

Other results are `rejected` and `recorded`. `recorded` may also mean that only the wait timer is left. If every item is refused, the status is `403`, with the same body.

## History

- [1.28] `GET /repos/{owner}/{repo}/actions/runs/{run}/approvals`: decisions of a run.
- [1.29] `GET /repos/{owner}/{repo}/environments/{environment_name}/deployments`: all states, paged, with `state`, `sha` and `ref` filters. Items contain commit, environment, initiators, approvers or break-glass administrator, result and timestamps.
- [1.29] `GET /repos/{owner}/{repo}/environments/{environment_name}/deployments/{deployment_id}`

## Later endpoints [1.29]

`break_glass` and `gate/resend` return `204`.

| Method and path | Access |
|---|---|
| `POST .../deployments/{deployment_id}/break_glass` with `{"reason": ""}` | instance admin |
| `POST .../deployments/{deployment_id}/gate/resend` | repository admin |
| `PUT .../environments/{environment_name}` with `external_gate: {"url": "", "secret": ""}` | repository admin; the secret is never returned |
| `/orgs/{org}/environments...`, same shapes as for repositories | organisation owner |
| Callback for external gates | see [external-gate.md](./external-gate.md) |

## Existing endpoints

- The run and job `status` is `waiting` for `awaiting_approval`, as on GitHub. The status filter `waiting` includes it.
- `workflow_job` webhooks send `action: waiting` when a job is held. `workflow_run` webhooks send `requested`.
- `GET /notifications` can return subjects of type `Deployment`.

## Deviations from GitHub

- `deployment_ids`, `required_approvals`, `environment_url`, patterns inside `deployment_branch_policy` and per-item results are additions.
- The review `POST` returns results instead of deployment objects.
- `prevent_self_review` is always true.
