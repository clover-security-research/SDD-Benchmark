# Contract: REST API (`/api/v1`)

All endpoints are registered only when `[actions] EXTERNAL_SECRETS = true`. When the setting is off they return `404`. Swagger annotations are added to the handlers, and `make generate-swagger` regenerates `templates/swagger/v1-*.json`.

The org endpoints use the `reqToken()` and `reqOrgOwnership()` middleware, plus the `organization` token scope:

- `read:organization` for GET
- `write:organization` for writes

The repository endpoint uses `reqRepoAdmin()` (FR-010, FR-025).

## Org: connections

| Method & path | Body | Success | Errors |
|---|---|---|---|
| `GET /orgs/{org}/actions/secret-backends` | — | `200 []SecretBackend` (paginated) | 403, 404 |
| `POST /orgs/{org}/actions/secret-backends` | `CreateSecretBackendOption` | `201 SecretBackend` | 409 (name taken), 422 (validation, or "host is not permitted") |
| `GET /orgs/{org}/actions/secret-backends/{name}` | — | `200 SecretBackend` | 404 |
| `PATCH /orgs/{org}/actions/secret-backends/{name}` | `EditSecretBackendOption` | `200 SecretBackend` | 409, 422 |
| `DELETE /orgs/{org}/actions/secret-backends/{name}` | — | `204` | 404 |
| `POST /orgs/{org}/actions/secret-backends/{name}/health-check` | — | `200 SecretBackendHealth` | 404 |
| `GET /orgs/{org}/actions/secret-backends/{name}/events` | `?page&limit&outcome&repo` | `200 []ExternalSecretEvent` | 404 |

## Org: grants

| Method & path | Body | Success |
|---|---|---|
| `GET /orgs/{org}/actions/secret-backends/{name}/grants` | — | `200 []SecretBackendGrant` |
| `POST /orgs/{org}/actions/secret-backends/{name}/grants` | `CreateSecretBackendGrantOption` | `201 SecretBackendGrant` |
| `GET\|PATCH\|DELETE /orgs/{org}/actions/secret-backends/{name}/grants/{id}` | `EditSecretBackendGrantOption` for PATCH | `200` / `200` / `204` |

## Repo: usable connections (read-only, FR-010)

| Method & path | Success |
|---|---|
| `GET /repos/{owner}/{repo}/actions/secret-backends` | `200 []RepoSecretBackend` |

## Types (`modules/structs/secret_backend.go`)

```text
SecretBackend {
  name: string
  type: "vault" | "aws_secrets_manager"
  endpoint: string
  audience: string
  vault?: { auth_mount, role, namespace, has_ca_cert: bool }   // the CA cert itself is not echoed, only its presence
  aws?:   { region, role_arn }
  allow_passthrough: bool
  disabled: bool
  health: SecretBackendHealth
  created, updated: time
}
SecretBackendHealth { status: "unknown"|"reachable"|"unreachable", reason: string, checked: time }

CreateSecretBackendOption {
  name*, type*, endpoint, audience,
  vault?: { auth_mount, role*, namespace, ca_cert },
  aws?:   { region*, role_arn* },
  allow_passthrough
}
EditSecretBackendOption   // all fields optional; type cannot change; ca_cert "" removes it
  { name, endpoint, audience, vault?, aws?, allow_passthrough, disabled }

SecretBackendGrant {
  id: int64
  repositories: "all" | [ "owner/name", ... ]
  refs: { condition: "any"|"protected"|"patterns", patterns: [string] }
  environments: [string]
  paths: [string]
  keys: [string]
  allow_pull_request_target: bool
}
Create/EditSecretBackendGrantOption: same fields as SecretBackendGrant, without id

RepoSecretBackend { name, type, paths: [string], keys: [string], refs, environments, passthrough_available: bool }
  // only grants matching this repository, nothing else from the configuration

ExternalSecretEvent {
  id, connection, repository, run_id, job_id, kind, secret_name, path, key,
  requested_version, resolved_version, outcome, reason, lease_id, created
}
```

## Invariants

- No response contains a token, value, or backend response content (SC-008).
- Every successful write records the matching `organization:secret_backend:*` audit action.
- Validation errors are `422` with a message the user can act on. For a host blocked by the egress policy, the message is "the host is not permitted by the instance's outbound network policy". Network detail stays out of the response.
