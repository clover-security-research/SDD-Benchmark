# Contract: Public API (API key, `/api/v1/`)

Implemented in `apps/api/plane/api/views/git_sync.py` and `apps/api/plane/api/urls/git_sync.py`, documented with drf-spectacular like the other `/api/v1/` endpoints. Permissions are those of the API key's user, identical to the app (FR-045).

## Work item `development` field (read-only)

- `GET /api/v1/workspaces/<slug>/projects/<project_id>/work-items/<work_item_id>/` — response gains `"development": {...}` (shape in [data-model.md](../data-model.md#derived-read-model-development-work-item)).
- List endpoints include it only with `?expand=development` (avoids N+1 cost by default).
- Restricted-guest rule applies: if the item is hidden from the caller, the item itself is `404`/hidden, so no `development` is returned (FR-022).
- `development` is ignored on write.

## Repository links

| Method | Path | Permission | Notes |
|---|---|---|---|
| GET | `/api/v1/workspaces/<slug>/projects/<project_id>/git-repository-links/` | project member (non-guest) | list, same item shape as app API minus internal ids of other users' connections |
| POST | same | project admin | `{connection_id, provider_repository_id, state mappings?}`; `connection_id` must be usable by the key's user (personal → owner only, FR-012); provider access verified (FR-015) |

No connection CRUD and no credential fields in the public API.
