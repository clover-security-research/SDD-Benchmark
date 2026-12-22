# Contract: Live collaboration WebSocket (`apps/live`, `/collaboration`)

This contract keeps the Hocuspocus v3 wire protocol (Yjs sync, awareness, stateless messages) and adds the Plane-specific rules below. Each rule applies only when its phase is listed in the connection's `coeditPhases`. With every phase off, behaviour is unchanged from today.

## Connection

`ws(s)://{LIVE_BASE_URL}{LIVE_BASE_PATH}collaboration?documentType=project_page&workspaceSlug={slug}[&lastSyncedSeq={n}]`

- `documentName` is the page UUID.
- `token` is the JSON `{id, cookie?}`, as today. The cookie header is preferred.
- `lastSyncedSeq` is a new, optional non-negative integer that the client sends when it has unsynced local edits (`offline` phase).

**Server checks at connect (every connect and every reconnect, FR-003/FR-007):**
1. `/api/users/me/` must succeed with the cookie, and its `id` must equal `token.id`.
2. `GET /api/workspaces/{slug}/pages/{id}/live-access/?action=view` must return 200 (see [rest-api.md](./rest-api.md#live-access-extended)).
3. `connection.readOnly = response.read_only`. With the flag on, `read_only` is also true for locked or archived pages.
4. If `lastSyncedSeq` is present, the `offline` phase is on, and `response.last_synced_at(lastSyncedSeq)` is null or more than 30 days old, the connection is marked `staleOffline` and the server sends `manual_merge_required`.

## Client → server rules

| Message | Rule | Violation outcome |
|---|---|---|
| Any frame | ≤ `COEDIT_MAX_MESSAGE_BYTES` (2 MiB) | Close `4013 MESSAGE_TOO_LARGE` |
| Any frame | Token bucket of 60/s, burst 300 | Close `4029 RATE_LIMITED` |
| Sync step 2 / Update | The connection must be editable and not `staleOffline` | The message is dropped and never applied or relayed. `edit_refused` is audited. After 20 strikes, close `4003 SECURITY_VIOLATION`. |
| Awareness | Exactly one clientID per connection, keys ⊆ `{cursor, selection, section}`, ≤ 4 KiB, `section` ≤ 120 chars | Close `4003` |
| Stateless (client) | Only `{"type":"ping"}` and `{"type":"request_presence_snapshot"}` are accepted | Ignored |

## Server → client stateless messages (JSON strings)

| `type` | Payload | Phase | When |
|---|---|---|---|
| `persisted` | `{seq: number, version: string}` | multiwriter | After each successful durable store. `version` is the signed catch-up token. |
| `access_changed` | `{access: "edit"\|"view"\|"none", reason: "permission"\|"locked"\|"archived"\|"session"\|"deleted"\|"moved", reconnect: boolean}` | multiwriter | On downgrade (`reconnect:false`) or a possible upgrade (`reconnect:true`). It is followed by a close when `access:"none"`. |
| `manual_merge_required` | `{reason: "offline_too_old"\|"history_compacted"}` | offline | The connection is `staleOffline`. Local edits were not applied. |
| `presence_identities` | `{participants: [{client_id, user_id, display_name, avatar_url, color}]}` | presence | On join and leave. Never includes email. |
| `presence_snapshot` | `{participants: [...], activity: [{user_id, kind:"join"\|"leave"\|"edit", section?, at}]}` | presence | After auth, and on `request_presence_snapshot`. Activity covers ≤ 10 min. |
| `embed_invalidate` | `{entity_type: "page"\|"work_item", entity_id}` | embeds | A referenced entity changed. Carries **no content**, so the client refetches through the resolver. |
| `restored` | `{version_id, restored_by: {user_id, display_name}}` | versions | After a restore is applied. |
| `force_close`, `error` | Existing | — | Unchanged. |

## Close codes (added to `CloseCode`)

| Code | Name | Client behaviour |
|---|---|---|
| 4000–4003 | Existing | Unchanged |
| 4010 | `ACCESS_REVOKED` | Stop reconnecting. Keep local unsynced edits and show the "access lost" banner. |
| 4011 | `SESSION_INVALID` | Redirect to sign-in. Local data is cleared on logout. |
| 4013 | `MESSAGE_TOO_LARGE` | Split pending edits into batches of ≤ 1 MiB and reconnect. |
| 4029 | `RATE_LIMITED` | Back off (exponential, at least 2 s) and reconnect. |

## Timing guarantees

- Accepted edits are relayed to other participants on every node through the Redis extension, with p95 under 1 s (SC-001).
- Revocation takes effect within 30 s after the access-changing commit (event-driven, with a periodic re-validation every ≤ 60 s as the backstop).
- `persisted` is sent at most 5 s after the last edit (debounce 2 s, maximum 5 s).
