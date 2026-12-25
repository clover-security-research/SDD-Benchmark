# Contract: Realtime protocol (apps/live, Hocuspocus over WebSocket)

## Connection
`wss://<host>/live/collaboration?documentType=project_page&workspaceSlug=<slug>`; document name = page UUID.
Token = JSON `{id, cookie}` (existing). `onAuthenticate` verifies cookie user == `id`, then `live-access`; sets
`connection.readOnly`. Any failure closes without revealing existence (`AUTH_PAGE_ACCESS_DENIED`).

## Close codes (extends existing 4000–4003)
| Code | Meaning | Client behaviour |
|---|---|---|
| 4000–4003 | existing force-close / too-large | unchanged |
| 4004 | access revoked | stop reconnect, keep local copy, show notice |
| 4005 | abusive client (rate/size violations) | stop reconnect for backoff window |

## Messages
- **Sync update from read-only connection** → dropped, `PageAuditEvent(edit_rejected)` logged (rate-limited), client
  receives stateless `{type:"edit_rejected"}`; never broadcast.
- **Oversize (> 1 MiB update) / rate > 50 msg/s sustained** → dropped, then 4005 after threshold.
- **Stateless (server→client)**: `force_close` (existing), `capability_changed {readOnly}`, `edit_rejected`,
  `restore_applied {versionId}`.
- **Stateless (client→server)**: only existing page events; ignored when `readOnly`.

## Awareness (presence)
Client may set only `{cursor, selection}`; server replaces the state with
`{user:{id,name,avatar,color}, cursor, selection}` (≤ 1 KiB, else dropped). No email or other profile fields.
Late joiners receive the current set via the standard awareness sync; nothing historical is stored.
Stale entries removed ≤ 30 s after disconnect.

## Internal (service-to-service, `LIVE_SERVER_SECRET_KEY`-authenticated)
- `POST /live/internal/restore` `{pageId, versionId, actorId}` → applies restore as a Yjs update (D8).
- `POST /live/internal/apply-updates` `{pageId, authorId, updates[]}` → used by mobile sync POST (D9).
- `POST /live/pdf-export/` (existing) additionally receives the Django-issued `jobId`; Django remains the authorizer.
- Redis channel `plane:access_changed` `{workspaceId?, userId?, pageId?}` → triggers immediate re-validation.
