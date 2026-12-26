# Contract: REST API

Base path `/api/v1/repos/{owner}/{repo}`. Structs go in `modules/structs/repo_environment.go` and are registered under `routers/api/v1/swagger/`. Differences from GitHub are explained in [research R13](../research.md).

**Common rules**
- Requests made with an Actions job token get 403 on every write below.
- With the feature off, all endpoints return 404.
- Lists accept `page` and `limit` and set `X-Total-Count`.
- `{environment}` is the URL-encoded name, matched ignoring case.
- "Read" is read access to the Actions unit. "Admin" is repository admin.

## Phase A

### Environments

| Method and path | Access | Result |
|---|---|---|
| `GET /environments` | Read | 200 `{total_count, environments: [Environment]}` |
| `GET /environments/{environment}` | Read | 200 `Environment` |
| `PUT /environments/{environment}` | Admin | 201 created, 200 updated, 422 invalid. Invalid secrets and variables return 400, like the existing endpoints |
| `DELETE /environments/{environment}` | Admin | 204. Fails its held and queued deployments |

`PUT` body. All fields are optional, and omitted fields are unchanged on update:

```json
{
  "url": "https://shop.example.com",
  "wait_timer": 10,
  "required_approvals": 1,
  "reviewers": [{"type": "User", "id": 5}, {"type": "Team", "id": 9}],
  "deployment_branch_policy": {"branches": ["main", "release/*"], "tags": ["v*"]}
}
```

`"reviewers": []` removes the reviewer rule, `"reviewers": null` leaves it unchanged, and `"deployment_branch_policy": null` removes the branch policy.

`Environment`:

```json
{
  "id": 3,
  "name": "production",
  "level": "repository",
  "url": "https://shop.example.com",
  "html_url": "https://gitea.example.com/acme/shop/actions/environments/3",
  "created_at": "2026-12-25T10:00:00Z",
  "updated_at": "2026-12-25T10:00:00Z",
  "protection_rules": [
    {"type": "wait_timer", "wait_timer": 10},
    {"type": "required_reviewers", "prevent_self_review": true, "required_approvals": 1,
     "reviewers": [{"type": "User", "reviewer": {}}, {"type": "Team", "reviewer": {}}]},
    {"type": "branch_policy"}
  ],
  "deployment_branch_policy": {"branches": ["main", "release/*"], "tags": ["v*"]},
  "warnings": ["branch pattern \"release/*\" can match unprotected branches"]
}
```

`level` is `repository` or `organization`. `warnings` is returned to admins only.

### Secrets and variables

| Method and path | Access | Result |
|---|---|---|
| `GET /environments/{environment}/secrets` | Admin | 200, names and descriptions only |
| `PUT /environments/{environment}/secrets/{name}` | Admin | 201 or 204. Body `{data, description}` |
| `DELETE /environments/{environment}/secrets/{name}` | Admin | 204 |
| `GET /environments/{environment}/variables` and `/{name}` | Admin | 200 |
| `POST`, `PUT /environments/{environment}/variables/{name}` | Admin | As for repository variables |
| `DELETE /environments/{environment}/variables/{name}` | Admin | 204 |

### Pending deployments

| Method and path | Access | Result |
|---|---|---|
| `GET /environments/{environment}/pending_deployments` | Read | 200 `[PendingDeployment]` |
| `GET /actions/runs/{run}/pending_deployments` | Read | 200 `[PendingDeployment]` |
| `POST /actions/runs/{run}/pending_deployments` | Eligible reviewer | 200 `[DecisionResult]` |
| `GET /actions/runs/{run}/approvals` | Read | 200, decisions made for the run |

`POST` body:

```json
{"deployment_ids": [41, 42], "state": "approved", "comment": "CR-1182"}
```

- `state` is `approved` or `rejected`. `comment` is optional.
- At most 100 IDs. `environment_ids` returns 422.
- Each deployment is decided separately, so the response is 200 even if some are refused.

`DecisionResult`:

```json
{"deployment_id": 42, "result": "refused", "code": "self_review", "message": "You requested this deployment."}
```

`result` is `approved`, `rejected`, `released` or `refused`. `code` is set when refused: `self_review`, `not_reviewer`, `not_pending`, `not_found` (also for a deployment in another run or repository), `audit_unavailable`, `internal_error`.

`PendingDeployment`:

```json
{
  "id": 42,
  "state": "awaiting_approval",
  "environment": {"id": 3, "name": "production", "url": "https://shop.example.com", "html_url": ""},
  "run_id": 900, "job_id": 1207, "job_name": "deploy", "attempt": 1,
  "sha": "4f1c0f3e", "ref": "refs/heads/main", "workflow_id": "deploy.yml",
  "requesters": [{}],
  "held_at": "2026-12-25T10:05:00Z",
  "expires_at": "2027-01-24T10:15:00Z",
  "wait_timer": 10, "wait_timer_started_at": "2026-12-25T10:05:00Z",
  "required_approvals": 1,
  "approvals": [{"user": {}, "state": "approved", "comment": "", "created_at": "", "counts": true}],
  "enough_reviewers": true,
  "current_user_can_approve": true,
  "baseline_sha": "91ab22d0",
  "replaces_newer": false
}
```

`baseline_sha` is empty without a baseline, or if the caller cannot read code.

### Existing endpoints

Job and run `status` is `waiting` for a held deployment. The status filter `waiting` includes them.

## Phase B

| Method and path | Access | Result |
|---|---|---|
| `GET /deployments?environment=&state=` | Read | 200 `[Deployment]`, newest first, with `approvals`, `release_type`, `released_at`, `started_at`, `finished_at`. `run_id` may refer to a deleted run |
| `POST /actions/runs/{run}/deployments/{id}/gate/resend` | Admin | 202, or 409 if not held |
| `/orgs/{org}/environments...` | Organisation owner | Same shapes, plus `all_repos` and `repository_ids` |

`PUT /environments/{environment}` also accepts `gate: {url, secret}` or `gate: null`. Only admins see `gate.url`, and nobody can read `gate.secret`.

Break-glass has no API ([research R17](../research.md)).
