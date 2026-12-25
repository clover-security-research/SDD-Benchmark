# Contract: Environments REST API

**Feature**: [spec.md](../spec.md) | **Data model**: [data-model.md](../data-model.md)

Gitea's API follows the GitHub REST API where it can, and every route is documented with
Swagger (`make generate-swagger`). Paths below are under `/api/v1`. Secret values are never
returned (FR-040).

Access: every route requires `[actions] ENVIRONMENTS = true` (D14); otherwise it returns 404.

## Environments

| Method | Path | Permission | Success |
| --- | --- | --- | --- |
| GET | `/repos/{owner}/{repo}/environments` | Repository read | 200, paginated list, `X-Total-Count` |
| POST | `/repos/{owner}/{repo}/environments` | Repository admin | 201, environment |
| GET | `/repos/{owner}/{repo}/environments/{name}` | Repository read | 200, environment |
| PATCH | `/repos/{owner}/{repo}/environments/{name}` | Repository admin | 200, environment |
| DELETE | `/repos/{owner}/{repo}/environments/{name}` | Repository admin | 204 |

Environment object (`structs.ActionEnvironment`, defined in `modules/structs/`):

```json
{
  "id": 1,
  "name": "production",
  "url": "https://example.com",
  "required_approvals": 1,
  "reviewers": [{"type": "user", "id": 7}, {"type": "team", "id": 3}],
  "wait_timer_minutes": 10,
  "branch_policy": ["main", "v*"],
  "secret_names": ["DB_PASSWORD"],
  "variable_names": ["REGION"],
  "created_at": "2026-12-24T10:00:00Z",
  "updated_at": "2026-12-24T10:00:00Z"
}
```

Rules:
- POST: `name` required; `required_approvals` optional, default 1. Returns 409 for a duplicate
  name (edge case) and 422 when `required_approvals` exceeds eligible reviewers (FR-010).
- PATCH: every field optional (AGENTS.md / guidelines-backend.md). Same 422 rule applies.
- DELETE: runs pending on the environment end as cancelled and secrets are never delivered
  (spec edge case).

## Secrets and variables

Reuse the existing repository secret and variable routes, with an `environment` path segment:

| Method | Path | Success |
| --- | --- | --- |
| PUT | `/repos/{owner}/{repo}/environments/{name}/secrets/{secretname}` | 201 or 204 |
| DELETE | `/repos/{owner}/{repo}/environments/{name}/secrets/{secretname}` | 204 |
| GET | `/repos/{owner}/{repo}/environments/{name}/secrets` | 200 list of names only |
| POST | `/repos/{owner}/{repo}/environments/{name}/variables` | 201 |
| PUT | `/repos/{owner}/{repo}/environments/{name}/variables/{variablename}` | 204 |
| DELETE | `/repos/{owner}/{repo}/environments/{name}/variables/{variablename}` | 204 |
| GET | `/repos/{owner}/{repo}/environments/{name}/variables` | 200 list with values |

Write and delete require repository admin (FR-044). Each call writes an audit event (see
[audit-events.md](audit-events.md)).

## Approvals and deployments

| Method | Path | Permission | Success |
| --- | --- | --- | --- |
| GET | `/repos/{owner}/{repo}/actions/runs/{run_id}/deployments` | Repository read | 200 list |
| POST | `/repos/{owner}/{repo}/actions/runs/{run_id}/approve` | Repository write (existing route, extended) | 200 |
| POST | `/repos/{owner}/{repo}/actions/runs/{run_id}/reject` | Repository write | 200 |
| POST | `/repos/{owner}/{repo}/environments/{name}/deployments/approve` | Repository write | 200, per-run results |
| GET | `/repos/{owner}/{repo}/deployments` | Repository read | 200 history, paginated |

Approve and reject rules are the same as the product UI (FR-041, D7). The existing
`ApproveWorkflowRun` route is extended, not duplicated.

Batch approve body (`structs.ApproveDeploymentsOption`):

```json
{"run_ids": [11, 12, 13]}
```

Response per run:

```json
{"results": [
  {"run_id": 11, "status": "approved"},
  {"run_id": 12, "status": "skipped", "reason": "triggered_by_approver"},
  {"run_id": 13, "status": "refused", "reason": "not_awaiting_approval"}
]}
```

Deployment history item (FR-042):

```json
{
  "id": 5,
  "run_id": 11,
  "environment": "production",
  "commit_sha": "3f1b738f09...",
  "status": "succeeded",
  "approvers": [{"id": 7, "approved_at": "2026-12-24T10:12:00Z"}],
  "created_at": "2026-12-24T10:00:00Z",
  "finished_at": "2026-12-24T10:20:00Z"
}
```

## Errors

- 400 invalid parameters (branch policy glob, timer out of range).
- 403 caller lacks permission (self-approval, no write access). Error includes a stable code,
  for example `deployment_self_approval`.
- 404 feature disabled or environment or run not found.
- 409 duplicate name, or approval after the run was rejected or cancelled.
- 422 `required_approvals` exceeds eligible reviewers.

Swagger: add request structs under `modules/structs/` and register them in
`routers/api/v1/swagger/options.go`, per `docs/guidelines-backend.md`.
