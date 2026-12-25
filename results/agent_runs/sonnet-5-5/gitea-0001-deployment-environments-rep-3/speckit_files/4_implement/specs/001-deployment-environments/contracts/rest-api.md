# REST API contract (1.29; list/read parts available earlier if the flag is on)

Base `/api/v1`. All endpoints 404 when `ENVIRONMENTS_ENABLED=false`. Permissions mirror the UI. Secret values are never returned.

| Method & path | Permission | Purpose |
|---|---|---|
| `GET /repos/{owner}/{repo}/environments` | read | list environments + rules |
| `GET /repos/{owner}/{repo}/environments/{name}` | read | one environment |
| `PUT /repos/{owner}/{repo}/environments/{name}` | repo admin | create/update (body: url, reviewers{users,teams}, min_approvals, wait_timer_minutes, refs[{kind,pattern}], gate{url,timeout_hours}) |
| `DELETE /repos/{owner}/{repo}/environments/{name}` | repo admin | delete |
| `PUT/DELETE /repos/{owner}/{repo}/environments/{name}/secrets/{secret}` | repo admin | write-only secrets (names listed via GET `/secrets`, no values) |
| `GET/PUT/DELETE /repos/{owner}/{repo}/environments/{name}/variables/{variable}` | read / admin | variables |
| `GET /repos/{owner}/{repo}/deployments` | read | history: id, commit, environment, approvers, break_glass, result |
| `GET /repos/{owner}/{repo}/deployments/pending` | write | pending approvals |
| `POST /repos/{owner}/{repo}/deployments/{id}/approve` | write + reviewer + independent | body `{comment}` |
| `POST /repos/{owner}/{repo}/deployments/{id}/reject` | write + reviewer | body `{comment}` |
| `POST /repos/{owner}/{repo}/deployments/{id}/breakglass` | instance admin | body `{reason}` required |
| `GET/PUT/DELETE /orgs/{org}/environments[...]` | read / org owner | org-shared environments |

Errors: 403 (not permitted or not independent), 404 (unknown/flag off), 409 (deployment not awaiting approval), 422 (validation, missing reason). Swagger annotations added; `make generate-swagger` regenerates the spec.
