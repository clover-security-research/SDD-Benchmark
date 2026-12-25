# Contract: REST API (org owners only)

Base: `/api/v1/orgs/{org}/actions/secret-backends`. Auth and token scopes same as org Actions management (`write:organization` / `read:organization`). Returns 404 when the feature is disabled. Documented via swagger comments (`make generate-swagger`).

| Method | Path | Purpose |
|---|---|---|
| GET | `` | list connections |
| POST | `` | create |
| GET | `/{name}` | get (no credential) |
| PATCH | `/{name}` | edit address/config/passthrough/disabled |
| PUT | `/{name}/credential` | replace credential (write-only) |
| DELETE | `/{name}` | delete (releases leases, drops cache) |
| POST | `/{name}/test` | health check now |
| GET | `/{name}/grants` | list policy |
| PUT | `/{name}/grants` | replace full policy |

**SecretBackend** response: `{name, type, address, auth_method, config, passthrough_enabled, disabled, status, last_checked, has_credential, created, updated}`; `credential` is never present.

**CreateSecretBackendOption**: `{name, type, address, auth_method, config, credential?, passthrough_enabled?}`.

**Grant**: `{repository?: "name" | null (all org repos), environment?: string, path_prefix: string}`.

Errors: 400 invalid input / address rejected by egress policy, 403 non-owner, 404 not found or disabled, 409 name exists, 422 oversized fields. Every mutation is audited.
