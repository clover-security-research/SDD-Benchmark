# Contract: HTTP endpoints

Conventions follow the existing `apps/api` routes:
- Session-cookie auth.
- Trailing slashes.
- JSON bodies.
- Denials that must not reveal existence return **404 `{"error": "Page not found"}`**, the same body as a missing page.

The paths below are relative to `/api/` unless shown otherwise.

---

## A. API server (`apps/api`)

### A1. `GET workspaces/{slug}/pages/{page_id}/live-access/?action=view|edit` (existing, extended)

Callers are the live server's `onAuthenticate` and the periodic re-validation, which send the user's own cookie. Reads go to the primary database.

**200** response:

```json
{ "project_id": "uuid", "read_only": false, "role": 15, "is_locked": false, "is_archived": false }
```

- `read_only` is now `true` when the page is locked or archived (FR-007), in addition to the existing guest rule.
- The new fields are additive, so older live servers keep working.

**Other responses**:
- **404**: the page is missing, in the wrong workspace, or not readable.
- **401**: no session.
- **400**: bad `action`.

### A2. `GET public/anchor/{anchor}/pages/live-access/` (new)

This endpoint needs no auth. It is called only by the live server for portal guests.

- **200** `{ "page_id": "uuid", "workspace_slug": "…", "read_only": true }`, only when `DeployBoard(anchor, entity_name="page")` exists and is not deleted.
- **404** otherwise.

### A3. `PATCH workspaces/{slug}/projects/{project_id}/pages/{page_id}/description/` (existing, extended)

New body fields. They are accepted **only** with a valid `X-Plane-Live-Signature` header and ignored otherwise:

```json
{
  "description_binary": "<base64>", "description_html": "…", "description_json": {},
  "change_update": "<base64 Yjs update>",
  "contributors": ["user-uuid", "…"]
}
```

**Signature**: `X-Plane-Live-Signature: t=<unix>,v1=<hex HMAC-SHA256(LIVE_SERVER_SECRET_KEY, t + "." + page_id + "." + sha256(body))>`.
- The signature must be ≤ 60 s old.
- It is compared in constant time.
- A failed check logs `coedit.signature_invalid` (without the body) and the call proceeds as an unsigned PATCH.

**Effects**:
- Appends a `PageChange` and increments `Page.change_seq`.
- Records the contributors.
- Schedules version capture (data-model §1.2).

**Response** `200 {"message": "Updated successfully", "seq": 42}`. The existing errors stay: 400 for `PAGE_LOCKED`/`PAGE_ARCHIVED`, and 413.

### A4. `GET workspaces/{slug}/projects/{project_id}/pages/{page_id}/versions/` and `…/versions/{version_id}/` (existing, extended)

- Permission is unchanged (`ProjectPagePermission`, read). FR-023 is enforced.
- The list now includes `kind`, `capture_reason`, `contributors` (`[{id, display_name, avatar_url}]`, no emails), and `restored_from`.
- The detail returns the version's own content only. Embed nodes are references (FR-027). The client resolves them per viewer (A7).

### A5. `POST workspaces/{slug}/projects/{project_id}/pages/{page_id}/versions/{version_id}/restore/` (new)

Callers are the live server, using the restoring user's cookie (research R9). Edit access is re-checked fresh from the primary database (FR-024).

- **201** response:

  ```json
  { "pre_restore_version_id": "uuid", "source_version_id": "uuid", "description_json": {}, "description_binary": "<base64>" }
  ```

- **Side effects**, in one transaction with the page row locked:
  - a `PageVersion(kind="pre_restore", restored_from=version)`;
  - a `PageActivity(verb="restored")`;
  - an audit log line `coedit.restore`.
- **Errors**:
  - **404**: no read access, or the page/version is missing. Uniform.
  - **403** `{"error_code": "PAGE_EDIT_FORBIDDEN"}`: read but not edit.
  - **400** `PAGE_LOCKED` or `PAGE_ARCHIVED`.

### A6. `GET workspaces/{slug}/projects/{project_id}/pages/{page_id}/activity/` (new)

Requires read access.

- **200** `[{ "id", "verb": "restored", "actor": {id, display_name, avatar_url}, "metadata": {"source_version_id", "pre_restore_version_id"}, "created_at" }]`. Results are cursor-paginated using the existing paginator.

### A7. `POST workspaces/{slug}/embeds/resolve/` (new)

The viewer's session is used. Each reference is checked independently against the normal read rules for that entity (FR-030).

Request:

```json
{ "refs": [ { "entity_type": "page" | "work_item", "entity_id": "uuid" } ] }
```

- At most 50 refs per request. Duplicates are de-duplicated.

Response `200`, in the same order as the request:

```json
{ "results": [
  { "entity_type": "page", "entity_id": "uuid", "status": "ok",
    "page": { "id", "name", "project_id", "description_html", "updated_at", "logo_props" } },
  { "entity_type": "work_item", "entity_id": "uuid", "status": "ok",
    "work_item": { "id", "name", "sequence_id", "project_identifier", "state": {...}, "description_html", "updated_at" } },
  { "entity_type": "page", "entity_id": "uuid", "status": "restricted" }
] }
```

- `restricted` is returned **identically** for every non-readable case: no access, non-existent, deleted, archived, or another workspace. It has no other fields.
- Nested embeds inside returned `description_html` are **not** expanded. The caller resolves them level by level (depth ≤ 3).
- Supports `ETag` / `If-None-Match`, which returns **304**.
- Rate limit: 120/min per user.

### A8. `POST public/anchor/{anchor}/embeds/resolve/` (new)

Same shape as A7, for portal guests. A ref is `ok` only when its source has its own live `DeployBoard` in the same workspace (FR-033).

### A9. `GET workspaces/{slug}/projects/{project_id}/pages/{page_id}/changes/?since={seq}&limit={n}` (new)

Catch-up sync (FR-039 – FR-043). It is read-only.

- **Auth**: session, plus read access, checked on every request.
- **Query parameters**:
  - `since`: integer ≥ 0.
  - `limit`: 1–200, default 100. The response is also capped at 4 MiB of updates.
- **200** response:

  ```json
  { "changes": [ { "seq": 41, "update": "<base64 Yjs update>" } ], "current_seq": 57, "next_since": 41, "has_more": true }
  ```

  The changes are in ascending `seq` order and contain the page's own content and embed references only.
- **409** `{"reload_required": true, "current_seq": 57}`: `since` is invalid, future (`> current_seq`), or older than the oldest retained change minus 1.
- **404**: uniform, for no access, a missing page, or another workspace (FR-040).
- **429**: 60 requests per minute per (user, page) is exceeded. The response has a `Retry-After` header (FR-043).
- `X-Page-Seq` is also returned on `GET …/pages/{page_id}/` and `GET …/pages/{page_id}/description/` so clients learn their base version.

### A10. Export templates: `workspaces/{slug}/page-export-templates/` (new)

| Method | Path | Who | Notes |
|---|---|---|---|
| GET | `page-export-templates/` | active workspace member | `[{id, name, is_default, schema_version, updated_at}]` |
| GET | `page-export-templates/{id}/` | active workspace member | includes `definition` |
| POST | `page-export-templates/` | workspace ADMIN | body `{name, definition, is_default?}`. Validated against `export-template.schema.json`, size ≤ 1 MiB, otherwise **400** `{"error_code": "TEMPLATE_INVALID", "detail": [...]}` or **413** |
| PATCH | `page-export-templates/{id}/` | workspace ADMIN | same validation |
| DELETE | `page-export-templates/{id}/` | workspace ADMIN | soft delete |

Each write emits the audit log line `export.template_changed` (FR-036, FR-045).

### A11. Instance config (existing, extended)

`IInstanceConfig` gains `is_coedit_enabled: boolean` and `coedit_phases: string[]` (research R7).

---

## B. Live server (`apps/live`, under `LIVE_BASE_PATH`)

### B1. `POST /pdf-export/` (existing, extended)

New body fields:
- `templateId?: uuid`. The template is fetched with the requester's cookie from A10.
- `includeEmbeds?: boolean`, default `true`.

**Responses**:
- **200** `application/pdf`.
- **Header**: `X-Export-Template-Fallback: invalid` when the template failed validation and the default layout was used (FR-036 §6).
- **Errors** are JSON `{ "code", "message", "limit"? }`:
  - 401: no cookie.
  - 404: page not readable or missing, uniform.
  - 422 `EXPORT_LIMIT_EXCEEDED` with `limit ∈ {pages, images}`.
  - 504 `EXPORT_TIMEOUT` (60 s).
  - 503 `EXPORT_QUEUE_FULL` with `Retry-After`.

**Image rules (FR-035)**:
- Asset images: resolved via the API with the requester's cookie, and bytes fetched only from `LIVE_ASSET_ORIGINS`.
- External images: `https`, public IP only (re-checked on every redirect, max 3), ≤ 10 MiB, ≤ 40 MP, png/jpeg/gif/webp/svg.
- Anything else is rendered as a captioned link.

### B2. `POST /pdf-export/public/` (new)

Body `{ anchor, pageSize?, pageOrientation?, fileName? }`. No cookie is used. Content comes from the public anchor API (A2/A8 rules), and embeds resolve with the guest rule (FR-038). The responses are the same as B1.
