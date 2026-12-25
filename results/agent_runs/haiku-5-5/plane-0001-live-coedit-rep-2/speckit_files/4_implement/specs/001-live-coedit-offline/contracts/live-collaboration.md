# Contract: Live Collaboration Socket

**Covers**: FR-001..FR-006, FR-010..FR-016, FR-020, FR-034, SC-005, SC-010
**Server**: `apps/live` (Hocuspocus), extending the existing `collaboration` controller and `lib/auth.ts`
**Related**: [page-versions.md](./page-versions.md), [page-changes.md](./page-changes.md)

## Connection

The existing socket path is unchanged. The client connects to the live server's collaboration route with the same parameters as today:

| Parameter | Value | Notes |
|-----------|-------|-------|
| `documentType` | `project_page` | Only user document type accepted (`USER_DOCUMENT_TYPES`) |
| `workspaceSlug` | workspace slug | Used for the access call |
| document name | page id (UUID) | |
| token | JSON `{id, cookie}` | Existing; the cookie is the user's session |

On connect, `onAuthenticate` calls `PageLiveAccessEndpoint` (`?action=view`). The result sets `connectionConfig.readOnly`:

- `read_only: false` → edit session. Counts toward the 25-editor limit (spec Assumptions).
- `read_only: true` → read-only session (guest, or a user whose only link is read-only).
- 404 → connection refused with `AUTH_PAGE_ACCESS_DENIED`. No content is returned (FR-005, SC-010).

### Edit capacity

If the page already has 25 edit sessions, a new connection that would be an editor is opened read-only and receives a `coedit.write-refused` message with `reason: "edit_capacity"` (spec Edge Cases). No connection is refused for capacity alone.

## Close codes

| Code | Name | When |
|------|------|------|
| 4000–4003 | existing | Unchanged (forced close, document too large, etc.) |
| **4004** | `ACCESS_REVOKED` (new) | Read access lost during the session (R-002). Client must not auto-reconnect as edit; reconnect is allowed only after a fresh `view` check. |

## Access revalidation (R-002)

- Every 30 s per connection, the live server calls `GET /api/workspaces/{slug}/pages/{pageId}/live-access/?action=view` and `?action=edit` (existing `PageLiveAccessEndpoint`, route `page-live-access` in `apps/api/plane/app/urls/page.py`; client call in `apps/live/src/services/user.service.ts` `getPageAccess`).
- `edit` lost: `connection.readOnly = true`. The server sends `coedit.write-refused` with `reason: "access_revoked"` on the next rejected write. Edits are refused within one interval (≤60 s, FR-004).
- `read` lost (or 404, or 401): close with `4004`.
- Two consecutive failed checks: treated as revoked for edit (fail closed); read is kept until 60 s of failures, then closed.

## Awareness (presence) — FR-011..FR-016

Client-set awareness fields (allow-list). Any other key is dropped by the server before relay; a client that sends a disallowed key is logged and its update refused:

```text
{
  "userId": "<uuid>",          // for de-duplication only; never shown to guests
  "name": "<display name>",
  "avatarUrl": "<url or null>",
  "color": "<hex>",
  "cursor": { "anchor": <int>, "head": <int> } | null,
  "selection": ... | null,
  "sectionId": "<heading id or null>"
}
```

Forbidden keys (dropped and logged): `email`, `phone`, `contact*`, any key not in the list above.

Relay rules:
- Edit and read-only (member) sessions receive awareness from other member sessions (FR-013).
- Guest sessions receive no awareness relay. They receive `coedit.viewer-count` (count of other connected sessions) only (FR-014).
- A session's awareness is removed on close, and at the latest 30 s after its last heartbeat (FR-016).

## Stateless messages (server → client)

Sent with `connection.sendStateless` (or the `broadcastStateless` equivalent). All payloads are JSON.

| Type | Payload | When |
|------|---------|------|
| `coedit.presence` | `{ participants: [...] }` (allow-listed fields only) | On join (SC-008: within 2 s) and on change |
| `coedit.viewer-count` | `{ count: <int> }` | Guest sessions, on change |
| `coedit.activity` | `{ entries: [{actorId, displayName, type, sectionId, at}] }` (≤200, last 30 min) | On join (FR-015) and on new entries |
| `coedit.write-refused` | `{ reason: "read_only" \| "access_revoked" \| "edit_capacity", message }` | A write is dropped (FR-002, FR-020) |
| `coedit.restore` | `{ status: "applied" \| "failed", restoreVersionId, changeSeq }` | After a restore transaction (FR-034, FR-037) |
| `coedit.page-unavailable` | `{ reason: "archived" \| "deleted" }` | Page archived or deleted during a session (Edge Cases) |

## Restore transaction (R-008)

Triggered by an API call (`contracts/page-versions.md`, `POST …/restore/`), not by the socket. The live server:

1. Loads the document (existing `fetch`) if it is not held.
2. Builds the restored state on a copy of the document: the copy's `Y.XmlFragment("default")` content is replaced in one `doc.transact(...)` with the target's nodes (no text diff, R-008). Nothing live has changed yet.
3. Persists the copy through `storeDocument` (existing). A failure here stops the restore with nothing applied.
4. Applies the difference between the copy and the pre-restore state to the live document in one `doc.transact(...)`. Typing that reached the server meanwhile is merged by Yjs (FR-034). Hocuspocus then broadcasts it to all sessions.
5. Records a `PageChange` with `kind="restore"`, `author` = the requester. Its `seq` is the `changeSeq`. If this record fails after the content is stored, the restore still counts as `applied`, `changeSeq` is `null`, and the failure is logged.
6. Sends `coedit.restore` with `status: "applied"` to all sessions. On any failure before step 4, nothing is stored or applied, and `status: "failed"` is sent (FR-037).

### Restore endpoint (internal, used by the API)

`POST {LIVE_URL}/restore/` (`LIVE_URL` is `LIVE_BASE_URL` plus `LIVE_BASE_PATH`, as for `convert-document`). Registered only when `FEATURE_COEDIT=1`; otherwise the route does not exist (404).

Request headers:

- `live-server-secret-key: <LIVE_SERVER_SECRET_KEY>` (`requireSecretKey`). Missing or wrong: 401 `{ "error": "Unauthorized", "status": 401 }`.
- `Cookie: <the requester's session cookie>`. The page is loaded and the change is recorded as the requester, so Django checks the requester's edit access. Missing: 401 `{ "message": "Authentication required", "code": "authentication_required" }`.
- `Content-Type: application/json`. The body limit is 10 MB.

Request body:

```json
{
  "pageId": "<uuid>",
  "workspaceSlug": "<slug>",
  "projectId": "<uuid>",
  "restoreVersionId": "<uuid> or null",
  "targetBinary": "<base64 of the version's description_binary>",
  "requesterId": "<uuid>",
  "requesterDisplayName": "<string, max 255>"
}
```

- `restoreVersionId` is the id of the `PageVersion(trigger=restore)` the API creates for this restore. The API should generate it before the call, so the sessions receive it. It may be `null` or omitted.
- `targetBinary` is decoded to the Yjs update that the page store uses.
- `pageId`, `workspaceSlug` and `projectId` are the expected page and project. A page that is not in that project fails the page load.

Responses:

- 200 `{ "status": "applied", "restoreVersionId": "<uuid> or null", "changeSeq": <number> or null }`.
- 409 `{ "status": "failed", "restoreVersionId": "<uuid> or null", "changeSeq": null, "code": "restore_failed" }`. Nothing was stored or applied.
- 400 `{ "message": "Invalid request body", "code": "invalid_request", "context": { "validationErrors": [...] } }`.
- 500 `{ "status": "failed", "restoreVersionId": ..., "changeSeq": null, "code": "internal_error" }`. Treat it as a failure.

The API maps these as in `contracts/page-versions.md`: 200 to applied, 409 to `restore_partial_refused`, and a timeout (10 s), a network error or a 5xx to `live_unavailable` (503).

Stateless message sent to the page's sessions (flat JSON, step 6): `{ "type": "coedit.restore", "status": "applied" | "failed", "restoreVersionId": "<uuid> or null", "changeSeq": <number> or null }`.

## Errors

- A read-only session that sends a write receives `coedit.write-refused` and the write is not applied. Its local copy is unchanged (FR-002, Acceptance Scenario 5 of US1).
- Document too large: existing behavior (`content_too_large`, forced close).

## Tests (per AGENTS.md)

- `apps/live/tests/lib/coedit/awareness-allowlist.test.ts`: forbidden keys dropped; guest receives no awareness.
- `apps/live/tests/lib/coedit/revalidation.test.ts`: edit loss → read-only within one interval; read loss → close 4004; API outage → fail closed.
- `apps/live/tests/integration/coedit-readonly.test.ts`: read-only write not persisted; read-only users see live changes (US1 scenario 4).
