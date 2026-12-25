# Contract: Live server HTTP (`apps/live`)

Base path `/live` (`LIVE_BASE_PATH`). Authenticated routes use the Plane session cookie sent by the browser or mobile client. On every request the server calls the API access check ([rest-api.md](./rest-api.md) §1) with that cookie; if the check fails for any reason the request is refused. The page's project is taken from the access check, never from the request.

Common errors: `400` validation, `401` no session, `404` no access / unknown page / flag off or below phase, `429` rate limited (`Retry-After`), `503` access check unavailable or server busy.

Error body: `{ "message": "…", "code": "<MACHINE_CODE>" }`.

## 1. Catch-up — phase 7

`POST /live/pages/{pageId}/catch-up`

Requires `page.read`. Limit: 30 requests per account per minute.

Request:

```json
{ "workspaceSlug": "acme", "syncToken": "<opaque>" | null, "stateVector": "<base64>" | null, "cursor": "<opaque>" | null }
```

- First request of a catch-up: send the last `syncToken` and the client's current Yjs `stateVector`. With neither, the full page is returned.
- Following requests: send only `cursor`.

Response `200`:

```json
{
  "mode": "incremental" | "full",
  "update": "<base64, ≤ 256 KB decoded>",
  "nextCursor": "<opaque>" | null,
  "syncToken": "<opaque>" | null,
  "capability": "view" | "edit",
  "contentEpoch": 0
}
```

- Concatenate `update` chunks in order until `nextCursor` is `null`, then apply the result as one Yjs update. `syncToken` is present on the last chunk only.
- `mode: "full"`: the client must discard its copy and replace it. Returned when the token is missing, unverifiable, issued for another page or account, older than 90 days, or from another `contentEpoch`.
- A cursor is bound to the account and page, expires after 60 s, and the access check runs again for every chunk. An expired cursor returns `400 { "code": "CATCH_UP_CURSOR_EXPIRED" }`; the client restarts.
- The update contains embed references only; embedded content is obtained separately under the caller's access.
- The route accepts no document changes.

## 2. Restore a version — phase 5

`POST /live/pages/{pageId}/versions/{versionId}/restore`

Requires `page.write` at request time. Request: `{ "workspaceSlug": "acme" }`.

Response `200`: `{ "preRestoreVersionId": "uuid", "restoreVersionId": "uuid" }`.

Behaviour: restores are serialised per page. The server saves the current state as a `pre_restore` version, applies the chosen version's content to the live document as a forward change, saves a `restore` version, and sends a `restored` message to every session ([live-websocket.md](./live-websocket.md)). If the pre-restore version cannot be saved, nothing is changed and `503` is returned.

Errors: `404` no access or unknown version of this page; `403 { "code": "PAGE_READ_ONLY" }` for a caller with view access only; `409 { "code": "PAGE_LOCKED" | "PAGE_ARCHIVED" }`. Success and refusal are audited.

## 3. PDF export (existing route, extended) — phase 6

`POST /live/pdf-export`

Requires `page.read`. Limit: 10 per account per minute; a bounded queue per server.

Request (existing fields kept):

```json
{
  "pageId": "uuid", "workspaceSlug": "acme",
  "pageSize": "A4", "pageOrientation": "portrait",
  "fileName": "…", "noAssets": false,
  "templateId": "uuid" | null,
  "versionId": "uuid" | null
}
```

- `projectId`, `title` and `author` from the request are ignored when the flag is on: project, title and author are taken from the access check and the page.
- `templateId` must belong to the page's workspace.

Response `200`: `application/pdf` with `Content-Disposition: attachment`. Header `X-Plane-Export-Partial: true` when any embed or image was replaced because of a limit.

Guarantees:

- Embeds are resolved with the caller's access; `no_access` and `gone` render as the same placeholders shown on screen.
- Images are retrieved only from the workspace's storage or public internet addresses, with redirects re-checked; limits of 10 MB per image, 50 images and 25 MB per export, 8 s per image; PNG, JPEG, GIF and WebP only. Anything else renders as an "image unavailable" placeholder and the export still completes.
- Hard limit of 30 s; on expiry the render is stopped and `504 { "code": "EXPORT_TIMEOUT" }` is returned.
- `429` when the account limit is hit; `503 { "code": "EXPORT_BUSY" }` when the queue is full.

Outcomes are audited (`export_completed`, `export_refused`, `export_failed`).

## 4. Public stream — phase 2

`GET /live/published/{anchor}/stream` — no authentication, `text/event-stream`.

| Event | Data | When |
|-------|------|------|
| `sync` | `{ "update": "<base64 full state>", "contentEpoch": 0 }` | On connect |
| `update` | `{ "update": "<base64>" }` | On each accepted change (batched to at most 4 per second) |
| `viewers` | `{ "count": 12 }` | On change, at most every 5 s |
| `closed` | `{ "reason": "unpublished" \| "unavailable" }` | Before the server ends the stream |

- One-way: the server reads nothing from the client after the request.
- Carries no names, avatars, emails, cursors, sections or activity. `count` is the total number of people viewing.
- The publish record is re-validated every 20 s and on the `page_state_changed` event; the stream ends within 60 s of unpublishing.
- Limits: per-IP connection cap, heartbeat comment every 15 s. `404` when the anchor is not a published page or the flag is off.

## 5. Public PDF download — phase 6

`POST /live/published/{anchor}/pdf-export` — no authentication; `404` unless the page is published with `download_enabled`.

Request: `{ "pageSize"?, "pageOrientation"? }`. No template selection; the workspace default template applies if one exists.

Content and embeds are resolved for the public audience: only sources that are themselves published appear; all others render as placeholders. Same image, size and time limits as §3; limited per IP.

## 6. Unchanged routes

`GET /live/health`, `POST /live/convert-document`, and `WS /live/collaboration` (see [live-websocket.md](./live-websocket.md)).
