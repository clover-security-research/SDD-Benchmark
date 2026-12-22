# Contract: Live Server Protocol (`apps/live`, Hocuspocus 3.4.4)

This covers the realtime client↔server protocol and live's HTTP endpoints. The transport is unchanged: Hocuspocus WebSocket at `{LIVE_BASE_URL}{LIVE_BASE_PATH}/collaboration` (the existing `CollaborationController`).

---

## 1. Connection

**Request** (existing):
- Hocuspocus `token`: JSON `{"id": userId, "cookie": "..."}`
- query parameters `documentType=project_page` and `workspaceSlug={slug}`
- document name = page UUID

**New optional query param**: `clientCapabilities=coedit-v1`. With it, the client advertises that it understands the stateless messages in §3. Older clients without it receive no coedit-specific stateless messages, but still get all the server-side enforcement.

**Server checks on connect**:
1. Authentication: `/api/users/me/` cookie check (existing).
2. Authorization: `live-access?action=view` (existing). This sets `readOnly`, `coedit_features` and roster identity.
3. If the access is read-only and the client advertised `coedit-v1`, the server sends `coedit.access_changed {access:"read"}` right away. When the client has pending offline changes, this is also how it learns its resync was rejected (§3).

---

## 2. Close codes

Close codes 4000–4003 exist today. The client must treat **4000–4099** as forced closes, which means changing `isForcedCloseCode` in `packages/editor/src/hooks/use-yjs-setup.ts`.

| Code | Name | When | Client behavior |
|------|------|------|-----------------|
| 4000–4003 | existing | existing | existing |
| 4005 | `ACCESS_REVOKED` | re-validation returned 404/401, user deactivated/signed out, page deleted/archived | stop reconnecting; keep local data; show reason |
| 4006 | `MESSAGE_REJECTED` | malformed, oversize or schema-violating message | stop; show "Your last change could not be applied"; offer reload |
| 4007 | `RATE_LIMITED` | over-limit for ≥10 s | back off ≥30 s, then reconnect |

---

## 3. Stateless messages

Each message is a JSON string sent via `sendStateless` or `broadcastStateless`. The `type` field is namespaced `coedit.*`. Clients must ignore unknown types.

### Server → client

| `type` | Payload | Notes |
|--------|---------|-------|
| `coedit.access_changed` | `{access: "read"\|"edit"\|"none", reason: "role_changed"\|"removed"\|"page_deleted"\|"page_archived"\|"account_inactive"\|"signed_out"\|"access_changed", message}` | Sent before a downgrade or close (FR-004). |
| `coedit.sync_rejected` | `{reason: "no_edit_access", message}` | Sent after a read-only reconnect if the client sent a doc update that was dropped (FR-024). |
| `coedit.roster` | `{participants: [{clientId:number, userId, displayName, avatarUrl, color}], full: boolean}` | Identity map for presence (FR-030/031). Never contains email. `full:true` on join; deltas otherwise. |
| `coedit.roster_leave` | `{clientIds:number[]}` | |
| `coedit.restored` | `{versionId, versionSavedAt, byDisplayName}` | US4-AS3 notification. |
| `coedit.embed.changed` | `{entityType, entityId}` | Only for refs this connection is allowed to watch. |
| `coedit.throttled` | `{retryAfterMs}` | A message was dropped by the rate limit. |
| existing `force_close` and `DocumentCollaborativeEvents` | unchanged | |

### Client → server

| `type` | Payload | Server behavior |
|--------|---------|-----------------|
| `coedit.embed.watch` | `{refs: [{entityType, entityId}]}` (≤50) | Verifies each ref via `/coedit/embeds/resolve/` with this connection's cookie. Watches only `ok` refs, and replaces this connection's previous watch set. |
| existing `DocumentCollaborativeEvents` | unchanged (ignored for read-only, existing) | |

Unknown or invalid client stateless messages are ignored. A message over 4 KiB → close 4006.

---

## 4. Awareness payload schema (enforced server-side)

```ts
type CoeditAwarenessState = {
  v: 1;
  cursor?: { type: Uint8Array | number[]; tname?: string; item?: unknown; assoc?: number }; // Y.RelativePosition JSON
  selection?: { anchor: RelPos; head: RelPos };
  section?: string; // ≤ 64 chars, block id
};
```
- Any other top-level key → rejected.
- A JSON encoding over 4 KiB → rejected.
- An awareness clientID already owned by another connection → update dropped (not applied).
- `null` state (leave) is allowed.
- Clients render a cursor only when `clientId ∈ roster`.

---

## 5. Message limits (defaults, env-overridable)

| Message | Max size | Rate (refill/s, burst) |
|---------|----------|------------------------|
| Yjs update | 512 KiB | 60, 240; plus 1 MiB/s bytes |
| Yjs SyncStep2 | 8 MiB | counted against the byte bucket only |
| Awareness | 4 KiB | 20, 40 |
| Stateless | 4 KiB | 10, 20 |

**Env names**: `COEDIT_MAX_UPDATE_BYTES`, `COEDIT_MAX_SYNC_BYTES`, `COEDIT_MAX_AWARENESS_BYTES`, `COEDIT_UPDATE_RATE`, `COEDIT_UPDATE_BURST`, `COEDIT_BYTE_RATE`, `COEDIT_AWARENESS_RATE`, `COEDIT_REVALIDATE_INTERVAL_MS` (default 45000, max 55000).

---

## 6. Admin pub/sub command (Django → all live nodes)

On the existing channel `hocuspocus:admin`:

```json
{ "command": "revalidate",
  "scope": "user" | "page" | "project" | "workspace",
  "ids": ["uuid", "..."],
  "reason": "role_changed" | "removed" | "page_deleted" | "page_archived" | "account_inactive" | "signed_out" | "access_changed",
  "originServer": "django", "timestamp": "iso" }
```

Each node re-validates every local connection whose `userId`, `documentName`, `projectId` or `workspaceSlug`→workspace id matches, within 1 s. Validation is in `isRevalidateCommand()`, and invalid payloads are ignored. The payload carries ids only and no content.

`AdminCommand` gains `REVALIDATE = "revalidate"`.

---

## 7. Live HTTP endpoints

### 7.1 PDF export (existing, extended): `POST {LIVE_BASE_PATH}/pdf-export/`

Auth is the user cookie (existing). The body is the existing `PdfExportRequestBody` plus:
```ts
templateId?: string /* uuid */;
audience?: "member" | "public";   // "public" only accepted with live-server-secret-key (portal proxy)
anchor?: string;                  // required when audience === "public"
```
**Responses**:
- `200 application/pdf` (existing).
- New error mappings:
  - `404 {message}`: page or template not readable (via export-context);
  - `413 {message:"Export exceeds the maximum size of 100 MB"}`;
  - `422 {message:"Export exceeds the limit of 200 images"}`. The excess images are *not* fatal by default; they become placeholders. 422 is used only when the cap is hit before layout and `strictLimits` is set;
  - `503 {message:"Export service busy, please retry"}`;
  - `504 {message:"Export took longer than 60 seconds"}`.

### 7.2 Template preview (new): `POST {LIVE_BASE_PATH}/pdf-export/template-preview`
Body `{workspaceSlug, templateId}`, user cookie. The caller must be ADMIN (enforced via export-context `purpose=preview`). It renders a built-in sample document and returns `200 application/pdf`.

### 7.3 Restore (new, internal): `POST {LIVE_BASE_PATH}/internal/coedit/pages/{pageId}/restore`
- **Auth**: `live-server-secret-key` header (existing `requireSecretKey`).
- **Body**:
```json
{ "workspaceSlug": "…", "projectId": "uuid", "versionId": "uuid",
  "versionBinary": "<base64 Yjs state of the version>",
  "restoredBy": { "id": "uuid", "displayName": "Ada" } }
```
- **Response**: `200 {"seq": 1250, "preRestoreSeq": 1249}`. Errors: `409` if the page is not loadable, `500` on failure (no partial apply, since the change is one transaction).
- The pre-restore version is created by Django *before* this call, from the latest stored snapshot plus the WAL flush, which live performs on request through a `flush` call to §7.4 first.

### 7.4 Flush (new, internal): `POST {LIVE_BASE_PATH}/internal/coedit/pages/{pageId}/flush`
- Same auth as §7.3.
- Forces an immediate store and WAL→Django flush. Returns `200 {"version": n}`.
