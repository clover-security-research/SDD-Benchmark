# Contract: Live collaboration WebSocket (`apps/live`)

**Endpoint**: `wss://<host>{LIVE_BASE_PATH}/collaboration` (unchanged). The transport is the Hocuspocus 3 protocol (Yjs sync + awareness + stateless), multiplexed by document name.

## 1. Connection / authentication

| Parameter | Where | Rules |
|---|---|---|
| `documentName` | Hocuspocus document name | Page UUID. Must match `^[0-9a-f-]{36}$`, else refused. |
| `documentType` | query | `project_page` (members) or `published_page` (portal guests). Any other value is refused (`AUTH_INVALID_DOCUMENT_TYPE`). |
| `workspaceSlug` | query | Required for `project_page`. |
| `anchor` | query | Required for `published_page`. |
| `token` | Hocuspocus token | JSON `{id, cookie?}`. The `id` must equal `/api/users/me/`.id. Not used for `published_page`. |

**Server checks (FR-003)**. All of these run on every connection, including reconnects:

1. Session is valid (`/api/users/me/`).
2. `GET /api/workspaces/{slug}/pages/{id}/live-access/?action=view` (members) or `GET /api/public/anchor/{anchor}/pages/live-access/` (guests). See [rest-api.md](./rest-api.md).
3. On success, the server sets `context.projectId` from the response, sets `connection.readOnly = read_only` (guests are always read-only), sets `context.profile` from `/users/me` (`id, display_name, avatar_url`), and sets `audience`.

**Refusal**: Hocuspocus authentication failure, with reason `"Page access denied"` for every case: page missing, wrong workspace or project, or no access. The client cannot tell those cases apart.

## 2. Close codes (extends `apps/live/src/types/admin-commands.ts::CloseCode`)

| Code | Name | When | Client behavior |
|---|---|---|---|
| 1007 | INVALID_DATA | Malformed message | Reconnect with backoff. If it repeats, `sync_failed`. |
| 1009 | MESSAGE_TOO_BIG | Frame > `LIVE_MAX_MESSAGE_BYTES` (2 MiB) | Split the queued diff and retry once. Otherwise quarantine with `too_large`. |
| 4001 | DOCUMENT_TOO_LARGE | Would exceed `LIVE_MAX_DOCUMENT_BYTES` (10 MiB) | Quarantine with `too_large`. Show a message. |
| 4004 | ACCESS_REVOKED | Re-validation or event shows no read access | Quarantine unsynced edits (`access_lost`). Show the "access changed" message (FR-006). Do not reconnect. |
| 4005 | SESSION_EXPIRED | 401 or user mismatch on re-validation | Keep IndexedDB. Prompt sign-in. Reconnect after login. |
| 4006 | RATE_LIMITED | Flood persisted after `coedit.throttled` | Reconnect after 10 s. Unsynced edits stay queued. |
| 4000/4002/4003 | existing | unchanged | unchanged |

## 3. Message enforcement (server)

| Inbound message | Member, `edit` | Member, `read` | Guest |
|---|---|---|---|
| Sync step 1 | ✔ | ✔ | ✔ |
| Sync step 2 / Update | applied, broadcast, logged for store | **dropped**, followed by `coedit.edit_rejected` (FR-004) | dropped |
| Awareness | sanitized (§5), applied | sanitized, applied (viewers have cursors) | **dropped** |
| Stateless `coedit.restore` | forwarded to API with the user's cookie (§4) | refused: `coedit.restore_result{ok:false, reason:"forbidden"}` | ignored |
| Other stateless (existing page events) | broadcast | not broadcast (existing) | ignored |

All inbound messages are subject to the size limit (1009), the page size limit (4001), and the rate limit (`coedit.throttled`, then 4006).

Outbound **Awareness frames are never sent to guest connections** (FR-018).

## 4. Stateless messages (JSON strings, `type` namespaced `coedit.*`)

### Server → client

```ts
type CoeditServerMessage =
  | { type: "coedit.access_changed"; level: "edit" | "read"; reason: "role_changed" | "page_locked" | "page_archived" | "page_private" | "revalidated" }
  | { type: "coedit.edit_rejected"; reason: "read_only" | "stale_access" | "throttled" }
  | { type: "coedit.throttled"; retry_after_ms: number }
  | { type: "coedit.presence_snapshot"; recent: Array<{ user: { id: string; name: string; avatar: string | null; color: string }; left_at: string }> } // last 10 min, sent on join
  | { type: "coedit.viewers"; count: number }            // guests: total viewers; members: guest_count
  | { type: "coedit.restored"; version_id: string; actor: { id: string; name: string } }
  | { type: "coedit.restore_result"; request_id: string; ok: true; pre_restore_version_id: string }
  | { type: "coedit.restore_result"; request_id: string; ok: false; reason: "forbidden" | "not_found" | "page_locked" | "page_archived" | "error" }
  | { type: "force_close"; reason: string; code: number; message?: string; timestamp?: string }; // existing
```

Before closing with 4004 or 4005, the server sends `force_close` with reason `access_revoked` or `session_expired`.

### Client → server

```ts
type CoeditClientMessage =
  | { type: "coedit.restore"; version_id: string; request_id: string }; // version_id UUID; ≤ 1 in flight per connection
```

## 5. Awareness state (after server sanitization)

```ts
type CoeditAwarenessState = {
  user: { id: string; name: string; avatar: string | null; color: string }; // ALWAYS server-written
  cursor?: { anchor: unknown; head: unknown } | null; // y-prosemirror relative positions, opaque
  section?: string; // ≤ 200 chars
};
```

- Unknown keys are removed.
- Never present: email, cookie, or any contact field (FR-017).
- An awareness clientID that is claimed by a second connection is ignored for that second connection.
- States are removed 30 s after the last heartbeat, or when the connection closes (FR-020).

## 6. Offline replay semantics (client contract)

1. The client reconnects and authenticates (§1). It **must not** send updates before `authenticated`.
2. If `authenticated` arrives and the connection is not read-only, the provider sends SyncStep1 and the server's SyncStep2 merges, so Yjs idempotency applies (FR-014).
3. If the connection is read-only (`coedit.edit_rejected` or `access_changed{level:"read"}`), or the server closes with 4004 or 4001, the client quarantines its local diff (see [data-model.md §4](../data-model.md)) and reloads the server state.
4. There is no age-based rejection anywhere (FR-012).
