# Contract: REST API and Settings Pages

## API

Base: `/api/v1/orgs/{org}/actions`. Every route below requires organization ownership (`reqOrgOwnership`, which also rejects public-only tokens) and the organization token scope, read for `GET` and write otherwise. All return 404 while `[actions] EXTERNAL_SECRETS_ENABLED` is off. Errors use the standard error response. There is no GitHub equivalent for these endpoints.

| Method | Path | Body | Success |
|---|---|---|---|
| GET | `/secret-backends` | | 200 `[SecretBackend]`, paginated, `X-Total-Count` |
| POST | `/secret-backends` | `CreateSecretBackendOption` | 201 `SecretBackend` |
| GET | `/secret-backends/{name}` | | 200 `SecretBackend` |
| PATCH | `/secret-backends/{name}` | `EditSecretBackendOption` | 200 `SecretBackend` |
| DELETE | `/secret-backends/{name}` | | 204 |
| GET | `/secret-backends/{name}/grants` | | 200 `[SecretBackendGrant]`, paginated |
| POST | `/secret-backends/{name}/grants` | `CreateSecretBackendGrantOption` | 201 `SecretBackendGrant` |
| PATCH | `/secret-backends/{name}/grants/{id}` | `EditSecretBackendGrantOption` | 200 `SecretBackendGrant` |
| DELETE | `/secret-backends/{name}/grants/{id}` | | 204 |
| GET | `/secret-backend-events` | query: `repo`, `connection`, `outcome`, `page`, `limit` | 200 `[SecretBackendEvent]`, paginated |

### SecretBackend

```json
{
  "id": 3,
  "name": "prod-vault",
  "type": "vault",
  "address": "https://vault.example.com",
  "config": {"jwt_mount": "jwt", "jwt_role": "gitea-acme", "audience": "https://vault.example.com", "approle_mount": "approle", "approle_role_id": "..."},
  "credential_set": true,
  "passthrough_enabled": false,
  "check_status": "ok",
  "checked_at": "2026-12-24T10:00:00Z",
  "created_at": "...",
  "updated_at": "..."
}
```

The credential is never returned.

### CreateSecretBackendOption

`name`, `type`, `address`, `config`, `credential`: all required. `passthrough_enabled`: optional.

### EditSecretBackendOption

All optional: `name`, `address`, `config`, `credential`, `passthrough_enabled`. `type` cannot be changed.

### Validation (422 unless noted)

| Case | Message identifies |
|---|---|
| name invalid or already used in the organization (409 for a duplicate) | the name rule |
| address not `http`/`https`, or carrying user info, query or fragment | the address rule |
| address not permitted by the outbound network policy | `[security] ALLOWED_HOST_LIST`; nothing about the target |
| address or `sts_address` changed without `credential` | that the credential must be entered again |
| credential rejected by the backend, or backend unreachable | which of the two; no backend output |
| configuration cannot give the backend a per-repository identity | the failed requirement (research R6) |
| `passthrough_enabled: true` | that this backend type cannot issue a token limited to a repository's granted paths that is revocable at job end |

### SecretBackendGrant

```json
{"id": 9, "all_repositories": false, "repositories": ["acme/shop", "acme/billing"], "paths": ["secret/data/apps/shop"]}
```

`CreateSecretBackendGrantOption`: `paths` required; one of `all_repositories: true` or a non-empty `repositories`. `EditSecretBackendGrantOption`: all optional.

Validation (422): a path prefix that is malformed (research R8); a repository that does not exist or is not owned by the organization (same message for both).

### SecretBackendEvent

```json
{"id": 120, "repository": "acme/shop", "run_id": 55, "run_attempt": 1, "job_id": 301, "connection": "prod-vault", "secret_name": "DB_PASSWORD", "path": "secret/data/apps/shop/db", "key": "password", "outcome": "resolved", "leased": false, "created_at": "..."}
```

Outcomes are listed in [../data-model.md](../data-model.md).

## Settings pages

Under `/org/{org}/settings/actions`, owners only, listed in the Actions section of the organization settings navigation as "Secret backends". Hidden and 404 while the feature is off.

| Page | Path | Content |
|---|---|---|
| List | `/secret-backends` | name, type, address, reachability status and time; add, edit, delete |
| Add / edit | `/secret-backends/new`, `/secret-backends/{id}` | type (add only), name, address, type options, credential (write-only, "set" indicator on edit), passthrough switch shown disabled with the reason; grants: repositories (all or selected), path prefixes |
| Events | `/secret-backends/events` | repository, run, job, connection, name, path, key, outcome, lease use, time; filters as in the API |

The pages offer exactly what the API offers (FR-031).

## Audit actions

| Action | Message |
|---|---|
| `organization:secretbackend:add` | Added secret backend {secret_backend} to organization {scope}. |
| `organization:secretbackend:update` | Updated secret backend {secret_backend} of organization {scope}. |
| `organization:secretbackend:remove` | Removed secret backend {secret_backend} from organization {scope}. |
| `organization:secretbackend:grant:add` | Added a grant to secret backend {secret_backend} of organization {scope}. |
| `organization:secretbackend:grant:update` | Updated a grant of secret backend {secret_backend} of organization {scope}. |
| `organization:secretbackend:grant:remove` | Removed a grant from secret backend {secret_backend} of organization {scope}. |

Grant entries carry the repositories and path prefixes as metadata. No entry carries the credential.

## Configuration (`[actions]`)

| Key | Default | Meaning |
|---|---|---|
| `EXTERNAL_SECRETS_ENABLED` | `false` | Enables secret backend connections and `external-secrets` in workflows. |
| `EXTERNAL_SECRETS_RESOLVE_TIMEOUT` | `4s` | Time allowed to resolve all external secrets of one job. Keep it below the runners' `fetch_timeout`. |

Backend addresses are subject to `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST`.
