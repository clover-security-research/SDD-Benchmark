# Contract: REST API (`/api/v1/orgs/{org}/actions/secret-backends`)

Requires org owner and an `write:organization` token; the group is absent when the feature is disabled. Responses never contain `credential`.

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/secret-backends` | List connections (id, name, type, endpoint, config, passthrough_enabled, cache_ttl_seconds, status, last_checked) |
| POST | `/secret-backends` | Create. Body: `name`, `type`, `endpoint`, `config`, `credential`, `passthrough_enabled`, `cache_ttl_seconds` → 201 |
| GET | `/secret-backends/{name}` | Get one |
| PATCH | `/secret-backends/{name}` | Update; omitted `credential` keeps the old one |
| DELETE | `/secret-backends/{name}` | Delete, discards cache and releases leases → 204 |
| GET | `/secret-backends/{name}/grants` | List grants |
| PUT | `/secret-backends/{name}/grants` | Replace grants: `[{repository, environment, path_prefixes}]` |

Errors: 403 non-owner or insufficient scope, 404 unknown, 422 invalid endpoint (egress policy reason) or invalid grant. Error bodies never echo credentials. Structs live in `modules/structs/secret_backend.go`; swagger via `make generate-swagger`.

# Contract: Web UI

`/org/{org}/settings/actions/secret-backends` (list, create, edit with grants and passthrough toggle, delete), owner only, nav entry hidden when disabled. The credential field is write-only (blank on edit means unchanged).
