# Contract: REST API

Interface contract for the rulesets feature. Follows `docs/guidelines-backend.md`: GET 200, POST 201 with the created object, PATCH 200 with the changed object, PUT 204, DELETE 204. Each request body is a struct in `modules/structs/` and each response is registered in `routers/api/v1/swagger/`. Lists support `page`, `limit` and `X-Total-Count`.

Base paths: `/api/v1`. Authentication and permissions follow the existing repository and organization API.

## Organization rulesets

| Method | Path | Who | Success |
|---|---|---|---|
| GET | `/orgs/{org}/rulesets` | Org members (FR-039) | 200 list |
| POST | `/orgs/{org}/rulesets` | Org owners (FR-001) | 201 |
| GET | `/orgs/{org}/rulesets/{id}` | Org members | 200 |
| PATCH | `/orgs/{org}/rulesets/{id}` | Org owners | 200 |
| DELETE | `/orgs/{org}/rulesets/{id}` | Org owners | 204 |
| GET | `/orgs/{org}/rulesets/insights` | Org members (FR-040) | 200 list, filterable |

## Repository rulesets

| Method | Path | Who | Success |
|---|---|---|---|
| GET | `/repos/{owner}/{repo}/rulesets` | Anyone with read access, including anonymous on public repos (FR-039). Includes inherited organization rulesets, marked as inherited (US1 scenario 1) | 200 list |
| POST | `/repos/{owner}/{repo}/rulesets` | Repository admins (FR-001) | 201 |
| GET | `/repos/{owner}/{repo}/rulesets/{id}` | Read access | 200 |
| PATCH | `/repos/{owner}/{repo}/rulesets/{id}` | Repository admins. Refused when the change would disable or lower an inherited Active organization ruleset (FR-007) | 200 |
| DELETE | `/repos/{owner}/{repo}/rulesets/{id}` | Repository admins | 204 |
| GET | `/repos/{owner}/{repo}/rulesets/insights` | Read access (FR-039). Filters: `ruleset`, `actor`, `outcome`, `branch` (FR-036) | 200 list |
| GET | `/repos/{owner}/{repo}/rulesets/insights/{id}` | Read access | 200 |

**Request body fields** (create and patch): `name`, `enforcement`, `repo_include`, `repo_exclude` (organization only), `ref_include`, `ref_exclude`, `rules`, `bypass`, `reviewer_team_ids`. On create, `enforcement` defaults to `evaluate` (FR-006). Patch fields are all optional (backend guideline).

**Errors**

- 403 when the change would weaken an inherited Active organization ruleset (FR-007, SC-009).
- 422 when the owner has reached `MAX_PER_OWNER`. The message names the limit (FR-043).
- 404 for every ruleset endpoint when `[ruleset] ENABLED = false`.

## Bypass requests

| Method | Path | Who | Success |
|---|---|---|---|
| GET | `/repos/{owner}/{repo}/bypass-requests` | Read access (FR-039). Filters: `status`, `ruleset`, `requester` | 200 list |
| POST | `/repos/{owner}/{repo}/bypass-requests` | The pusher of a rejected push (FR-041). Body: `evaluation_id`, `reason` (required) (FR-017) | 201 |
| GET | `/repos/{owner}/{repo}/bypass-requests/{id}` | Read access. Includes the decrypted match for readers (FR-033) | 200 |
| POST | `/repos/{owner}/{repo}/bypass-requests/{id}/approve` | Members of the ruleset's reviewer teams (FR-042). Refused if not pending (FR-018) | 200 |
| POST | `/repos/{owner}/{repo}/bypass-requests/{id}/deny` | Same as approve | 200 |

Approve and deny are action sub-resources, which the backend guideline does not cover. They are used here because a decision is not an edit of the request's fields. They return the updated request with 200.

**Errors**: 409 when the request is no longer pending. 403 when the caller is not a reviewer.

## External checks

| Method | Path | Who | Success |
|---|---|---|---|
| GET | `/repos/{owner}/{repo}/external-checks` | Repository admins | 200 list. Never includes the secret (FR-023) |
| POST | `/repos/{owner}/{repo}/external-checks` | Repository admins (FR-022). Body: `name`, `url`, `secret`, `timeout_seconds` | 201. Response omits the secret |
| PATCH | `/repos/{owner}/{repo}/external-checks/{id}` | Repository admins. An empty `secret` keeps the stored one | 200 |
| DELETE | `/repos/{owner}/{repo}/external-checks/{id}` | Repository admins | 204 |
| POST | `/repos/{owner}/{repo}/external-checks/{id}/test` | Repository admins (FR-030). Sends a sample request | 200 with `status_code`, `body_excerpt` (first 4 KB), `duration_ms`. Completes within 15 seconds (SC-010) |

## Audit

Create, edit and delete of rulesets, bypass decisions, and external check add, edit and remove are recorded as audit events when audit logging is enabled (FR-045).
