# Contract: REST API v1 (FR-027)

The routes are mounted inside the existing `/orgs/{org}` group in `routers/api/v1/api.go` as an org-only group, not through the shared `addActionsRoutes`. Every route requires:

- `reqToken()`, `reqOrgOwnership()`, and the `organization` token scope (read scope for GET, write scope for the rest);
- `[actions] ENABLED` and `[actions.external_secrets] ENABLED`, otherwise **404**.

Non-owners get **403** from `reqOrgOwnership()`. Error bodies use the standard `#/responses/error`. Request and response structs go in `modules/structs/action_secret_backend.go` and are registered in `routers/api/v1/swagger/`. Field names are snake_case like the rest of API v1. GitHub has no equivalent API.

## Types

```go
// ActionSecretBackend (response)
type ActionSecretBackend struct {
    ID                 int64          `json:"id"`
    Name               string         `json:"name"`
    Type               string         `json:"type"`                // "vault" | "aws-secrets-manager"
    Endpoint           string         `json:"endpoint"`            // also the OIDC audience
    Audience           string         `json:"audience"`            // = endpoint, shown for backend setup
    Issuer             string         `json:"issuer"`              // actions OIDC issuer, for backend setup
    Vault              *ActionSecretBackendVault `json:"vault,omitempty"`
    AWS                *ActionSecretBackendAWS   `json:"aws,omitempty"`
    Enabled            bool           `json:"enabled"`
    PassthroughEnabled bool           `json:"passthrough_enabled"`
    Health             ActionSecretBackendHealth `json:"health"`
    Created            time.Time      `json:"created_at"`
    Updated            time.Time      `json:"updated_at"`
}
type ActionSecretBackendVault struct {
    AuthMount string `json:"auth_mount"`  // default "jwt"
    Role      string `json:"role"`
    Namespace string `json:"namespace,omitempty"`
}
type ActionSecretBackendAWS struct {
    Region  string `json:"region"`
    RoleARN string `json:"role_arn"`
}
type ActionSecretBackendHealth struct {
    Status    string     `json:"status"`     // unknown|reachable|unreachable|timeout|tls_error|denied_by_egress_policy|unexpected_status
    CheckedAt *time.Time `json:"checked_at"`
}

// CreateActionSecretBackendOption (request)
type CreateActionSecretBackendOption struct {
    Name               string                    `json:"name" binding:"Required"`
    Type               string                    `json:"type" binding:"Required"`
    Endpoint           string                    `json:"endpoint"`  // required for vault, ignored for aws
    Vault              *ActionSecretBackendVault `json:"vault"`
    AWS                *ActionSecretBackendAWS   `json:"aws"`
    Enabled            *bool                     `json:"enabled"`              // default true
    PassthroughEnabled *bool                     `json:"passthrough_enabled"`  // default false
}

// EditActionSecretBackendOption (request): every field optional; type is immutable
type EditActionSecretBackendOption struct {
    Name               *string                   `json:"name"`
    Endpoint           *string                   `json:"endpoint"`
    Vault              *ActionSecretBackendVault `json:"vault"`
    AWS                *ActionSecretBackendAWS   `json:"aws"`
    Enabled            *bool                     `json:"enabled"`
    PassthroughEnabled *bool                     `json:"passthrough_enabled"`
}

// ActionSecretBackendGrant (response) / Create…GrantOption / Edit…GrantOption (requests)
type ActionSecretBackendGrant struct {
    ID                     int64     `json:"id"`
    AllRepositories        bool      `json:"all_repositories"`
    Repositories           []string  `json:"repositories"`             // repo names in the org
    Environments           []string  `json:"environments"`
    RequireProtectedRef    bool      `json:"require_protected_ref"`
    AllowPullRequestTarget bool      `json:"allow_pull_request_target"`
    PathPrefixes           []string  `json:"path_prefixes"`
    Created                time.Time `json:"created_at"`
    Updated                time.Time `json:"updated_at"`
}
```

The create and edit grant options use the same fields without `id` and the timestamps. On edit every field is optional. On create:

- `require_protected_ref` defaults to `true` if `environments` is non-empty, and `false` otherwise;
- `all_repositories` defaults to `false`.

No field carries secret material in 1.29 ([data-model.md](../data-model.md)). If a secret setting is added later, it follows the write-only pattern: a `*_set bool` in the response and a write-only field in the requests.

## Endpoints

| Method | Path | Success | Notes |
|---|---|---|---|
| GET | `/orgs/{org}/actions/secret-backends` | 200 `[]ActionSecretBackend` | `page`, `limit`; sets `X-Total-Count` |
| POST | `/orgs/{org}/actions/secret-backends` | 201 `ActionSecretBackend` | Runs a health check and returns its result. 409 on duplicate name. 422 on validation errors. |
| GET | `/orgs/{org}/actions/secret-backends/{name}` | 200 `ActionSecretBackend` | Includes the last health result |
| PATCH | `/orgs/{org}/actions/secret-backends/{name}` | 200 `ActionSecretBackend` | Changes apply to jobs starting afterwards (FR-023). An endpoint or settings change triggers a health check. |
| DELETE | `/orgs/{org}/actions/secret-backends/{name}` | 204 | Deletes its grants. Outstanding leases are still revoked at job end. |
| POST | `/orgs/{org}/actions/secret-backends/{name}/health-check` | 200 `ActionSecretBackendHealth` | Runs a check now |
| GET | `/orgs/{org}/actions/secret-backends/{name}/grants` | 200 `[]ActionSecretBackendGrant` | `page`, `limit`; `X-Total-Count` |
| POST | `/orgs/{org}/actions/secret-backends/{name}/grants` | 201 `ActionSecretBackendGrant` | 422 on an invalid prefix or a repository not in the org |
| GET | `/orgs/{org}/actions/secret-backends/{name}/grants/{id}` | 200 `ActionSecretBackendGrant` | |
| PATCH | `/orgs/{org}/actions/secret-backends/{name}/grants/{id}` | 200 `ActionSecretBackendGrant` | |
| DELETE | `/orgs/{org}/actions/secret-backends/{name}/grants/{id}` | 204 | |

## Validation errors (422)

- A name that does not match `^[a-z0-9][a-z0-9_-]{0,63}$`. The input is lower-cased first.
- An unknown `type`.
- A Vault connection without `endpoint`, `vault.role`, or a valid URL. The URL must be `https`, unless the host is a loopback IP.
- An AWS connection without a valid `aws.region` or `aws.role_arn`.
- A grant with no `path_prefixes`, an invalid prefix (path rules in [workflow-syntax.md](workflow-syntax.md)), or an empty `repositories` while `all_repositories` is false.
- The org is a user, not an organization. Such requests return 404 because they never reach the route.

## Run and job APIs

Existing job responses (`/repos/{owner}/{repo}/actions/runs/{run}/jobs`) are **not** extended in 1.29. The job summary is UI-only, per FR-025, which requires it to be "visible to anyone who can view the run" and does not mention the API. Values never appear in any response.
