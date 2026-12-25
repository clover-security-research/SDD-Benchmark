# Contract: Live session over WebSocket (`apps/live`)

Endpoint (existing): `wss://{host}{LIVE_BASE_PATH}/collaboration`, Hocuspocus 3 protocol over
Yjs. Document name = page id. This contract describes behaviour when co-edit is enabled for the
page's workspace; with the flag off the connection behaves as it does today.

## Join

Query parameters (existing): `documentType=project_page`, `workspaceSlug`.
Token (existing): JSON `{"id": "<user id>", "cookie": "<session cookie>"}`; the cookie header is
used when the token has none.

| Outcome | Result |
|---------|--------|
| Signed in, `edit` access, page active | joined, writable |
| Signed in, `view` access, or page locked/archived | joined, read-only |
| No credentials, invalid session, user id mismatch | authentication failure; no content |
| No access / no such page | authentication failure (`AUTH_PAGE_ACCESS_DENIED`); no content, presence or metadata |
| Participant limit reached | close `4009` |

Access is checked on every join and every reconnect (FR-007). A join for one page gives no
ability to read or write another page; each document name on a socket is authorized separately
(FR-013).

## While joined

| Frame from client | Writable session | Read-only session |
|-------------------|------------------|-------------------|
| Document update | validated, applied, relayed, logged for durability, attributed to the session's account | dropped; never applied or relayed (FR-009) |
| Presence (awareness) | sanitized and relayed | sanitized and relayed |
| Stateless page event (existing set) | relayed | dropped |
| `embed_watch` (below) | accepted | accepted |

Limits (FR-005, FR-006): frames over the size limit, undecodable frames and frames over the rate
limit are dropped without affecting other participants; three violations within 60 s close the
connection with `4008`. At the page size limit, updates that add content are refused with a
`limit` notice to the sender.

### Presence payload (server-enforced)

What other participants receive for each client:

```json
{ "user": { "id": "uuid", "name": "Ada", "avatar_url": "https://…" },
  "cursor": { "anchor": { }, "head": { } },
  "section": "heading-id" }
```

- `user` is written by the server from the authenticated account; any `user` sent by the client
  is discarded (FR-015).
- Only `cursor` and `section` are taken from the client; all other keys are removed. No email
  address or other personal data is ever present (FR-016).
- A connection can set presence only for its own client id.

## Server → client stateless messages (JSON)

| `type` | Payload | When |
|--------|---------|------|
| `access_changed` | `{access: "view" \| "edit", reason}` | re-verification changed this session's level |
| `presence_recent` | `{participants: [{id, name, avatar_url, section, last_active_at}]}` (≤ 5 min old) | once after join (FR-017) |
| `embed_changed` | `{ref: {type, id}}` | a source this connection holds a valid watch for has changed |
| `limit` | `{code: "page_size" \| "rate" \| "message_size"}` | a frame from this session was refused |
| `force_close` (existing) | `{reason, code, message, timestamp}` | before a server-initiated close |

`reason` for `access_changed` and closes: `access_revoked`, `access_downgraded`,
`access_upgraded`, `page_locked`, `page_unlocked`, `page_archived`, `page_unarchived`,
`sign_in_ended`, `account_deactivated`, `page_deleted`, `unverifiable`.

## Client → server stateless messages (new)

| `type` | Payload | Rule |
|--------|---------|------|
| `embed_watch` | `{tokens: ["…"]}` (≤ 100) | each token is verified (signature, expiry, bound to this session's user); invalid tokens are ignored |

## Close codes

Existing `4000`–`4003` keep their meaning. New:

| Code | Meaning | Client behaviour |
|------|---------|------------------|
| `4008` | repeated invalid/oversized/too-frequent frames | stop; show message |
| `4009` | participant limit reached | show message; retry later |
| `4010` | access could not be re-verified in time | reconnect with backoff (offline mode keeps edits) |
| `4011` | access removed | stop; keep unsynced content recoverable |
| `4012` | page deleted | stop; keep unsynced content recoverable |
| `4013` | sign-in session ended or account deactivated | stop; go to sign-in |

## Timing guarantees

| Guarantee | Bound |
|-----------|-------|
| Session reflects a change in the user's access, page state or sign-in | ≤ 60 s (target: seconds, via push) |
| Session whose access cannot be verified | read-only at 45 s, closed at 55 s |
| Presence removed after leave / lost connection | ≤ 30 s |
| Presence removed after access removal | immediately on detection |
| `embed_changed` after a source change | ≤ 5 s |
