# Contract: REST API

Routes under `/api/v1`, following `docs/guidelines-backend.md`: request and response bodies are structs in `modules/structs`, registered under `routers/api/v1/swagger`, with swagger comments on each handler and `make generate-swagger` after changes.

GitHub's API has no equivalent resource, so these are new endpoints.

## Access

- Every route requires a token with the `organization` scope (read for `GET`, write otherwise) and `reqOrgOwnership()`: the caller is an owner of the organization or a site administrator (FR-007).
- Every route returns 404 while `[actions] EXTERNAL_SECRETS_ENABLED` is false (FR-001), and for a `{org}` that is not an organization.
- Errors use the standard `#/responses/error` shape. Messages never include backend responses (FR-011).

## Connections

| Method | Path | Body | Success |
|--------|------|------|---------|
| GET | `/orgs/{org}/actions/secret-backends` | | 200 `[]SecretBackend`, paginated (`page`, `limit`, `X-Total-Count`) |
| POST | `/orgs/{org}/actions/secret-backends` | `CreateSecretBackendOption` | 201 `SecretBackend` |
| GET | `/orgs/{org}/actions/secret-backends/{name}` | | 200 `SecretBackend` |
| PATCH | `/orgs/{org}/actions/secret-backends/{name}` | `EditSecretBackendOption` | 200 `SecretBackend` |
| DELETE | `/orgs/{org}/actions/secret-backends/{name}` | | 204 |
| POST | `/orgs/{org}/actions/secret-backends/{name}/check` | | 200 `SecretBackend` with fresh health status |

### `SecretBackend`

```json
{
  "id": 3,
  "name": "vault-prod",
  "type": "vault",
  "address": "https://vault.example.com",
  "vault": {
    "namespace": "",
    "auth_mount": "jwt",
    "role": "gitea-actions",
    "passthrough_role": "gitea-actions-passthrough",
    "audience": "https://vault.example.com",
    "ca_cert": ""
  },
  "passthrough_enabled": false,
  "passthrough_supported": true,
  "health": {
    "status": "healthy",
    "reason": "",
    "checked_at": "2026-12-25T10:00:00Z"
  },
  "created_at": "2026-12-20T09:00:00Z",
  "updated_at": "2026-12-20T09:00:00Z"
}
```

For `"type": "aws_secrets_manager"` the type block is `"aws": { "region": "eu-central-1", "role_arn": "arn:aws:iam::123456789012:role/gitea-actions" }` and `address` is empty.

The credential is never part of any response (FR-005).

### `CreateSecretBackendOption`

| Field | Required | Notes |
|-------|----------|-------|
| `name` | yes | `^[a-z0-9][a-z0-9_-]{0,63}$`, unique in the organization |
| `type` | yes | `vault` or `aws_secrets_manager` |
| `address` | Vault | `https` URL |
| `vault` / `aws` | yes, matching `type` | Same fields as in `SecretBackend` |
| `credential` | yes | Vault: `{ "role_id", "secret_id" }`. AWS: `{ "access_key_id", "secret_access_key" }` |
| `passthrough_enabled` | no | Default false |

### `EditSecretBackendOption`

All fields optional. `type` cannot be changed. `credential` is required in the same request when `address`, `vault.namespace`, `vault.auth_mount`, `aws.region` or `aws.role_arn` changes (FR-005).

### Errors

| Status | When |
|--------|------|
| 400 | Invalid name, address not `https`, missing type block, credential missing where required |
| 403 | Caller is not an owner |
| 404 | Feature disabled, unknown organization or connection |
| 409 | Name already used in the organization |
| 422 | Address refused by the outbound network policy. The message names `security.ALLOWED_HOST_LIST` and nothing about the target. Also: `passthrough_enabled` on a type that does not support it |

## Grants

| Method | Path | Body | Success |
|--------|------|------|---------|
| GET | `/orgs/{org}/actions/secret-backends/{name}/grants` | | 200 `[]SecretBackendGrant`, paginated |
| POST | `/orgs/{org}/actions/secret-backends/{name}/grants` | `CreateSecretBackendGrantOption` | 201 `SecretBackendGrant` |
| PATCH | `/orgs/{org}/actions/secret-backends/{name}/grants/{id}` | `EditSecretBackendGrantOption` | 200 `SecretBackendGrant` |
| DELETE | `/orgs/{org}/actions/secret-backends/{name}/grants/{id}` | | 204 |

### `SecretBackendGrant`

```json
{
  "id": 12,
  "repository": { "id": 44, "name": "payments-api", "full_name": "acme/payments-api" },
  "environments": ["production"],
  "path_prefixes": ["secret/data/payments/"],
  "created_at": "2026-12-20T09:05:00Z",
  "updated_at": "2026-12-20T09:05:00Z"
}
```

`repository` is `null` for a grant to all repositories of the organization.

### `CreateSecretBackendGrantOption` / `EditSecretBackendGrantOption`

| Field | Required on create | Notes |
|-------|--------------------|-------|
| `repository` | no | Repository name in the organization. Omitted means all repositories. Not editable |
| `environments` | no | Only with `repository` |
| `path_prefixes` | yes | At least one. A prefix ending in `/` covers everything below it; otherwise it matches that exact path |

Errors: 400 for an empty `path_prefixes`, an invalid prefix, or `environments` without `repository`; 404 for a repository that is not in the organization.

Changes apply to every resolution that starts afterwards. Removing or narrowing a grant releases the leases it covered.

## Resolution records

| Method | Path | Success |
|--------|------|---------|
| GET | `/orgs/{org}/actions/secret-backend-resolutions` | 200 `[]SecretBackendResolution`, paginated, newest first |

Query filters: `connection` (name), `repository` (name), `outcome` (`resolved`, `refused`, `failed`, `withheld`).

### `SecretBackendResolution`

```json
{
  "id": 981,
  "repository": "acme/web-frontend",
  "run_id": 512,
  "job_id": 2044,
  "connection": "vault-prod",
  "secret_name": "DB_PASSWORD",
  "path": "secret/data/billing/db",
  "key": "password",
  "version": "",
  "passthrough": false,
  "outcome": "refused",
  "reason": "repo_not_granted",
  "reused": false,
  "leased": false,
  "created_at": "2026-12-25T10:02:11Z"
}
```

No value, credential or lease token appears in a record (FR-045).

Configuration changes are in the organization's audit log, under the `organization:secretbackend` action family.
