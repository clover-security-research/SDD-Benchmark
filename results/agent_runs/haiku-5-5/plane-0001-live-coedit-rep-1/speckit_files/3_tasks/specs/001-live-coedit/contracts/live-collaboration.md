# Contract: Live Collaboration (WebSocket, presence, access, catch-up)

**Feature**: `001-live-coedit` | **Covers**: FR-001..FR-011, FR-014, FR-015..FR-020 | **Services**: `apps/live` (WebSocket), `apps/api` (access and update log)

## 1. WebSocket connection

Existing endpoint: `WS /collaboration` (`apps/live/src/controllers/collaboration.controller.ts`), handled by Hocuspocus.

Connection parameters (query): `documentType=project_page`, `workspaceSlug`, and the page id as the document name.

Authentication (existing, `apps/live/src/lib/auth.ts`):
- The token carries the user id and cookie. The server re-reads the current user and requires the id to match.
- The server calls the API page-access endpoint with `action=view` for this connection. The response sets `read_only`.

Outcomes:

| Condition | Result |
|---|---|
| Missing credentials or document type | Connection refused, code `AUTH_MISSING_CREDENTIALS` or `AUTH_INVALID_DOCUMENT_TYPE` |
| No page access | Connection refused, code `AUTH_PAGE_ACCESS_DENIED` |
| Access API unavailable | Connection refused with its own error code (not read-only) |
| View-only access, or guest | Connection accepted, `readOnly = true` |
| Edit access | Connection accepted, `readOnly = false` |

## 2. Update handling

| Client action | Server behaviour |
|---|---|
| Yjs update on an edit connection | Applied, broadcast over Redis to other instances, appended to `PageUpdateLog` with the next `seq` (FR-001, FR-002) |
| Yjs update on a read-only connection | Dropped before it reaches the document. Server sends `stateless` message `{"type":"rejected","reason":"read_only","update_id":"<id>"}` (FR-008, SC-004) |
| Update whose access was removed during the session | Same as read-only, with reason `access_removed` |

Invariant: a rejected update never appears in the document or in `PageUpdateLog`.

## 3. Access re-check (FR-011)

| Trigger | Server behaviour |
|---|---|
| Redis `page-access` event for this page (matching `user_id` or page-wide) | Re-check now via API `action=view` |
| Periodic sweep, every 60 s per session (default) | Re-check via API `action=view` |
| Re-check result: `read_only` changed to `true` | Set `readOnly = true`; send `stateless` `{"type":"access_changed","access":"view"}` |
| Re-check result: access removed (refused) | Send `stateless` `{"type":"access_changed","access":"none"}`, then close the connection with code `4403` |
| Re-check result: edit granted or view granted | Update `readOnly`; send `{"type":"access_changed",...}` |

Bound: any change is effective for the session within 60 seconds (SC-005). The event path is normally faster.

## 4. Presence (FR-004..FR-006)

Presence travels as Hocuspocus awareness. The server builds the outgoing payload, not the client.

Awareness payload shape (server-validated):

```json
{
  "user": { "id": "uuid", "name": "string<=100", "avatar_url": "string|null" },
  "cursor": { "anchor": 0, "head": 0 } | null,
  "section": "string<=200 | null"
}
```

Rules:
- `email` is never included, for any viewer, including guests on published pages (FR-005, FR-009).
- On join, the server sends `stateless` `{"type":"presence_history","events":[...]}`. At most 50 events, each no older than 15 minutes (FR-006).
- Event: `{"type":"joined"|"left"|"moved","user":{"id","name","avatar_url"},"at":"ISO-8601"}`.

## 5. Offline catch-up (FR-015..FR-020)

Clients keep queued edits locally (IndexedDB). On reconnect, they send them as normal updates over the socket.

| Outcome on reconnect | Client shows | Server |
|---|---|---|
| Access still `edit` | `synced` once acknowledged | Applies and logs (FR-017, FR-018) |
| Access now `view` or `none` | `failed` with reason `access_removed`; change kept for copy-out (FR-019) | Rejects, sends `rejected` messages |

Mobile catch-up without a socket (FR-020):

```text
GET /api/workspaces/{slug}/projects/{project_id}/pages/{page_id}/updates/?since={seq}&limit=500
```

Response `200`:

```json
{
  "page_id": "uuid",
  "updates": [
    { "seq": 1201, "update": "base64(yjs-update)", "actor_id": "uuid|null", "kind": "edit", "created_at": "ISO-8601" }
  ],
  "next_since": 1250,
  "has_more": true
}
```

Rules:
- Ordered by `seq` ascending; `seq` is unique per page (FR-020).
- Requires edit or view access (same rules as the page). Viewers receive updates; they cannot write them.
- `limit` max 500. Clients loop while `has_more` is true.
- `404` when the page is not accessible to the caller (no existence leak).

## 6. Feature flag (FR-014)

`LIVE_COEDIT_ENABLED` (default `false`). When `false`:
- Presence UI, offline status UI, page embeds, versions panel, and new export options are hidden or refused (`403 feature_disabled` on the new endpoints).
- The existing multi-editor WebSocket path keeps working without data loss.

## 7. Errors

All HTTP errors use the existing API error envelope. WebSocket close codes:

| Code | Meaning |
|---|---|
| `4403` | Access removed during session |
| `4401` | Authentication failed |
| `1011` | Internal server error (existing) |
