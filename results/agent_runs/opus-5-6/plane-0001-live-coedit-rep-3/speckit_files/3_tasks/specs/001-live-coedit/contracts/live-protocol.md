# Contract: Live connection

Hocuspocus 3.4 protocol over WebSocket at `{LIVE_BASE_PATH}/collaboration`, with the additions below. Applies to co-edit documents only.

## Connecting

- Query: `documentType=coedit_page`, `workspaceSlug`. Anything else, including credentials, is refused.
- Document name: `coedit:{pageId}`. One per socket.
- Auth message token, JSON:

```json
{ "device_id": "uuid", "schema_version": 2, "client": "web/1.6.0", "cookie": "native clients only" }
```

The account comes from the session. A claimed user id is ignored.

| Refusal reason | Meaning | Client action |
|---|---|---|
| `not-available` | No access, no such page, bad session, bad origin | Remove the stored copy, keep own unsynced text |
| `client-outdated` | Schema version too old | Ask to reload |
| `mode-changed` | Feature is off for this page | Reload the page state |
| `limit-reached` | Too many connections | Show message, retry later |
| `try-later` | Access could not be checked | Keep working locally, retry with backoff |

`not-available` never says which case applies. Because an expired login also gives this reason, the client confirms its login with `/api/users/me/` first, and keeps local data if the login has expired.

## Client messages

| Type | Accepted | Handling |
|---|---|---|
| Sync, SyncReply | yes | Updates need `edit`, a valid lease and passing validation |
| Awareness | yes | Rewritten |
| QueryAwareness, Auth, Close | yes | |
| Stateless | yes | JSON from the table below, up to 16 KiB |
| BroadcastStateless, SyncStatus, others | no | Connection closed with `4003` |

**Update validation**: decodes as Yjs, touches only the `default` and `title` roots, has no missing dependency after reading the log, and is within size limits. A refused update gets `SyncStatus(false)` and a `change_refused` message.

**Acknowledgement**: `SyncStatus(true)` means the change is committed to the change log.

**First sync**: if the client's first sync contains changes the server lacks, the 30-day rule is applied before they are accepted. Accepted ones are recorded with source `offline`.

## Awareness state sent to participants

```json
{
  "user": { "id": "uuid", "name": "Display name", "avatar_url": "/api/assets/…", "color": "#hex" },
  "cursor": { "anchor": {}, "head": {} },
  "section_id": "block id or null"
}
```

`user` is set by the server. Other keys are removed.

## Stateless messages

Client to server:

| `type` | Fields |
|---|---|
| `embed_subscribe` | `refs: [{entity_name, entity_identifier}]`, up to 100, replaces the previous list |
| `consistency` | `state_vector_hash`, `content_hash` |

Server to client:

| `type` | Fields | Notes |
|---|---|---|
| `session` | `connection_id`, `access`, `reason`, `limits`, `page_size` | After connecting |
| `access_changed` | `access`, `reason`: `role`, `locked`, `archived`, `null` | Editor switches in place |
| `change_refused` | `code`: `read_only`, `locked`, `archived`, `page_full`, `invalid`, `review_required` | Client moves pending changes to recovery and reloads the document |
| `page_size` | `bytes`, `limit` | From 90% |
| `recent_activity` | `users: [{id, name, avatar_url, last_active_at}]` | Up to 10 minutes |
| `visitors` | `count` | |
| `embed_changed` | `entity_name`, `entity_identifier` | Only for authorized subscriptions. No reason given |
| `restored` | `version_id`, `by` | For the notice. Content arrives as a normal update |
| `closing` | `code` | Sent before closing |

Unauthorized subscriptions get no message and no error.

## Close codes

| Code | Meaning | Client |
|---|---|---|
| 4001 | Page too large | Existing meaning |
| 4003 | Protocol or policy violation | Stop |
| 4010 | Access could not be confirmed for 60 s | Keep local edits, retry |
| 4011 | Access lost | As `not-available` |
| 4012 | Feature mode changed | Reload page state |
| 4013 | Rate limit | Retry with backoff |

## Offline changes over HTTP (live server)

Both need the session cookie and an allowed `Origin`, and apply the same access rules.

### `POST {LIVE_BASE_PATH}/pages/{pageId}/resync/check`

Request: `{ "workspace_slug", "device_id", "account_id" }`

Response `200`: `{ "decision": "merge" | "review" | "refused", "reason": null | "read_only" | "locked" | "archived", "head_seq": 42 }`

`404` for no access or no such page. `409 ACCOUNT_MISMATCH` if `account_id` is not the signed-in account.

### `POST {LIVE_BASE_PATH}/pages/{pageId}/resync/parts`

```json
{
  "workspace_slug": "acme", "device_id": "uuid", "account_id": "uuid",
  "queue_id": "uuid", "part_index": 0, "is_last": false,
  "reviewed": false, "updates": ["base64"]
}
```

- Idempotency key: `{user_id}:{queue_id}:{part_index}`. Repeating a part returns the original result.
- Access and page state are checked for every part.
- `reviewed: true` is required when the decision is `review`.
- `200`: `{ "accepted_through": 0, "head_seq": 57, "targets_removed_content": false }`
- `409`: `REVIEW_REQUIRED`, `LOCKED`, `ARCHIVED`, `READ_ONLY`, `ACCOUNT_MISMATCH`. `413 PAGE_FULL`. `422 INVALID`. `404` as above. `503` if access could not be checked.
- Parts already accepted stay applied if a later part is refused. The client keeps the rest for recovery.
