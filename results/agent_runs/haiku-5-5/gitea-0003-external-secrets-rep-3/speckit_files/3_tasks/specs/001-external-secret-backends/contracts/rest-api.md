# Contract: Organization Secret Backend REST API

**Feature**: `001-external-secret-backends` | **Covers**: FR-001 to FR-006, FR-028, FR-029

Base path: `/api/v1/orgs/{org}/actions/secret-backends`. Mirrors `/orgs/{org}/actions/secrets` in `routers/api/v1/api.go`. Owner-only, enforced by the same `reqManagerCheck` as secrets. Request and response types are added to `modules/structs` and covered by `make generate-swagger`.

## Endpoints

| Method | Path | Purpose | Success | Errors |
|--------|------|---------|---------|--------|
| GET | `/` | List connections for the org | 200 list | 401, 403, 404 |
| POST | `/` | Create connection | 201 connection | 400 invalid address or type, 403, 409 name exists, 422 feature disabled |
| GET | `/{name}` | Read one connection (no credentials) | 200 | 403, 404 |
| PATCH | `/{name}` | Edit address, credentials, enabled, passthrough, policy | 200 connection | 400, 403, 404 |
| DELETE | `/{name}` | Delete connection | 204 | 403, 404 |
| POST | `/{name}/check` | Run a health check now | 200 health result | 403, 404 |

## Request: create or edit

```json
{
  "name": "prod-vault",
  "type": "vault",
  "address": "https://vault.example.com:8200",
  "credentials": { "method": "approle", "role_id": "...", "secret_id": "..." },
  "enabled": true,
  "passthrough_enabled": false,
  "policy": { "type": "selected_repos", "repo_ids": [12, 34] }
}
```

- `credentials` is write-only. Responses never include it (FR-005).
- For edit, a missing `credentials` field leaves stored credentials unchanged.
- `policy.type` is one of `all_repos`, `selected_repos`, `environments`. `environments` takes `"environments": ["production"]`.

## Response: connection

```json
{
  "name": "prod-vault",
  "type": "vault",
  "address": "https://vault.example.com:8200",
  "enabled": true,
  "passthrough_enabled": false,
  "policy": { "type": "selected_repos", "repo_ids": [12, 34] },
  "health": { "status": "reachable", "last_successful_check": "2026-12-24T10:00:00Z" }
}
```

## Behavior rules

- Address validation runs on create and edit. A rejected address returns 400 with a message that explains why, and nothing is stored (FR-004).
- Every successful create, edit, delete, enable or policy change emits an audit event with the actor and the changed field names, never values (FR-032).
- When the feature is disabled instance-wide, all endpoints return 422 with a message naming the feature (FR-007).
- Non-owners get 403 for every method, including GET of the list (FR-028).

## Errors

Responses follow the existing Gitea API error shape used by the secrets API (`api.APIError`).
