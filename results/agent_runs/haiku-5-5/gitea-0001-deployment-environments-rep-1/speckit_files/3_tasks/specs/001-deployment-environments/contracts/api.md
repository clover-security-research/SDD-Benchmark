# Contract: REST API v1 (1.28)

Routes are added under `/repos/{owner}/{repo}` in `routers/api/v1/api.go`, next to the existing `/actions` and `/secrets` groups. They follow the existing Actions routes: `reqToken()` for writes, `reqRepoWriter(unit.TypeActions)` for mutations, and read access for repository readers. Request and response types live in `modules/structs/environment.go`. Swagger is regenerated with `make generate-swagger`.

When `[actions] ENVIRONMENTS_ENABLED` is `false`, every route below returns `404`.

## Environments

| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | `/environments` | repo read | List environments with protection rules (no secret values). FR-035. |
| GET | `/environments/{name}` | repo read | One environment with rules, reviewers and variable names. |
| PUT | `/environments/{name}` | repo admin | Create or replace rules (idempotent). FR-001. |
| DELETE | `/environments/{name}` | repo admin | Delete the environment, its secrets and variables. FR-001. |
| GET | `/environments/{name}/variables` | repo read | List variables. FR-004. |
| PUT | `/environments/{name}/variables/{variablename}` | repo admin | Create or update a variable. |
| DELETE | `/environments/{name}/variables/{variablename}` | repo admin | Delete a variable. |
| GET | `/environments/{name}/secrets` | repo admin | List secret names and metadata only. FR-003. |
| PUT | `/environments/{name}/secrets/{secretname}` | repo admin | Create or replace a secret value. Write-only. |
| DELETE | `/environments/{name}/secrets/{secretname}` | repo admin | Delete a secret. |

### Environment body (PUT `/environments/{name}`)

```json
{
  "url": "https://example.com",
  "wait_minutes": 10,
  "required_reviewer_count": 1,
  "reviewers": [{ "user": "dana" }, { "team": "release-approvers" }],
  "branch_patterns": ["main"],
  "tag_patterns": ["v*"]
}
```

Validation: `wait_minutes` 0 to 43200; `required_reviewer_count` at least 1 when `reviewers` is non-empty and at most the number of distinct eligible reviewers; at most 10 reviewers; patterns must compile.

## Deployments and approvals

| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | `/actions/deployments` | repo read | List deployments. Query: `environment`, `status` (`waiting_reviewers`, `approved`, `rejected`, `completed`, `cancelled`). FR-035, FR-037. |
| GET | `/actions/deployments/{id}` | repo read | Deployment with commit, environment, decisions, wait and result. |
| POST | `/actions/deployments/{id}/approve` | repo write | Record an approval. FR-036. |
| POST | `/actions/deployments/{id}/reject` | repo write | Record a rejection. FR-036. |
| POST | `/environments/{name}/deployments/approve` | repo write | Batch approve. Body: `{ "deployment_ids": [1, 2] }`. Response lists approved IDs and skipped IDs with reasons. FR-016. |

### Decision rules (same for UI and API, FR-036)

- Caller must have repository write access at the time of the call (FR-011).
- Caller must be a listed user, or a current member of a listed team (FR-011).
- Caller must not be the deployment's trigger user (FR-012). Such a call returns `403` with reason `trigger_user`; in batch, the ID is listed in `skipped`.
- A repeated approval by the same caller returns `200` with no change (spec edge case).
- A decision on a deployment that is not `waiting_reviewers` returns `409`.
- A fork pull request deployment returns `403` with reason `fork_pull_request` (research.md item 9).

### Response shape (deployment)

```json
{
  "id": 42,
  "environment": "production",
  "run_id": 1001,
  "run_job_id": 2002,
  "commit_sha": "3f1b738f09...",
  "workflow_hash": "5e1d...",
  "trigger_user": "dana",
  "status": "waiting_reviewers",
  "required_approvals": 1,
  "approvals": [],
  "rejections": [],
  "wait_until": null,
  "approved_from_id": 0,
  "created": "2026-12-24T10:00:00Z"
}
```

Secret values never appear in any response.

## Errors

| Status | When |
|---|---|
| 400 | Invalid name, N, wait, pattern or reviewer. |
| 403 | Caller lacks rights; trigger user; fork pull request. |
| 404 | Feature switch off; environment or deployment not found. |
| 409 | Decision on a deployment that is not waiting, or environment name already exists. |
