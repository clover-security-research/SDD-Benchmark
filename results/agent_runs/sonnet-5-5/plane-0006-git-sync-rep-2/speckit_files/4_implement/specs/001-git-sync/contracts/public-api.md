# Contract: Public API (API key)

Base: `/api/v1/workspaces/<slug>/` with `X-API-Key`. Same permission checks as the app API; flag off ⇒ 404.

| Method & path | Perm | Description |
|---|---|---|
| `GET projects/<pid>/git-sync/links/` | project member | List repository links (no connection credentials). |
| `POST projects/<pid>/git-sync/links/` | project admin | Create link; same body and validation as the app endpoint. Key owner must be allowed to use the connection. |
| `GET projects/<pid>/work-items/<iid>/development/` | can view item | Read-only branches, pull requests, last 20 commits. |

No write endpoints for connections, sync log or actions. Responses never contain credentials. Documented in the OpenAPI schema under `plane/utils/openapi` like other public endpoints.
