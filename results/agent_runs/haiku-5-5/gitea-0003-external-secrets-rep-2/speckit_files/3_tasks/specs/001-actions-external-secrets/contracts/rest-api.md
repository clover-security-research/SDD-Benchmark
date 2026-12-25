# Contract: Organization secret-backend REST API

**Scope**: FR-040. Management operations under the organization's Actions resources. Only organization owners may call them (FR-001, FR-009). Every route is registered only when `[actions] EXTERNAL_SECRETS` is true (FR-036). Responses follow the existing `/orgs/{org}/actions/secrets` style in `routers/api/v1/org/action.go`. Swagger comments are required on each route and the spec is regenerated with `make generate-swagger`.

## Resources

Base path: `/api/v1/orgs/{org}/actions/secret-backends`

| Method | Path | Purpose | Success | Errors |
|---|---|---|---|---|
| GET | `` | List connections of the organization | 200 array of connection view | 401, 403 for non-owner |
| POST | `` | Create a connection | 201 connection view | 400 with reason (endpoint, path rule, type/auth mismatch), 403, 409 name taken |
| GET | `/{name}` | Read one connection | 200 connection view | 403, 404 |
| PATCH | `/{name}` | Update endpoint, credentials, path rules, usage policy, passthrough | 200 connection view | 400 with reason, 403, 404 |
| DELETE | `/{name}` | Delete connection | 204 | 403, 404 |
| POST | `/{name}/health` | Run a health check now | 200 connection view | 403, 404, 503 when feature disabled |

## Connection view (response)

```json
{
  "name": "prod-vault",
  "type": "vault",
  "endpoint": "https://vault.example.com:8200",
  "auth_method": "approle",
  "region": "",
  "path_rules": ["kv/data/ci/*", "kv/data/shared/**"],
  "usage_policy": {
    "type": "selected_repos",
    "repositories": [{"name": "backend"}],
    "environments": []
  },
  "passthrough_enabled": false,
  "health": {
    "reachable": true,
    "checked_at": "2026-12-24T10:05:00Z",
    "last_reachable_at": "2026-12-24T10:05:00Z",
    "error": ""
  },
  "created_at": "2026-12-20T09:00:00Z",
  "updated_at": "2026-12-24T10:00:00Z"
}
```

Rules:
- Credential material is accepted on create and update only, under a `credentials` object, and is never returned (FR-005). `credentials` is omitted from every response.
- `usage_policy.type` is one of `all_repos`, `selected_repos`, `environment_restricted` (FR-008). For `environment_restricted`, `environments` lists `{repository, environment}` pairs.
- `error` is a short sanitized reason and never contains credential content (data-model.md).

## Create request

```json
{
  "name": "prod-vault",
  "type": "vault",
  "endpoint": "https://vault.example.com:8200",
  "auth_method": "approle",
  "credentials": {"role_id": "<value>", "secret_id": "<value>"},
  "path_rules": ["kv/data/ci/*"],
  "usage_policy": {"type": "selected_repos", "repositories": [{"name": "backend"}]},
  "passthrough_enabled": false
}
```

For `aws_secrets_manager`: `region`, `auth_method: aws_iam_role`, `credentials: {role_arn, external_id}`. `passthrough_enabled` must be `false` for AWS in 1.29 (research R14), and a request that sets it true is refused with 400.

## Validation errors

Every 400 response carries a `message` that states the reason, for example:
- "endpoint must use https"
- "endpoint is not permitted by the instance outbound network policy"
- "path rule \"kv/../x\" is not a canonical path"
- "auth_method approle does not match type aws_secrets_manager"
- "passthrough is not available for AWS connections in this release"

## Health

`POST /{name}/health` runs the same check as the 5-minute cron (research R8) and returns the updated connection view. It does not change policy or path rules.

## Non-goals in this contract

- Resolution is not exposed through the API. Values are only delivered to runners.
- Per-reference version pinning is out of scope (FR-029).
