# Contract: Collaboration Socket

**Service**: `apps/live` | **Protocol**: Hocuspocus 3 over WebSocket | **Used by**: web app, space app, mobile app

Endpoint: `wss://<host><LIVE_BASE_PATH>/collaboration` (default base path `/live`). The Yjs sync and awareness sub-protocols are standard Hocuspocus/Yjs; this document specifies what Plane adds on top.

## Connection

| Item | Value |
|------|-------|
| Document name | the page id (UUID) |
| Query `documentType` | `project_page` (signed-in member) or `published_page` (guest) |
| Query `workspaceSlug` | required for `project_page` |
| Token (`project_page`) | JSON string `{"id": "<user id>", "cookie": "<session cookie, optional>"}`; the cookie falls back to the request's `Cookie` header |
| Token (`published_page`) | JSON string `{"anchor": "<publish anchor>"}` |

Any other `documentType` is refused.

## Access decision

Made once per connection, during authentication, and again on every reconnect (FR-003). It is not re-evaluated while the socket stays open (FR-004).

| Outcome | Result for the client |
|---------|-----------------------|
| Edit | authenticated, scope `read-write` |
| View-only | authenticated, scope `readonly`; document updates sent by this connection are discarded and never broadcast (FR-005) |
| Guest on a published page | always scope `readonly` |
| No access, unknown page, feature not available for the document type | authentication fails; no document content, no presence, no stateless messages are sent (FR-006) |

Authentication failure reasons (surfaced through the provider's `onAuthenticationFailed`): `AUTH_MISSING_CREDENTIALS`, `AUTH_INVALID_DOCUMENT_TYPE`, `AUTH_USER_MISMATCH`, `AUTH_PAGE_ACCESS_DENIED`, `AUTH_PAGE_ACCESS_UNKNOWN`, `AUTH_TOO_MANY_GUESTS`.

## Document

- Yjs document with XML fragment `default` (body) and `title` (title), as today.
- Updates are idempotent; resending an update has no effect (FR-019).
- A pending offline batch is applied as a single transaction or not at all.

## Awareness (client → everyone)

Clients set only these fields on their own awareness state:

```json
{
  "cursor": { "anchor": "<relative position>", "head": "<relative position>" },
  "section": { "id": "<heading block id or null>", "label": "<heading text, ≤ 120 chars>" }
}
```

- Identity fields sent by clients are ignored; identity comes from the roster below.
- An awareness update for a client id that the sending connection does not own is dropped.
- View-only and guest connections may publish awareness (they are visible in presence).

## Stateless messages: server → client

All payloads are JSON strings with a `type` field. Legacy non-JSON page-event strings (`locked`, `archived`, …) continue to be sent as today.

### `presence_roster`

Sent to a connection after it authenticates and to everyone when the roster changes (requires capability `presence`).

```json
{
  "type": "presence_roster",
  "participants": [
    {
      "client_id": 123456,
      "user_id": "<uuid or null for a guest>",
      "display_name": "Asha",
      "avatar_url": "<url or empty>",
      "email": "asha@example.com",
      "access": "edit",
      "is_guest": false
    }
  ]
}
```

`email` is empty for guests' own entries. Entries disappear when the participant disconnects or their awareness times out (FR-012).

### `presence_history`

Sent once to a newly authenticated connection (FR-013). Contains only events from the preceding 5 minutes.

```json
{
  "type": "presence_history",
  "window_seconds": 300,
  "events": [
    { "at": "2026-12-26T10:15:02Z", "event": "join", "user_id": "<uuid>", "display_name": "Asha" },
    { "at": "2026-12-26T10:16:40Z", "event": "section", "user_id": "<uuid>", "display_name": "Asha", "section": "Rollout plan" },
    { "at": "2026-12-26T10:18:11Z", "event": "leave", "user_id": "<uuid>", "display_name": "Asha" }
  ]
}
```

### `embeds_resolved`

Sent to a connection after it authenticates and to everyone on the page when an embedded source changes (capability `embeds`).

```json
{
  "type": "embeds_resolved",
  "embeds": {
    "<block id>": {
      "status": "ok",
      "source_type": "page",
      "source_identifier": "<uuid>",
      "title": "Runbook",
      "content": { "type": "doc", "content": [] },
      "embeds": { "<nested block id>": { "status": "placeholder", "reason": "depth" } },
      "resolved_at": "2026-12-26T10:15:02Z"
    }
  }
}
```

- `status`: `ok` or `placeholder`; `reason` for a placeholder: `cycle`, `depth` (more than 3 levels), `unavailable` (source deleted, archived, not registered, or budget exceeded).
- For `source_type: "issue"`, `content` is the description and the entry also carries `identifier`, `name`, `state`.
- Nested embeds appear under `embeds`, to at most 3 levels.

### `version_saved`

```json
{ "type": "version_saved", "version_id": "<uuid>", "kind": "auto_interval", "saved_at": "2026-12-26T10:20:00Z" }
```

### `version_restored`

Sent to everyone after a restore has been applied. The restored content itself arrives as ordinary document updates; no reload is needed.

```json
{ "type": "version_restored", "version_id": "<uuid of the new restore version>", "restored_from": "<uuid>", "restored_by": "<user id>", "at": "2026-12-26T10:21:00Z" }
```

### `sync_rejected`

Sent to one connection when its update was refused as a whole.

```json
{ "type": "sync_rejected", "reason": "read_only", "message": "You no longer have edit access to this page." }
```

`reason`: `read_only`, `document_too_large`.

### `page_unavailable`

Sent to everyone when the page is deleted or archived during a session; further edits are not saved.

```json
{ "type": "page_unavailable", "reason": "archived" }
```

### `force_close` (existing)

Unchanged; followed by a close with code 4000–4003.

## Stateless messages: client → server

Existing page-event names (`lock`, `unlock`, `archive`, …) are unchanged and are ignored from read-only connections. No new client-to-server stateless messages are introduced.

## Behaviour when the feature is off

With no capabilities for the workspace, the socket behaves exactly as it does today: no roster, history, embed or version messages are sent, and `published_page` connections are refused.
