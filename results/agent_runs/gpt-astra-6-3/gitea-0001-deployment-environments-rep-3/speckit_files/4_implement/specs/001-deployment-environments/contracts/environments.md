# Workflow, web and REST contracts

## Pilot

A job may declare `environment: staging` or `environment: {name: production, url: "https://example.org"}`. Treat URL as display metadata only. Missing declaration preserves ordinary execution. Empty, unsupported, disabled, ambiguous and inaccessible declarations fail visibly. Show a generic unavailable target for inaccessible names.

Settings → Environments exposes configuration to repository admins. The run summary projects `awaiting_approval` while any job is held, with outstanding rules, distinct count/required, shortfall and remaining seconds. Show pending details only to designated writers and admins. Render actor, repository, environment, workflow revision, job, attempt, exact commit and comparison. Show full revision and “No previous successful deployment” on first use. Disable approval on unavailable comparison and enforce this server-side. Explicitly select and confirm each batch item on the environment page. Display individual outcomes. Run operators use existing cancellation and rerun controls plus repeat at recorded revision.

Proposed JSON routes relative to `/api/v1/repos/{owner}/{repo}`. Require normal API authentication, matching repository read/write token scope and live actor permissions. Web mutations require CSRF protection. Both adapters call the same service. List routes use page and limit with repository pagination headers.

| Method and path | Contract |
| --- | --- |
| GET, POST /environments | Admin list or create. Body contains name, optional url and policy. Return ID, scope, name, url, version and policy. |
| GET, PATCH, DELETE /environments/{id} | Admin detail, partial update including policy replacement or delete. Require current version via If-Match on mutations. |
| GET /environments/{id}/secrets or /variables | Admin list of name and updated_at. Only variables include value. |
| PUT, DELETE /environments/{id}/secrets/{name} or /variables/{name} | Admin set with value string or remove. Empty success response. |
| GET /actions/runs/{run}/deployments/pending | Return authorized review cards including deployment_id, job_id, attempt_id, environment_id, sha, baseline_sha, version, diff link and gate summary. |
| POST /actions/runs/{run}/deployments/{deployment}/reviews | Submit displayed job_id, attempt_id, environment_id, sha, baseline_sha, version and decision approve or reject. Return refreshed state. |
| POST /environments/{id}/reviews | Submit explicit items with run_id, deployment_id and review fields. Return ordered per-item status and result, separate transaction per item. |

Example policy

```json
{"wait_seconds":600,"reviewers":[{"user_id":12},{"team_id":8}],"required":2,"refs":[{"kind":"branch","pattern":"release/*"}]}
```

Only currently designated human writers can decide. Exclude initiator, retry requester and proposed author from approval. Admin visibility alone grants no vote. Bind review version to immutable review inputs so concurrent distinct votes can succeed. Return 200 for reads and decisions, 201 create, 204 empty success, 401 unauthenticated, 403 forbidden, 404 hidden or foreign resource, 409 conflict/stale/duplicate, 422 invalid data and 503 unavailable evidence. Disabled routes return 404. Audit refused operations without raw inputs.

## Extension

- Organisation owners use equivalent management under `/api/v1/orgs/{org}/environments`. Repository admins see inherited ownership and protections read-only. Reject shadowing. Existing conflicts block both candidates.
- GET `/actions/deployments` under the repository base supports environment_id and run_id filters, newest first with ID tie-breaker. Repository readers receive attempts, commits, gate outcomes, approvers, timing, emergency marker and outcome. Scope before pagination. Pending details retain stricter visibility.
- Policy may reference an admin-configured HTTPS endpoint and service identity. POST JSON contains request_id, repository_id, run_id, job_id, attempt_id, deployment_id, environment_id, sha and actor_id. Retry transient failures with bounded backoff and same ID while held. Show blocked or failed state. HTTP success acknowledges delivery only.
- POST `/api/v1/actions/deployment-decisions` echoes those identifiers plus decision. Require service-bound HMAC-SHA256 over timestamp, newline and exact body using standard Go libraries, hex X-Signature and Unix X-Timestamp within five minutes. Use distinct direction keys, constant-time verification and atomic one-time consumption. Reject bad authentication with 401 and closed, stale or mismatched requests with 409. Only approval satisfies external gate. Rejection terminates.
- Run page emergency POST for one deployment requires instance administrator, CSRF, explicit confirmation, displayed identity/version, outstanding rule IDs and nonblank reason. Reconfirm changed gates. Return updated state or the same errors as review.
