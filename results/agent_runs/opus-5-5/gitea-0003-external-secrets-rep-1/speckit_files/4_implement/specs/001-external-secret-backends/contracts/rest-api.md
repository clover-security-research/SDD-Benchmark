# Contract: REST API (`/api/v1`)

These routes are registered under `/orgs/{org}/actions/secret-backends` in `routers/api/v1/api.go`, with handlers in `routers/api/v1/org/action.go`. They require:

- the `[actions] EXTERNAL_SECRETS_ENABLED` setting, otherwise every route returns 404;
- a token with `reqToken()` and the `write:organization` scope (`read:organization` for GET);
- org ownership (`reqOrgOwnership()`), so non-owners get 403 (FR-008, FR-024).

Request and response structs live in `modules/structs/actions_secret_backend.go`. They are registered in `routers/api/v1/swagger/` and regenerated with `make generate-swagger`. Errors use `#/responses/error` as the `default` response. Lists support `page` and `limit` and set `X-Total-Count`.

GitHub has no equivalent endpoint, so these are new Gitea endpoints.

## Connections

| Method | Path | Body | Success |
|---|---|---|---|
| GET | `/orgs/{org}/actions/secret-backends` | — | 200 `[]SecretBackend` |
| POST | `/orgs/{org}/actions/secret-backends` | `CreateSecretBackendOption` | 201 `SecretBackend` |
| GET | `/orgs/{org}/actions/secret-backends/{name}` | — | 200 `SecretBackend` |
| PATCH | `/orgs/{org}/actions/secret-backends/{name}` | `EditSecretBackendOption` (all fields optional) | 200 `SecretBackend` |
| DELETE | `/orgs/{org}/actions/secret-backends/{name}` | — | 204 |
| POST | `/orgs/{org}/actions/secret-backends/{name}/health` | — | 200 `SecretBackendHealth` |

```jsonc
// SecretBackend
{
  "id": 1,
  "name": "vault-prod",
  "type": "vault",                      // "vault" | "aws-secrets-manager"
  "endpoint": "https://vault.example.com",
  "auth_mount": "jwt",                  // vault only
  "role": "gitea-default",
  "audience": "https://vault.example.com",
  "namespace": "",                      // vault only
  "ca_cert_pem": "",                    // vault only, public data
  "region": "",                         // aws only
  "health": {"status": "reachable", "checked_at": "2026-11-29T16:00:00Z"},
  "created_at": "...", "updated_at": "..."
}

// CreateSecretBackendOption: name, type, endpoint required for vault; region and role required for aws;
// remaining fields as above. EditSecretBackendOption: the same fields, all optional; type cannot change.
```

Error cases:

| Case | Status | Message |
|---|---|---|
| Invalid name or type | 422 | — |
| Duplicate name | 409 | — |
| Endpoint blocked by the network policy (US1.3) | 422 | Contains the policy's message, for example "host … is not allowed by security.ALLOWED_HOST_LIST" |
| Non-https endpoint | 422 | — |

`SecretBackendHealth` is `{"status": "reachable|unreachable|blocked|unknown", "checked_at": …}`. It never contains a response body (FR-007).

## Grants

| Method | Path | Body | Success |
|---|---|---|---|
| GET | `/orgs/{org}/actions/secret-backends/{name}/grants` | — | 200 `[]SecretBackendGrant` |
| POST | `/orgs/{org}/actions/secret-backends/{name}/grants` | `CreateSecretBackendGrantOption` | 201 `SecretBackendGrant` |
| PATCH | `/orgs/{org}/actions/secret-backends/{name}/grants/{id}` | `EditSecretBackendGrantOption` | 200 `SecretBackendGrant` |
| DELETE | `/orgs/{org}/actions/secret-backends/{name}/grants/{id}` | — | 204 |

```jsonc
// SecretBackendGrant
{
  "id": 7,
  "all_repositories": false,
  "repositories": [{"id": 42, "full_name": "acme/payments-api"}], // response only; requests use "repository_ids"
  "path_patterns": ["secret/data/payments/*", "database/creds/payments"],
  "environments": [],
  "protected_refs_only": true,
  "allow_pull_request_target": false,
  "allow_passthrough": false,
  "role": ""                            // optional override
}
```

Error cases:

| Case | Status |
|---|---|
| A repository ID not owned by the org | 422 |
| An invalid path pattern | 422 |
| No patterns and no passthrough | 422 |

## Web UI (same validation, FR-024)

The pages are at `/org/{org}/settings/actions/secret-backends`: list, new, `{id}/edit`, `{id}/delete`, `{id}/health`, `{id}/grants/new`, `{id}/grants/{gid}/edit` and `{id}/grants/{gid}/delete`. They are registered next to `addSettingsSecretsRoutes()` in the org settings group of `routers/web/web.go`. Handlers live in `routers/web/shared/actions/secret_backends.go`, and forms in `services/forms`. The templates are `templates/shared/actions/secret_backend_list.tmpl` and `secret_backend_edit.tmpl`, dispatched from `templates/org/settings/actions.tmpl` (`PageType "secret-backends"`). The navbar entry in `templates/org/settings/navbar.tmpl` is shown only when the feature is enabled. Both the web UI and the API go through the same `services/actions/externalsecret` create, update and delete functions, so validation and audit are identical.
