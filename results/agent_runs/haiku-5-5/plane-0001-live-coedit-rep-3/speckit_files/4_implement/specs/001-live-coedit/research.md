# Research: Live Co-edit (Real-time Collaborative Editing & Offline Sync)

**Feature**: `001-live-coedit` | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

This file resolves every open technical choice in the plan. Each entry gives the decision, the rationale, and the alternatives considered. Findings are grounded in the repository as it is on branch `001-live-coedit`; file references are project-relative.

## Repository findings that shape the decisions

| Area | What exists today | Gap against the spec |
|------|-------------------|----------------------|
| Realtime transport and merge | `apps/live` runs Hocuspocus 3.4.4 over Yjs with a Redis extension (`apps/live/src/hocuspocus.ts`, `apps/live/src/extensions/redis.ts`). `packages/editor` uses `@hocuspocus/provider` and `y-indexeddb` (`packages/editor/src/hooks/use-yjs-setup.ts`). | None for merge (CRDT). Multi-writer editing exists in principle; the spec's "single-writer coarse locking" claim should be verified in the web app before tasks are cut. |
| Access check | `apps/live/src/lib/auth.ts` calls `GET .../pages/{page_id}/access/?action=view|edit` (`apps/api/plane/app/views/page/live.py`) once per connection, using the user's own cookie. Rules mirror `ProjectPagePermission`. | No periodic re-check (FR-010). No per-edit check is needed (FR-006). |
| Offline | Local IndexedDB persistence through `y-indexeddb` in the editor. | No record of which local updates the server has acknowledged, no "changes waiting to sync" indicator, no access-rejection path for queued edits (FR-012–FR-014). |
| Versions | `PageVersion` model, `apps/api/plane/bgtasks/page_version_task.py` (coalesces per user within 600 s, keeps 20), `apps/api/plane/app/views/page/version.py` (list and retrieve only). | No restore endpoint (only `urls/page.py` lines 63-70 for list and detail). Retention is 20 versions, and `apps/api/plane/bgtasks/cleanup_task.py` deletes anything beyond 20: this conflicts with FR-026 (at least 1 year). Recording cadence differs from FR-022. |
| Embeds | `packages/editor/src/extensions/work-item-embed/` is an atom TipTap node with a reference only, and `apps/live` has no resolver. | No page embed node, no resolution, no cycle or depth handling, no per-source access decision (FR-008, FR-017–FR-021). |
| Presence | Yjs awareness is used through the Hocuspocus provider. | Awareness payloads are client-supplied, so the server must control the display fields. No activity history (FR-016). |
| Export | `apps/live/src/services/pdf-export/` and `apps/live/src/lib/pdf/` (react-pdf) with image fetching via `withTimeoutAndRetry`, a `sharp` dependency, and `apps/live/src/schema/pdf-export.ts`. | No embed resolution in export, no template system, no image resize policy, no missing-image report field, no end-to-end deadline. |
| Feature flags | No feature-flag mechanism in the repo. `apps/api/plane/settings/common.py` uses plain environment variables. | Per-environment and per-workspace gating (FR-039) does not exist. |
| Guest access | `ROLE.GUEST` is handled in `apps/api/plane/app/permissions/page.py` and `live.py`. | Guest presence and read-only behaviour need the server-side awareness override (FR-015, FR-009). |
| Grants | No `Grant` model or term in the code. The spec's "Grants access model" maps to `ProjectPagePermission`, `ProjectPage` links, `ProjectMember` roles, and `Page.access`. | Recorded as an assumption mismatch in the plan. |
| Constitution | `.specify/memory/constitution.md` is still the unfilled template. | No gates can be evaluated. |

## Decisions

### R1. Realtime engine: keep Hocuspocus and Yjs

- **Decision**: Keep Hocuspocus 3.4.4 and Yjs as the realtime engine and the merge layer. Yjs merges concurrent edits, so FR-002 and FR-003 are met by the CRDT without a user choice. Delete-versus-edit races converge the same way.
- **Rationale**: The repo already runs this stack in production, with Redis fan-out for multiple instances. Replacing it would not meet FR-001's one-second target more quickly, and it would break the existing single-writer path that must keep working when the flag is off (FR-039).
- **Alternatives considered**:
  - Operational transform on a custom server. Rejected: more code to own, and it does not match the existing editor.
  - A new CRDT library (Automerge). Rejected: the editor, the stored binary format (`description_binary`), and the PDF export already speak Yjs.

### R2. Multi-writer enablement and the flag (FR-039)

- **Decision**: Add two gates. An environment flag `LIVE_COEDIT_ENABLED` (default `0`) read by both `apps/api` and `apps/live`, plus a workspace-level boolean stored in a new `WorkspaceFeatureFlag` row keyed by feature name (`live_coedit`). A feature is on only when both are true. When it is off, the existing single-writer path runs unchanged.
- **Rationale**: The environment gate gives per-environment rollout. The workspace row gives per-workspace rollout without a deploy. Both gates are cheap to check at connection time, and the spec's rollback rule (pause without losing work) is met because the flag only changes the connection mode.
- **Alternatives considered**:
  - Environment variable only. Rejected: fails FR-039's per-workspace requirement.
  - A third-party flag service. Rejected: adds an external dependency and an outward-facing data flow for a feature that is not yet decided; no such dependency exists in the repo.

### R3. Access re-check every 5 minutes (FR-010, FR-006)

- **Decision**: Keep the connection-time check in `onAuthenticate` (`apps/live/src/lib/auth.ts`). Add a per-connection timer in `apps/live` that calls the same `PageLiveAccessEndpoint` with `action=view` every 4 minutes (a one-minute margin inside the 5-minute window). If the answer becomes `read_only: true`, set the connection read-only and send a stateless message `access_changed` with `{ reason: "downgraded" }`. If the answer is 404, close the connection and send `{ reason: "removed" }`. A timeout or 5xx is treated as "unknown", and the connection is kept only until the window expires, then closed.
- **Rationale**: This meets SC-006 (access removal stops edits within 5 minutes). Per-edit checks are not needed, so FR-006 holds. Four minutes leaves room for a slow check.
- **Alternatives considered**:
  - Per-edit checks. Rejected: violates FR-006's responsiveness intent.
  - A push revocation from Django to the live server over Redis. Recommended as a later improvement. It would cut revocation time to seconds, but it is not needed for the 5-minute requirement, and it adds a new cross-service contract.
#### R3a. Hocuspocus connection APIs (verified, T001)

Checked against the installed `@hocuspocus/server` 3.4.4 (`apps/live/node_modules/@hocuspocus/server/dist/hocuspocus-server.esm.js` and `dist/packages/server/src/Connection.d.ts`).

- **Per-connection read-only**: the public field `Connection.readOnly: boolean`, set in the constructor from `connectionConfig.readOnly` returned by `onAuthenticate`. Reach the instance through the `connection` property of the `connected` hook payload, or through `document.getConnections()`.
- **Can it change on an open session? Yes.** `MessageReceiver` reads `connection.readOnly` on each incoming Yjs update and on sync step 2 at apply time. Setting `connection.readOnly = true` refuses the next update with no reconnect. The refused update is answered with a sync status of `false` to that connection only, and nothing says why, so the `edit_refused` stateless message must be sent by our code (`connection.sendStateless(payload: string)`). Awareness messages are not gated by `readOnly`, so a read-only connection can still send presence.
- **Upgrading** (`readOnly = false`) also takes effect at the next update. The spec table never upgrades (200 with `read_only: false` means no change), so the code should only downgrade.
- **Close one connection**: `connection.close(event?: CloseEvent)`. It is a no-op if the connection is already removed. It removes the connection from the document, runs the `onClose` callbacks (which receive the event), and sends a CLOSE frame for that document only. The CLOSE frame carries only the reason text. The event code is not sent on the wire, and `close()` does not call `webSocket.close()`.
- **WebSocket close codes** (`4401`, `4403`, `4409`, `4503` in `contracts/realtime.md`): these need `connection.webSocket.close(code, reason)`. That closes every document multiplexed on the same socket (`ClientConnection.close` iterates all its document connections). Whether the web client shares one socket across pages is not verified. Until it is, use `connection.close()` for single-page close, which sends the reason but no numeric code.
- **Not suitable for single connections**: `Hocuspocus.closeConnections(documentName?)` closes every connection of a document with `ResetConnection`.

#### R3a result

- `readOnly` can be flipped on an open connection (`connection.readOnly = true`), and the next update is refused.
- A single connection is closed with `connection.close({ reason })`. The WebSocket close code needs `connection.webSocket.close(code, reason)`, which affects the whole socket.

### R4. Offline sync and waiting-changes state (FR-012–FR-014, US3)

- **Decision**: Keep `y-indexeddb` as the local store. Track the server-acknowledged state vector per page on the client: after each sync step, record the server's state vector. A local change is "waiting" when the local state vector is ahead of the acknowledged one (`Y.encodeStateVector` comparison). Show the count or the "changes waiting to sync" status in the editor header. On reconnect, Hocuspocus sends a sync step 1 and the server returns only the missing updates, so no custom wire format is needed.
- **Rationale**: Yjs state vectors are the native mechanism for "what has the other side not seen", so offline replay needs no new protocol. Using the acknowledged vector avoids inventing per-update acks.
- **Access rejected at sync (FR-014)**: On reconnect, if `onAuthenticate` refuses (404 or `read_only` denial for edit), the client keeps the IndexedDB updates, marks the page `blocked_by_access`, and shows the message. Nothing is applied to the server because the connection is refused, so FR-014 holds without a server-side replay filter. Export of the blocked edits is a follow-up (the spec allows "kept on the device for export or review").
- **Alternatives considered**:
  - A custom offline queue that replays edits as HTTP requests. Rejected: duplicates the merge logic and breaks the CRDT guarantee.
  - Dropping the state vector comparison and showing "offline" only. Rejected: fails FR-012's "show whether changes are waiting to sync".
- **Open risk**: The spec requires no maximum offline age (FR-013). Yjs handles old updates. Because the server may have compacted history, very old clients may need a full sync; this is what Yjs does by default, so no extra work is planned, but it must be covered by a test (SC-005).

#### R4a. Current single-writer path (verified, T003)

Plan Assumptions require that the flag-off path equals today's behaviour, so the current path was read from the source.

- `packages/editor/src/hooks/use-collaborative-editor.ts` has no single-writer lock and no edit gate. It binds TipTap `Collaboration` to `provider.document` for the `default` and `title` fields and takes `editable` as a prop. Concurrent edits merge through Yjs, so multi-writer editing already works for every writable connection.
- `packages/editor/src/hooks/use-yjs-setup.ts` creates one `HocuspocusProvider` per page (`name: docId`, token) and persists locally with `IndexeddbPersistence` from `y-indexeddb`. Close codes 4000–4003 count as a forced close and pause the provider. Other losses retry up to 3 times. `onAuthenticationFailed` moves the stage to `auth-failed`. The hook does not read the server's `readOnly` value and has no acknowledged-state-vector tracking, which matches the gap in R4.
- The editable decision is client-side. `apps/web/store/pages/project-page.ts` `isContentEditable` is true when the page is not archived, not locked, and the user is the owner or the page is public and the user's project role is at least MEMBER. It feeds `editable` at `apps/web/components/pages/editor/editor-body.tsx:278`.
- The server already sets `connectionConfig.readOnly` from the access endpoint's `read_only` (`apps/live/src/lib/auth.ts`, `authorizePage`), so a read-only connection is refused updates today.
- **Result**: the flag-off path is "Yjs merge on writable connections, server refusal on read-only connections, client `editable` from page state". The spec's "single-writer coarse locking" is not in the code (the assumption mismatch recorded in plan.md). Flag-off therefore needs no change to these hooks.

### R5. Presence, cursors, and the join history (FR-015, FR-016)

- **Decision**: Use Yjs awareness for cursor and selection. The server overwrites the `user` field of each awareness state with values from the authenticated context (`name`, `avatar`, and for guests a display name only). Email is never sent. Section is derived on the client from the heading the cursor sits under, and sent as part of the awareness state. Recent activity is a Redis list per page: `LPUSH` each join, leave, and presence event, then `LTRIM` to 200 and `EXPIRE` the key to 30 minutes after the last write. A joining client fetches the list through a stateless request.
- **Rationale**: Awareness is the existing cursor transport. Server-side override of the identity fields closes the gap that client-supplied awareness would otherwise leave (a guest or client could claim another name or send an email). Redis is already a dependency of `apps/live`, and a TTL plus trim meets the 30-minute and 200-event caps exactly.
- **Alternatives considered**:
  - In-memory history per process. Rejected: a joiner routed to another instance would see nothing.
  - A database table. Rejected: high write volume for data that expires in 30 minutes.
#### R5a. Server-side rewrite of awareness (verified, T002)

**Result: Hocuspocus 3.4.4 cannot rewrite awareness states before they are broadcast.** The "server overwrites `user`" decision above is not achievable as written. Checked in the same installed package as R3a.

- Order in the installed code. `MessageReceiver` (`MessageType.Awareness`) calls `applyAwarenessUpdate(document.awareness, …)`, which stores the client's parsed JSON state and emits the awareness `update` event. The Document's own listener (registered in the Document constructor) encodes the stored states and sends them to every connection. Only then does the `onAwarenessUpdate` hook fire, because its listener is registered later in `Hocuspocus.createDocument`. So `onAwarenessUpdate` runs after the broadcast and cannot change it.
- `beforeHandleMessage(connection, update)` runs before the message is applied, but its return value is ignored and the message is decoded from the original buffer, so it cannot replace the bytes. If it throws, `handleMessage` closes the connection.
- So the only control before the broadcast is to refuse the whole message by closing the connection. A silent per-field drop is not possible through public hooks.
- A post-broadcast correction (a server-authored awareness update for the client's `clientID` with a higher clock) is possible in principle but not recommended. The leak window has already opened, and the server's clock for that `clientID` would then be ahead of the client's own clock, so the client's later presence updates would be ignored.
- **Consequence**: the fallback in the task ("drop mismatched `user` fields") cannot be a silent drop. Options for the owner to choose:
  1. **Recommended**: server-side identity roster. The Document already records which socket added which awareness `clientID` (`Document.connections` keyed by WebSocket, with a `clients` set, updated in `handleAwarenessUpdate`). The server sends a stateless roster that maps each `clientID` to the server-known `{ name, avatar }`, and clients render names from the roster and ignore awareness `user`. No rewrite is needed. Guests get name and avatar only.
  2. Close the connection in `beforeHandleMessage` when an awareness `user` field does not match the server identity. This is enforceable, but it needs the client to send exactly the server identity and it disconnects abruptly.

#### R5a result

- Implemented as the combination of options 1 and 2 (tasks.md, implementation decision 10). The server sends an identity roster (clientID to server-known `name` and `avatar`), and the web client renders names from the roster. `beforeHandleMessage` closes the connection when an awareness `user` carries any field other than `name` and `avatar`, so no extra identity data is broadcast.
- The owner's sign-off on this approach and on the authz mapping (see the open items) is still needed.

### R6. Embeds: reference node, server-side resolution with the viewer's identity (FR-008, FR-017–FR-021)

- **Decision**: Add a `page-embed` TipTap node in `packages/editor/src/extensions/` next to `work-item-embed`, holding only `{ source_type: "page" | "work_item", source_id }`. Resolution is a new batch endpoint in `apps/api` (`POST /api/workspaces/{slug}/embeds/resolve/`) that takes the containing page and the viewer's session. For each embed it performs a separate access decision for the viewer (`ProjectPagePermission` semantics for pages; work-item visibility for work items), follows nested embeds up to depth 3, and records a `visited` set for cycle detection. Results: `content`, `restricted`, `unavailable` (deleted or archived), `cycle`, or `depth_exceeded`. The editor renders the markers. Open sessions re-request resolution every 5 seconds while the page is visible (polling), so source edits appear within a few seconds (SC-009 and US5 scenario 1).
- **Rationale**: Authorization stays in Django, where the Grants-equivalent rules already live. Server-side resolution keeps restricted content out of the client, so no hidden text can leak through the DOM (SC-007). Polling is simple and meets "within a few seconds" without a new push channel.
- **Alternatives considered**:
  - Resolution in `apps/live` via a Hocuspocus document per embedded source. Rejected: it would need the live server to re-implement access rules, and a single shared Y document cannot carry per-viewer redaction.
  - Push updates per source over Redis pub/sub. Recommended as a later step to replace polling. It is not needed for the spec's "a few seconds".
- **Open risk**: Polling multiplies load by the number of open embeds. Cap resolution to 50 embeds per page and batch them per request.

### R7. Version history: extend `PageVersion`, do not add a new store (FR-022–FR-026)

- **Decision**: Reuse `PageVersion` and `track_page_version` and change them in three ways:
  1. Recording trigger: a snapshot every 5 minutes of active editing, and one at the end of 60 seconds of idle. The live server sends a stateless "checkpoint" signal, or the API writer (`track_page_version`) is called from `apps/live`'s `onStoreDocument` path with a throttle. The existing per-user 600-second coalescing is replaced with per-page throttling so that multiple editors do not overwrite each other's snapshot.
  2. Retention: remove the 20-version limit from `cleanup_task.py` (lines around 108-125) and keep versions for at least 1 year, or for the workspace's shorter retention setting. Version rows are deleted with their page through the existing cascade.
  3. Restore (FR-024, FR-025): a new `POST .../versions/{pk}/restore/` endpoint first records the current content as a new version (so the restore is undoable), then asks the live server to apply the restored content as a Yjs change to the open document (`apps/live` internal endpoint). When no session is open, the API writes `description_binary` directly and bumps the page `updated_at`. It also appends one `PageUpdateLog` row with no actor, holding the version's own Yjs state, under the same page row lock as the append path (R8), so catch-up sees the restore. The API has no Yjs library, so this row cannot be a replacement diff: a client that already holds the current content merges it in rather than replacing it. The live path (`apps/live/src/lib/restore.ts`) makes the true replacement.
- **Rationale**: The model already stores `description_binary`, `description_json`, and `description_html`, which are all that a snapshot needs. A restore applied as a CRDT change meets FR-024's "merged in the same way as FR-002", and it avoids clobbering a concurrent typist (US4 scenario 3).
- **Alternatives considered**:
  - A new version store with deltas. Rejected for this phase: it is more work and the snapshot size is manageable at 5-minute intervals. Revisit if storage data shows growth beyond budget.
  - Keeping the 20-version cap and adding a separate archive. Rejected: two stores to keep consistent, and the cap is the root cause.
- **Storage risk**: A 1-year retention at 5-minute snapshots during long sessions can be large. Mitigation: record only when the content has changed, and measure `description_binary` size in the first rollout before tuning the interval (the spec allows tuning in planning).

#### R7a Storage measurement (T059)

- `apps/api/plane/bgtasks/page_version_task.py` logs `Live page version recorded` with `page_id`, `version_id`, and `description_binary_size` (bytes) for every version it records. The log carries IDs and sizes only, never content.
- **Production measurement: none exists yet.** No size distribution has been collected from a real workspace, so the interval and the 1-year retention cannot be sized from data.
- Measuring it is a rollout step: enable the flag for a pilot workspace, collect `description_binary_size` per version and the number of versions per page per day, and compare the projected 1-year storage with the budget before changing the 5-minute interval or the no-change skip (R7 alternative).

### R8. Catch-up without a live connection (FR-033–FR-035, US7)

- **Decision**: Add an append-only `PageUpdateLog` table keyed by `(page_id, seq)`, where `seq` increases per page. The live server writes each committed Yjs update (the `onChange` payload) as one row, batched. The catch-up request sends `since_seq` and gets back the rows after it, in order. A request older than the retained log (the log is trimmed to the same retention as versions, 1 year) gets `410` with `{ "action": "fetch_full_page" }` (FR-034). Clients send their own waiting changes with the same rules as FR-013 and FR-014. Access is checked with the same per-page decision as the live socket (FR-033's authorization rule).
- **Rationale**: A sequence number gives a stable "version N" that the client can store and compare. Storing raw Yjs updates lets the client rebuild the page exactly, which meets SC-012.
- **Alternatives considered**:
  - Use `PageVersion` snapshots as the catch-up source. Rejected: snapshots are sparse (5-minute intervals), so they cannot return "every change after N".
  - Derive changes by diffing versions. Rejected: loses the order and the author.
- **Scope**: This is the last priority (P3). It can ship after the others. Its table is the largest new schema element, so it gets its own migration.

### R9. Export: extend the existing react-pdf exporter (FR-027–FR-032, US6)

- **Decision**: Keep the PDF pipeline in `apps/live` (`apps/live/src/services/pdf-export/`, `apps/live/src/lib/pdf/`). Add three changes:
  1. Embeds: resolve embeds through the R6 endpoint with the exporter's identity before rendering. Restricted or unavailable embeds render as labeled placeholders.
  2. Images: resize and convert with `sharp` (already a dependency) to JPEG at a fixed maximum edge. Missing images render a labeled placeholder and are listed in the export report's `missing_images` array (FR-028).
  3. Templates: a declarative JSON template (header, footer, cover, section styles, and computed fields `page_title`, `export_date`, `author`) stored per workspace in a new `ExportTemplate` table with a `version` integer. Validation runs at upload in `apps/api` against an allowlist schema, and it refuses unknown fields or limit breaches with a message naming the problem (FR-030, FR-031). The export records the template version at start and uses that version throughout (FR-032). The renderer has no code execution, no network access, and reads only the page being exported.
  - A 60-second deadline wraps the whole export, using the existing Effect timeout pattern, and fails cleanly (FR-031).
- **Rationale**: react-pdf already renders the page's TipTap JSON, so the change is additive. A declarative template meets the security requirement without a sandbox.
- **Alternatives considered**:
  - A headless browser (Chromium print to PDF). Rejected: heavy, slow for SC-011's 30-second target, and it would need a network path that the template rule forbids.
  - A code-based template language. Rejected: the spec forbids arbitrary code.
- **Open decision recorded**: The spec leaves the export job entity open. Export jobs are synchronous in this plan (the request returns the file or a report within 60 seconds). A persisted `ExportJob` row is kept only for the template version and the report, for audit. Background jobs with a download link are a follow-up, and the spec's "user can download the file when ready" is met by returning a signed download URL from the completed job.

### R10. Guests (FR-009, FR-015)

- **Decision**: Guests get the same connection path with `read_only` forced to true (already the behaviour of `PageLiveAccessEndpoint`). Presence shows only `name` and `avatar`. Embeds resolve only for published sources, which uses the existing published-page checks in `apps/api/plane/app/views/page/base.py`.
- **Rationale**: Reuses existing guest rules and avoids a second policy.

### R11. Testing stack

- **Decision**: Use the existing frameworks. `apps/live`: vitest (`apps/live/tests/`, e.g. `lib/auth.test.ts`, `integration/hocuspocus-v3.test.ts`). `packages/editor`: its existing test setup (`src/hooks/__tests__/`). `apps/api`: pytest in the Docker stack (`docker-compose-test.yml`), with unit and contract tests under `apps/api/plane/tests/`. Add an end-to-end two-session test for SC-001 and SC-002 with two Hocuspocus providers in vitest, since the spec requires convergence under simultaneous edits.
- **Rationale**: AGENTS.md requires unit tests for every feature and points to the existing frameworks per package.

## Summary of open items

Closed by the implementation and tests:

- R3a: resolved (T001). `connection.readOnly` can be flipped on an open connection, and a single connection closes with `connection.close()`. See R3a and R3a result.
- R5a: resolved in the design (T002). Awareness cannot be rewritten before broadcast, so presence uses a server identity roster plus close-on-mismatch. See R5a result. The owner's sign-off is still pending (below).
- R4a: the current single-writer path was verified (T003). See R4a.

Still open (not closed by any automated check):

- R7 storage: no production measurement exists. Measuring `description_binary_size` (T059 logs it) is a rollout step. See R7a.
- Owner sign-off on the R5a presence approach (tasks.md, decision 10).
- Assumption mismatch: the spec's "Grants" model is implemented in the repo as `ProjectPagePermission` plus the page's ownership and access fields. Platform (authz) reviewers must confirm this mapping before US1 ships.

No `NEEDS CLARIFICATION` items remain in `plan.md`'s Technical Context. The items above are verification and sign-off tasks, not unresolved design choices.
