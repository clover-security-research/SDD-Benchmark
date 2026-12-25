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
2. Applies the target version's Yjs state as one `doc.transact(...)`, computed against the current state, so concurrent typing is merged (FR-034).
3. Persists through `storeDocument` (existing) and records a `PageChange` with `kind="restore"`.
4. Sends `coedit.restore` with `status: "applied"` to all sessions. On any failure, nothing is stored and `status: "failed"` is sent (FR-037).

## Errors

- A read-only session that sends a write receives `coedit.write-refused` and the write is not applied. Its local copy is unchanged (FR-002, Acceptance Scenario 5 of US1).
- Document too large: existing behavior (`content_too_large`, forced close).

## Tests (per AGENTS.md)

- `apps/live/tests/lib/coedit/awareness-allowlist.test.ts`: forbidden keys dropped; guest receives no awareness.
- `apps/live/tests/lib/coedit/revalidation.test.ts`: edit loss → read-only within one interval; read loss → close 4004; API outage → fail closed.
- `apps/live/tests/integration/coedit-readonly.test.ts`: read-only write not persisted; read-only users see live changes (US1 scenario 4).
