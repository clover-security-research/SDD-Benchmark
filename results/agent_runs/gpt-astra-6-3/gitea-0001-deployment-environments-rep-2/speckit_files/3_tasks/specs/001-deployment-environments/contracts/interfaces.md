# Interface contracts

## Workflow and web

Accept job-level `environment: staging` or a mapping with `name` and optional HTTP(S) `url` for display. Resolve names once in the concrete job context. Empty, malformed or unresolved declarations fail closed. A display URL cannot select a target or change policy. With [actions] ENVIRONMENTS false, hide management and explain targeted job failure. Leave ordinary jobs unchanged.

Settings → Environments provides admin CRUD, rules, named secret replacement/removal and variable editing. The run page and environment review list show target, workflow revision, SHA, typed source, initiator and retry actor, comparison link, counts, elapsed time and remaining gates. Compare against latest successful deployment for that repository and stable ID. Show “No successful baseline” or “Comparison unavailable” distinctly. Present review details before enabling decisions. Bulk approval submits only explicitly checked deployment IDs and versions, returning one result each. Run-page retry includes redeployment of success under existing Actions write and rerun checks. Protect browser mutations with existing CSRF checks.

## REST v1

Paths below are relative to `/api/v1/repos/{owner}/{repo}/actions`. Use authenticated scoped tokens for mutations, existing repository and Actions unit checks and normal API errors. Lists accept page and limit and return X-Total-Count. Return 401 for missing required authentication, 403 for insufficient rights, 404 for invisible or incorrectly scoped resources, 409 for stale/conflicting state and 422 for invalid input. Disabled management returns 404.

| Method and path | Access and result |
|---|---|
| GET, POST /environments | Repository admin. List 200 or create 201. |
| GET, PATCH, DELETE /environments/{id} | Admin. Read or edit 200, delete 204. Require current generation via If-Match on mutations to existing targets. |
| GET /environments/{id}/secrets or /environments/{id}/variables | Admin. 200 names only for secrets, name/value pairs for variables. |
| PUT, DELETE /environments/{id}/secrets/{key} or /environments/{id}/variables/{key} | Admin with generation check. PUT accepts value, both return 204. Never echo secret input in errors. |
| GET /deployments/pending | Run readers. Filter by environment_id or run_id. Apply visibility before counting. |
| GET /runs/{run}/deployments/{id} | Run readers. 200 review projection including exact attempt and comparison state. |
| POST /runs/{run}/deployments/{id}/decisions | Current designated human with repository write and run access. 201 decision and updated counts. |
| POST /runs/{run}/deployments/{id}/override | 1.29 independent instance admin with run access. 201 recorded exception. |
| GET /deployments | 1.29 run readers. Paginated history by environment_id, newest first, with target, SHA, attempt, times, approvers, exceptions and result. |

Example create body, with all fields optional on PATCH and supplied arrays replacing the corresponding set atomically. Responses add id and generation with matching ETag.

```json
{"name":"Production","url":"https://example.org","wait_seconds":600,"reviewers":[{"type":"user","id":7},{"type":"team","id":8}],"required_count":2,"refs":[{"type":"branch","mode":"glob","pattern":"release/**"}]}
```

Decision body `{"attempt":2,"version":4,"decision":"approve"}` also accepts reject and optional reason. Check the deployment against the entire path and proposal version. Reject repeats without counting twice. Exclude initiator, retry requester and proposed authors even if otherwise designated. Ordinary run approval remains separate. Add job/run status `awaiting_approval` and deployment data including id, version, attempt, target, sha, workflow, actor, baseline, comparison state, gates, elapsed_seconds, approvals and required_count. Never expose scoped values. Override requires attempt, version, confirmed=true and nonblank incident reason. Show exactly which gates will be bypassed before confirmation.

## 1.29 shared and external contracts

Mirror management under `/api/v1/orgs/{org}/actions/environments` for organization admins. Include repository_ids and external service configuration with write-only credential. Reject foreign repositories. Inherited entries are read-only locally.

POST JSON over HTTPS to the configured destination with request_id, repository_id, run_id, job_id, deployment_id, attempt, environment_id, sha, actor_id, expiry and callback URL. Use instance egress restrictions on every retry and disable redirects. No deployment values or callback credential in the request. A delivery 2xx acknowledges receipt only. Show failed delivery or no response as outstanding.

POST `/api/v1/actions/deployment-requests/{request_id}/decision` with a separately provisioned per-service bearer credential over TLS and deployment_id, attempt, sha and decision (approve or reject). Verify current credential, service binding, outstanding request and expiry. Return 204 on acceptance or identical authenticated replay, 409 on conflicting or stale responses. Audit refusals without credentials. Approval satisfies only external review. Rejection ends the hold.

## Audit

Use existing scoped audit access and action filter `actions:environment`. Export includes manifest reference and sequence. Provide authorized auditors a verification action accepting the export and retained manifest ID, reporting integrity and affected event IDs per the [evidence model](../data-model.md).
