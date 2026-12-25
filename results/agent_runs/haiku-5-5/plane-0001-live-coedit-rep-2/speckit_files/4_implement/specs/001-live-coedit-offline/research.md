# Research: Live Co-edit — Real-time Collaborative Editing & Offline Sync

**Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md) | **Spec**: [spec.md](./spec.md)

No item in the plan's Technical Context was marked NEEDS CLARIFICATION. The research below covers what the existing code already provides, the gaps it leaves against the spec, and the decisions the spec deferred to planning. Each decision lists the alternatives considered. Items marked **Verify** must be confirmed in the first implementation task before the decision is relied on.

## What the repository already provides

| Area | Existing code | Gap against spec |
|------|---------------|------------------|
| Real-time sync | `apps/live/src/hocuspocus.ts`: Hocuspocus 3.4.4 with Redis extension (`extensions/redis.ts`), `debounce: 10000`, Yjs documents in `packages/editor` | No change-level attribution, no ordered log, no revalidation after connect |
| Access at connect | `apps/live/src/lib/auth.ts` `authorizePage` calls `PageLiveAccessEndpoint` (`apps/api/plane/app/views/page/live.py`) and sets `connectionConfig.readOnly` | Checked once per socket; a revoked user keeps editing until disconnect (FR-003/004 require ≤60 s) |
| Offline cache | `packages/editor/src/hooks/use-yjs-setup.ts` uses `y-indexeddb`; `packages/services/src/indexedDB.service.ts` | No pending-change state, no storage-full handling, no refusal message on merge |
| Presence | `packages/editor/src/types/extensions.ts` lists `collaboration-cursor` | No allow-list for awareness fields; no guest suppression; no activity history |
| Versions | `PageVersion` model (`plane/db/models/page.py`), `track_page_version` task (`plane/bgtasks/page_version_task.py`), `PageVersionEndpoint` (`plane/app/views/page/version.py`) | Coalesces by owner within 600 s; `cleanup_task.py` caps at 20 versions (conflicts with FR-036's 365 days); no restore; no read/edit split beyond project permission |
| Embeds | `packages/editor/src/extensions/work-item-embed/` (issue embed) | No page embed; no server-side access resolution; no nesting or cycle rules |
| PDF | `apps/live/src/services/pdf-export/`, `apps/live/src/lib/pdf/` (react-pdf, Effect) | Image fetch is a plain `fetch(url)` (`pdf-export.service.ts` ~line 186): no private-address block, no redirect control, no size or time limit; no export templates; no page or time cap |
| Tests | vitest in `apps/live` and `packages/editor`; pytest in `apps/api/plane/tests` | Tests needed for every new module |

## Decisions

### R-001 — Build on Yjs/Hocuspocus for multi-writer convergence (FR-001, FR-002, FR-006)

- **Decision**: Keep Yjs as the CRDT. Concurrent edits to different or the same text converge through Yjs. Only the characters that directly conflict are affected (FR-006). Read-only sessions (`connectionConfig.readOnly = true`) are already dropped by Hocuspocus on the server, so FR-002 is enforced at the server, not only in the UI. The server sends a refusal message on a rejected write (see `contracts/live-collaboration.md`).
- **Rationale**: Yjs gives the convergence guarantee in SC-002 with no new merge code. The live server already enforces read-only.
- **Alternatives considered**: (a) OT-based service: needs a new merge engine and a rewrite of the editor binding. Rejected. (b) Last-writer-wins on the page binary: loses concurrent edits (violates FR-006). Rejected.
- **Verify**: That a refused write from a read-only connection is never persisted by `storeDocument`. Its updates are not applied in the server Y.Doc. Covered by a vitest test in `apps/live/tests/integration/`.

### R-002 — Live access revalidation every 30 s, with immediate close on loss (FR-003, FR-004, SC-005)

- **Decision**: On each open document connection, the live server records `(userId, pageId, cookie, workspaceSlug)` and re-calls `PageLiveAccessEndpoint` with `?action=view` and `?action=edit` every 30 s. Results are applied to the connection:
  - edit lost: `connection.readOnly = true` (further edits refused within one interval, so within 60 s);
  - read lost, or the endpoint answers 404 or 401: the connection is closed with a new close code (4004 `ACCESS_REVOKED`).
  - an outage of the API is treated as a failed check: after two consecutive failures, edit is revoked (fail closed); read is kept until a 60 s budget is used.
- **Rationale**: 30 s interval plus one call leaves margin under 60 s. The existing endpoint already answers both questions and reads the primary database (so revocation is not missed on a lagging replica).
- **Alternatives considered**: (a) Push revocation from Django to Redis on each membership change. Lower latency, but needs a new event path across every role-change code path. Deferred: it may become the primary path later, while polling stays as the fallback. (b) Re-check on every change. Adds one API call per update; too slow for 25 editors. Rejected.
- **Verify**: Hocuspocus 3.x lets the server change `connection.readOnly` or close a single connection from the server side, without touching the document. If not, close and let the client reconnect with the new access (it will then be read-only).

**Verify outcome (T001, Hocuspocus 3.4.4): partly confirmed.** Setting `connection.readOnly` on the server's `Connection` works mid-session: `MessageReceiver` reads the flag for every incoming sync-step-2 and update message, so a refused update gets `SyncStatus(false)` and is not applied to the server Y.Doc or persisted (`tests/integration/hocuspocus-v3.test.ts`, "R-002: the server can set a connection's readOnly mid-session"). Not confirmed as written: a close with code 4004. `Connection.close()` is per document. It sends a CLOSE frame carrying the reason, and the client sees code 1000 with that reason (test pins this). A raw `ws.close(4004)` would drop every document on that socket. **Fallback:** close the document connection with reason `ACCESS_REVOKED` and have the client treat that reason, not the code, as the revocation signal. Update the close-code table in `contracts/live-collaboration.md` to match.

### R-003 — Presence on the Yjs awareness channel, with an allow-list and guest suppression (FR-011..FR-014, FR-016)

- **Decision**: Presence uses the existing Yjs awareness channel (`collaboration-cursor` already sets cursor state). The client sets only: `name`, `avatarUrl`, `color`, `cursor`, `selection`, `sectionId`. Contact details, including email, are never set. The live server drops any other awareness field before relaying it. A client that sends a disallowed field is refused and logged. Guest connections receive no awareness relay. They get a viewer count through a stateless message. Presence is removed when the connection closes, and at the latest 30 s after a missed heartbeat (FR-016).
- **Rationale**: Reuses the existing awareness protocol and renderer. The allow-list is enforced where the data leaves the server, since a client cannot be trusted to omit fields.
- **Alternatives considered**: (a) Client-side filtering only. Rejected: a modified client could still leak email. (b) A separate presence WebSocket. Rejected: duplicates the connection model and auth.
- **Verify**: Hocuspocus exposes an awareness hook that lets the server inspect or reject an awareness update before relay (`onAwarenessUpdate` in 3.x). If it cannot rewrite the payload, the fallback is to reject any update containing a disallowed key and close the sender. Confirm which before implementation.

**Verify outcome (T001): not confirmed; fallback applies.** `onAwarenessUpdate` runs after the awareness state is applied and after the relay has been queued (the Document's own listener broadcasts first, and the hook's return value is ignored). It cannot filter or rewrite what is relayed. **Fallback (reject, as the design allows):** a `beforeHandleMessage` extension runs before an awareness frame is applied or relayed. It can parse the frame and throw; Hocuspocus then closes the sender's document connection with a reason, and nothing is relayed (test "R-003: a beforeHandleMessage hook ..."). Parse the frame with `Awareness` and `applyAwarenessUpdate` from `y-protocols/awareness`, because y-protocols 1.0.6 has no standalone decoder. Guest suppression is not covered by this check: the relay sends to every document connection (`Document.handleAwarenessUpdate`), so guest filtering needs a per-connection send filter. That is untested and belongs to the US2 task. Removal on close is confirmed (`Document.removeConnection` removes the connection's awareness clients); the 30 s timeout is y-protocols' `outdatedTimeout`.

### R-004 — Recent activity and presence history in Redis, not Postgres (FR-015)

- **Decision**: Each page has a Redis sorted set of activity entries (`coedit:activity:{pageId}`) scored by timestamp. Entries older than 30 minutes are trimmed on write, and the set is capped at 200 entries. Each activity entry carries only `actorId`, `displayName`, `type`, `sectionId`, and `at`. Live presence is a Redis hash with a 30 s TTL per session.
- **Rationale**: Activity is a 30-minute, capped, non-audit view. Redis is already a required dependency of the live server (`REDIS_HOST`/`REDIS_URL`). This avoids migrations for ephemeral data.
- **Alternatives considered**: Postgres table with a cron cleanup. Rejected: writes on every change, and retention is shorter than the audit trail (which uses `PageChange`, R-006).

### R-005 — Offline pending changes stored in IndexedDB, merged by Yjs state-vector sync (FR-017..FR-023, SC-003, SC-004)

- **Decision**: `y-indexeddb` (already used) keeps the local Y.Doc, and the editor marks an update as pending until the server acknowledges it. Acknowledgment uses the existing Hocuspocus sync: the server returns its state vector, and the client sends only what the server lacks. This makes re-sending idempotent (FR-022). The client shows a pending indicator while any local update is unacknowledged. On reconnect, sync is automatic (FR-018). When the server refuses writes for a revoked user (R-002, FR-020), the client keeps the IndexedDB data, shows the reason, and offers a copy-out action (FR-021). Storage-full errors surface as a warning before any unsaved edit is lost (Edge Cases).
- **Rationale**: Yjs state-vector sync is already how Plane reconciles reconnects. Using it means no second merge path. The 7-day window (FR-023) is satisfied by the IndexedDB store, which has no age limit (FR-019).
- **Alternatives considered**: (a) A separate offline queue of REST patches. Rejected: duplicates the CRDT and does not give convergence. (b) Clear the local store after a reconnect. Rejected: violates FR-021.
- **Verify**: `y-indexeddb` persists updates across page reloads (existing behavior) and that a pending flag can be derived from the provider's unsynced state. If it cannot, track an ack counter in `packages/services/src/indexedDB.service.ts`.

**Verify outcome (T001, provider 3.4.4): not confirmed as a per-update pending marker; fallback applies.** `provider.hasUnsyncedChanges` is a counter, not a per-update state. It goes up by one for each local document update, down by one for each `SyncStatus(true)`, and is unchanged by `SyncStatus(false)`, so a refused write stays counted. Each connect (`startSync`) resets it to 1. Measured in the test "R-005": +1 on a local edit, back to the baseline on the ack. **Fallback:** keep the pending set in our own store (`packages/services/src/indexedDB.service.ts`): mark each local update, clear the marks the server's acknowledgment covers (the server's own SyncStep1 carries its state vector, so compare against that, because an offline merge arrives in one SyncStep2 and gets one ack), and flag refused updates from `coedit.write-refused`. Use the counter only for deltas.

### R-006 — Ordered, attributed change log in Postgres, retained 30 days (FR-007, FR-047, FR-048)

- **Decision**: The live server writes one `PageChange` row per accepted Yjs update batch: `(page, seq, author, update_binary, update_hash, created_at)`. `seq` is a per-page integer allocated under a row lock on the page (`Page.change_seq`). `update_hash` is unique per page, which makes re-sent updates idempotent at the database level. Change rows are kept for 30 days. A catch-up request older than the earliest retained `seq` gets full state (FR-048).
- **Rationale**: The spec needs a single order per page and attribution per change (FR-007). Yjs updates have neither. A database log is the only store in this repository that can be queried for "after N" with access checks.
- **Alternatives considered**: (a) Kafka or Redis streams. Not in the stack; adds an operational dependency for one feature. (b) Only snapshots. Cannot attribute or replay individual changes. Rejected.
- **Retention decision (not in spec)**: 30 days for changes, because FR-048 allows the server to return full state when a version is too old. Versions keep 365 days (R-007) and are the long-term record. Product should confirm (spec Assumptions).
- **Verify**: Batching window for `PageChange` (proposed: per Hocuspocus `storeDocument` call, debounce 10 s) still meets FR-047 ordering. With more than one live server, `seq` allocation must go through Postgres, not process memory.

### R-007 — Versions on an idle or five-minute cadence, 365-day retention, keep latest (FR-031, FR-032, FR-036)

- **Decision**: `track_page_version` is extended from a PATCH-driven hook to a change-driven one. The live server calls the API after each store with the new `change_seq`. The API records a per-page "dirty since" timestamp in Redis and schedules a Celery task with `countdown=30`. The task creates a version when the page has been idle 30 s since the last change, or when 5 minutes have passed since the last recorded version while changes continue. A Redis lock (`redlock` is already a dependency of `apps/live`; the API uses Django's cache lock) prevents duplicate versions. Each version stores `trigger` (`auto` or `restore`), `change_seq`, and `owned_by` (the author of the last change in it). `cleanup_task.py` drops the 20-version cap and keeps versions for 365 days, always keeping the latest one.
- **Rationale**: Matches the spec's cadence exactly and keeps one place that decides when a version exists. The 20-version cap contradicts FR-036 and must be removed.
- **Alternatives considered**: (a) Keep the 600 s same-owner coalescing. Violates the 30 s idle rule. (b) Timer per live document. Fragile across multiple live servers. Rejected.
- **Risk**: Storage. At most ~288 versions per active page per day (one per 5 minutes) times 365 days. Each version stores binary plus HTML and JSON. Mitigation in the plan: store only the binary and derive HTML on read; add a per-page cap per day (proposed 288 auto versions) and measure storage in quickstart. Product should confirm.
- **Verify**: The existing `PageVersionSerializer` fields still meet FR-032 (time and author). The cleanup task's behavior change needs a migration-free test (it is a query change).

### R-008 — Restore as one Yjs transaction inside the live server (FR-033..FR-037, SC-007)

- **Decision**: A restore request goes to the API, which checks edit access, creates a `PageVersion` with `trigger=restore` after taking a forced pre-restore snapshot of the current content (so FR-035 holds), and returns the target binary. The live server then applies the target to the open Y.Doc inside one `doc.transact(...)`. The diff is computed against the current state, so concurrent typing is merged (FR-034) and the restore is all-or-nothing (FR-037). If the live server is not holding the document, it loads it first. After the transaction, Hocuspocus broadcasts the update to all connected sessions. The restore is then stored as a normal change with `author` set to the requesting user.
- **Rationale**: The live server holds the authoritative document. Writing the binary directly to Postgres is overwritten by the next Hocuspocus store, so it cannot satisfy FR-034.
- **Alternatives considered**: (a) Replace the page binary and force-close all sessions. Violates FR-034 (sessions must see the restore within 2 s without losing typing); the disconnect would also drop offline-pending edits. Rejected. (b) A full-document replace inside the transaction. Loses concurrent edits. Rejected.
- **Verify**: The diff is produced by Yjs-compatible means (replace the Y.XmlFragment content, not a text diff of HTML). Covered by a vitest test with two simulated clients.

**Verify outcome (T001): confirmed.** A server-side `doc.transact` on a direct connection emits a document update, and `storeDocument` persists it after the debounce, with no client connected (test "R-008: a server-side transaction on a direct connection is persisted by storeDocument"). The restore design (one transaction in the live server) can rely on this. Broadcast to connected sessions comes from `Document.handleUpdate` and is not separately tested here.

### R-009 — Embeds resolved by the API; page embeds update over a read-only live connection; issue embeds poll (FR-024..FR-030, SC-006)

- **Decision**: A new TipTap node `page-embed` (under `packages/editor/src/extensions/page-embed/`, modeled on `work-item-embed`) stores only the target id and type. A single batch endpoint, `POST …/embeds/resolve/`, resolves a list of embeds for the viewer. It checks the viewer's own read access to each target (`ProjectPagePermission` for pages, the work item permission for issues). For guests of a published page, the target must be published too (FR-030). Nesting is resolved up to three levels, and cycles (the ancestor chain) and depth overflow return a placeholder (`no_access`, `unavailable`, `depth_limit`, `cycle`). Page embeds update by opening a read-only live connection to the target page, so the 5 s bound (FR-025) is met with the same access rules. Issue embeds poll every 3 s.
- **Rationale**: The API is the one place that knows the access model. Read-only live connections reuse the existing auth path, and the placeholder rules keep content from leaking.
- **Alternatives considered**: (a) Client-side resolution. Leaks content of items the viewer cannot read, or relies on trusting the client. Rejected. (b) Polling pages as well. Simpler, but more load and harder to meet the 5 s bound on large pages. Rejected for pages.
- **Verify**: The live server allows several documents per socket or per user (it can, Hocuspocus allows multiple `HocuspocusProvider`s). Count against the 25-editor limit: a read-only embed connection must not count as an editor.

### R-010 — PDF export: SSRF-safe image fetching, hard limits, declarative templates (FR-038..FR-046, SC-009)

- **Decision**: Image fetching moves to one helper, `apps/live/src/lib/pdf/safe-fetch.ts`. It resolves the host before connecting and rejects private, loopback, link-local, and cloud-metadata ranges (IPv4 and IPv6). It follows redirects manually, re-running the check on each hop, and caps each hop. Limits: 10 s and 20 MB per image; 60 s and 200 pages per export. A failed image produces a placeholder, not a failed export (FR-039). Templates are a declarative JSON document stored in Django (`ExportTemplate`) and validated at upload by a schema that allows only the header, footer, cover, styling, and the three computed fields (title, export date, author). Unknown keys, code, URLs, and file references fail validation with a message naming the key (FR-043, FR-044). Exports are streamed and never stored (FR-045). Guests export only published pages (FR-046).
- **Rationale**: The current `fetch(url)` call is an SSRF path; fixing it is required by FR-040 and by SC-006 for guests. The declarative schema keeps templates out of the code path.
- **Alternatives considered**: (a) Allow-list of hostnames for images. Too restrictive for public images. Rejected. (b) Sandboxed JS templates. Violates FR-043. Rejected.
- **Verify**: DNS rebinding. The IP check must be done on the connected address (use a custom `lookup` on the HTTP agent), not only on the hostname string.

### R-011 — Native mobile client location (spec Assumption "Mobile client")

- **Decision**: The mobile client is not in this repository. The repository contains `apps/web`, `apps/space`, `apps/admin`, `apps/live`, `apps/api`, `apps/proxy`. This plan defines the server contract the mobile client needs (`contracts/page-changes.md` for catch-up, `contracts/live-collaboration.md` for live). Mobile delivery is out of scope here and should be confirmed by the product owner.
- **Verify**: With the product owner, before tasks are scheduled.

### R-012 — Feature flag `FEATURE_COEDIT` (FR-010)

- **Decision**: `FEATURE_COEDIT` is an environment variable with default `"0"`, read in `apps/api/plane/settings/common.py` (same pattern as `ENABLE_READ_REPLICA`), and as an optional, default-off entry in `apps/live/src/env.ts`. The web app reads the flag through the existing instance configuration response (`apps/api/plane/license/api/views/instance.py`, `InstanceConfigurationSerializer`). No new flag service is introduced; the repository has none.
- **Rationale**: Matches existing patterns, no new dependency. Off means the existing code paths stay in use.
- **Verify**: The instance configuration endpoint is reachable by the web app without workspace context. If it is not, the web app reads the flag from the existing user-me endpoint instead.
- **Verify outcome** (T002): Confirmed. `InstanceEndpoint.get` in `apps/api/plane/license/api/views/instance.py` uses `permission_classes` `AllowAny` (only PATCH requires `InstanceAdminPermission`), so no workspace context is needed. The user-me fallback is not used. Two corrections to the decision text: (a) the public response is assembled in `InstanceEndpoint.get` (the `config` dict), not by `InstanceConfigurationSerializer`, which serializes the admin-managed `InstanceConfiguration` rows and is not on this path; the flag is therefore added to `config` as `is_coedit_enabled`. (b) The response is cached for 2 hours (`cache_response(60 * 60 * 2, user=False)`), so a changed flag value is visible to the web app up to 2 hours after a restart unless the cache is invalidated.

### R-013 — "Published page" and "guest" (FR-009, FR-014, FR-030, FR-046)

- **Decision**: Map a "published page" to the existing public-page access model (`Page.access == PUBLIC_ACCESS`, `access = 0`) as served by the space app's page views (`apps/api/plane/space/views/`). A "guest" is a user with `ROLE.GUEST` on the project, as in `PageLiveAccessEndpoint`. Guests always get `read_only = True`. Guest presence is a count only (R-003).
- **Verify**: That the space app's published-page path is the one the spec means by "published". The guest-visibility rules (`guest_view_all_features`) already apply and must not be changed.
- **Verify outcome** (T002): Not confirmed. The decision above does not hold as written. `apps/api/plane/space/views/` has no page endpoints (its views cover assets, cycles, issues, labels, modules, projects, states, meta), and `apps/space` makes no page API calls. `Page.access == PUBLIC_ACCESS` (0) means "visible to all active project members" under `ProjectPagePermission` (`apps/api/plane/app/permissions/page.py`), not "published outside the workspace". The only anonymous sharing mechanism is `ProjectDeployBoard` (anchor-based), which serves no page endpoints. So no published-page path exists to map to. Guests are unchanged: `ROLE.GUEST` with `guest_view_all_features` governs what a guest can see, and `ProjectPagePermission` enforces it. Product owner must decide what "published" means (a new flag on `Page`, or a deploy-board page share) before FR-009, FR-030 and FR-046 can be implemented. Until then, guest-facing "published" checks must fail closed (deny).

## Summary of open items for the product owner

These are decisions made here so planning could proceed. Each is recorded in plan.md and can be changed later:

1. Change-log retention of 30 days (R-006); versions retained 365 days (FR-036).
2. Auto-version cap of 288 per page per day (R-007).
3. Native mobile client is outside this repository (R-011).
4. Revocation is by 30 s polling; push-based revocation is a later option (R-002).
