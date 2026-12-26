# Contract: REST API

Served by `apps/api` under `/api/`, with session authentication and the existing origin check. New routes return `404` when the feature or capability is off, except the state route.

"No access" and "does not exist" are always the same `404 {"error": "Page not found"}`.

Prefixes: `W` = `/api/workspaces/{slug}`, `P` = `W/projects/{project_id}/pages/{page_id}`.

## State

`GET W/pages/{page_id}/coedit/` (view)

```json
{ "enabled": true, "capabilities": ["presence", "offline"], "access": "edit", "reason": null, "can_view_history": true }
```

With the feature off: `{ "enabled": false }`, after the same access check.

## Changed behaviour of existing routes while co-edit is on

| Route | Change |
|---|---|
| `PATCH P/description/` | `409 COEDIT_ACTIVE`. The log is the only way to change content |
| `PATCH P/` | `409 COEDIT_ACTIVE` if it contains `description_*` or `name`. Other fields unchanged |
| `GET P/versions/`, `GET P/versions/{id}/` | Need edit access when the `versions` capability is on |
| lock, unlock, archive, unarchive, access, delete, membership and role changes, sign-out, deactivation | Also publish an access event |

Renaming from the page list goes through `POST W/pages/{page_id}/title/` with `{ "name" }` (edit), which the live server applies as a normal change.

## Embeds

`POST W/embeds/resolve/`

```json
{ "refs": [{ "entity_name": "page", "entity_identifier": "uuid", "known_revision": "…" }], "mode": "content" }
```

Up to 100 refs, each source once (`400` otherwise). `mode` is `content` or `link`. Results are in request order:

```json
{ "results": [
  { "status": "ok", "entity_name": "page", "revision": "…", "title": "…", "url": "/…", "content": {} },
  { "status": "not_modified" },
  { "status": "unavailable" }
] }
```

- `unavailable` has no other field, whatever the cause: no access, deleted, other workspace, unknown id.
- Page `content` is the editor JSON of the source. It contains nested references, never nested content.
- Work item `content`: key, title, state, priority, assignees' display names, description JSON.
- `mode: "link"` omits `content`. So does an item whose content would take the answer above 20 MB in total.
- Responses are `Cache-Control: no-store`.

## Versions (edit access)

- `GET P/versions/`: adds `reason`, `contributor_ids`, `restored_from`, `title`. Paginated with the existing cursor paginator.
- `GET P/versions/{version_id}/`: as today, plus the fields above.
- `POST P/versions/{version_id}/restore/`: `200 { "version_id", "pre_restore_version_id" }`

| Error | Case |
|---|---|
| `404` | No edit access, or the version belongs to another page |
| `409 PAGE_LOCKED`, `409 PAGE_ARCHIVED` | |
| `409 RESTORE_IN_PROGRESS` | |
| `503 RESTORE_FAILED` | Nothing was changed |

## Exports

- `POST W/pages/{page_id}/exports/` (view): `{ "template_id", "page_size", "page_orientation" }` → `202 { "id", "status": "queued" }`. `429 EXPORT_LIMIT` over the limits.
- `GET W/page-exports/{export_id}/` (requester): `{ "id", "status", "error_code", "omitted": [{ "kind", "position", "reason_code" }], "expires_at" }`
- `GET W/page-exports/{export_id}/download/` (requester, page access checked again): `302` to a storage link valid for 60 s, as an attachment.

Other people's exports return `404`. Author, date and title are taken from the server, not the request.

For other features: `plane.app.services.page_export.create_page_export(page, audience, requested_by, origin, template=None)`. `audience` is required. `public` requires the page to be currently published.

## Export templates

- `GET W/export-templates/` (workspace member): `id`, `name`
- `GET W/export-templates/{id}/`, `POST W/export-templates/`, `PATCH`, `DELETE` (workspace admin)
- `POST W/export-templates/preview/` (workspace admin): `{ "layout" }` → `202`, an export job of a fixed sample page

Invalid layouts: `400 { "error": "INVALID_TEMPLATE", "problems": [{ "path": "header.left[1].name", "message": "…" }] }`. Format: [export-template.md](./export-template.md).

## Catch-up (view)

`GET W/pages/{page_id}/changes/?since={version}[&cursor={cursor}]`

```json
{ "kind": "changes", "since": 120, "version": 120, "head": 134, "has_more": true, "cursor": "…", "data": "base64" }
```

- `kind`: `changes`, or `full` when `since` is before the retained history. A client that gets `full` replaces its local copy.
- With `has_more: true`, repeat with the same `since` and the new `cursor`. Join the `data` parts in order, then apply them as one Yjs update.
- `version` equals `head` only in the last part. Use it as the next `since`.
- Access is checked before `since` is validated, and on every part.

| Error | Case |
|---|---|
| `400 INVALID_VERSION` | Missing, not an integer, negative, or above `head` |
| `409 CURSOR_EXPIRED` | Restart from `since` |
| `404` | No access |
| `503` | Try again |

## Published pages

`GET /api/public/anchor/{anchor}/page/` (anonymous, existing anonymous throttle)

`200 { "title", "content", "active_count" }` with an `ETag`, or `304`. `404` if the page is not currently published. Header `X-Visitor-Token` is optional: a random id made by the browser and used only for counting.

`content` holds no user ids, mentions, or embed ids. Embeds are expanded when the source is itself published, otherwise replaced by a placeholder. Work item embeds are always placeholders.
