# Contract: Django REST endpoints (`apps/api`, user-facing)

These endpoints use session (cookie) or API-token auth, like the other `plane/app` endpoints. Every new endpoint returns **404** when its phase is off for the workspace. A denial of read access always returns **404 with the same body as "not found"**, so it never confirms that a page exists. Paths are relative to `/api/`.

## Feature discovery

### `GET workspaces/{slug}/coedit/features/`
Workspace member. `200 {"phases": ["multiwriter", "presence", ...]}`.

## live-access (extended)

### `GET workspaces/{slug}/pages/{page_id}/live-access/?action=view|edit[&last_synced_seq=n]`
The existing endpoint, now backed by the shared `get_page_access` helper. It adds these fields to the 200 response:

```json
{
  "project_id": "uuid",
  "read_only": false,
  "coedit_phases": ["multiwriter", "presence"],
  "last_synced_at": "2026-11-20T10:00:00Z"
}
```

- `read_only` is true for viewers (as today). When the `multiwriter` phase is on, it is also true for locked or archived pages.
- `last_synced_at` is present only when `last_synced_seq` is sent. It is `null` if that seq is compacted, unknown, or in the future.

## Version history

### `GET workspaces/{slug}/projects/{project_id}/pages/{page_id}/versions/` *(existing, extended)*
Requires read access. Each item now also has `version_type`, `contributors: [{id, display_name, avatar_url}]`, `source_version` and `restored_by`. There is no email field.

### `POST workspaces/{slug}/projects/{project_id}/pages/{page_id}/versions/{version_id}/restore/`
Requires **edit** access at request time (not a guest viewer, page not locked, page not archived).
- Request: `{"idempotency_key": "uuid"}`
- `202 {"pre_restore_version_id", "restore_version_id", "applied_at"}`. The response is sent after live confirms the restore was applied.
- `403` for viewers, `404` with no read access or an unknown version, `409 {"code":"PAGE_LOCKED"|"PAGE_ARCHIVED"}`, `503 {"code":"LIVE_UNAVAILABLE"}` (no state changed).
- A repeated `idempotency_key` from the same user within 24 h returns the original 202 body.
- Side effects: `pre_restore` and `restore` version rows, a `restore` audit event, and a `restored` stateless message to every participant.

## Offline drafts

### `POST workspaces/{slug}/projects/{project_id}/pages/{page_id}/offline-drafts/`
Requires read access to the page and permission to create pages in the project.
- Request: `{"client_draft_id": "uuid", "offline_since": "iso8601", "description_binary": "base64 Yjs state", "description_html": "string"}`. The total size is ≤ the existing page description limit.
- `201 {"draft_page_id", "page_id"}`. A retry with the same `client_draft_id` returns `200` with the same body.
- `404` (no read access or page deleted), `403` (cannot create pages).

## Live embeds

### `POST workspaces/{slug}/pages/{page_id}/embeds/resolve/`
Requires read access to `page_id`.
- Request: `{"refs": [{"entity_type": "page"|"work_item", "entity_id": "uuid"}]}`, at most 50 refs.
- `200`:

```json
{
  "results": [
    {"entity_type": "page", "entity_id": "uuid", "status": "ok",
     "content": {"name": "Architecture", "description_html": "<p>…</p>", "embeds": [ /* nested results, depth ≤ 3 */ ]}},
    {"entity_type": "work_item", "entity_id": "uuid", "status": "ok",
     "content": {"name": "…", "sequence_id": 12, "project_identifier": "ENG", "state": {"name": "…", "group": "started"}}},
    {"entity_type": "page", "entity_id": "uuid", "status": "restricted"},
    {"entity_type": "page", "entity_id": "uuid", "status": "unavailable"},
    {"entity_type": "page", "entity_id": "uuid", "status": "link"}
  ],
  "budget_exhausted": false
}
```

- `restricted` and `unavailable` carry **only** `entity_type`, `entity_id` and `status`, with no other fields (FR-027/FR-030).
- `link` means depth > 3, the 50-embed budget is used up, or a cycle was found.
- References are resolved only inside `{slug}`. Client-stored `workspace_identifier` and `project_identifier` are ignored.

## Export templates

### `GET workspaces/{slug}/export-templates/`, `GET …/{template_id}/`
Workspace member. Returns `[{id, name, description, is_default, schema_version, definition, updated_at}]`.

### `POST workspaces/{slug}/export-templates/`, `PATCH …/{template_id}/`, `DELETE …/{template_id}/`
Workspace **admin** only (others get 403).
- The body follows [export-template-schema.md](./export-template-schema.md).
- `400 {"code":"INVALID_TEMPLATE", "errors": {"<json-path>": ["message"]}}` on validation failure.
- Writes are audited (`template_created`, `template_updated`, `template_deleted`).

### `POST workspaces/{slug}/export-templates/preview/`
Workspace admin. Takes `{definition}` and returns `200 {"valid": true}` or a `400` with the same body as above. Rendering the preview PDF goes through live `POST /pdf-export` with `templateDefinition` (admin only).

## Mobile catch-up

### `GET workspaces/{slug}/pages/{page_id}/updates/?since={version}&limit={1..500, default 100}&cursor={opaque}`
Requires read access (on every request).
- `200`:

```json
{
  "page_id": "uuid",
  "current_version": "signed-token",
  "updates": [{"version": "signed-token", "update": "base64", "created_at": "iso8601"}],
  "next_cursor": "opaque|null"
}
```

- `400 {"code":"INVALID_VERSION"}` for a token that is malformed, forged, from another page, or from the future.
- `410 {"code":"FULL_RELOAD_REQUIRED"}` when the seq is below `compacted_before_seq`.
- `404` for no access, unauthenticated users after auth redirect rules, or a page that does not exist (one shared body).
- `since` may be omitted, which returns `410` (the client must do a full load). The full load is the existing `GET .../pages/{id}/description/` plus `current_version` from the `persisted` message or from this endpoint.

## Public portal (server-side only, see research R11)

### `GET public/anchor/{anchor}/pages/{page_id}/export-content/`
Anonymous. Returns content **only** if a non-disabled `DeployBoard(entity_name="page", entity_identifier=page_id, anchor=anchor)` exists. Embedded pages are included only when they are themselves published in the same workspace; anything else is returned as `restricted`. Work-item embeds are always `restricted`. Any other case returns `404`. The response is `{name, description_binary(base64), embeds: [resolve results]}` and is consumed by live `POST /pdf-export/public`.
