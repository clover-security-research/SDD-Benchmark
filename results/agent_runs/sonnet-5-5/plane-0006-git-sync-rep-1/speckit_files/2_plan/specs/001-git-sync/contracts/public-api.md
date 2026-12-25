# Contract: Public API (API key)

Base `/api/v1/` (see `plane/api/urls/`), header `X-API-Key`. Same permission and visibility rules as the UI (FR-042).

| Method & path | Required role | Description |
|---|---|---|
| `GET /workspaces/<slug>/projects/<project_id>/work-items/<work_item_id>/development/` | any key holder who can read the item | Read-only branches, PRs, last 20 commits. Hidden items → 404. |
| `GET /workspaces/<slug>/projects/<project_id>/git-sync/links/` | project member | List repository links |
| `POST /workspaces/<slug>/projects/<project_id>/git-sync/links/` | project admin | Create link: `{connection_id, repository_provider_id, mappings?, hide_drafts?}` → 201 link (same shape as the app API) |

No endpoint exposes connections, credentials, deliveries or the sync log. Non-admin `POST` → 403. Write attempts on the
development endpoint (POST/PATCH/DELETE) → 405. Documented through `plane/utils/openapi` decorators.
