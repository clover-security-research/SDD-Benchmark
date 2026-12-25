# Contract: Repository API for environments and deployments

**Date**: 2026-12-24 | **Spec**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

Covers FR-027 (API) and the 1.28 operations behind FR-001 to FR-019. Routes live under `routers/api/v1/repo/` and follow the GitHub-style conventions in `docs/guidelines-backend.md`. Swagger comments are required on each route, and `make generate-swagger` must be run after the change.

All routes are gated by the feature flag (FR-007): when `ENVIRONMENTS_ENABLED` is off, they return `404`.

## Environments (repository admin for writes, repository reader for reads)

| Method | Path | Purpose |
| :--- | :--- | :--- |
| GET | `/repos/{owner}/{repo}/environments` | List environments. Reader. |
| GET | `/repos/{owner}/{repo}/environments/{name}` | One environment with its protection rules. Reader. |
| PUT | `/repos/{owner}/{repo}/environments/{name}` | Create or update, including reviewers, `required_approvals`, `wait_timer_minutes`, branch and tag patterns, URL. Repo admin. Returns `422` if `required_approvals` exceeds distinct eligible reviewers (FR-009). |
| DELETE | `/repos/{owner}/{repo}/environments/{name}` | Delete. Repo admin. Returns `409` while deployments are waiting (spec Assumptions). |

Response shape (excerpt): `name`, `url`, `protection_rules`: `required_approvals`, `wait_timer_minutes`, `reviewers` (`users`, `teams`), `branch_policy` (`patterns`, `tag_patterns`). No secret values are present in any response.

## Environment secrets and variables (repository admin)

| Method | Path | Purpose |
| :--- | :--- | :--- |
| GET | `/repos/{owner}/{repo}/environments/{name}/secrets` | Names and descriptions only. Never values (FR-002). |
| PUT | `/repos/{owner}/{repo}/environments/{name}/secrets/{secret}` | Create or replace. `201` or `204`. |
| DELETE | `/repos/{owner}/{repo}/environments/{name}/secrets/{secret}` | Delete. |
| GET | `/repos/{owner}/{repo}/environments/{name}/variables` | Names and values (variables are readable, as repo variables are). |
| POST / PUT / DELETE | `.../variables/{variable}` | Create, update, delete, as repo variables. |

Each write produces an audit entry (FR-003).

## Deployments (read: repository reader, decide: FR-011 eligibility)

| Method | Path | Purpose |
| :--- | :--- | :--- |
| GET | `/repos/{owner}/{repo}/deployments?environment={name}&state={state}` | History and pending list. Each entry: `id`, `run_id`, `environment`, `commit_sha`, `ref`, `state`, `approvers` (distinct actors with `approve`), `decisions` (with `actor`, `kind`, `reason`, `time`). Paginated. (FR-026) |
| GET | `/repos/{owner}/{repo}/deployments/{id}` | One deployment with its decisions. |
| POST | `/repos/{owner}/{repo}/deployments/{id}/approve` | Approve one deployment. Refused with `403` if the actor is not an eligible reviewer, or is the trigger actor (FR-011, FR-012). |
| POST | `/repos/{owner}/{repo}/deployments/{id}/reject` | Reject with optional `reason`. Eligible reviewer only. |
| POST | `/repos/{owner}/{repo}/environments/{name}/deployments/decisions` | Batch decision (FR-016, 1.28). Body: `{"decision": "approve"|"reject", "deployment_ids": [...]}`. Response: `200` with per-ID results `{id, ok, error}`. A refused item does not block the others. |

## Break-glass (1.29, instance administrator only, FR-024)

| Method | Path | Purpose |
| :--- | :--- | :--- |
| POST | `/admin/deployments/{id}/force` | Body: `{"reason": "..."}`, required and non-empty. Repo admins receive `403`. |

## External gate callback (1.29, FR-022)

| Method | Path | Purpose |
| :--- | :--- | :--- |
| POST | `/-/deployments/callback` | Reports a decision for a waiting deployment. Path given in the PRD; kept as the interface for implementation (spec Assumptions). |

Request body (JSON):

```json
{ "deployment_id": 123, "environment": "production", "decision": "approved", "token": "<gate token>" }
```

- `decision`: `approved` or `rejected`.
- Accepted only when the token matches the environment's gate token (constant-time compare) **and** the deployment is `waiting` on that gate. Otherwise `403`, and the refused attempt is audited (`actions:environment:gate:refused`).
- A second decision for the same deployment after one is accepted returns `409` and has no effect.
- The token is never echoed in responses or logs.

Outbound request from Gitea to the gate URL (FR-021):

```text
POST <gate url>
Authorization: Bearer <gate token>
Content-Type: application/json

{ "run_id", "run_url", "deployment_id", "environment", "commit_sha", "actor", "callback_url" }
```

The request goes through the instance's outbound allow-list (research 10). A failed request keeps the deployment waiting and is audited as `actions:environment:gate:result` with result `error` (spec edge case). It is never treated as approval.

## Errors

- `403` for ineligible actor, self-approval, or wrong token.
- `404` when the feature is disabled or the environment does not exist in the repository.
- `409` for a conflicting state change (already decided, waiting deployments on delete).
- `422` for an invalid rule, such as `required_approvals` above eligible reviewers.
