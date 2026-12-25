# Contract: Collaboration WebSocket

Endpoint: `wss://<host>/live/collaboration?documentType=project_page&workspaceSlug=<slug>`. Document name: the
page ID. Transport: Hocuspocus 3.4.4 frames. Everything below applies when the workspace stage is at least 1.

## Connecting

1. If an `Origin` header is present and is neither the request host nor in `CORS_ALLOWED_ORIGINS`, authentication is
   refused with `unauthenticated`. The check is made there rather than at the upgrade, because only then is the
   workspace, and so its stage, known.
2. The client has 10 s to authenticate and may send at most 64 KiB before that. This applies to every socket, at
   every stage.
3. The token is JSON:

```json
{ "id": "<user uuid>", "protocol": 2, "position": "<epoch>:<seq>", "oldest_queued_at": "2026-12-20T08:00:00Z" }
```

`position` and `oldest_queued_at` are optional and advisory. Identity comes from the session cookie; `id` must match
it. Clients without `protocol` (tabs opened before the upgrade) may edit under the same checks but get no
`coedit.*` messages.

### Refusal reasons (`authenticationFailed.reason`)

| Reason | Meaning | Client action |
|---|---|---|
| `page_unavailable` | No access, deleted or never existed; not distinguished | Delete the local copy, say access was removed |
| `unauthenticated` | No valid session | Keep local data, ask for sign-in |
| `user_mismatch` | Session belongs to another account | Send nothing, reload |
| `retry_later` | Access could not be determined | Keep local data, retry with backoff |
| `too_many_connections` | Limit reached | Explain, retry with backoff |

An existing page in another workspace and a random UUID must give the same reason.

## Server to client (stateless JSON)

| `type` | Fields | When |
|---|---|---|
| `coedit.access` | `mode`, `reason`, `stage` | On connect and on every change |
| `coedit.saved` | `through`, `position` | The first `through` mutating frames of this connection are committed |
| `coedit.presence` | see below | On connect and roster change, at most every 500 ms |
| `coedit.restored` | `version_id`, `version_saved_at`, `by: {id, name}` | A restore was applied |
| `coedit.edits_recovered` | `version_id` | To the author whose edits lost their place |
| `coedit.embed_changed` | `refs: [{type, id}]` | A watched source changed or its access changed |
| `coedit.closing` | `reason` | Just before the server closes the document |

After connecting, the server sends `coedit.access`, then `coedit.saved` with `through: 0` and the current position.
When the stage is lowered to 0 it sends `coedit.access` with `stage: 0`, then `coedit.closing` with `retry_later`.

Closing reasons: the refusal reasons above, plus `access_unverified`, `content_rejected`, `resync_required`,
`rate_limited`, `message_too_large`, `server_shutdown`. Hocuspocus reports document closes as code 1000, so clients must use this message, not the
code.

What the client does with edits that are not confirmed yet:

| Reason | Edits |
|---|---|
| `page_unavailable` | Deleted with the local copy |
| `content_rejected`, `message_too_large` | Kept but not sent again; the person can copy or discard them |
| `unauthenticated`, `user_mismatch` | Kept on the device and sent when that person opens the page again |
| All others | Kept and sent again after reconnecting |

### Presence payload by audience

| Recipient | People | History (last 5 min) |
|---|---|---|
| Workspace role above guest | `user_id`, `name`, `avatar_url`, `color`, `client_ids`, `email` | `user_id`, `name`, `avatar_url`, `event`, `at` |
| Workspace guest | same without the `email` key | same |
| Published-page visitor | `{ "count": n }` only; not served over this socket | none |

A person with several tabs is one entry with several `client_ids`. Visitors appear as
`{ "visitor": true }` with no other field.

## Client to server

| Frame | Rules |
|---|---|
| Sync step 2, update | Requires `write`. Validated before being applied. At most 2 MiB |
| Awareness | Keys `cursor` (relative positions) and `section` (heading ID, at most 100 characters). One client ID per connection. At most 4 KiB. Invalid frames are dropped |
| `coedit.watch_embeds` | `refs`, at most 100. The server watches only those the person can read |
| `coedit.digest` | `state_vector_hash`, `content_hash`; compared for SC-002 |
| Existing event names (`lock`, `archive`, …) | Relayed as today, from `write` connections only. They change no state and are not trusted for access |

Any other stateless payload is ignored.

The server sends every client an empty awareness update every 10 s: clients reconnect when they hear nothing for 30 s.

## Limits (initial values, set through environment variables)

| Limit | Value |
|---|---|
| Frame size | 2 MiB; the socket's `maxPayload` is slightly higher |
| Mutating frames | 50/s sustained, burst 200 |
| Awareness frames | 20/s; excess dropped |
| Bytes during resync | 4 chunks unacknowledged, 256 KiB each |
| Connections | 10 per person per page, 50 per person |
| Page size | Existing `FILE_SIZE_LIMIT` |

A violation affects only the offending connection. `maxPayload` is raised from the limit before authentication to the
frame size once the socket has authenticated. A resync above the limit is not a violation: the server waits
with the next frame until earlier ones are committed.

## Guarantees

- `coedit.saved` is sent only after the change is committed in Postgres.
- A frame that arrives while the mode is not `write` is never applied, broadcast or stored. It also stops `through`, so
  it is never reported as saved. When the mode returns to `write`, the server closes with `resync_required` and the
  client sends its queue again.
- After access loss the connection receives no further content or presence within 60 s; 5 minutes during a
  permission-service outage.
- Reapplying a frame has no effect.
