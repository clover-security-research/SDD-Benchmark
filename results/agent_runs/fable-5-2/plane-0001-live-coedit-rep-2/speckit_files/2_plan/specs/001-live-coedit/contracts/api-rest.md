# Contract: API endpoints for signed-in users (`apps/api`)

All routes are under the existing app API (`plane/app/urls/`), use the existing session
authentication, and are scoped by workspace slug.

Common rules:

- **Flag**: every route marked *new* returns `404` when `FEATURE_COEDIT` is off for the workspace
  or the route's phase is not enabled (FR-056).
- **Denial shape**: a caller without access to a page, or naming a page that does not exist,
  receives the same `404 {"error": "Page not found"}` (no existence signal).
- **Not signed in**: `401` from the existing authentication layer.
- **Limits**: `429` with `Retry-After`.
- Bodies are JSON unless stated.

## 1. Page access for live sessions (existing, extended) — phase 1

`GET /api/workspaces/{slug}/pages/{page_id}/live-access/?action=view|edit`

Existing response fields are unchanged. Added fields:

```json
{
  "project_id": "uuid",
  "read_only": false,
  "coedit": { "enabled": true, "phase": 7 },
  "access": "edit",
  "page_state": "active",
  "user": { "id": "uuid", "display_name": "Ada", "avatar_url": "https://…" }
}
```

- `coedit` is always present. `access`, `page_state` and `user` are present only when
  `coedit.enabled` is true.
- `access` is `view` or `edit` (no access is the `404`). `page_state` is `active`, `locked` or
  `archived`; when not `active`, `access` is at most `view` and `read_only` is `true`.
- `user` never contains an email address.
- Reads the primary database. Records decision time for SC-011.

## 2. Workspace co-edit configuration (new) — phase 1

`GET /api/workspaces/{slug}/coedit/config/` — any workspace member.

```json
{ "enabled": true, "phase": 7, "export_templates": true,
  "limits": { "max_participants": 100, "embed_max_depth": 3 } }
```

Returns `{"enabled": false}` (status `200`) when the flag is off, so the web app can choose the
existing editor.

## 3. Embed resolution (new) — phase 4

`POST /api/workspaces/{slug}/coedit/embeds/resolve/`

```json
{ "refs": [ { "type": "page", "id": "uuid" }, { "type": "work_item", "id": "uuid" } ],
  "known": { "page:uuid": "etag" } }
```

Response `200`:

```json
{ "results": [
  { "ref": { "type": "page", "id": "uuid" }, "status": "ok", "etag": "…",
    "watch": "signed-token", "watch_expires_in": 60,
    "content": { "title": "…", "description_html": "…" },
    "children": [ { "ref": { "type": "work_item", "id": "uuid" }, "status": "unavailable" } ] },
  { "ref": { "type": "work_item", "id": "uuid" }, "status": "unavailable" }
] }
```

| `status` | Meaning | Other fields |
|----------|---------|--------------|
| `ok` | caller can view the source | `content`, `etag`, `watch`, `children` |
| `not_modified` | caller can view it and `known` etag matches | `etag`, `watch` |
| `link` | depth > 3, cycle, or > 100 sources | `title` only if the caller can view the source |
| `unavailable` | no access, missing, deleted, archived, or other workspace | **none** |

- Access is evaluated for the caller, per source, at every nesting level; a level the caller
  cannot view hides everything below it (FR-028, FR-032).
- `unavailable` is byte-for-byte identical for all its causes (FR-029).
- `content` for a page: title and sanitized body with nested embeds as references. For a work
  item: identifier, name, state, priority, assignee display names, sanitized description.
- Max 100 refs per request; 60 requests per minute per user.
- Used by the web client, by version preview and (as the exporting user) by live's export.

## 4. Version history (existing routes, changed rule) — phase 5

`GET /api/workspaces/{slug}/projects/{project_id}/pages/{page_id}/versions/`
`GET /api/workspaces/{slug}/projects/{project_id}/pages/{page_id}/versions/{version_id}/`

- With the flag on: requires `edit` access; otherwise the `404` denial (FR-035). With the flag
  off: unchanged.
- Added response fields: `kind`, `contributor_ids`, `restored_from`.
- Version bodies contain embed references only; previews resolve them through §3 as the current
  viewer (US5-6).

## 5. Restore a version (new) — phase 5

`POST /api/workspaces/{slug}/projects/{project_id}/pages/{page_id}/versions/{version_id}/restore/`

(The path the web client's `ProjectPageVersionService.restoreVersion` already calls.)

- Requires `edit` access **at the time of the call** and page state `active`.
- The version must belong to `page_id` in this workspace; otherwise `404`.
- `200 {"version_id": "uuid", "pre_restore_version_id": "uuid"}` once the restored content has
  been applied to the live page.
- `409 {"error_code": "PAGE_LOCKED" | "PAGE_ARCHIVED"}` when the page is not editable.
- `503` when the live service cannot be reached (nothing is changed).
- 10 restores per minute per user.
- Writes `version_restored` to the audit trail.

## 6. Export templates (new) — phase 6

| Method & path | Who | Result |
|---------------|-----|--------|
| `GET /api/workspaces/{slug}/coedit/export-templates/` | workspace member | list `{id, name, updated_at}` |
| `GET …/export-templates/{id}/` | workspace member | full template |
| `POST …/export-templates/` | workspace admin, entitled workspace | `201` |
| `PATCH …/export-templates/{id}/` | workspace admin | `200` |
| `DELETE …/export-templates/{id}/` | workspace admin | `204` |

Body: `{"name": "…", "definition": { … }}` where `definition` validates against
[export-template.schema.json](./export-template.schema.json).

- Invalid template: `400 {"error": "Unsupported template content", "issues": [{"path": "cover.elements[2].type", "message": "…"}]}` (FR-047).
- A template id from another workspace is a `404`.
- Each write records a `template_*` audit event.

## 7. Export admission (new, called by live as the exporting user) — phase 6

`POST /api/workspaces/{slug}/pages/{page_id}/coedit/exports/` body `{"template_id": "uuid" | null}`

- Requires `view` access. Applies per-user and per-workspace limits.
- `201 {"export_id": "uuid", "project_id": "uuid", "fields": {"page_title": "…", "author": "…", "workspace_name": "…"}, "template": { … } | null}`.
- `429` when a limit is reached. Records `export_requested`.

`PATCH /api/workspaces/{slug}/pages/{page_id}/coedit/exports/{export_id}/`
body `{"status": "completed" | "failed", "reason": "…"}` — releases the concurrency slot and
records the outcome. Slots also expire on their own after the export timeout.

## 8. Audit trail (new) — phase 1

`GET /api/workspaces/{slug}/coedit/audit-events/?page_id=&event_type=&cursor=`

- Workspace admins only. Existing cursor pagination.
- Items: `{id, event_type, page_id, actor_id, metadata, source, created_at}`. No page content.
