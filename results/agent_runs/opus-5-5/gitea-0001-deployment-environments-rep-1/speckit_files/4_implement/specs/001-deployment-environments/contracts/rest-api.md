# Contract: REST API v1

All endpoints exist only when `[actions] ENABLE_ENVIRONMENTS = true` and Actions is enabled; otherwise they return 404. Paths and fields follow GitHub where an equivalent exists (`docs/guidelines-backend.md`, "GitHub API compatibility"). Lists support `page` and `limit` and set `X-Total-Count`. Errors use `#/responses/error`. Request and response structs go in `modules/structs/action_environment.go`, are registered in `routers/api/v1/swagger/`, and are followed by `make generate-swagger`.

Token scopes: repository endpoints use `read:repository` / `write:repository` (through the existing `tokenRequiresScopes` on the `/repos` group). Organisation endpoints use `read:organization` / `write:organization`. The gate callback needs no user token.

## Environments (repository)

| Method & path | Permission | Success |
|---|---|---|
| `GET /repos/{owner}/{repo}/environments` | repo read + Actions unit read | 200 `EnvironmentList` |
| `GET /repos/{owner}/{repo}/environments/{environment_name}` | repo read + Actions unit read | 200 `Environment` |
| `PUT /repos/{owner}/{repo}/environments/{environment_name}` | repo admin | 200 `Environment` (creates or updates; GitHub-compatible) |
| `DELETE /repos/{owner}/{repo}/environments/{environment_name}` | repo admin | 204 |

The organisation equivalents live under `/orgs/{org}/environments[...]` and require organisation ownership for writes and organisation membership for reads.

### `CreateOrUpdateEnvironmentOption` (PUT body; all fields optional)

```json
{
  "url": "https://prod.example.com",
  "wait_timer": 15,
  "reviewers": [{"type": "User", "id": 12}, {"type": "Team", "id": 3}],
  "required_approvals": 1,
  "deployment_branch_policy": {
    "branch_patterns": ["main", "release/*"],
    "tag_patterns": ["v*"]
  },
  "external_gate": {"url": "https://cm.example.com/hook", "secret": "…"}
}
```

- `wait_timer` is in minutes, 0–10080.
- `deployment_branch_policy: null` removes the policy. When an object is present, the policy is enabled.
- `external_gate: null` removes the gate. `secret` is write-only; omitting it keeps the current secret.
- `required_approvals` defaults to 1 when reviewers are given (>= 1).

### Validation errors

The endpoint returns 422 when:
- the name is invalid;
- the timer is out of range;
- a team is not in the owning organisation;
- `required_approvals` is less than 1 while reviewers are set;
- the gate URL is forbidden by the outbound policy (the message names the policy, as in US6-5);
- a gate URL is given without a secret on first set.

### `Environment`

```json
{
  "id": 7, "name": "production", "url": "https://prod.example.com",
  "html_url": "https://gitea.example.com/o/r/actions/environments/production",
  "scope": "repository",
  "created_at": "…", "updated_at": "…",
  "protection_rules": [
    {"type": "required_reviewers", "required_approvals": 1,
     "reviewers": [{"type": "User", "reviewer": {"id": 12, "login": "sofia"}}, {"type": "Team", "reviewer": {"id": 3, "name": "release-approvers"}}]},
    {"type": "wait_timer", "wait_timer": 15},
    {"type": "external_gate", "url": "https://cm.example.com/hook"}
  ],
  "deployment_branch_policy": {"branch_patterns": ["main", "release/*"], "tag_patterns": ["v*"]}
}
```

`prevent_self_review` is not exposed: self-review is always prevented (FR-015). The gate secret is never returned.

## Environment secrets and variables

These mirror the existing `/actions/secrets` and `/actions/variables` shapes (`modules/structs/secret.go`, `variable.go`).

| Method & path | Permission | Success |
|---|---|---|
| `GET /repos/{o}/{r}/environments/{env}/secrets` | repo admin | 200 `[]Secret` (name, description, created; never data) |
| `PUT /repos/{o}/{r}/environments/{env}/secrets/{secretname}` | repo admin | 201 created / 204 updated (`CreateOrUpdateSecretOption`) |
| `DELETE /repos/{o}/{r}/environments/{env}/secrets/{secretname}` | repo admin | 204 |
| `GET /repos/{o}/{r}/environments/{env}/variables` | repo admin | 200 `[]ActionVariable` |
| `GET/POST/PUT/DELETE /repos/{o}/{r}/environments/{env}/variables/{variablename}` | repo admin | 200 / 201 / 204 / 204 |

The same set exists under `/orgs/{org}/environments/{env}/...` for organisation owners.

## Pending deployments (GitHub-compatible, per run)

| Method & path | Permission | Success |
|---|---|---|
| `GET /repos/{o}/{r}/actions/runs/{run}/pending_deployments` | repo read + Actions read | 200 `[]PendingDeployment` |
| `POST /repos/{o}/{r}/actions/runs/{run}/pending_deployments` | eligible reviewer (see below) | 200 `[]Deployment` |

`PendingDeployment` has the following fields:
- `environment {id,name,url,html_url}`
- `wait_timer`, `wait_timer_started_at`
- `current_user_can_approve`
- `reviewers [{type, reviewer}]`
- Gitea additions: `deployment_ids` (one per job), `approvals` (count), `required_approvals`, `gate_state`

`ReviewPendingDeploymentsOption`: `{"environment_ids": [7], "state": "approved"|"rejected", "comment": "…"}`. Every awaiting job of the run that targets one of those environments is reviewed. Each job is checked and recorded individually; a job the caller is not eligible for makes the whole request fail with 403 and an explanation (US2-3, US2-4).

## Deployments (Gitea additions)

| Method & path | Permission | Success |
|---|---|---|
| `GET /repos/{o}/{r}/actions/deployments?environment=&status=&page=&limit=` | repo read + Actions read | 200 `[]Deployment`, newest first |
| `GET /repos/{o}/{r}/actions/deployments/{id}` | repo read + Actions read | 200 `Deployment` |
| `POST /repos/{o}/{r}/actions/deployments/{id}/review` | eligible reviewer | 200 `Deployment` (`{"state","comment"}`) |
| `POST /repos/{o}/{r}/actions/deployments/review` | eligible reviewer | 200 `BatchReviewResult` (`{"deployment_ids":[…],"state","comment"}`) |
| `POST /repos/{o}/{r}/actions/deployments/{id}/break-glass` | site admin | 200 `Deployment` (`{"justification"}`, required, 1–1000 chars) |
| `POST /repos/{o}/{r}/actions/deployments/{id}/cancel` | repo write on Actions (same as cancelling the run) | 200 `Deployment` |
| `GET /orgs/{org}/environments/{env}/deployments` | org member with read on each listed repo | 200 `[]Deployment` (entries filtered to repos the caller can read) |

The batch endpoint is the API counterpart of the environment-page batch action (FR-019). It returns `{"reviewed": [Deployment], "skipped": [{"deployment_id", "reason"}]}`; ineligible or already-decided deployments are skipped, not failed.

### `Deployment` (FR-035)

```json
{
  "id": 42, "environment": {"id": 7, "name": "production"},
  "run_id": 100, "job_id": 555, "job_name": "deploy-prod", "attempt": 2, "is_rerun": true,
  "sha": "abc…", "ref": "refs/heads/main",
  "creator": {"id": 5, "login": "dana"},
  "status": "awaiting|released|succeeded|failed|rejected|cancelled|expired|policy_failed|error",
  "required_approvals": 1,
  "wait_until": "…|null",
  "gate_state": "none|pending|approved|rejected|delivery_failed",
  "decisions": [
    {"kind": "approve|reject|gate_approve|gate_reject|break_glass", "user": {"id": 9, "login": "sofia"}, "comment": "…", "created_at": "…"}
  ],
  "failure_reason": "",
  "created_at": "…", "released_at": "…|null", "stopped_at": "…|null"
}
```

Break-glass justifications are visible to anyone who can read the deployment, which makes their use visible (FR-031).

### Error semantics for review and break-glass

| Case | Status |
|---|---|
| Caller is the attempt's trigger user | 403, message "the user who triggered a deployment cannot approve it" |
| Caller is not a configured reviewer, or lacks read access | 403 |
| Break-glass by a non-site-admin (including repo or org admins) | 403 |
| Break-glass without a justification | 422 |
| Deployment not awaiting (already decided, expired, policy_failed) | 409 |
| Repeated approval by the same user | 200, no change (counted once) |

## External gate callback

`POST /api/v1/actions/deployment-gates/callback`. No user authentication; this endpoint is outside the repository middleware. See [gate-webhook.md](gate-webhook.md).

```json
{"token": "…", "state": "approved|rejected", "comment": "CHG0012345 approved"}
```

| Case | Response |
|---|---|
| Valid, unexpired, unused token for an awaiting deployment | 204 |
| Missing, invalid, already-used or expired token, or a deployment that is no longer awaiting | 404 (same body for every refusal), audited as `gate_refused` |
| Malformed body | 422 |
