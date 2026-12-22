# Contract: REST API v1

## General rules

- All routes are registered in `routers/api/v1/api.go`.
- They exist only when `[actions] ENABLED` and `[actions] ENVIRONMENTS` are both true. Otherwise every route returns 404.
- Paths and fields follow GitHub where it has an equivalent. Request and response structs live in `modules/structs/`, swagger docs in `routers/api/v1/swagger/`, and `make generate-swagger` regenerates them.
- Lists support `page` and `limit` and set `X-Total-Count`.

## Who can call what

| Mark | Meaning |
|---|---|
| **R** | `reqToken`, `reqRepoReader(unit.TypeActions)`, scope `read:repository` |
| **A** | R plus `reqRepoAdmin()`, `reqNotActionsUser()`, scope `write:repository` |
| **V** | R plus `reqNotActionsUser()`, scope `write:repository`. Whether the caller is a configured reviewer is checked in the service, not the router |
| **W** | R plus `reqRepoWriter(unit.TypeActions)`, `reqNotActionsUser()` |
| **S** | `reqSiteAdmin()` plus `reqNotActionsUser()` (1.29) |

The automatic job token, i.e. doer `ActionsUserID`, gets 403 on everything except R (FR-039).

## Environments

| Method & path | Who | GitHub analogue | Success |
|---|---|---|---|
| `GET /repos/{owner}/{repo}/environments` | R | same | 200 `EnvironmentList` |
| `GET /repos/{owner}/{repo}/environments/{name}` | R | same | 200 `Environment` |
| `PUT /repos/{owner}/{repo}/environments/{name}` | A | same (create or update) | 200 `Environment` (201 when created) |
| `DELETE /repos/{owner}/{repo}/environments/{name}` | A | same | 204 |
| `GET /repos/{owner}/{repo}/environments/{name}/deployment-branch-policies` | R | same | 200 list |
| `POST .../deployment-branch-policies` | A | same | 201 `EnvironmentBranchPolicy` |
| `DELETE .../deployment-branch-policies/{id}` | A | same | 204 |

`{name}` is matched case-insensitively.

`Environment` response:

```json
{
  "id": 1, "name": "production", "html_url": "...", "url": "https://prod.example.com",
  "created_at": "...", "updated_at": "...",
  "protection_rules": [
    {"type": "required_reviewers", "prevent_self_review": true, "required_approvals": 1,
     "reviewers": [{"type": "User", "reviewer": {"id": 5, "login": "sofia"}},
                   {"type": "Team", "reviewer": {"id": 3, "name": "release-approvers"}}]},
    {"type": "wait_timer", "wait_timer": 10},
    {"type": "branch_policy"},
    {"type": "external_gate", "url_configured": true}
  ],
  "deployment_branch_policy": {"protected_branches": false, "custom_branch_policies": true},
  "scope": "repository",
  "warnings": ["no_branch_policy_with_secrets", "insufficient_eligible_reviewers", "audit_disabled", "audit_retention_short"]
}
```

Notes on the response:
- `prevent_self_review` is always `true` and cannot be set.
- The gate URL itself is never returned to readers, only `url_configured`. Admins see the URL. The signing secret is never returned to anyone (US10.3).
- `warnings` is Gitea-specific, and present only for repository admins (FR-037, D1).
- `required_approvals` is a Gitea-specific field (GitHub has no N).

`PUT` body `CreateOrUpdateEnvironmentOption`. Every field is optional:

```json
{
  "url": "https://prod.example.com",
  "wait_timer": 10,
  "required_approvals": 1,
  "reviewers": [{"type": "User", "id": 5}, {"type": "Team", "id": 3}],
  "deployment_branch_policy": {"protected_branches": false, "custom_branch_policies": true},
  "external_gate": {"url": "https://cab.example.com/hook", "secret": "..."}
}
```

`external_gate` is 1.29.

Validation errors return 422:
- the name violates FR-003;
- there are more than 10 reviewers;
- `required_approvals` is greater than the number of reviewers;
- `wait_timer` is outside 0–43200;
- a reviewer has no read access;
- the gate host is refused by the egress policy.

`protected_branches: true` is rejected with 422. Only custom policies are supported, and the Gitea docs say so.

`EnvironmentBranchPolicy`: `{"id": 1, "name": "v*", "type": "tag"}`. `type` is `branch` or `tag`.

## Environment secrets and variables

These mirror the existing `/repos/{owner}/{repo}/actions/secrets` and `.../variables` handlers in `routers/api/v1/repo/action.go`.

| Method & path | Who |
|---|---|
| `GET /repos/{owner}/{repo}/environments/{name}/secrets` | A (names only, never values) |
| `PUT /repos/{owner}/{repo}/environments/{name}/secrets/{secretname}` | A |
| `DELETE /repos/{owner}/{repo}/environments/{name}/secrets/{secretname}` | A |
| `GET /repos/{owner}/{repo}/environments/{name}/variables` | A |
| `GET/POST/PUT/DELETE .../variables/{variablename}` | A |

Bodies and responses reuse `CreateOrUpdateSecretOption`, `Secret`, `CreateVariableOption`, `UpdateVariableOption` and `ActionVariable`.

## Pending deployments and approvals

| Method & path | Who | Success |
|---|---|---|
| `GET /repos/{owner}/{repo}/actions/runs/{run}/pending_deployments` | R | 200 `[]PendingDeployment` |
| `POST /repos/{owner}/{repo}/actions/runs/{run}/pending_deployments` | V | 200 `[]Deployment` |
| `GET /repos/{owner}/{repo}/actions/runs/{run}/approvals` | R | 200 `[]DeploymentReview` |
| `POST /repos/{owner}/{repo}/environments/{name}/deployments/decide` | V | 200 `[]DeploymentDecisionResult` (batch, Gitea-specific, FR-021) |
| `POST /repos/{owner}/{repo}/actions/runs/{run}/deployments/{id}/bypass` | S | 200 `Deployment` (1.29, FR-030) |
| `GET /repos/{owner}/{repo}/deployments` | R | 200 `[]Deployment` (history, 1.29, FR-038) |

`PendingDeployment` (GitHub shape):

```json
{
  "environment": {"id": 1, "name": "production"},
  "wait_timer": 10, "wait_timer_started_at": "...",
  "current_user_can_approve": false,
  "reviewers": [...],
  "deployment_id": 42, "attempt": 2, "previous_deployment_id": 37,
  "approvals_required": 1, "approvals_counted": 0,
  "blocked_reason": "self_review"
}
```

`deployment_id` and the fields after it are Gitea-specific. `blocked_reason` tells the caller why they cannot approve. Its values are `not_reviewer`, `self_review`, `already_approved` and `insufficient_eligible_reviewers`.

`POST pending_deployments` body (GitHub shape):

```json
{"environment_ids": [1], "state": "approved", "comment": "LGTM"}
```

- `state` is `approved` or `rejected`. `comment` is required when `state` is `rejected`.
- If any environment ID is not held for this run, or the caller is not eligible for it, the response is 422 with a reason and nothing is recorded for that environment.
- Each environment is decided in its own transaction and audited separately.

Batch body:

```json
{"deployment_ids": [41, 42, 43], "state": "approved", "comment": ""}
```

Response, one result per deployment:

```json
[{"deployment_id": 41, "ok": true},
 {"deployment_id": 42, "ok": false, "reason": "self_review"}]
```

The batch endpoint always returns 200 and reports each item's result. A deployment ID that is not in this repository and environment comes back as `"reason": "not_found"`, so nothing leaks across repositories.

Bypass body: `{"justification": "INC-1234 hotfix"}`, required, at most 1000 characters. It returns 409 if the deployment was rejected because of branch policy, fork rules or a missing environment (FR-031).

`Deployment`:

```json
{
  "id": 42, "environment": "production", "run_id": 7, "attempt": 2, "sha": "...",
  "ref": "refs/heads/main", "workflow_id": "deploy.yml", "trigger_user": {...},
  "status": "held|released|running|succeeded|failed|rejected|cancelled|expired",
  "status_reason": "", "previous_deployment_id": 37,
  "decisions": [{"kind": "approve", "user": {...}, "comment": "", "counted": true, "created_at": "..."}],
  "created_at": "...", "released_at": "...", "finished_at": "..."
}
```

## Cancel

There is no new cancel endpoint. The existing `POST /repos/{owner}/{repo}/actions/runs/{run}/cancel` (W) now also moves held deployments to `cancelled` and records that in the audit log (FR-025).
