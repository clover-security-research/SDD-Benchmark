# Contract: Django REST API (`apps/api`)

All browser-facing routes are under `/api/`, use the existing session cookie, and follow existing conventions: JSON bodies, trailing slashes, `404` for "not found or not allowed" so a refusal never confirms that something exists. Each route states the capability it requires; capabilities come from the single resolver described in [research.md](../research.md) R-01. Every route below except `live-access` and `coedit/` returns `404` when the workspace's co-edit flag is off or below the listed phase.

Error body: `{ "error": "<message>", "code": "<MACHINE_CODE>" }`.

## 1. Access check (existing route, extended) — phase 1

`GET /api/workspaces/{slug}/pages/{page_id}/live-access/?action=view|edit`

Called by the live server with the user's cookie on every connection, re-check, catch-up, restore and export.

`200` for `action=view`:

```json
{
  "project_id": "uuid",
  "read_only": false,
  "page_state": { "is_locked": false, "is_archived": false },
  "content_epoch": 0,
  "coedit": { "enabled": true, "phase": 5 },
  "user": { "id": "uuid", "display_name": "…", "avatar_url": "…" }
}
```

- `read_only` is `true` when the user holds `page.read` only, or the page is locked or archived.
- `action=edit` returns `200` only for `page.write`, with the same body minus `read_only`.
- New fields are additive; with the flag off, `coedit` is `{ "enabled": false, "phase": 0 }` and the rest of the behaviour is unchanged.
- `400` invalid `action`; `401` no valid session; `404` no access, unknown page, deleted page. A refused request is audited (`access_refused`).

## 2. Co-edit flag

`GET /api/workspaces/{slug}/coedit/` — any workspace member.

```json
{ "enabled": true, "phase": 5, "export_templates_enabled": false,
  "limits": { "embed_depth": 5, "embeds_per_page": 100, "embed_refresh_seconds": 5 } }
```

`PATCH /api/workspaces/{slug}/coedit/` — workspace admin; body `{ "is_enabled"?, "phase"? (0–7), "export_templates_enabled"? }`. `400` when the instance switch is off or `phase` is out of range. Audited (`flag_changed`) and pushed to the live server.

## 3. Embeds — phase 4

`POST /api/workspaces/{slug}/projects/{project_id}/pages/{page_id}/embeds/resolve/` — requires `page.read` on the host page.

Request: `{ "version_id": "uuid" | null }`. The server reads the embed references from the stored page (or version) itself; the client does not supply the list.

Response `200` (with `ETag`; honours `If-None-Match` → `304`):

```json
{
  "partial": false,
  "embeds": {
    "<node id path, e.g. n1/n7>": {
      "status": "ok",
      "entity_type": "page",
      "entity_id": "uuid",
      "depth": 2,
      "payload": { "name": "…", "description_json": { }, "updated_at": "…", "url": "…" }
    },
    "<path>": { "status": "no_access" },
    "<path>": { "status": "gone" },
    "<path>": { "status": "link", "reason": "depth" | "circular" | "limit", "url": "…" }
  }
}
```

- For `entity_type: "issue"` the payload is `{ name, sequence_id, project_identifier, state: { name, group, color }, description_json, updated_at, url }`.
- `no_access` carries no other field. `gone` is returned only if the caller would have been allowed to see the source. `link` with a `url` is returned only if the caller may view the source; otherwise `no_access`.
- Depth > 5 ⇒ `link/depth`; a source already on the ancestor chain ⇒ `link/circular`; beyond 100 resolved embeds ⇒ `link/limit` and `partial: true`.
- Throttled per account. Response is `Cache-Control: private, no-store`.

`POST …/pages/{page_id}/embeds/validate/` — requires `page.write` on the host page. Body `{ "entity_type": "page" | "issue", "entity_id": "uuid" }`. `200 { "allowed": true }` when the caller can view the source; `403 { "code": "EMBED_SOURCE_NOT_VIEWABLE" }` otherwise (same answer whether or not the source exists). Refusals are audited (`embed_refused`).

## 4. Versions — phase 5

Existing routes, same paths:

- `GET /api/workspaces/{slug}/projects/{project_id}/pages/{page_id}/versions/` — `page.read`. Each item adds `kind`, `contributors` (list of `{ id, display_name, avatar_url }`), `restored_from`.
- `GET …/versions/{version_id}/` — `page.read`. Adds the same fields. Content holds embed references only; the client resolves them with `embeds/resolve/` and `version_id`.

Restore is on the live server: see [live-http.md](./live-http.md).

## 5. Export templates — phase 6

Base: `/api/workspaces/{slug}/page-export-templates/`

| Method | Path | Who | Result |
|--------|------|-----|--------|
| `GET` | `/` | Workspace member | List `{ id, name, description, is_default, schema_version, updated_at }` |
| `GET` | `/{template_id}/` | Workspace member | Full template including `definition` |
| `POST` | `/` | Workspace admin, `export_templates_enabled` | `201` |
| `PATCH` | `/{template_id}/` | Workspace admin | `200` |
| `DELETE` | `/{template_id}/` | Workspace admin | `204` |

Validation failure: `400 { "code": "TEMPLATE_INVALID", "errors": [ { "path": "header.center", "message": "Unsupported field {{user.email}}" } ] }`. Definition schema: [editor-schemas.md](./editor-schemas.md). Writes are audited.

## 6. Audit — phase 1

`GET /api/workspaces/{slug}/coedit/audit-events/?page_id=&actor_id=&event_type=&from=&to=&cursor=` — workspace admin. Cursor-paginated with the existing paginator, newest first. Items: `{ id, occurred_at, event_type, outcome, surface, page: { id, name } | null, actor: { id, display_name } | null, metadata }`.

## 7. Publish a page — phase 2

- `POST /api/workspaces/{slug}/projects/{project_id}/pages/{page_id}/publish/` — project admin. Body `{ "download_enabled": false }`. `200 { "anchor": "…", "download_enabled": false }`. Private pages cannot be published (`400`).
- `PATCH …/publish/` — change `download_enabled`.
- `DELETE …/publish/` — unpublish. Pushes `page_state_changed` so public streams end within 60 s.

## 8. Public (unauthenticated) — `plane/space`, phase 2

Under `/api/public/`, addressed by anchor, anonymous-throttled:

- `GET /api/public/anchor/{anchor}/page/` → `{ id, name, logo_props, description_json, updated_at, download_enabled, content_epoch }`. `404` when not published or the flag is off.
- `POST /api/public/anchor/{anchor}/page/embeds/resolve/` → same shape as §3, resolved for the public audience: a source resolves `ok` only if it is itself published; everything else is `no_access`. No `gone` is ever returned to the public.

No member identity appears in any public response.

## 9. Internal routes (live server only)

Under `/api/internal/live/`, not routed from outside (refused in the Caddy configuration). Authentication headers:

- `X-Live-Timestamp`: Unix seconds; rejected if more than 60 s from server time.
- `X-Live-Signature`: hex HMAC-SHA256 with `LIVE_SERVER_SECRET_KEY` over `METHOD \n PATH \n TIMESTAMP \n SHA256(body)`.

Failures return `401` with no detail. If `LIVE_SERVER_SECRET_KEY` is unset in the API, every internal route returns `401`.

| Method | Path | Body | Result |
|--------|------|------|--------|
| `POST` | `pages/{page_id}/state/` | `{ description_binary (base64), description_html, description_json, contributor_ids: [uuid], version: null \| { kind, actor_id, restored_from } }` | `200 { version_id \| null }`; `410` page deleted; `413` too large. Writes page and optional version in one transaction under a page row lock |
| `POST` | `audit-events/` | `{ events: [ { workspace_slug, page_id, actor_id, event_type, outcome, surface, metadata, ip_address, occurred_at } ] }` (≤ 100) | `202` |
| `POST` | `pages/{page_id}/presence-identities/` | `{ viewer_id, account_ids: [uuid] }` (≤ 200) | `200 { identities: [ { id, display_name, avatar_url, email? } ] }` — `email` present only where `viewer_id` may see it |

These routes never return page content.

## 10. Events published by the API to the live server

Redis channel `hocuspocus:admin` (existing), JSON:

```json
{ "command": "access_changed", "workspaceId": "uuid", "userId": "uuid" | null, "pageId": "uuid" | null, "projectId": "uuid" | null, "timestamp": "…" }
{ "command": "page_state_changed", "pageId": "uuid", "state": "locked" | "unlocked" | "archived" | "unarchived" | "deleted" | "moved" | "access_changed" | "unpublished", "timestamp": "…" }
```

Emitted after commit on: project membership change or removal, role change, workspace member removal, user deactivation, sign-out, page access change, lock, archive, delete, move, unpublish, co-edit flag change. These are hints; the periodic re-check is what guarantees the 60-second bound.
