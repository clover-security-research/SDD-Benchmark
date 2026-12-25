# Live Service Protocol (apps/live, Hocuspocus over WebSocket)

## Connection
- URL params: `documentType=project_page`, `workspaceSlug`; token JSON `{id, cookie}` (unchanged). Document name = page UUID.
- On every (re)connect `onAuthenticate` calls `live-access`; result sets `connection.readOnly` and `context.capability`. Nothing carries over.
- Close codes: `4401` unauthenticated, `4403` access lost/refused, `4404` page deleted/archived, `4409` flag disabled, `4413` oversize, `4429` rate-limit abuse.

## Sync messages
Standard Yjs sync/awareness. Updates from `readOnly`/revoked connections are dropped, not persisted, not forwarded (FR-004). Frames above `maxPayload` close with 4413.

## Awareness (server-sanitized)
Allowed state: `{ user: {name, color, avatar}, section, cursor, selection }`. Any other key is stripped. Guest/public connections neither receive nor emit member awareness.

## Stateless messages (JSON string)
Client → server:
- `{type:"replay_meta", oldestChangeAt, bytes}` — precedes an offline replay; used for size/age gates only.
- `{type:"restore_request", versionId}` — edit capability required; otherwise `{type:"error", code:"forbidden"}`.
Server → clients:
- `{type:"restored", versionId, by:{id,name}, at}` – broadcast after restore.
- `{type:"capability", mode:"read"|"edit"}` – after revalidation downgrade.
- `{type:"replay_rejected", reason:"no_permission"|"too_large"|"held_for_review"}` – to the submitter only; client must keep its local copy.
- `{type:"page_state", state:"locked"|"archived"|"deleted"}`.
- Existing `force_close` messages unchanged.

## Redis admin commands (existing channel)
- `force_close {docId, reason, code}` (existing)
- `capability_changed {docId?, userId?, workspaceId?}` — nodes revalidate matching connections immediately.

## Export errors (HTTP from live controller)
`{error: "export_too_large" | "export_timeout" | "export_busy" | "template_invalid"}` with 413/504/429/400.
