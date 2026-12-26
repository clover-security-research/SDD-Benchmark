# Contract: REST API

All paths are under `/api/v1`. All routes return 404 while the feature is switched off. Lists support `page` and `limit` and set `X-Total-Count`. Request and response bodies are structs in `modules/structs` registered for Swagger.

## Rules that apply to every route

- Permission and eligibility checks are the same service functions the web interface calls; a route never implements its own.
- Access tokens need the repository scope (organisation scope for organisation routes) at read level for `GET` and write level otherwise. Public-only tokens cannot reach private repositories or organisations.
- A workflow's automatic token (`gitea-actions` user) is refused with 403 on every route that changes anything: environments, rules, secrets, variables, reviews and break-glass.
- Reviews and break-glass are refused with 403 when the request uses `sudo`.
- A deployment ID is only accepted together with the run and repository it belongs to; a mismatch is 404.
- No response ever contains a secret value, the gate signing secret or a gate credential.

## Environments

| Method and path | Who | Result |
|-----------------|-----|--------|
| `GET /repos/{owner}/{repo}/environments` | Actions readers | 200 `{total_count, environments: [Environment]}`; includes inherited organisation environments not shadowed by the repository, marked `inherited: true` |
| `GET /repos/{owner}/{repo}/environments/{environment_name}` | Actions readers | 200 `Environment` |
| `PUT /repos/{owner}/{repo}/environments/{environment_name}` | Repository admins | 200 `Environment`; creates or updates the repository's environment |
| `DELETE /repos/{owner}/{repo}/environments/{environment_name}` | Repository admins | 204 |
| `GET`, `PUT`, `DELETE /orgs/{org}/environments[/{environment_name}]` | Organisation owners | Same shapes, for organisation environments |

`PUT` and `DELETE` on a repository path never touch an inherited environment: `PUT` creates a repository environment of that name, `DELETE` returns 404 if the repository has none.

`PUT` body (all fields optional; omitted fields keep their value):

| Field | Type | Notes |
|-------|------|-------|
| `url` | string | `http` or `https` |
| `wait_timer` | integer | Minutes, 0–43200 |
| `reviewers` | array of `{type: "User" \| "Team", id}` or null | null or empty removes the reviewer rule |
| `required_approvals` | integer | ≥ 1 when reviewers are set, default 1; 422 if larger than the number of distinct eligible reviewers |
| `branch_patterns` | array of string or null | With `tag_patterns`; both null or empty means any ref may deploy |
| `tag_patterns` | array of string or null | |
| `external_gate` | `{url, timeout_minutes}` or null | 422 if the address is not permitted by the instance |

`Environment` response:

| Field | Notes |
|-------|-------|
| `id`, `name`, `url`, `html_url`, `created_at`, `updated_at` | |
| `inherited` | true when defined by the organisation |
| `wait_timer`, `reviewers`, `required_approvals`, `branch_patterns`, `tag_patterns` | Rules. Reviewers are `{type, reviewer}` with a user or team summary |
| `prevent_self_review` | Always true |
| `external_gate` | `{url, timeout_minutes, last_delivery: "ok" \| "failed" \| null}` |
| `gate_signing_secret` | Only in the response that first sets or replaces the gate |
| `has_protection_rules`, `secrets_count`, `variables_count` | |

Repository admins who are not organisation owners see an inherited environment's name, rules and secret and variable names, and cannot change them.

## Environment secrets and variables

Same shapes as the existing `/repos/{owner}/{repo}/actions/secrets` and `/actions/variables` routes.

| Method and path | Who | Result |
|-----------------|-----|--------|
| `GET .../environments/{environment_name}/secrets` | Admins (owners for organisation paths) | 200 list of `{name, description, created_at, updated_at}` |
| `PUT .../environments/{environment_name}/secrets/{secretname}` | same | 201 created, 204 updated |
| `DELETE .../environments/{environment_name}/secrets/{secretname}` | same | 204 |
| `GET .../environments/{environment_name}/variables` | same | 200 list |
| `GET`, `POST`, `PUT`, `DELETE .../environments/{environment_name}/variables/{variablename}` | same | As existing variable routes |

`...` is `/repos/{owner}/{repo}` or `/orgs/{org}`. On repository paths these routes act on the repository's own environment only.

## Deployments

| Method and path | Who | Result |
|-----------------|-----|--------|
| `GET /repos/{owner}/{repo}/environments/{environment_name}/deployments` | Actions readers | 200 list of `Deployment`, newest first. Query: `state` (for example `awaiting_approval` for the pending list), `sha`, `run` |
| `GET /repos/{owner}/{repo}/actions/runs/{run}/pending_deployments` | Actions readers | 200 list of `Deployment` in `awaiting_approval` for the run's latest attempt |
| `POST /repos/{owner}/{repo}/actions/runs/{run}/pending_deployments/{deployment_id}` | Eligible reviewers of that deployment | 200 `Deployment`. Body `{state: "approved" \| "rejected", comment}` |
| `POST /repos/{owner}/{repo}/actions/runs/{run}/pending_deployments/{deployment_id}/force` | Instance administrators; token needs the admin write scope | 200 `Deployment`. Body `{reason}` (required, non-empty) |

Review errors: 403 with a reason code when the caller is not eligible (`not_reviewer`, `no_write_access`, `self_review`, `impersonated`, `workflow_token`); 409 when the deployment is no longer awaiting approval. Every refusal is audited.

`Deployment` response:

| Field | Notes |
|-------|-------|
| `id`, `state`, `created_at`, `held_at`, `released_at`, `finished_at` | `state`: `awaiting_approval`, `proceeding`, `succeeded`, `failed`, `rejected`, `expired`, `cancelled` |
| `environment` | `{id, name, inherited}` |
| `sha`, `ref`, `workflow`, `run_id`, `run_attempt`, `job_id`, `job_name`, `html_url` | |
| `triggered_by` | User summary |
| `release_kind` | `none`, `no_rules`, `rules_satisfied`, `approval_reused`, `break_glass` |
| `reused_from` | Deployment ID whose approvals were reused |
| `reviews` | `[{reviewer, state, comment, sha, created_at, counted}]`; `counted` is false for approvals from people no longer eligible |
| `required_approvals` | In force now for pending deployments, at release otherwise |
| `wait_timer_ends_at` | When a timer applies |
| `gate` | `{delivery: "pending" \| "delivered" \| "failed", decision: "approved" \| "rejected" \| null, decided_at}` |
| `break_glass` | `{actor, reason, bypassed: [rule names]}` |
| `failure_reason` | For failed, rejected, expired |
| `previous_successful_sha` | Last successful deployment to this environment, for comparing changes |
| `can_review`, `cannot_review_reason` | For the calling user, on pending deployments |

## External gate decision

Defined in [external-gate.md](external-gate.md).

## Delivery by release

- 1.28: environments, secrets, variables, `pending_deployments` (list and review), and the deployment list restricted to `state=awaiting_approval`.
- 1.29: organisation routes, `external_gate`, `force`, the gate decision route, and the full deployment list.
