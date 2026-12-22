# Contract: Public API (`/api/v1/…`, `X-Api-Key`)

**Feature**: `001-git-sync-integration` | Requirement: FR-045 (with FR-012, FR-013, FR-016, FR-024)

Authenticated as the API key's user; all authorization identical to the app API ([app-api.md](./app-api.md)). Documented with drf-spectacular like the other `plane.api` views (OpenAPI tags `Git Sync`). Responses never contain credentials. API-key rate limits apply (existing `API_KEY_RATE_LIMIT`).

## Work-item development view (read-only)

| Method & path | Who | Response |
|---|---|---|
| `GET /api/v1/workspaces/<slug>/projects/<project_id>/work-items/<work_item_id>/development/` | VI (else 404) | Same body as the app API development panel **without** the `actions` block |
| `GET /api/v1/workspaces/<slug>/work-items/<PROJECT_IDENTIFIER>-<sequence>/development/` | VI (else 404) | same |
| `GET /api/v1/workspaces/<slug>/projects/<project_id>/issues/<issue_id>/development/` | VI | legacy `issues` alias, same as above |

## Repository links

| Method & path | Who | Request | Response |
|---|---|---|---|
| `GET /api/v1/workspaces/<slug>/projects/<project_id>/repository-links/` | project member (≥15) | `?cursor=&per_page=` | paginated `RepositoryLink` (app shape) |
| `POST /api/v1/workspaces/<slug>/projects/<project_id>/repository-links/` | PA | `{connection_id, provider_repository_id}` | `201 RepositoryLink`; same verification and errors as app API (FR-013); personal connection only by its owner (FR-012) |

No update/delete, connection management, log or replay endpoints are exposed publicly in v1.

## Error codes

`400 GIT_SYNC_INVALID_REQUEST`, `403 GIT_SYNC_FORBIDDEN`, `404` (not found or not visible), `409 GIT_SYNC_ALREADY_LINKED`, `422 GIT_SYNC_REPOSITORY_NOT_ACCESSIBLE`, `404 GIT_SYNC_DISABLED`.
