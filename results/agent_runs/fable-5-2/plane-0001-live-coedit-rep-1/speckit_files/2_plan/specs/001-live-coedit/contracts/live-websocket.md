# Contract: Collaboration socket (`apps/live`)

Endpoint: `WS /live/collaboration`, Hocuspocus v3 protocol over Yjs. This contract is what the web editor implements and what a mobile client must implement for Stories 1–3.

## Handshake

Query parameters: `documentType=project_page`, `workspaceSlug=<slug>`. Document name: the page id (uuid). Token: JSON `{ "id": "<account id>", "cookie": "<session cookie>" }` (existing format; the cookie header is used when present).

The server, in order:

1. Verifies the session and that the token's `id` matches the session's account.
2. Calls the access check with the user's cookie. Refuses on any failure.
3. Sets the session's capability (`edit` or `view`) and records the single page this socket may use.

Authentication failure codes (existing and new): `AUTH_MISSING_CREDENTIALS`, `AUTH_INVALID_DOCUMENT_TYPE`, `AUTH_USER_MISMATCH`, `AUTH_PAGE_ACCESS_DENIED`, `AUTH_PAGE_ACCESS_UNKNOWN`, `AUTH_ACCESS_CHECK_UNAVAILABLE`.

One socket carries one page. A message naming any other document is refused and the socket is closed.

Every reconnect repeats the full handshake; no capability is carried over.

## Document sync

- Fields: `default` (body) and `title`, as today.
- Updates from a `view` session are not applied and not relayed, whatever the client sends. The server answers with the protocol's negative sync status and sends `edit-refused`.
- Updates are idempotent: re-sending an update that was already applied changes nothing.
- A client reconnecting with offline changes sends them through the normal sync steps; they are accepted only if the session is `edit` after the fresh access check.

## Awareness

A client may publish only:

```json
{ "cursor": { "anchor": <relative position>, "head": <relative position> } | null, "section": "<heading node id>" | null }
```

- Any other field is removed by the server before relay.
- A socket may publish awareness only for client ids it introduced; updates for other client ids are dropped.
- `view` sessions may publish `section` only; `cursor` is removed.
- A participant is removed when their socket closes or after 30 s without contact.
- Identity is **not** in awareness. Clients render a cursor only for client ids present in the latest `presence-roster`.

## Stateless messages: server → client

All are JSON with a `type`. Text shown to users is chosen by the client from `code` values; the server sends no display text for new messages.

| `type` | Payload | Meaning |
|--------|---------|---------|
| `presence-roster` | `{ participants: [ { clientId, accountId, displayName, avatarUrl, color, capability, email? } ], publicViewerCount }` | Sent per recipient on join, on any join/leave, and every 20 s. `email` only when the recipient may see it |
| `presence-activity` | `{ events: [ { accountId, kind: "joined" \| "left" \| "section", section?, at } ] }` | Sent once after join; covers at most the last 5 minutes |
| `access-changed` | `{ capability: "view" \| "edit", code: "ROLE_CHANGED" \| "PAGE_LOCKED" \| "PAGE_UNLOCKED" \| "PAGE_ARCHIVED" \| "PAGE_UNARCHIVED" \| "ACCESS_UNCONFIRMED" \| "ACCESS_RESTORED" }` | The session's capability changed; the editor switches mode |
| `edit-refused` | `{ code: "READ_ONLY" \| "RATE_LIMITED" \| "PAGE_TOO_LARGE" }` | A change was not applied |
| `embed-refused` | `{ nodeId, code: "EMBED_SOURCE_NOT_VIEWABLE" }` | An embed the user inserted was removed by the server |
| `restored` | `{ versionId, restoredBy: { accountId, displayName }, preRestoreVersionId, at }` | A restore was applied |
| `page-state` | `{ state: "deleted" \| "moved" \| "archived" \| "locked", movedTo? }` | Sent before the capability change or close that follows |
| `coedit-flag` | `{ enabled, phase }` | The workspace flag changed |
| `force_close` | existing shape | Existing behaviour |
| `"locked"`, `"unlocked"`, `"archived"`, … | existing plain strings | Existing behaviour, kept for flag-off clients |

## Stateless messages: client → server

Existing event names (`lock`, `unlock`, `archive`, `unarchive`, `make-public`, `make-private`, …) keep their behaviour and are ignored from `view` sessions. No new client → server stateless message is added. Unknown payloads are ignored and counted against the rate limit.

## Close codes

| Code | Name | Client behaviour |
|------|------|------------------|
| 4000–4003 | Existing forced closes | Unchanged |
| 4004 | `ACCESS_REVOKED` — view access removed | Stop; keep unsynced local content; show the access message; do not auto-reconnect |
| 4005 | `SESSION_ENDED` — signed out or account deactivated | Stop; send the user to sign in |
| 4006 | `PAGE_UNAVAILABLE` — page deleted or moved | Stop; keep unsynced local content |
| 4007 | `PROTOCOL_VIOLATION` — malformed, oversized or unknown message, or a message for another page | Stop; may reconnect once after a delay |
| 4008 | `RATE_LIMITED` — sustained excess | Reconnect with back-off |

The editor treats 4000–4008 as forced closes.

## Limits (defaults; configurable in the live server environment)

| Limit | Default |
|-------|---------|
| Maximum frame size | 1 MB |
| Messages per connection | 60/s, burst 120 |
| Update volume per connection | 2 MB/min |
| Access re-check interval | 20 s; edit suspended when unconfirmed for 45 s |
| Socket idle timeout | 20 s |
| Save debounce / maximum wait | 4 s / 10 s |
| Sockets per account per page | 10 |

## Timing guarantees

- A change in access, account status, session or page state is applied to an open session within 60 s.
- No access check is performed while handling a document update.
- A participant who leaves disappears from others within 30 s.
