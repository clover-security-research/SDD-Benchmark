# Contract: REST API

Base path `/api/v1`. Paths and field names follow GitHub unless noted. Request and response types go in `modules/structs/` and are registered in `routers/api/v1/swagger/`. All routes return 404 while the feature is disabled.

The API calls the same service functions as the web interface, so permission and eligibility rules cannot differ.

## Environments

| Method and path (under `/repos/{owner}/{repo}`) | Access | Success |
|---|---|---|
| `GET /environments` | Actions read | 200, paginated |
| `GET /environments/{environment_name}` | Actions read | 200 |
| `PUT /environments/{environment_name}` | Repository admin | 200, creates or updates |
| `DELETE /environments/{environment_name}` | Repository admin | 204 |
| `GET /environments/{environment_name}/pending_deployments` | Actions read | 200, paginated |
| `GET /environments/{environment_name}/secrets` | Repository admin | 200, paginated |
| `PUT /environments/{environment_name}/secrets/{secretname}` | Repository admin | 201 created, 204 updated |
| `DELETE /environments/{environment_name}/secrets/{secretname}` | Repository admin | 204 |
| `GET /environments/{environment_name}/variables` | Repository admin | 200, paginated |
| `GET /environments/{environment_name}/variables/{variablename}` | Repository admin | 200 |
| `POST`, `PUT` on the same path | Repository admin | 201, 204 |
| `DELETE` on the same path | Repository admin | 204 |
| `GET /environments/{environment_name}/deployments` [1.29] | Actions read | 200, paginated |

Names are URL-encoded and matched regardless of case. Lists set `X-Total-Count`. Writes also need a token with `write:repository`, and are refused on archived repositories.

### PUT environment

All fields are optional. A field that is left out keeps its value on update and takes its default on creation.

```json
{
  "external_url": "https://shop.example.com",
  "wait_timer": 10,
  "required_approvals": 1,
  "reviewers": [{"type": "User", "id": 12}, {"type": "Team", "id": 3}],
  "deployment_branch_policy": {"branches": ["main"], "tags": ["v*"]}
}
```

- `reviewers: []` removes all reviewers and requires `required_approvals: 0`. If reviewers are given for an environment that had none and `required_approvals` is left out, it becomes 1.
- `deployment_branch_policy: null` removes the policy.
- Deviations from GitHub: `prevent_self_review` is not offered because self-approval is always refused, and the branch policy lists its patterns directly.

### Environment object

```json
{
  "id": 7,
  "name": "production",
  "external_url": "https://shop.example.com",
  "html_url": "https://git.example.com/acme/shop/actions/environments/7",
  "wait_timer": 10,
  "required_approvals": 1,
  "reviewers": [{"type": "User", "reviewer": {"id": 12, "login": "sofia"}}],
  "deployment_branch_policy": {"branches": ["main"], "tags": ["v*"]},
  "created_at": "2026-12-25T10:00:00Z",
  "updated_at": "2026-12-25T10:00:00Z"
}
```

The list response is `{"total_count": 1, "environments": [...]}`. Secret objects contain only `name`, `description`, `created_at` and `updated_at`.

## Pending deployments of a run

### GET /repos/{owner}/{repo}/actions/runs/{run}/pending_deployments

Access: Actions read. Returns an array.

```json
[{
  "id": 91,
  "state": "held",
  "environment": {"id": 7, "name": "production"},
  "run_id": 512, "run_number": 40, "run_attempt": 1, "job_id": 2044, "job_name": "deploy",
  "ref": "refs/heads/main", "sha": "…",
  "event": "push", "is_pull_request": false,
  "triggered_by": {"id": 9, "login": "dana"},
  "held_at": "2026-12-25T10:05:00Z",
  "wait_until": "2026-12-25T10:15:00Z",
  "expires_at": "2027-01-24T10:15:00Z",
  "rules": [
    {"type": "wait_timer", "satisfied": false},
    {"type": "required_reviewers", "satisfied": false, "approved": 0, "required": 1, "can_be_satisfied": true}
  ],
  "decisions": [],
  "current_user_can_approve": true,
  "current_user_can_reject": true,
  "html_url": "https://git.example.com/acme/shop/actions/deployments/91"
}]
```

### POST /repos/{owner}/{repo}/actions/runs/{run}/pending_deployments

Access: signed in, Actions read. The service then applies the reviewer rules to each deployment.

```json
{"deployment_ids": [91, 92], "state": "approved", "comment": "Checked with support"}
```

`deployment_ids` (1 to 100) and `state` (`approved` or `rejected`) are required. `comment` is optional. GitHub's `environment_ids` is not accepted, because it does not name a specific deployment.

Returns 200 with one result per requested deployment, in request order:

```json
[
  {"id": 91, "result": "accepted", "state": "released"},
  {"id": 92, "result": "refused", "reason": "self_approval", "message": "You triggered this deployment."}
]
```

| `result` | `reason` |
|---|---|
| `accepted` | none |
| `refused` | `not_reviewer`, `no_write_access`, `self_approval`, `already_approved`, `impersonated`, `automatic_token`, `cannot_verify_initiator` |
| `not_pending` | none. The deployment is already decided, cancelled or expired |

A deployment that is not part of the run is `not_found`. If only one deployment was requested and it was not accepted, the status is 403 (refused), 409 (not pending) or 404 (not found).

## Error codes

| Status | When |
|---|---|
| 400 | Malformed request |
| 403 | Signed in but not permitted |
| 404 | Not found, not visible, or feature disabled |
| 409 | Single decision on a deployment that is no longer pending |
| 422 | Validation failed, for example too few eligible reviewers |

## Existing endpoints

Job and run objects report `status: "waiting"` for held work, and the `waiting` status filter includes it. Nothing else changes.

## [1.29] Gate, break-glass and history

| Method and path | Access |
|---|---|
| `PUT`, `DELETE /repos/{owner}/{repo}/environments/{name}/gate` | Repository admin. The secret is write-only |
| `POST /repos/{owner}/{repo}/actions/deployments/{id}/gate/resend` | Repository admin |
| `POST /repos/{owner}/{repo}/actions/deployments/{id}/break_glass` with `{"reason": "…", "confirm": true}` | Instance administrator acting personally |
| `/orgs/{org}/environments…` | Organisation owner. Same shapes, plus `selected_repository_ids` |

History entries contain environment, commit, ref, state, times, `approvers`, `break_glass_by`, and `released_by`. They stay available after the run is deleted.

### Request to the gate

`POST` to the configured address, with `X-Gitea-Event: deployment_gate` and `X-Gitea-Signature: <hex HMAC-SHA256 of the body>`.

```json
{
  "deployment_id": 91, "run_id": 512, "run_attempt": 1, "job_id": 2044,
  "environment": "production", "repository": "acme/shop",
  "ref": "refs/heads/main", "sha": "…", "actor": "dana",
  "callback_url": "https://git.example.com/api/v1/actions/deployment_gate/callback",
  "callback_token": "…"
}
```

Any 2xx reply means delivered. The reply body is ignored and is never a decision.

### POST /actions/deployment_gate/callback

Not tied to a user or repository. Needs `Authorization: Bearer <callback_token>` and `X-Gitea-Signature` over the body.

```json
{"deployment_id": 91, "state": "approved", "comment": "CHG-1042"}
```

Returns 204 if accepted. Every failure (bad token, bad signature, different deployment, replay, deployment no longer held) returns the same 404. There is no `GET`, so following a link cannot decide anything.
