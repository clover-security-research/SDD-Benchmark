# Contract: Live Server HTTP Endpoints

**Service**: `apps/live` (Express) | **Base path**: `<LIVE_BASE_PATH>` (default `/live`)

Errors are JSON `{ "message": "<text>" }` with the status codes listed. Ids in paths and bodies must be UUIDs; workspace slugs follow the rule already used by `PdfExportRequestBody`.

## Public endpoints (browser and mobile)

### POST `/pdf-export` — export a page (existing, extended)

Auth: session cookie. Requires view access to the page (same decision as a live view session). Capability `export` enables the new fields; without it the endpoint behaves as today.

Request body (new fields marked):

| Field | Type | Notes |
|-------|------|-------|
| `pageId` | uuid | required |
| `workspaceSlug` | string | required |
| `projectId` | uuid | optional; the project is taken from the access decision |
| `title`, `author`, `subject`, `fileName` | string | optional, as today |
| `pageSize` | `A4` \| `A3` \| `A2` \| `LETTER` \| `LEGAL` \| `TABLOID` | optional |
| `pageOrientation` | `portrait` \| `landscape` | optional |
| `noAssets` | boolean | optional |
| `templateId` *(new)* | uuid | optional; requires capability `export_templates`; must belong to the workspace |
| `includeEmbeds` *(new)* | boolean | default `true` |

Responses:

| Status | Meaning |
|--------|---------|
| 200 | `application/pdf`, `Content-Disposition: attachment` |
| 400 | invalid body, or template failed validation (message explains which rule) |
| 401 | no session |
| 404 | page not found or no view access (indistinguishable) |
| 413 | page or output exceeds the size bound |
| 504 | export exceeded the time bound (60 s) |
| 502 / 500 | upstream or rendering failure |

Guarantees: embeds are rendered in place with their content as read during this export; an image that cannot be retrieved is replaced by a visible placeholder and does not fail the export; absolute external image URLs are not fetched.

### POST `/pdf-export/published` — "download this page" for a published page

Auth: none. Rate-limited per client address.

Request body: `{ "anchor": "<publish anchor>", "pageSize"?, "pageOrientation"? }`

Responses: 200 PDF; 404 when the anchor does not resolve to an active published page; 413 / 429 / 504 as applicable. Workspace templates are applied only if the workspace has a default template and capability `export_templates`.

### POST `/pages/:pageId/catch-up` — changes since a sync point

Auth: session cookie. Requires view access (FR-045). Capability `catch_up`.

Request body:

```json
{ "workspaceSlug": "acme", "syncPoint": "<opaque token or omitted>" }
```

Response 200:

```json
{
  "mode": "incremental",
  "update": "<base64 Yjs update; empty-update encoding when nothing changed>",
  "syncPoint": "<token to send next time>",
  "serverTime": "2026-12-26T10:15:02Z"
}
```

- `mode` is `incremental` when `update` contains only what the client lacked, `full` when it contains the whole current page (no point given, or the point could not be used).
- Applying `update` to the client's copy and then to it again yields the same result.
- An up-to-date client receives an empty update and its own point back.

Other statuses: 400 invalid body; 401 no session; 404 no view access or no such page (no content returned); 413 page exceeds the response bound; 429 rate limited.

## Internal endpoints (service-to-service)

Auth: header `live-server-secret-key` equal to `LIVE_SERVER_SECRET_KEY` (existing `requireSecretKey` middleware, upgraded to a constant-time comparison). These are called by the Django API and by other Plane services, never by browsers.

### POST `/internal/pages/:pageId/restore`

Called by Django after it has authorised a restore.

Request:

```json
{
  "workspaceSlug": "acme",
  "projectId": "<uuid>",
  "versionId": "<uuid>",
  "restoredBy": "<user id>"
}
```

Behaviour: saves the current content as a `pre_restore` version; replaces the page content with the version's content as a single forward change; stores immediately; creates the `restore` version; broadcasts `version_restored`. Connected sessions stay connected.

Response 200: `{ "restore_version_id": "<uuid>", "pre_restore_version_id": "<uuid>" }`. 404 unknown page/version; 409 page archived, locked or deleted; 423 another restore of the same page is in progress.

### POST `/internal/source-changed`

Called by Django when an embeddable source changes outside the live server (issues).

Request: `{ "sourceType": "issue", "sourceIdentifier": "<uuid>", "workspaceSlug": "acme" }` → 202. The server re-resolves the embed for loaded pages that embed the source and broadcasts `embeds_resolved`.

### POST `/internal/pages/:pageId/unavailable`

Called by Django when a page is deleted or archived.

Request: `{ "reason": "deleted" | "archived" }` → 202. Open sessions receive `page_unavailable`; pending changes are not stored.

### POST `/internal/pdf-export`

Service export for archive rendering (FR-041). Same body as `/pdf-export` plus `"requestedBy": "<service name>"`; no user session. Same bounds and responses.

## Bounds (configurable through environment variables)

| Bound | Default |
|-------|---------|
| Whole export deadline | 60 s |
| PDF output size | 50 MB |
| Images per export | 500 |
| Embeds resolved per assembled page | 50 |
| Embed nesting depth | 3 |
| Catch-up response size | 20 MB |
| Sync point token size | 64 KB |
| Guest sockets per published page | 200 |
