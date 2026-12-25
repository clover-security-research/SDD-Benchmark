# Contract: Live connection (browser or native client ↔ live server)

`GET /live/collaboration` (WebSocket), using the existing Hocuspocus 3 protocol. This contract applies when `FEATURE_COEDIT` is on. With it off, the connection behaves as it does today.

## Connecting

Query parameters: `documentType=project_page`, `workspaceSlug`, and new `coedit=1` (protocol version). The page ID is the Hocuspocus document name. The token is unchanged: JSON with `id` and optional `cookie`.

Before authenticating, the server checks `Origin`:

- Present: it must be a configured Plane origin. `null` is refused.
- Absent (non-browser client): allowed only if the token contains the session cookie.

### Refusal reasons

Sent as the Hocuspocus permission-denied reason.

| Reason | Meaning | Client must |
|---|---|---|
| `access-denied` | The API said definitely that this person cannot read the page, or it does not exist | Delete the page's local store and say that unsynced changes were not applied |
| `unauthenticated` | Session missing or expired | Keep local data, ask to sign in |
| `temporarily-unavailable` | Access could not be checked | Keep local data, retry with backoff |
| `too-many-connections` | Limit reached | Keep local data, explain, retry slowly |
| `client-upgrade-required` | No protocol version, or too old | Keep local data, ask to reload |
| `mode-changed` | Client asked for co-edit but the flag is off | Reload the page details and reopen in the old mode |

Only `access-denied` may delete anything.

## Allowed message types from clients

`Sync`, `SyncReply`, `Stateless`, `CLOSE`, and `Auth` during connection only. Any other type, including `Awareness` and `BroadcastStateless`, closes the connection.

## Changes

1. The client sends one batch as a Yjs update, preceded by a `change.meta` message. It waits for the result before sending the next.
2. The server validates the batch, commits it, then applies and broadcasts it.
3. The server replies with `change.accepted` or `change.refused`.

Validation, in order: message size, rate, capability, decodable update, allowed top-level types, no gap in client clocks, page size. The API then checks session, access, page state and client ID ownership.

A `SyncStep2` with nothing new is acknowledged and not logged.

## Stateless messages

JSON with a `type`. Unknown types are ignored by clients and refused by the server. Existing plain-text page events (`locked`, `archived` and so on) still work as hints, but the server does not rely on them.

### Client → server

| Type | Fields |
|---|---|
| `change.meta` | `change_id`, `queued_at` (only for edits made offline), `position` (optional; the last position the client had before this connection, used for `restored_since`) |
| `presence.update` | `cursor`, `selection` (Yjs relative positions or null), `section` (heading block ID or null). Any other field is refused |
| `embed.watch` | `refs[]` of `{source_type, source_id}`. Replaces the earlier list. Max 100 |
| `state.digest` | `position`, `hash`. Sent when idle and fully synced |
| `resync.result` | `outcome`, `queued_count`, `duration_ms` |

### Server → client

| Type | Fields |
|---|---|
| `session.ready` | `session_id`, `capability`, `read_only_reason`, `position` |
| `session.capability` | `capability`, `read_only_reason` |
| `session.closing` | `reason`: `access-denied`, `unauthenticated` or `mode-changed`. Sent before closing, with the same client duties as above |
| `change.accepted` | `change_id`, `position`, `long_offline` (true if a version was saved first), `restored_since` (true if a restore happened after the client's last position) |
| `change.refused` | `change_id`, `code`: `read_only`, `page_locked`, `page_archived`, `too_large`, `page_full`, `invalid`, `client_id_conflict` |
| `presence.state` | See below. Sent on change and at least every 10 s |
| `embed.changed` | `refs[]`. Sent only for sources this session can read, or could read until now |

`embed.watch` never reports that a reference was refused, unknown or invalid.

## Presence by recipient

| Recipient | Receives |
|---|---|
| Workspace or project member, including guests | `participants[]` of `{session_id, user_id, name, avatar_url, cursor, selection, section}`, `recent[]` of `{user_id, name, avatar_url, last_active_at}`, `visitor_count` |
| Published-page visitor | `active_count` only. No connection path exists yet, so none is accepted |

No recipient ever gets an email address. Identity fields come from the account, whatever the client sends.
