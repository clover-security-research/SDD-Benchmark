# REST API contract

Base `/api/v1`. Authentication and token scopes follow existing conventions. Errors use the standard `APIError` shape. Responses never include secret values or gate credentials. Swagger comments are added to each handler and `make generate-swagger` is run.

| Method and path | Permission | Notes |
|---|---|---|
| `GET /repos/{o}/{r}/environments` | repo read | list, includes inherited org environments (flagged `inherited`) |
| `POST /repos/{o}/{r}/environments` | repo admin | body: name, url, required_approvals, wait_timer_minutes, ref_policies, reviewers, gate_url. 409 on an existing or org-reserved name |
| `GET/PATCH/DELETE /repos/{o}/{r}/environments/{name}` | read / admin | PATCH cannot change `name` |
| `PUT/DELETE /repos/{o}/{r}/environments/{name}/secrets/{secret}` | repo admin | PUT is write-only. GET lists names and `created` |
| `GET/POST/PATCH/DELETE .../environments/{name}/variables[/{var}]` | repo admin | |
| `GET /repos/{o}/{r}/deployments` | repo read | history (FR-061): commit, environment, trigger actor, approvers, override, gate results, status. Filters: `environment`, `status` |
| `GET /repos/{o}/{r}/deployments/pending` | repo read | pending deployments, with reviewer eligibility for the caller |
| `POST /repos/{o}/{r}/deployments/{id}/approve` | `write:repository` and eligible reviewer | body `{comment}` |
| `POST /repos/{o}/{r}/deployments/{id}/reject` | same | |
| `POST /repos/{o}/{r}/deployments/approve` | same | body `{ids: []}`. Returns `{approved: [], skipped: [{id, reason}]}` |
| `POST /admin/deployments/{id}/override` | site admin | body `{reason}` (required) |
| `GET/POST/PATCH/DELETE /orgs/{org}/environments[...]` | org owner | same shapes as the repository ones |

Status codes: 403 for an ineligible approver or a read-only token, 404 when the caller cannot read the repository, 422 for validation errors, 409 for a deployment that is no longer pending.

The web endpoints (`/{o}/{r}/actions/runs/{run}/deployments/{id}/approve|reject`, batch approve on the environment page, and break-glass on the run page) call the same service functions as these handlers.
