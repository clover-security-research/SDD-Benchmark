# Contract: Realtime Socket (apps/live)

**Feature**: `001-live-coedit` | **Data model**: [../data-model.md](../data-model.md) | **Research**: [../research.md](../research.md)

The collaboration socket is the existing Hocuspocus endpoint served by `apps/live` (`apps/live/src/controllers/collaboration.controller.ts`). This contract adds the access re-check behaviour, the presence rules, and the stateless messages the client must handle. It does not change the Yjs sync wire format.

## Connection

- **Endpoint**: the existing collaboration WebSocket under `LIVE_BASE_PATH`.
- **Parameters**: `documentType=project_page` (existing) and `workspaceSlug`. The document name is the page ID.
- **Credentials**: the user's cookie or token, validated in `onAuthenticate` (`apps/live/src/lib/auth.ts`).
- **Access decision at connect**: the server calls `GET /api/workspaces/{slug}/projects/{project_id}/pages/{page_id}/access/?action=view`, then `action=edit` to decide whether the connection is writable. The response sets `connectionConfig.readOnly`.
- **Feature gate**: when `LIVE_COEDIT_ENABLED` is off, or the workspace flag is off, the server accepts only the existing single-writer behaviour and does not add the features below.

## Access re-check (FR-010)

- While connected, the server repeats the `action=view` check every 4 minutes.
- Result handling:

| Re-check result | Effect on the connection | Stateless message to client |
|-----------------|--------------------------|-----------------------------|
| 200, `read_only: false` | No change. | none |
| 200, `read_only: true` | Connection becomes read-only. Further client updates are refused. | `{"type":"access_changed","change":"downgraded"}` |
| 404 | Connection is closed. | `{"type":"access_changed","change":"removed"}` |
| 5xx or timeout | No change until 5 minutes since the last success; then the connection is closed. | `{"type":"access_changed","change":"unknown"}` at close |
| Page deleted | Connection is closed. | `{"type":"page_unavailable"}` |

- An edit refused for a read-only connection returns a message explaining why: `{"type":"edit_refused","reason":"read_only"}` (FR-004).

## Presence (FR-015, FR-016)

- Awareness states carry `user.name`, `user.avatar`, `section`, `cursor`, and `selection`.
- The server sets `user` from the authenticated context. Client-supplied `user` fields are discarded. Email is never included (FR-015).
- Guests send and receive only `name` and `avatar`.
- Join and leave events are appended to the activity history in Redis (30 minutes, 200 entries).

### Stateless: activity history request

- Client sends: `{"type":"activity_history_request","page_id":"<uuid>"}`
- Server replies: `{"type":"activity_history","entries":[{"type":"join|leave|presence","user":{"name":"","avatar":""},"section":"","at":0}]}`
- The entries are newest first, at most 200, and every entry is at most 30 minutes old.

## Offline sync (FR-012–FR-014)

- Reconnection uses the normal Yjs sync steps: the client sends its state vector; the server returns the missing updates.
- If `onAuthenticate` refuses the reconnection (404 or access denied), the client keeps its local updates and sets its local batch status to `blocked_by_access`. Nothing is applied on the server (FR-014).
- The client shows a waiting-to-sync indicator while local state is ahead of the last server-acknowledged state vector (FR-012).

## Close codes

| Code | Meaning |
|------|---------|
| `4401` | Authentication missing or invalid. |
| `4403` | Access removed or page not visible to the user. |
| `4409` | Page deleted or archived while connected. |
| `4503` | Access could not be confirmed in the 5-minute window. |

Codes are advisory for the client UI. The reason text in the close frame is for logs and must not contain page content.

## Errors

- Refused edits and refused connections log through `@plane/logger` and the `AppError` codes in `apps/live/src/lib/errors.ts`. No page content appears in logs.
