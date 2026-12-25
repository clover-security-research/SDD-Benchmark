# REST API Contract

Base `/api/v1`. Authorisation is the same as the UI: repo admin for configuration, write access + eligible reviewer for decisions, read for history. Secret values and gate credentials are never returned. All responses documented in swagger (`make generate-swagger`). Disabled feature → 404.

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/repos/{o}/{r}/environments` | read | List environments with rules |
| GET/PUT/DELETE | `/repos/{o}/{r}/environments/{name}` | read / admin | Get, create-or-update, delete |
| GET | `.../environments/{name}/secrets` | admin | Names + metadata only |
| PUT/DELETE | `.../environments/{name}/secrets/{secret}` | admin | Write-only set / remove |
| GET/POST/PATCH/DELETE | `.../environments/{name}/variables[/{v}]` | admin | Variables |
| GET | `/repos/{o}/{r}/actions/runs/{run}/pending_deployments` | read | Pending deployments for run |
| POST | `.../runs/{run}/pending_deployments` | write+reviewer | Body `{environment_ids:[], state:"approved"|"rejected", comment}`; each recorded individually |
| POST | `.../runs/{run}/pending_deployments/{id}/break_glass` | site admin | Body `{reason}` (required) |
| POST | `.../deployments/{id}/gate/retry` | repo admin | Retry failed gate notification |
| GET | `/repos/{o}/{r}/deployments` | read | History: commit, environment, approvers, break_glass, result |
| GET/PUT/DELETE | `/orgs/{org}/environments[/{name}]` (+ secrets/variables) | org owner | Shared environments |

Environment body: `{name, url, wait_minutes, required_approvals, reviewers:{users:[], teams:[]}, branch_policy:[], gate:{url, deadline_seconds}}`.
Errors: 403 not eligible/self-approval/non-admin break-glass, 404 unknown, 409 already decided, 422 validation (missing reason, N out of 1–6).
