# Contract: Public API v1 (`plane/api/urls/git_sync.py`, API-key auth)

Base: `/api/v1/`. Auth: `X-API-Key`, using the existing `APIKeyAuthentication`. Every check runs as **the user who owns the key** (FR-048), with the same service functions as the app API, so permissions match (FR-047). The endpoints are documented with `drf-spectacular` `@extend_schema` like the other v1 endpoints. Responses use the shapes from [app-api.md](./app-api.md), minus the UI-only fields (`can_create_branch`).

| Method & path | Permission | Notes |
|---|---|---|
| `GET workspaces/{slug}/projects/{project_id}/work-items/{work_item_id}/development/` | VIEW (restricted-guest rule applies, FR-024) | Read-only development info |
| `GET workspaces/{slug}/projects/{project_id}/git-repository-links/` | Project member | Lists links (no credentials, no connection secrets) |
| `POST workspaces/{slug}/projects/{project_id}/git-repository-links/` | PA **and** `connection_id ∈ usable_by(key_user)` | `{connection_id, provider_repo_id, state_mapping?}`. Another member's personal connection returns `403` (FR-012) |

The same routes are also registered under the deprecated `issues/` spelling (`…/issues/{issue_id}/development/`), following the `old_url_patterns` convention in `plane/api/urls/work_item.py`.

Errors:
- `404` when Git Sync is disabled or the object is outside the workspace.
- `403` when the permission is missing.
- `400` when validation fails (unknown repository for the connection, or a state from another project).
