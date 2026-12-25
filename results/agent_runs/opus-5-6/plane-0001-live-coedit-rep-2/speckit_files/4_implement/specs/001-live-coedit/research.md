# Phase 0 Research: Live Co-edit

All unknowns were resolved by reading this repository and the published source of the pinned
`@hocuspocus/*` 3.4.4, `@tiptap/y-tiptap` 3.0.9 and `y-indexeddb` 9.0.12 packages. Nothing was run against a
live stack; items marked **verify** need a test early in implementation.

## A. What the code does today

| # | Finding | Where | Consequence |
|---|---|---|---|
| A1 | `track_page_version` reads `page.description`; the model field is `description_json`. The `AttributeError` is caught and logged, so no version is saved. The spec's suspicion is confirmed by reading. | `apps/api/plane/bgtasks/page_version_task.py` | Prerequisite fix, with a regression test |
| A2 | Versions are capped at 20 in two places | `page_version_task.py`, `bgtasks/cleanup_task.py` | Both need the new retention rule |
| A3 | `lock`, `unlock`, `access` and PATCH call `page.save()` with every field, so they can write a stale `description_binary` over a newer one | `apps/api/plane/app/views/page/base.py`, `serializers/page.py` | Must use `update_fields` before multi-writer ships |
| A4 | Page access is checked once per socket. Lock/archive is deliberately not enforced there | `apps/live/src/lib/auth.ts`, `app/views/page/live.py` | Needs a renewable lease |
| A5 | A document is saved with the cookie of whoever made the last change, after a 10 s debounce. If that user has lost access, everyone's pending edits fail to save | `extensions/database.ts` | Needs service-authenticated persistence |
| A6 | Hocuspocus sends `SyncStatus(true)` when an update reaches memory, not when it is stored | Hocuspocus `MessageReceiver.ts` | Cannot be used as "saved" (FR-008) |
| A7 | Hocuspocus calls `beforeSync` without awaiting it, so rejecting there does not stop the update. `beforeHandleMessage` is awaited, but separate messages are not serialized against each other | Hocuspocus `MessageReceiver.ts`, `Connection.ts` | Validate in `beforeHandleMessage`, through a per-connection serial queue |
| A8 | Awareness bytes are applied and broadcast unmodified, including from read-only connections. A client can set state for any client ID | Hocuspocus `Document.ts` | Identity must not travel in awareness |
| A9 | Messages sent before authentication are queued without a limit | Hocuspocus `ClientConnection.ts` | Needs `maxPayload`, a pre-auth cap and an auth deadline |
| A10 | Authentication failures reach the client as `permission-denied` unless the thrown error has a `reason` | Hocuspocus `ClientConnection.ts` | Throw errors with explicit reasons |
| A11 | When the socket fails, the web client PATCHes the whole page through REST | `apps/web/hooks/use-page-fallback.ts` | Must be off for co-edit pages, and refused by the server |
| A12 | The browser cache is an IndexedDB database named only by page ID, shared by every account on the device. `y-indexeddb` does not report write failures | `packages/editor/src/hooks/use-yjs-setup.ts` | Needs account-scoped storage that reports durability |
| A13 | Reconnection stops after 3 failures until focus or an `online` event | same | Must keep retrying (FR-020) |
| A14 | There is no working service worker. `public/sw.js` is an unreferenced leftover from the former Next.js build. Offline startup ends at the maintenance view | `apps/web/public`, `apps/web/lib/wrappers` | An offline app shell is required for FR-019 |
| A15 | The HTML sanitizer does not allow `issue-embed-component`, so embeds are stripped from `description_html` while surviving in the binary | `apps/api/plane/utils/content_validator.py` | Allow embed tags with reference attributes only |
| A16 | The work item embed node is in the server schema, but `WorkItemEmbedExtension` has no caller in this repository | `packages/editor/src/extensions/work-item-embed` | Existing embeds need rendering wired up as well as preserved |
| A17 | The PDF renderer passes `http(s)` image sources straight to react-pdf, which fetches them from the live server | `apps/live/src/lib/pdf/node-renderers.tsx` | Existing SSRF exposure. Fix in slice 0, not slice 6 |
| A18 | The web export dialog builds PDFs in the browser. The live `/pdf-export` route exists but the web app does not call it | `components/pages/modals/export-page-modal.tsx` | Switch when the flag is on |
| A19 | The web restore clears and refills the editor. `restoreVersion` calls an API route that does not exist | `page-root.tsx`, `project-page-version.service.ts` | Implement the route |
| A20 | `LIVE_SERVER_SECRET_KEY` is documented for both services, but the API settings never read it and `requireSecretKey` is unused | `apps/api/.env.example`, `apps/live/src/lib/auth-middleware.ts` | Basis for signed internal calls |
| A21 | No diagram block type exists in the editor schema | `packages/editor/src/constants/extension.ts` | See R17 |
| A22 | Request bodies above `FILE_SIZE_LIMIT` (5 MB default) are refused, which is the effective page size limit | `settings/common.py` | Keep the same limit (R6) |
| A23 | An SSRF-safe fetcher with IP pinning and per-redirect checks already exists | `apps/api/plane/utils/url_security.py` | Reuse it (R15) |

## B. Decisions

### R1. Extend the existing stack
- **Decision**: Hocuspocus 3.4.4, Yjs, TipTap, Redis, Django/Celery and Postgres at current versions. No new runtime service and no new runtime dependency.
- **Rationale**: The repository already merges concurrent edits. The gaps are authorization over time, durability, presence, offline and history.
- **Alternatives**: `@tiptap/extension-collaboration-caret` was rejected because it expects identity in awareness (R7). A Python Yjs binding was rejected because rendering needs the TypeScript schema anyway.

### R2. Document name stays the bare page ID
- **Decision**: Keep `<page_id>` on the wire rather than the PRD's `page:<page_id>`. Redis keys added by this feature use `coedit:<kind>:<page_id>`.
- **Rationale**: Old tabs and new tabs must meet in the same document during a rollout. Two names for one page would create two diverging documents.
- **Alternatives**: Accepting both and mapping to one was rejected: Hocuspocus uses the name to route frames, so aliasing would need patching.

### R3. One access decision, held as a short lease
- **Decision**: Add `resolve_page_access()` in the API as the only page access rule. The live server calls it on connect and holds the result per connection as a lease:
  - renewed every 30 s (with ±5 s jitter, 5 s timeout, retry after 5 s), batched per replica;
  - renewed at once when Django publishes `coedit:access-changed` on Redis;
  - `write`, `read` or `none`, so lock and archive downgrade a connection and unlock upgrades it without a reload;
  - if the API is unreachable, valid for at most 5 minutes after the last success, then the connection closes with `access_unverified`.
- **Rationale**: Polling alone meets 60 s; the push makes it near-immediate but is not relied on, because `QuerySet.update()` and raw SQL (used by archive) skip Django signals. Each check covers session validity, `User.is_active`, project membership and page state.
- **Alternatives**: Caching for the connection's life (PRD §6.2) violates FR-004. Checking every message violates its second half.
- **Note**: The PRD's 10 ms p99 is applied to the resolver query and tracked as a metric. Connect adds a network round trip.

### R4. Signed service-to-service calls
- **Decision**: Internal routes in both directions carry an HMAC-SHA256 over method, path, timestamp and body hash, keyed by `LIVE_SERVER_SECRET_KEY`. 60 s clock tolerance, constant-time comparison, refusal when the key is unset. `/api/internal/*` and `/live/internal/*` are also blocked at the bundled proxies.
- **Rationale**: These routes can write any page, and the proxies currently forward all of `/api/*` and `/live/*`. The live code already carries a "move to hmac" TODO.
- **Alternatives**: A static header key can be replayed and leaks into logs. User cookies cause A5.
- **Trust boundary**: The live service becomes trusted to state who made a change, because it verified them. Replay inside the window is harmless: every mutation has an idempotency key.

### R5. Durability through an append-only change log
- **Decision**: Accepted updates are broadcast at once, batched per connection for up to 100 ms, then appended to `page_updates` with a per-page sequence. Only after commit does the server send `coedit.saved`. The client shows "Saved" from that message, never from `SyncStatus`.
- **Rationale**: Postgres is the durable store the deployment already protects. Broadcasting first keeps latency within SC-001. If a replica dies before the append, the author's device still holds the edit and resends it; Yjs makes that idempotent.
- **Ownership**: Each replica appends only updates originating from its own connections, never those relayed by Redis, so authorship is exact and nothing is appended twice.
- **Alternatives**: Redis Streams was rejected because the default Redis deployment is not durable. Appending before broadcast adds database latency to every keystroke.

### R6. Snapshots
- **Decision**: `Page.description_*` stays the snapshot. The live server renders it 2 s after the last change, at most every 10 s, or every 4 s while the page is embedded in an open page (SC-008). The snapshotter holds the existing redlock, fetches log entries between the previous snapshot and the current head, applies them to a copy, and writes with `snapshot_seq = head`. The API accepts it only if that is newer, under a row lock.
- **Rationale**: Fetching the tail first means a snapshot can never claim an update that this replica has not received. Search, flag-off behaviour and older code keep reading the same columns.
- **Size limit**: Unchanged (A22). A larger limit would leave pages that cannot be saved after the flag is turned off. At the limit the document becomes read-only with reason `size_limit`; accepted changes are already in the log.
- **Alternatives**: A second snapshot column doubles storage. Fixing A3 removes the reason for it.

### R7. Presence split: positions in awareness, identity in a roster
- **Decision**: Awareness may hold only `cursor` and `section`. The server drops frames with other keys, frames for a client ID owned by another connection, and more than one client ID per connection. Identity goes out in a separate `coedit.presence` message built per recipient from server-verified data.
- **Rationale**: Awareness is one byte stream broadcast to all, so it cannot be tailored. Keeping identity out makes FR-014 and FR-015 structural.
- **Cursors**: A small extension over `yCursorPlugin` from the installed `@tiptap/y-tiptap` looks up the name by client ID. Client IDs missing from the roster are not drawn.
- **Expiry**: Redis roster entries are refreshed every 10 s and expire after 25 s. The Hocuspocus ping interval is set to 10 s, so a dead socket is detected within 20 s.
- **History**: A Redis sorted set of joins and leaves, trimmed on every write, on read and by the heartbeat, with a 300 s key expiry.
- **Published-page visitors**: The audience filter returns only `{count}`. The live socket refuses visitors, because awareness and page history must never reach them. A future Portal reads the count through the reusable function.

### R8. Validation before anything is applied
- **Decision**: In `beforeHandleMessage`, on a per-connection serial queue: size, rate, access lease, then structural inspection using `Y.decodeUpdate`:
  - only root types `default` and `title`;
  - only node names, marks and attributes from the editor schema, with value checks per attribute (link protocols, colours, asset IDs, embed references);
  - no sub-documents, embeds or binary content;
  - causally complete against the current document. An update with missing dependencies is refused with `resync_required`, because Yjs would hold it and later release it under another person's transaction, breaking attribution.
- **Rationale**: This runs before broadcast, costs time proportional to the update, and complements the API's `nh3` pass over rendered HTML, which stays.
- **Shared rule**: The policy lives in `packages/editor` next to the schema. A test fails when a schema attribute has no policy.
- **On rejection**: Nothing is applied. The connection closes with `content_rejected` and the client offers to copy or discard its unsent content.
- **Alternatives**: Rendering after each update is too expensive and too late.

### R9. Offline storage
- **Decision**: Replace `y-indexeddb` on co-edit pages with a small store, one database per account (`plane-coedit-<user_id>`), holding page state, an ordered queue of local updates and page metadata. "Stored on this device" appears only after the IndexedDB transaction completes. Quota or access errors show a warning.
- **Rationale**: Per-account databases make sign-out removal a single deletion. The ordered queue enables R10 and the 24-hour rule.
- **Existing caches**: Unscoped databases have no recorded owner. They are never opened automatically as an account's content. After the page has synchronized, one with nothing extra is deleted; one with extra edits produces a prompt to add or discard them. This is a one-time transition for a page the person can already read.
- **Encryption at rest**: Not provided; anyone with control of the device's browser profile can read the store. The spec's scope notes already accept that a device that never reconnects cannot be wiped.

### R10. Resynchronization
- **Decision**: `CoeditProvider`, a subclass of `HocuspocusProvider`, answers the server's sync request by sending the queue in order in chunks of up to 256 KiB with at most 4 unacknowledged, instead of one large message. Entries leave the queue only on `coedit.saved`. A final state-vector exchange covers anything not in the queue. Retries continue indefinitely with backoff to 30 s.
- **Rationale**: Each chunk passes through the lease check, so access is rechecked during a long resync, and accepted chunks survive a later refusal. Yjs updates are idempotent, so resending is safe.
- **Late merges**: The client declares its last synchronized position and the time of its oldest queued edit. If either is more than 24 h old, or the position is missing and the queue is not empty, the server saves a `before_late_merge` version before applying the first chunk. A false claim only affects whether an extra safety version exists.

### R11. Offline app shell
- **Decision**: A hand-written service worker that caches the static app shell and hashed assets only, never `/api`, `/auth`, `/live` or uploads. When the network is unavailable, page URLs open a reduced offline page view that uses only the account's local store and bypasses the instance and authentication wrappers.
- **Rationale**: FR-019 requires opening a page after a browser restart while offline. The offline account comes from a local record written at sign-in and removed at sign-out.
- **Alternatives**: `vite-plugin-pwa` adds a dependency for a small need. Making the whole app offline-capable is out of scope.
- **Verify**: Registration at scope `/` replaces any old `sw.js` still installed in browsers.

### R12. Restore
- **Decision**: `POST …/versions/<id>/restore/` is authorized by the API and executed by the live server: take a per-page redlock, bring the document up to the log head, save a `before_restore` version, compute the change on a copy with `updateYFragment`, append it, then apply and broadcast it.
- **Rationale**: `updateYFragment` changes only what differs, so concurrent edits to unchanged parts survive. Appending first means a failed restore changes nothing.
- **Edits that lose their place**: After an update is applied, the server checks whether its new content landed under deleted parents. If so it replays the update on the matching `before_restore` state. If that changes the rendered result, it saves a `recovered_edits` version (grouped per author for 10 s) and tells the author. This is computed from document structure, not from client claims.
- **Retention**: `before_restore` versions are kept as long as the page, because edits of any age may need them.
- **Title**: Restore changes the body only, as today; versions have never listed titles.
- **Alternatives**: Replacing the binary breaks connected clients. Clearing and refilling from a browser (today) loses concurrent edits.

### R13. Versions
- **Decision**: The snapshot endpoint creates a `periodic` version when content differs from the latest version and that one is at least 10 minutes old, and an `idle` version when the live server reports 60 s without edits. A Celery beat task every 5 minutes covers replicas that died first. Contributors come from the change log.
- **Retention**: All for 7 days, then the last of each day for 90 days. Pages that have ever been co-edited keep this rule even if the flag is later turned off, so turning it off never deletes history. Other pages keep the existing 20-version cap.

### R14. Embeds resolved per reader
- **Decision**: The document stores `{type, id}` only. Clients call `POST …/embeds/resolve/`, which authorizes every node at every level as the caller and returns a tree with status `available`, `unavailable` or `link`. The live server sends content-free `coedit.embed_changed` signals; clients also re-resolve every 45 s.
- **Rationale**: Content never enters the shared document, snapshots, log, search or local storage. The 45 s timer bounds withdrawal even if a signal is lost.
- **Uniform denial**: Inaccessible, deleted and nonexistent sources share one code path and identical response bytes apart from the reference. Limits (3 levels, 100 nodes) are applied before access is evaluated.
- **Alternatives**: Yjs sub-documents or server-inserted content would share one reader's view with everyone.

### R15. Export
- **Decision**: Extend the existing Effect pipeline in `apps/live`. Content comes from the snapshot plus log tail at one sequence. Embeds use R14 as the requester. All images become bytes before rendering:
  - uploaded assets through the requester's own access to the asset API;
  - external images through a new internal API route that wraps `pinned_fetch_following_redirects` and `read_capped_body`;
  - react-pdf receives only `data:` URIs, so the renderer never opens a connection.
- **Isolation**: Image decoding and rendering run in a child process with a heap limit and an RSS watchdog, killed at 120 s. `sharp` uses a 50-megapixel input limit and accepts JPEG, PNG, WebP and GIF only (no SVG).
- **Limits**: 3 per user through an expiring Redis semaphore, 4 per replica with a short queue.
- **Alternatives**: Reimplementing pinning in Node duplicates security-critical code. Worker threads do not bound native memory used by `sharp`.

### R16. Templates
- **Decision**: JSON stored per workspace, validated by the API on save and again by the live server before rendering. Unknown keys are errors. Fields are a closed list inserted as text nodes, with no expression language.

### R17. "Diagrams"
- **Decision**: Diagrams are covered as image blocks and code blocks, the forms in which they exist in the current schema. Adding a diagram block is out of scope. The renderer registry gets a test that fails if a schema node has no PDF renderer, so a future diagram block cannot be forgotten.

### R18. Catch-up
- **Decision**: `GET /api/live/<page_id>/ops/?since=<position>`, session-authenticated. Positions are opaque `<epoch>:<seq>` strings. The epoch changes whenever content is written outside the log. An unknown epoch, a sequence ahead of the server or one older than retention returns the full state. Log entries are kept for at least 7 days and never deleted beyond the snapshot.
- **Rationale**: A bare number cannot reveal that history was replaced, which would give a silently incomplete result.
- **Trailing slash**: Added to match this API's convention.

### R19. Feature flag
- **Decision**: `FEATURE_COEDIT` is the instance switch (default off). A `WorkspaceCoeditSetting.stage` from 0 to 7 enables user stories 1 to N, set by a management command. The API reports the effective stage to web and live.
- **Rationale**: Slices are released in story order, so a single number prevents invalid combinations.
- **Turning it off**: The API writes remaining log entries into the snapshot through the live server before the stage change takes effect; legacy writes then change the epoch. Local queues stay on devices and are offered again when the flag returns, or can be copied meanwhile.

### R20. Observability
- **Decision**: Structured JSON log events and per-minute aggregates through `@plane/logger` and Django logging. No metrics server exists in the repository and none is added. Divergence (SC-002) is measured by comparing content hashes when client and server state vectors match.
- **Audit**: A `page_audit_events` table holds the events in FR-054, kept 180 days. Repeated denials for the same person and page are recorded once per minute.

### R21. Testing
- **Decision**: pytest unit and contract tests, vitest in `apps/live` (including two in-process replicas against real Redis, as the current integration test does) and vitest in `packages/editor`. `apps/web` has no test runner, so co-edit logic lives in `packages/editor` and web components stay thin. Load and failure tests are scripts under `apps/live/tests/load`.

## C. Items for the product owner

These do not block implementation.

1. Presence for published-page visitors cannot be exercised end to end until a Portal exists.
2. Session expiry (as opposed to sign-out) keeps local data for that account, so that unsent edits survive.
3. The 180-day audit retention and the rate limits in the contracts are initial values.
