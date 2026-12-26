# Contract: REST API, Web Routes and Configuration

## REST API

Base: `/api/v1/orgs/{org}/actions`

All endpoints require a token and organization ownership or site administration, enforced by the existing `reqToken()` and `reqOrgOwnership()`. Token scope is `read:organization` or `write:organization`; public-only tokens are rejected. While the feature is off, all return 404.

| Method and path | Result |
|-----------------|--------|
| `GET /secret-backends` | 200, list, paginated |
| `POST /secret-backends` | 201, connection |
| `GET /secret-backends/{name}` | 200, connection |
| `PATCH /secret-backends/{name}` | 200, connection |
| `DELETE /secret-backends/{name}` | 204 |
| `POST /secret-backends/{name}/test` | 200, test result |
| `GET /secret-backends/{name}/grants` | 200, list, paginated |
| `POST /secret-backends/{name}/grants` | 201, grant |
| `GET /secret-backends/{name}/grants/{id}` | 200, grant |
| `PATCH /secret-backends/{name}/grants/{id}` | 200, grant |
| `DELETE /secret-backends/{name}/grants/{id}` | 204 |
| `GET /secret-resolutions` | 200, records, paginated; filters `backend`, `repo`, `run_id`, `outcome` |

Errors use the standard error body: 400 or 422 for invalid input, 403 for non-owners, 404 for unknown objects, 409 for a name in use.

### Connection

```json
{
  "id": 7,
  "name": "vault-prod",
  "type": "vault",
  "endpoint": "https://vault.example.com",
  "auth_method": "jwt",
  "vault": {"namespace": "", "auth_mount": "jwt", "role": "gitea", "audience": ""},
  "ca_cert": "",
  "has_credential": false,
  "enabled": true,
  "health": {"status": "reachable", "checked_at": "2026-12-26T10:00:00Z"},
  "created_at": "2026-12-26T09:00:00Z",
  "updated_at": "2026-12-26T09:00:00Z"
}
```

For AWS, `vault` is replaced by `"aws": {"region", "role_arn", "sts_endpoint", "audience"}`.

Create and edit accept a write-only `credential`: `{"role_id", "secret_id"}` for `approle`, or `{"access_key_id", "secret_access_key"}` for `access_key`. It never appears in a response. In `PATCH` all fields are optional. `name` cannot be edited. Changing where the credential is sent without supplying it returns 422 (see [data-model.md](../data-model.md)).

### Grant

```json
{
  "id": 12,
  "all_repositories": false,
  "repositories": ["acme/payments"],
  "paths": ["secret/data/payments", "secret/data/shared/*"],
  "environments": [{"name": "production", "branches": ["main"], "tags": ["v*"]}],
  "role": "",
  "passthrough": false,
  "passthrough_policy": ""
}
```

### Connection test

Request: `{"repository": "acme/payments", "environment": "production"}`, both optional. The repository must be covered by a grant.

```json
{"ok": false, "checks": [
  {"name": "reachable", "ok": true},
  {"name": "authenticate", "ok": true},
  {"name": "identity_scope", "ok": false, "reason": "identity_too_broad"}
]}
```

- Checks run in order and stop at the first failure: `reachable`, `authenticate`, `identity_attribution`, `identity_scope`, `passthrough` (if a tested grant enables it).
- No secret is read, and any token obtained is revoked.
- Without a repository only `reachable` runs, plus the login for methods with a stored credential. The result then has `"partial": true`.
- The same checks run for every job, so a connection that would fail the test cannot be used.
- A blocked address and an unreachable host both return `backend_unavailable`.

### Resolution record

Fields follow `secret_backend_record` in [data-model.md](../data-model.md). There is no value field.

## Web routes

| Route | Access |
|-------|--------|
| `/org/{org}/settings/actions/secret-backends`, with pages for one connection, its grants and the organization's resolutions | organization owners |
| `/-/admin/actions/secret-backends` | site administrators; totals only |
| Existing run page | field `externalSecrets` (connection, path, key) per job, present only for users who can write code |

The grant form states next to "All repositories" that it includes repositories created later.

## Public endpoints

| Route | Content |
|-------|---------|
| `/api/actions/secrets-oidc/.well-known/openid-configuration` | issuer metadata |
| `/api/actions/secrets-oidc/jwks` | public signing key |

There is no token endpoint under this issuer.

## Audit actions

`organization:secret_backend:` `add`, `update`, `test`, `enable`, `disable`, `remove`, and `organization:secret_backend_grant:` `add`, `update`, `remove`. Metadata holds the connection name, grant ID and names of changed fields. It never holds credentials.

## Configuration

```ini
[actions]
;; Let organizations connect external secret backends (HashiCorp Vault, AWS Secrets Manager) for use in workflows.
;; Backends on private or loopback addresses must be allowed by [security] ALLOWED_HOST_LIST.
;EXTERNAL_SECRETS = false

[cron.check_secret_backends]
;ENABLED = true
;RUN_AT_START = true
;SCHEDULE = @every 5m
```

Other limits are constants, not settings.
