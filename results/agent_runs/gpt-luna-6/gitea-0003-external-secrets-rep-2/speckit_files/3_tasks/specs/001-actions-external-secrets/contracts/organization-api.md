# Organization API Contract: Secret Backends

All endpoints are scoped to `/api/v1/orgs/{org}/actions/secret-backends` and require organization-owner permission. List endpoints use Gitea pagination and `X-Total-Count`.

| Method and path | Behavior | Success |
|---|---|---|
| `GET /` | List connections and redacted health/policy metadata | `200 OK` |
| `POST /` | Create a connection, validate endpoint/authentication, and store credentials encrypted | `201 Created` |
| `GET /{name}` | Read one connection, health status, and usage policy | `200 OK` |
| `PATCH /{name}` | Update connection or policy; supplied authentication material replaces the current value | `200 OK` |
| `DELETE /{name}` | Disable future requests and begin cleanup of active leases | `204 No Content` |
| `POST /{name}/test` | Test endpoint reachability and configured authentication without returning credentials | `200 OK` |

The request resource contains `provider`, `endpoint` or AWS `region`, an `auth_method`, optional write-only `auth`, `passthrough_enabled`, and `usage_policy`. The policy contains `repository_mode` (`all` or `selected`), selected repository IDs when needed, `environment_mode` (`all` or `selected`), and selected environment names when needed.

Responses contain connection ID/name, provider, endpoint or region, auth method, passthrough setting, redacted policy, health status/check time, and timestamps. They never return `auth`, encrypted data, provider tokens, session keys, resolved values, or raw lease handles.

Rejected non-owner management attempts are denied and recorded without request credentials. Invalid provider/auth combinations or endpoints return a validation error; unsupported providers and version selection are rejected explicitly. Provider/path failures at job time use safe Actions errors and do not reveal backend credentials or values.
