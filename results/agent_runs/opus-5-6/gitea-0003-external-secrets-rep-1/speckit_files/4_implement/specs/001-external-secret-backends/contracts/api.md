# Contract: Management API

Base path: `/api/v1/orgs/{org}/actions/secret-backends`

- **Access**: `reqToken()` and `reqOrgOwnership()`, so organization owners and site administrators, with the `organization` token scope. Job tokens are refused.
- **Feature off**: every route returns `404`.
- **Lists** accept `page` and `limit` and set `X-Total-Count`.
- **Errors**: `403` no permission, `404` not found, `409` name already used, `422` invalid input.
- Structs go in `modules/structs/secret_backend.go` and are registered under `routers/api/v1/swagger/`.

| Method | Path | Body | Success |
|---|---|---|---|
| GET | `/` | | `200` `SecretBackend[]` |
| POST | `/` | `CreateSecretBackendOption` | `201` `SecretBackend` |
| GET | `/{id}` | | `200` `SecretBackend` |
| PATCH | `/{id}` | `EditSecretBackendOption` | `200` `SecretBackend` |
| DELETE | `/{id}` | | `204` |
| POST | `/{id}/check` | | `200` `SecretBackend` with fresh health |
| GET, POST | `/{id}/environments` | `CreateSecretBackendEnvironmentOption` | `200` list, `201` |
| GET, PATCH, DELETE | `/{id}/environments/{environment_id}` | `EditSecretBackendEnvironmentOption` | `200`, `200`, `204` |
| GET, POST | `/{id}/grants` | `CreateSecretBackendGrantOption` | `200` list, `201` |
| GET, PATCH, DELETE | `/{id}/grants/{grant_id}` | `EditSecretBackendGrantOption` | `200`, `200`, `204` |

Every field of an `Edit...` option is optional. Deleting an environment rule that a grant uses returns `422`.

## `SecretBackend`

```json
{
  "id": 7,
  "name": "vault-prod",
  "type": "vault",
  "endpoint": "https://vault.example.com",
  "auth_method": "jwt",
  "config": { "auth_mount": "gitea", "namespace": "", "ca_certificate": "" },
  "has_credential": false,
  "enabled": true,
  "allow_passthrough": false,
  "token_issuer": "https://gitea.example.com/api/actions/oidc",
  "token_audience": "gitea-secret-backend:5c0f...",
  "health": { "status": "healthy", "checked_at": "2026-12-24T12:00:00Z" },
  "created_at": "2026-12-24T11:00:00Z",
  "updated_at": "2026-12-24T11:00:00Z"
}
```

`token_issuer` and `token_audience` are what the backend must be set up to trust.

`CreateSecretBackendOption` has `name`, `type`, `endpoint`, `auth_method`, `config`, `credential`, `enabled` (default true) and `allow_passthrough`. For AWS, `config` has `region`, `sts_endpoint` and `ca_certificate`. The write-only `credential` is `{ "access_key_id": "...", "secret_access_key": "..." }`.

An edit that changes `type`, `endpoint`, `auth_method`, `config.region` or `config.sts_endpoint` without a required `credential` returns `422`.

## `SecretBackendEnvironment`

```json
{ "id": 3, "name": "production", "branches": ["main"], "tags": [], "require_protected": true }
```

## `SecretBackendGrant`

```json
{
  "id": 12,
  "all_repositories": false,
  "repositories": ["acme/shop"],
  "paths": ["secret/data/apps/shop/*"],
  "role": "gitea-shop",
  "environment": "production"
}
```

Repositories are given by full name and stored by ID, so a response shows the current name. Omit `environment`, or send an empty string, for a grant with no environment limit.
