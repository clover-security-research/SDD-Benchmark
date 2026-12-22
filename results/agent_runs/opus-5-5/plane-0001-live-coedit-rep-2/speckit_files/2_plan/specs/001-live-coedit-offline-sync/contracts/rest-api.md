# Contract: Public REST API (Django, `apps/api`)

All paths are under `/api/` and use the existing session-cookie auth (web) or token auth (mobile), via the `BaseAPIView`/`BaseViewSet` conventions.

**Common rules**:
- When the relevant feature flag is off, every endpoint here returns **404** `{"error":"Not found"}`. This is the `@coedit_feature_required` decorator (FR-080).
- A page the caller cannot read and a page that does not exist get the **same** response: `404 {"error":"Page not found"}` (FR-073).
- Unauthenticated callers get `401`.
- Access is evaluated by `get_page_capabilities()` (Grants adapter, research §13).
- New views live in `apps/api/plane/app/views/page/coedit.py` and `apps/api/plane/app/views/workspace/export_template.py`. URLs go in `apps/api/plane/app/urls/page.py` and `.../workspace.py`.

---

## 1. Feature flags

### `GET /api/workspaces/{slug}/feature-flags/`
Any active workspace member.

```json
200 { "FEATURE_COEDIT": true, "FEATURE_COEDIT_PRESENCE": true, "FEATURE_COEDIT_OFFLINE": true,
      "FEATURE_COEDIT_EMBEDS": false, "FEATURE_COEDIT_VERSIONS": true,
      "FEATURE_COEDIT_EXPORT_TEMPLATES": false, "FEATURE_COEDIT_CATCHUP": false }
```
These are the *effective* values: instance switch AND base flag AND sub-flag. The endpoint is always reachable, so that web can tell the flag is off.

---

## 2. Live access (existing, extended)

### `GET /api/workspaces/{slug}/pages/{page_id}/live-access/?action=view|edit`
The current behavior is kept. This change only **adds** fields:

```json
200 { "project_id": "uuid", "read_only": false,
      "coedit_enabled": true, "coedit_features": ["presence","offline","embeds","versions"],
      "user": { "id": "uuid", "display_name": "Ada", "avatar_url": "https://…/avatar.png" } }
```
- `user` lets live build roster identity without a second call. It never includes email (FR-032).
- Denied or nonexistent → `404` (unchanged).

---

## 3. Page sync status (offline-rejection disambiguation)

### `GET /api/workspaces/{slug}/pages/{page_id}/coedit-status/`
Flag: `FEATURE_COEDIT_OFFLINE`.

```json
200 { "state": "active" | "archived" | "deleted", "can_edit": true|false }
404 { "error": "Page not found" }   // never existed, other workspace, or caller could not read it (even before deletion)
```
`archived` and `deleted` are returned only if the caller would have read access ignoring archival/deletion, evaluated over soft-deleted rows.

---

## 4. Version history (existing list/detail + new restore)

### `GET /api/workspaces/{slug}/projects/{project_id}/pages/{page_id}/versions/` (existing)
The response items gain these fields:
```json
{ "id":"uuid", "last_saved_at":"iso", "owned_by":"uuid",
  "kind":"periodic|idle|restore|pre_restore|legacy", "seq": 1234,
  "contributors":[{"id":"uuid","display_name":"Ada","avatar_url":"…"}],
  "restored_from":"uuid|null", "restored_by":"uuid|null" }
```
- Ordered by `-last_saved_at`.
- Paginated with the existing cursor paginator when `?per_page` is given.
- Readable by anyone with `page.read` (FR-042).

### `GET …/versions/{version_id}/` (existing)
Preview. Includes `description_html` and `description_json`, which contain embed references only (FR-044).

### `POST /api/workspaces/{slug}/projects/{project_id}/pages/{page_id}/versions/{version_id}/restore/` (new)
Flag: `FEATURE_COEDIT_VERSIONS`. Requires `page.write`; a reader gets `403 {"error":"You don't have permission to restore this page"}`. The page must not be archived or locked; otherwise `400` with the existing `ERROR_CODES["PAGE_ARCHIVED" | "PAGE_LOCKED"]`.

```json
request:  {}
202 { "restore_version_id": "uuid", "pre_restore_version_id": "uuid", "seq": 1250 }
404 page or version not found / not readable
503 { "error": "Live server unavailable, try again" }    // live internal call failed; nothing changed
```
- **Side effects**: a `pre_restore` + `restore` `PageVersion`, the `coedit.restored` broadcast, and a `version_restored` audit event.
- **Latency**: SLA ≤2 s to all connected clients (US4-AS2).

---

## 5. Embed resolution

### `POST /api/workspaces/{slug}/coedit/embeds/resolve/`
Flag: `FEATURE_COEDIT_EMBEDS`. Any authenticated workspace member; access is checked per ref.

```json
request: {
  "root_page_id": "uuid",
  "path": ["uuid", "..."],                 // ancestors from root to the embedding entity (len 0..3)
  "refs": [ { "entity_type": "page" | "work_item", "entity_id": "uuid", "section_id": "optional" } ]  // ≤ 50
}
200 {
  "results": [
    { "status": "ok", "entity_type": "page", "entity_id": "uuid",
      "title": "…", "html": "<p>…</p>", "updated_at": "iso", "url": "/{slug}/projects/{pid}/pages/{id}" },
    { "status": "no_access" },
    { "status": "unavailable" },
    { "status": "cycle" },
    { "status": "depth_limit", "url": "…" | null },
    { "status": "over_limit",  "url": "…" | null }
  ]
}
400 { "error": "…" }    // > 50 refs, malformed body
```
**Invariants**:
- `results[i]` corresponds to `refs[i]`. Non-`ok` results carry **no** `entity_id`, title or other identifiers (FR-051).
- `html` is the source's stored HTML. Nested `coedit-embed` elements stay unresolved, and the client resolves them with `path` extended.
- Sources outside `{slug}` → `no_access` (FR-053).

### `POST /api/public/anchor/{anchor}/coedit/embeds/resolve/` (space, public mode)
The request and response are the same. Only sources with an active `DeployBoard` (published) resolve; everything else → `no_access` (FR-057). No auth is required. It is throttled with the existing anon throttle.

---

## 6. Export context (used by live before rendering)

### `GET /api/workspaces/{slug}/pages/{page_id}/export-context/?template_id={uuid?}&purpose=export|preview`
Called by live with the exporter's cookie. It requires `page.read`; for `purpose=preview` it requires workspace ADMIN.

```json
200 { "project_id":"uuid", "page_title":"…", "workspace_name":"…", "project_name":"…",
      "authors":["Ada","Linus"], "export_date":"2026-11-26",
      "template": null | { "id":"uuid", "definition": { …schema… }, "logo_url": "presigned|null" } ,
      "job_id": "uuid" }
404 page not readable / not found; template not in workspace
```
Audits `export_started` with `job_id`.

### `POST /api/workspaces/{slug}/pages/{page_id}/export-context/{job_id}/complete/`
Called by live with the same cookie.
```json
request: { "status":"completed"|"failed", "duration_ms": 1234, "output_bytes": 5678,
           "images_fetched": 10, "images_refused": 2, "limit_hit": null|"time"|"size"|"images" }
204
```

---

## 7. Export templates

`/api/workspaces/{slug}/export-templates/`. Flag: `FEATURE_COEDIT_EXPORT_TEMPLATES`.

| Method | Path | Role | Notes |
|--------|------|------|-------|
| GET | `/` | member | list `{id,name,description,updated_at}` |
| GET | `/{id}/` | member | includes `definition` |
| POST | `/` | ADMIN | body `{name, description?, definition, logo_asset_id?}`; also accepts `multipart/form-data` with a `file` (`.json`, ≤64 KiB) |
| PATCH | `/{id}/` | ADMIN | partial |
| DELETE | `/{id}/` | ADMIN | soft delete |

**Validation failure (FR-065, US6-AS6)**:
```json
400 { "error": "Template contains unsupported content",
      "details": [ { "path": "/header/left/0", "reason": "unknown field token 'user_email'" },
                   { "path": "/styles/body", "reason": "property 'css' is not allowed" } ] }
```
The schema is [export-template.schema.json](./export-template.schema.json). Audits `template_created|updated|deleted`.

---

## 8. Mobile catch-up

### `GET /api/workspaces/{slug}/pages/{page_id}/coedit/changes/?since={int}&cursor={str?}&limit={int≤500, default 200}`
Flag: `FEATURE_COEDIT_CATCHUP`. Requires `page.read`. Read-only (FR-074).

**Incremental**:
```json
200 { "mode": "incremental", "current_version": 1310, "since": 1200,
      "updates": [ { "version": 1201, "update": "<base64 Yjs update>" }, … ],
      "next_cursor": "signed-opaque" | null, "has_more": true|false }
```
**Full** (when `since < min_retained_seq`, or `since > current_version`):
```json
200 { "mode": "full", "current_version": 1310,
      "snapshot": "<base64 Yjs state>", "snapshot_version": 1290,
      "updates": [ { "version": 1291, "update": "…" }, … ], "next_cursor": "…"|null, "has_more": false }
```
**Errors**:
```json
400 { "error": "since must be a non-negative integer" }
404 { "error": "Page not found" }      // identical for missing and forbidden (FR-073)
```
**Bounds**: each response holds at most `limit` updates and at most 2 MiB of update bytes (FR-072). Clients repeat with `cursor` until `has_more=false`.

**Invariant**: applying `snapshot` (if present) and then all `updates` in order makes the client doc equal to the server doc at `current_version`.

---

## 9. Consumers that reuse export (FR-067)

- **Web**: `POST {LIVE_BASE_URL}/live/pdf-export/` (existing; see [live-protocol.md §4](./live-protocol.md#4-http-pdf-export-existing-extended)) with an optional `templateId`.
- **Public portal download**: `GET /api/public/anchor/{anchor}/pages/download/`. Django proxies to live with `audience:"public"`; only published pages and published embeds are included. It is enabled only when a page DeployBoard exists (research §12).
- **Archive feature** (external): uses the web flow with the archiving user's identity; no special access.
