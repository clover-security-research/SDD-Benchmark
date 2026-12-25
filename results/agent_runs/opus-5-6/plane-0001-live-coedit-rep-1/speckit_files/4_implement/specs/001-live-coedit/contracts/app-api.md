# Contract: App API

Base: `/api/workspaces/<slug>/`. Session authentication and the existing origin check for writes. With the flag off, new endpoints return 404 and changed ones behave as they do today.

**Refusals**: a person who cannot read a page gets `404 {"error": "Page not found"}`, the same as for a page that does not exist. This is checked before any parameter, so error messages reveal nothing. A person who can read but not write gets `403`.

## Changed endpoints

| Endpoint | Change when the flag is on |
|---|---|
| `GET pages/<id>/live-access/?action=view` | Adds `coedit: {capability, read_only_reason, user}` |
| `GET projects/<pid>/pages/<id>/` | Adds `coedit_enabled: true` |
| `PATCH projects/<pid>/pages/<id>/` | `name` and `description_html` give `409 {"error_code": "PAGE_COEDIT_ACTIVE"}`. Other fields are unchanged |
| `PATCH projects/<pid>/pages/<id>/description/` | Always `409 PAGE_COEDIT_ACTIVE` |
| `GET projects/<pid>/pages/<id>/versions/` | Adds `reason`, `name`, `contributors`, `restored_from`. Contributors are `{id, display_name, avatar_url}` |

## `POST projects/<pid>/pages/<id>/versions/<version_id>/restore/` (Phase 4)

The path the web client already defines. Empty body. Returns `200 {"version_id": "<restore version>"}`.

| Status | When |
|---|---|
| 403 | Can read, cannot write |
| 404 | Page not readable, or the version does not belong to this page |
| 409 | Page is locked or archived, or is changing too fast (retry) |
| 503 | Live server unavailable. Nothing was changed |

## `POST embeds/resolve/` (Phase 3)

Body: `{refs: [{source_type, source_id, known_revision?}]}`, 1 to 100.

```json
{
  "results": [
    {
      "source_type": "page", "source_id": "…", "status": "ok", "revision": "1042",
      "title": "Architecture", "description_html": "…", "url": "/acme/projects/…/pages/…"
    },
    { "source_type": "work_item", "source_id": "…", "status": "not_modified" },
    { "source_type": "page", "source_id": "…", "status": "unavailable" }
  ]
}
```

- `unavailable` has no other fields. It is the same for restricted, deleted, other-workspace and unknown sources, and for a `known_revision` on any of them.
- Access is checked per reference with the caller's own session. Pages use `page_access`. Work items use the existing work item rules, including restricted guests.
- Nested embeds stay as references inside `description_html`.
- Work items also include `identifier` and `state`.
- Responses have `Cache-Control: no-store`.

The insert menu uses the existing entity search, which already returns only readable items.

## `GET pages/<id>/changes/` (Phase 6)

| Query | Notes |
|---|---|
| `since` | Position from an earlier response, for example `v1:1042`. Leave out for the full state |
| `cursor` | From the previous part of a full-state response |

```json
{ "mode": "incremental", "changes": ["<base64 Yjs update>"], "position": "v1:1057", "has_more": false }
```

```json
{ "mode": "full", "document_part": "<base64>", "cursor": "…", "position": null, "has_more": true }
```

- Up to date: `incremental`, empty `changes`, current `position`.
- Older than the log keeps: `full`. The client replaces its synced copy and keeps its queued edits. `position` is set only on the last part.
- Malformed, negative or future `since`: `400 {"error_code": "INVALID_POSITION"}`.
- The stored document changed between parts: `409 {"error_code": "RESTART"}`. Start again without `cursor`.
- Over the rate limit: 429 with `Retry-After`.
- Read-only. Embeds are references only. `Cache-Control: no-store`.

## Export templates (Phase 5)

`export-templates/` and `export-templates/<id>/`. Workspace members can list and read. Only workspace admins can create, replace and delete.

| Method | Notes |
|---|---|
| `GET` | List or detail |
| `POST`, `PUT` | `{name, definition}`. Must match [export-template.schema.json](./export-template.schema.json). Errors are `400 {"errors": [{"path": "header.blocks.0.segments.0.name", "message": "…"}]}` |
| `DELETE` | Also removes the images |

Images are uploaded with the existing workspace asset flow and entity type `EXPORT_TEMPLATE_ASSET` (PNG or JPEG, workspace admins only). A definition can use only images that belong to that template.

## Live server: `POST /live/pdf-export` (Phase 5)

The existing endpoint with a new `templateId` and the same origin check as live connections. `title`, `author` and `subject` from the request are ignored when the flag is on and come from the page instead.

Response: `application/pdf`, `Cache-Control: no-store`. Access is checked at the start and again just before the first byte is sent. Nothing is stored.

| Status | When |
|---|---|
| 401 / 404 | Not signed in / page or template not available |
| 413 | Output, page length or memory limit |
| 429 | Too many exports running |
| 503 / 504 | Access could not be confirmed / took more than 60 s |

`POST /live/pdf-export/preview` renders sample content with an unsaved `definition`, for workspace admins.

Internally the service takes an explicit audience, with no default: `{kind: "user", cookie}` or `{kind: "published"}`. The second is refused until a published-page surface exists.
