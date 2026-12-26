# Contract: REST API (`/api/v1`)

All routes below:

- exist only when `[actions] EXTERNAL_SECRETS_ENABLED = true`; otherwise `404`,
- require a token (or session) of an **owner of the organization** or an instance administrator
  (`reqToken()`, `reqOrgOwnership()`), with the `organization` scope — `read:organization` for
  `GET`, `write:organization` for everything else,
- never return the credential, and never return backend response content.

Errors use the standard `#/responses/error` shapes: `403` not an owner, `404` unknown organization
or connection, `409` name already used, `422` validation failure (including an endpoint refused by
the outbound network policy, reported without any response detail).

## Connections

| Method | Path | Body | Success |
|--------|------|------|---------|
| `GET` | `/orgs/{org}/actions/secret-backends` | — (`page`, `limit`) | `200` `[SecretBackend]`, `X-Total-Count` |
| `POST` | `/orgs/{org}/actions/secret-backends` | `CreateSecretBackendOption` | `201` `SecretBackend` |
| `GET` | `/orgs/{org}/actions/secret-backends/{name}` | — | `200` `SecretBackend` |
| `PATCH` | `/orgs/{org}/actions/secret-backends/{name}` | `EditSecretBackendOption` | `200` `SecretBackend` |
| `DELETE` | `/orgs/{org}/actions/secret-backends/{name}` | — | `204` |

### `SecretBackend`

```json
{
  "name": "vault-prod",
  "type": "vault",
  "endpoint": "https://vault.example.com",
  "audience": "https://vault.example.com",
  "vault": {
    "namespace": "",
    "jwt_mount": "jwt",
    "jwt_role": "gitea-actions",
    "kv2_mounts": ["secret"],
    "passthrough_role": "",
    "approle_mount": "approle",
    "approle_role_id": "",
    "ca_cert": ""
  },
  "has_credential": false,
  "disabled": false,
  "passthrough_enabled": false,
  "health": { "status": "ok", "reason": "", "checked_at": "2026-12-25T10:00:00Z" },
  "created_at": "2026-12-25T09:00:00Z",
  "updated_at": "2026-12-25T09:00:00Z"
}
```

For `type: "aws"` the type-specific object is `"aws": {"region", "role_arn", "sts_endpoint", "ca_cert"}`.

### `CreateSecretBackendOption`

`name` (required), `type` (required, `vault` | `aws`), `endpoint` (required for `vault`),
`audience`, the matching `vault` or `aws` object, `credential` (write-only string; for `vault` the
AppRole secret ID), `passthrough_enabled`.

A new connection permits no repository until its policy is set.

### `EditSecretBackendOption`

All fields optional: `name`, `endpoint`, `audience`, `vault` / `aws`, `credential`, `disabled`,
`passthrough_enabled`. `type` cannot be changed. An omitted `credential` leaves the stored one
untouched; an empty string removes it.

Setting `passthrough_enabled: true` returns `422` unless the connection is `vault`, has a
credential and a `passthrough_role`.

## Usage policy and grants

| Method | Path | Body | Success |
|--------|------|------|---------|
| `GET` | `/orgs/{org}/actions/secret-backends/{name}/policy` | — | `200` `SecretBackendPolicy` |
| `PUT` | `/orgs/{org}/actions/secret-backends/{name}/policy` | `SecretBackendPolicy` | `204` |

`PUT` replaces the whole policy atomically and takes effect for every resolution that starts
afterwards.

### `SecretBackendPolicy`

```json
{
  "repository_access": "selected",
  "paths": [],
  "repositories": [
    { "name": "billing", "paths": ["secret/apps/billing/"] },
    { "name": "web", "paths": ["secret/apps/web/", "secret/shared/sentry"] }
  ]
}
```

| Field | Rule |
|-------|------|
| `repository_access` | `none`, `all` or `selected` |
| `paths` | Used with `all`: prefixes every repository of the organization may read. Must be empty otherwise |
| `repositories` | Used with `selected`: repositories of this organization, each with at least one prefix. Must be empty otherwise |
| each prefix | Valid path characters only; ends in `/` for a subtree, otherwise names one exact path |

## Swagger

Request and response structs are defined in `modules/structs/secret_backend.go` and registered in
`routers/api/v1/swagger/`; `make generate-swagger` regenerates the spec.
