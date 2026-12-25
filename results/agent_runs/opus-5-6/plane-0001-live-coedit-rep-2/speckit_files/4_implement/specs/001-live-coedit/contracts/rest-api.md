# Contract: Public HTTP API

Session-cookie authentication and trailing slashes, as elsewhere in `apps/api`. `P` stands for
`/api/workspaces/<slug>/projects/<project_id>/pages/<page_id>`.

**Uniform denial**: unless stated otherwise, a page the caller cannot read gives `404 {"error": "Page not found"}`, the same
body as for a page that does not exist. Endpoints for a stage that is not enabled return 404.

## Feature state

`GET /api/workspaces/<slug>/coedit/` → `200 {"stage": 3}` for workspace members.

## Versions (stage 5)

| Request | Access | Response |
|---|---|---|
| `GET P/versions/` | read | Existing list plus `reason`, `contributors` |
| `GET P/versions/<id>/` | read | Existing detail plus the same fields |
| `POST P/versions/<id>/restore/` | write | `200 {"version_id", "before_version_id", "position"}` |

Restore takes a required `Idempotency-Key` header (UUID). Errors: 403 when the caller can read but not write, 409
`PAGE_LOCKED` or `PAGE_ARCHIVED`, 404 when the version belongs to another page, 503 when the live service is
unavailable (nothing changed).

## Existing description routes (stage 1)

`PATCH P/description/`, and `PATCH P/` with any `description_*` field, return 409 `PAGE_COEDIT_ACTIVE`. This applies to every client.
Other fields of `PATCH P/` keep working, but archived pages now refuse content changes as locked ones do. With the flag off, both routes behave as
before and replace the epoch if a `PageCollabState` exists.

## Embeds (stage 4)

`POST /api/workspaces/<slug>/embeds/resolve/`

```json
{ "container": "<page uuid>", "refs": [{ "type": "page", "id": "<uuid>" }, { "type": "work_item", "id": "<uuid>" }] }
```

`container` is used only for cycle detection. At most 100 refs. Response, in request order:

```json
{ "results": [
  { "type": "page", "id": "…", "status": "available", "title": "…", "url": "…", "content": { }, "embeds": [ ] },
  { "type": "work_item", "id": "…", "status": "available", "title": "…", "url": "…",
    "state": { }, "priority": "high", "assignees": [ ], "description": { } },
  { "type": "page", "id": "…", "status": "unavailable" },
  { "type": "page", "id": "…", "status": "link" }
] }
```

- Every node is authorized as the caller, including nested ones.
- `unavailable` covers no access, deleted, other workspace and nonexistent, with no further field.
- `link` marks a cycle or a limit. `title` and `url` are added only if the caller can read the source.
- Content is sanitized editor JSON. Assignees carry `id`, `display_name` and `avatar_url`, never email.
- `Cache-Control: no-store`. Limit: 60 requests per minute per person.

Creating an embed needs no separate endpoint: the picker lists only what the person can read, and the reference
gives no access.

## Export templates (stage 6)

| Request | Access |
|---|---|
| `GET /api/workspaces/<slug>/page-export-templates/` | Workspace members. Guests get `id` and `name` only |
| `POST` same; `GET`, `PATCH`, `DELETE` `…/<id>/` | Workspace admin |

Invalid layouts give `400 {"layout": [{"path": "header.items[0].type", "message": "…"}]}`. Preview is an export with
`template_layout`, below.

## Export (live service, stage 6)

`POST /live/pdf-export/`, JSON only, same `Origin` rule as the socket. Existing fields plus:

| Field | Notes |
|---|---|
| `templateId` | Optional; must belong to the workspace |
| `templateLayout` | Optional, workspace admins only; unsaved layout for preview |

Below stage 6 the route behaves as before, and a request with one of these two fields gets 404.

`title` and `author` from the request are ignored when a template is used; computed fields come from the server.

| Status | Meaning |
|---|---|
| 200 | PDF, with `X-Export-Omitted-Images: <n>` (exposed through CORS) |
| 400 | Invalid `templateLayout`, with the same `layout` list as above |
| 403 | Foreign `Origin`, or `templateLayout` from someone who is not a workspace admin |
| 404 | Page or template unavailable to the caller |
| 415 | Not JSON |
| 422 | Page exceeds what can be rendered |
| 429 | 3 exports already running, or the replica's queue is full |
| 504 | Stopped at 2 minutes |

**Reuse by Portal and Vault**: `POST /live/internal/pdf-export/` with a signed request and a required `audience`:
`{"kind": "user", "user_id": "…"}` or `{"kind": "published", "anchor": "…"}`. There is no default. `published` is
refused with 404 until a page can be published.

## Catch-up (stage 7)

`GET /api/live/<page_id>/ops/?since=<position>&limit=<n>`

Without `since`, returns the full state. `limit` defaults to 200 (maximum 500); a response is also cut at 1 MiB of
updates but always contains at least one.

```json
{ "kind": "ops", "ops": [{ "position": "e:41", "update": "<base64>" }], "position": "e:41", "has_more": true }
```
```json
{ "kind": "state", "reason": "expired", "state": "<base64 snapshot>", "ops": [ ], "position": "e:90", "has_more": false }
```

- `state` is returned when the epoch is unknown, the sequence is ahead or the history was pruned. The client
  must **replace** its copy, then apply `ops`. If `has_more` is true it continues from `position`.
- `state` is always a valid Yjs update; it is an empty one when no snapshot was written yet.
- An unparseable `since` is 400. A page that could not be converted from HTML yet is 503 with `Retry-After`.
- Each request is authorized. Limit: 60 per minute per person, then 429 with `Retry-After`.
- Updates contain no authorship and embed references only.
