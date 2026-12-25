# Contract: Developer API subset (`/api/v1/workspaces/<slug>/…`)

Auth: existing `X-API-Key` tokens; actor = token's user; **identical permission and workflow checks** as the app API (FR-049); `RELEASES_ENABLED` respected.

- `POST /releases/` – create (owner = token user)
- `GET /releases/`, `GET /releases/<id>/`
- `POST /releases/<id>/items/` – `{issue_ids[]}` or `{entries[]}` (same ≤500 paste semantics and response shape)
- `POST /releases/<id>/submit/`, `POST /releases/<id>/publish/` – subject to the same guards

Documented in the OpenAPI schema (`plane/utils/openapi`). No access to settings, secrets or audiences.
