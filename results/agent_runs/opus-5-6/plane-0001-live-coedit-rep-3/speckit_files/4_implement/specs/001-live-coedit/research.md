# Research: Live Co-edit

**Date**: 2026-12-26 | **Plan**: [plan.md](./plan.md) | **Spec**: [spec.md](./spec.md)

Findings come from this repository and from the published source of the pinned packages (`@hocuspocus/*` 3.4.4, `y-indexeddb` 9.0.12, `yjs` 13.6). The PRD (EDIT-1890) is not in the repository, so its technology sections (6.1, 6.7, 6.9) could not be consulted. Choices below follow the existing stack.

## What the current code does

These facts drive the design. "Existing defect" marks a problem that is present today.

| # | Finding | Where | Consequence |
|---|---|---|---|
| F1 | Access is checked once, when a socket connects. | `apps/live/src/lib/auth.ts` | R4 |
| F2 | Page content is saved with one connection's cookie, 10 s after an edit. A crash loses up to 10 s of edits. | `apps/live/src/hocuspocus.ts`, `extensions/database.ts` | R2 |
| F3 | Hocuspocus sends `SyncStatus(true)` when an update is applied in memory, not when it is stored. | Hocuspocus `MessageReceiver.ts` | "Saved" cannot use it unless storage happens first (R2) |
| F4 | `beforeHandleMessage` is awaited before a message is applied. `beforeSync` is not awaited. Throwing from the first closes the connection. | Hocuspocus `Connection.ts` | Write checks go in `beforeHandleMessage`. Refusal without closing uses `connection.readOnly` |
| F5 | `connection.readOnly` is read for each message and can be changed on a live connection. It stops document updates only, not awareness or stateless messages. | Hocuspocus `MessageReceiver.ts` | Lock and downgrade work in place. Presence needs its own control (R5) |
| F6 | **Existing defect.** Any client, including a read-only one, can send a `BroadcastStateless` frame (type 6). It is relayed to everyone unchecked, bypassing `onStateless`. A viewer can forge `force_close` for all participants. | Hocuspocus `MessageReceiver.ts` | The gateway drops this type from clients (R3) |
| F7 | Awareness states are relayed as the client sent them, to every connection, before any hook runs. A new connection receives all states in its constructor. | Hocuspocus `Document.ts`, `Connection.ts` | Identity must be rewritten before Hocuspocus sees the frame. Visitors must not join the document (R5, R6) |
| F8 | Dead sockets are detected with a 30 s ping interval, so removal takes 30 to 60 s. | Hocuspocus `ClientConnection.ts` | FR-019 needs a faster check (R5) |
| F9 | WebSocket upgrades have no Origin check. The `cors` middleware does not cover them. | `apps/live/src/server.ts` | R3 |
| F10 | Refusing one update from a client leaves all its later inserts pending forever, because Yjs needs each client's changes without gaps. Confirmed by prototype. | Yjs | Any refusal needs a client reset with recovery (R7) |
| F11 | **Existing defect.** `track_page_version` reads `page.description`, renamed to `description_json` in migration 0117. The error is swallowed, so no version is ever stored. | `bgtasks/page_version_task.py` | R10 |
| F12 | The web client calls `POST …/versions/{id}/restore/`, which has no route. Restore today is a client-side clear and insert. | `project-page-version.service.ts`, `page-root.tsx` | R10 |
| F13 | `lock`, `unlock`, `access` and page `PATCH` load the whole row and save every column. A concurrent content save can be overwritten with older content. | `app/views/page/base.py` | R2 keeps the snapshot position in the same row, and these saves are narrowed |
| F14 | **Existing defect.** The PDF renderer passes `image` `src` straight to `@react-pdf/renderer`, which fetches it from the server. This is a server-side request forgery path. | `apps/live/src/lib/pdf/node-renderers.tsx` | R11 removes all network access from rendering |
| F15 | PDF export runs in the live server's event loop. | `pdf-export.service.ts` | R11 |
| F16 | An SSRF-safe fetcher with DNS pinning, per-redirect validation and body caps already exists. | `apps/api/plane/utils/url_security.py` | Reused by R11 |
| F17 | Browser page storage is one IndexedDB database per page id, shared by all accounts, and is not removed on sign-out. | `packages/editor/src/hooks/use-yjs-setup.ts` | R7 |
| F18 | `LIVE_SERVER_SECRET_KEY` is configured for both services, but Django never uses it. `/convert-document` on the live server is unauthenticated. | `.env.example`, `copy_s3_object.py` | R3 |
| F19 | Permission changes often use `queryset.update()` or raw SQL, so model signals do not see them. | `workspace/member.py`, `page/base.py` | Signals cannot be the guarantee. Expiring leases are (R4) |
| F20 | Clients with an editor schema that lacks a node type delete that node from the shared document when they open it. | y-prosemirror behaviour | The embed node ships before the feature, with a schema version check (R9) |

## Decisions

### R1. Switch and rollout

- **Decision**: `FEATURE_COEDIT` instance setting, default `0`, read with the existing `get_configuration_value`. `FEATURE_COEDIT_CAPABILITIES` lists the enabled later phases (`presence,offline,embeds,versions,export,catchup`). `FEATURE_COEDIT_WORKSPACES` optionally limits the feature to listed workspace ids for the beta. One helper, `plane/utils/coedit.py`, answers "is capability X on for workspace W" for every entry point.
- **Rationale**: FR-066 and FR-067 need server enforcement and separate phases. The existing instance settings mechanism fits.
- The web client learns the state from a per-page endpoint, not `/api/instances/`, because that response is cached for two hours.
- Co-edit documents are named `coedit:{pageId}` in Hocuspocus. Legacy documents keep the bare page id, so the two modes never share memory.
- **Turning on**: the live server stores legacy documents, then closes them with a "reload" message. **Turning off**: it writes a final snapshot, then closes. The snapshot is always written to the existing `Page.description_*` fields, so the legacy editor opens current content.
- **Alternatives**: a third-party flag service (new dependency); one switch with no phases (fails FR-067).

### R2. Durable change log written before a change is shown

- **Decision**: every accepted change is committed to a PostgreSQL append-only table (`PageUpdate`) with a per-page sequence number **before** it is applied to the shared document. Flow: `beforeHandleMessage` puts the update in a per-document queue and waits. The queue batches for 50 ms (150 ms above 10 active writers), merges updates per connection, and commits through an internal API. On success the whole batch is applied in one Yjs transaction, which gives one broadcast per batch. Hocuspocus then applies the original message as a no-op and sends its normal acknowledgement.
- **Rationale**:
  - `SyncStatus(true)` becomes a true durability signal, so "Saved" (FR-004, SC-005) needs no protocol fork.
  - A refused change is never shown to anyone (story 1, scenarios 4 and 7).
  - The sequence number is the "server version" needed for catch-up, versions and attribution.
  - One broadcast per batch keeps 50 writers and 200 participants affordable.
- **Ordering**: the commit locks the page row, so sequence order equals commit order. The same transaction checks lock, archive and deletion state, which closes the race with FR-005.
- **Load**: a live replica sends batches for many pages in one request, with at most 4 requests in flight. API load therefore follows replica count, not keystrokes.
- **Snapshots**: the live server writes `description_binary/html/json` and the title at most every 10 s (3 s when the page is an active embed source). `Page.description_seq` records the log position the snapshot contains. It is stored in the page row so that a stale full-row save (F13) writes an older snapshot *with* its matching position, and loading still recovers everything from the log.
- **Convergence across servers**: Redis pub/sub is best effort. Each access refresh also returns the page's latest sequence number, and a replica that is behind reads the missing rows from the log.
- **Recovery**: a Celery beat task asks the live server to fold log entries into a snapshot for any page whose log is ahead and idle, whatever the switch state.
- **Alternatives**: Redis Streams (a Redis failure loses acknowledged edits); live server writing directly to PostgreSQL (duplicates permissions and breaks the API-only convention); broadcast first and store later (shows changes that are then refused, and creates the F10 gap).

### R3. Socket admission, message gateway and service authentication

- **Decision**: a gateway object wraps each WebSocket before it reaches Hocuspocus. It:
  - checks `Origin`: same host as the request, or in the configured origins. A missing `Origin` is allowed only when the credential is sent explicitly in the auth message, as native clients do. An ambient cookie without `Origin` is refused.
  - allows one document per socket, closes sockets that do not authenticate in 10 s, and caps data sent before authentication at 64 KiB;
  - accepts only the client message types Sync, SyncReply, Awareness, QueryAwareness, Auth, Stateless and Close;
  - applies size and rate limits, and rewrites awareness (R5).
- Credentials in query parameters are refused in co-edit mode.
- **Service calls** between API and live are signed with HMAC-SHA256 using `LIVE_SERVER_SECRET_KEY` over method, path, timestamp, nonce, audience and body hash. Nonces are single use for 120 s. Co-edit refuses to start with the example key or a key under 32 characters. Internal API routes are mounted at `/internal/`, which the shipped proxies do not forward. Internal live routes sit under `/live/internal/`, which the proxies are changed to block.
- `/convert-document` requires the same signature once co-edit is on. The API caller always sends it.
- **Rationale**: FR-006, FR-012, FR-014, F6, F9, F18. The code already carries a `TODO - Move to hmac`. The signature is the control and proxy rules are defence in depth.
- **Alternatives**: Hocuspocus hooks only (cannot rewrite awareness or drop a message without closing); plain shared secret header (replayable, and easily leaked in logs).

### R4. Access that expires

- **Decision**: one Python function, `resolve_page_access(user, workspace, page)`, returns `none`, `view` or `edit` with the page's lock and archive state. Every route uses it. The live server holds a lease per connection:
  - refreshed every 15 s in batches, revalidating the login session, user, membership, privacy and page state;
  - **valid for at most 60 s from when the last successful check was sent**;
  - when it expires, the connection is closed with "access unconfirmed" and the client keeps its local edits and retries.
- Access changes made in the product also publish an event on Redis, so the usual reaction is under 2 s. The lease is the guarantee because events can be missed (F19).
- Loss of access closes the document and the socket. Reduction to read, lock and archive set `readOnly` in place and tell the client. Unlock reverses it.
- **Rationale**: FR-007 to FR-011, SC-006, SC-008. Per-message decisions are an in-memory comparison.
- Refusals use one code and message for "no access" and "does not exist".
- The function follows `ProjectPagePermission` and `PageLiveAccessEndpoint`, and also excludes archived projects, as the page detail query does.
- **Alternatives**: checking at each batch commit (adds latency and still does not stop reading); relying on signals (F19); short-lived tokens (cannot revoke receiving on an open socket).

### R5. Presence

- **Decision**: keep Yjs awareness, rewritten by the gateway. For each awareness frame the server binds the Yjs client id to the first connection that uses it, drops entries for other ids, keeps only `cursor` (relative positions) and `section_id` (a heading block id), and sets `user` from the verified account: id, display name, avatar URL and colour. If a display name looks like an email address, only the part before `@` is used.
- Cursors use `yCursorPlugin` from `@tiptap/y-tiptap`, already installed. No new dependency.
- The participant list groups by user id, with one cursor per tab.
- Client awareness frames are coalesced to one per 200 ms, or 500 ms above 25 active cursors.
- The gateway pings every 8 s and closes after two misses. Replicas drop states not renewed for 25 s, which covers a crashed replica (FR-019).
- Recent activity is a Redis sorted set of user ids by time, trimmed to 10 minutes and expiring after 10 minutes. It is sent to members on joining.
- Receivers resolve `section_id` to heading text from their own copy of the page, so presence never carries content (FR-021).
- **Alternatives**: trusting client identity (fails FR-016); a custom presence protocol (discards working editor support).

### R6. Published-page visitors

- **Decision**: visitors never open a live document. They read a server-prepared public view over HTTP, with an `ETag`, polled every 20 s. Each request checks that the page is currently published. The view has member mentions replaced by neutral text and embed references replaced by resolved content or the placeholder.
- A poll adds a random visitor token to a Redis set with a 60 s lifetime. Members see the count.
- **Rationale**: F7 makes any shared document a leak risk. A separate route makes FR-018 structural. Unpublishing takes effect on the next request, within 60 s.
- Publishing screens belong to the Portal PRD. This feature supplies the endpoint, using the existing `DeployBoard` record with `entity_name="page"`.
- **Alternatives**: filtering awareness per connection (one mistake leaks staff identities); giving visitors the Yjs document (contains user ids and embed ids).

### R7. Offline storage and resync

- **Decision (storage)**: replace `y-indexeddb` in co-edit mode with a small store, one database per account (`plane-coedit:{userId}`), which keeps acknowledged state separate from pending updates. `lib0/indexeddb` is already present through Yjs. Pending rows are deleted only after the durable acknowledgement. Failed writes raise a visible warning immediately.
- **Decision (app start)**: a small service worker in `apps/web` serves the app's built files when the network is unavailable. It never stores API responses. When started offline, the app shows only pages stored for the last signed-in account.
- **Decision (resync)**: before connecting with pending changes, the client asks the live server for a decision (`merge`, `review` or `refused`). On `merge` it uploads pending updates in parts over HTTP, then connects normally. Each part has an idempotency key, so retries are safe. Yjs also ignores repeated updates.
- **Decision (age)**: `PageSyncCheckpoint` records when each device last completed a sync, using server time. Changes with no record, or a record over 30 days old, need review. The socket applies the same rule: a first sync that contains new changes is refused if review is needed, so a modified client cannot skip the step.
- **Decision (refusal)**: because of F10, any refused change moves the pending updates to a recovery copy, and the client opens a fresh document from the server. The recovery copy can be copied, downloaded or discarded. If access was lost entirely, only text the person inserted is kept and the stored page is removed.
- **Decision (sign-out)**: warn about unsynced changes, then delete the account's database. An expired session leaves the data in place, visible only when the same account signs in.
- **Legacy data**: old per-page databases have no owner, so they cannot be attributed safely. They are deleted, not merged, when a page first opens in co-edit mode. The legacy editor already saves unsynced edits over HTTP every 10 s, so little is at risk. This belongs in the release notes.
- **Alternatives**: `y-indexeddb` with an account prefix (cannot tell pending from acknowledged); trusting the device clock (excluded by FR-026); encrypting local data (the key would have to be on the same device to work offline).

### R8. Limits

| Limit | Value | Note |
|---|---|---|
| Client message | 2 MiB | Larger pastes are refused in the editor first |
| Messages per connection | 60/s sustained, burst 200 | Excess closes that connection |
| Page (encoded Yjs state) | 5 MiB | Matches today's `FILE_SIZE_LIMIT` default. Warning at 90%. At the limit only deletion-only updates are accepted |
| Connections | 10 per person per page, 50 per person, 250 per page | Counted in Redis across servers |
| Offline part | 1 MiB of updates, or one larger update up to 2 MiB | No limit on number of parts |
| Embeds | depth 3, 100 per view or export | FR-036 |
| Catch-up response | 1 MiB of data | Continues with a cursor |
| Export media | 10 MiB per file, 50 MiB total, 100 files, 40 megapixels, 10 s per fetch, 3 redirects | PNG, JPEG, WebP, GIF (first frame). SVG only from workspace files, rasterized |
| Export job | 120 s total, 60 s render, 512 MiB memory, 50 MiB output, 300 pages | |
| Export concurrency | 1 running and 3 queued per person, 3 running per workspace, 2 per live server | |
| Export file lifetime | 24 h | Download links last 60 s |

All are settings with these defaults. They are compatible with SC-001, SC-002 and SC-012, subject to the load tests in [quickstart.md](./quickstart.md).

### R9. Embeds

- **Decision**: a new block node, `embed-component`, with only `id`, `entity_name` (`page` or `issue`) and `entity_identifier`. The existing `issue-embed-component` stays readable for old content.
- Content comes from `POST /api/workspaces/{slug}/embeds/resolve/`, which authorizes each reference for the calling user on every call. Inaccessible, deleted, foreign and unknown references all return the same `unavailable` result.
- Nested embeds are resolved by further calls with the reader's own access. The client tracks the chain of ancestors for cycles and depth. For exports the server applies the same rules.
- **Updates**: the client subscribes over its live connection. The live server authorizes each subscription, holds it under a lease like R4, and sends a content-free "changed" notice. The client then resolves again. It also re-resolves every 30 s and hides content that has not been confirmed for 60 s, which covers missed notices and FR-035.
- **Schema safety (F20)**: the node ships in the editor, server, HTML sanitizer and PDF schemas in the foundation phase, while the feature is off. Clients send a schema version when connecting, and older ones are asked to reload.
- **Alternatives**: copying content into the page (fails FR-033); one permission check for the container (fails FR-032).

### R10. Versions and restore

- **Decision**: extend `PageVersion` with sequence number, reason, contributors and `restored_from`. Versions are created when a snapshot is written at least 9 minutes after the first unversioned change, and by a beat task after 2 minutes without changes. Contributors come from `PageUpdate.submitted_by`, never from Yjs client ids.
- **Restore** runs on the server. The API takes a short write fence on the page (5 s maximum, new changes wait), the live server builds the current document from snapshot and log, computes a Yjs update that turns the content into the version's content, and commits it with the fence token. One transaction saves the pre-restore version, the restore update, the restore version and the audit record. Servers with the page open then apply the update from the log.
- **Rationale**: the fence makes "immediately before" exact (FR-044) and cannot starve while people type. Expressing the restore as a normal CRDT change gives FR-045 and the offline edge case. The prototype confirmed convergence with concurrent and offline edits.
- Restore replaces the page body. The title is not changed, and neither are permissions, privacy, publication or lock state. A version stores the title only for display.
- **Retention**: time-based for versions created by this feature (30 days all, 180 days last per UTC day), even when the switch is off. Older rows keep the 20-per-page rule.
- F11 is fixed for the legacy path too.
- **Alternatives**: replacing the binary (diverges from connected and offline clients); client-side restore as today (not atomic, no pre-restore version).

### R11. Export

- **Decision**: a job. The API creates it, and a Celery task: (1) asks the live server for a current snapshot, (2) assembles content and embeds authorized for the job's audience, (3) fetches media with `pinned_fetch_following_redirects` and `read_capped_body`, (4) streams everything to the live server, which renders in a separate low-priority child process with a memory cap and a kill timer, (5) re-checks access and stores the file under a random private key.
- **Rationale**: rendering needs no network, credentials or database. That removes F14 as a class of problem. A child process protects live editing from CPU, memory and crash effects (FR-052). SSRF protection is not written twice.
- Every image must be supplied with the job. Anything else becomes a missing-image marker and is listed as omitted.
- Audience is explicit: `user` or `public`. The Portal and Vault call one Python service function. No Portal or Vault screens are built.
- The editor has no diagram node, so diagrams are images or code blocks and are covered by those renderers.
- When the export capability is on, the old `/live/pdf-export` route is disabled, because it lacks these limits.
- **Alternatives**: a headless browser (large new dependency and attack surface); worker threads (share memory limits and crash with the live process); a separate service (extra deployment unit for self-managed users, possible later without changing the contract).

### R12. Templates

- **Decision**: templates are JSON validated against a closed schema, with text stored as a list of literal and field segments. There is no template string to parse, so field values cannot be interpreted. Validated on save and again at render.
- **Alternatives**: Jinja or Handlebars sandboxes (sandbox escapes, and values can become instructions); HTML and CSS (network loading, large surface).

### R13. Mobile catch-up without exposing deleted text

- **Decision**: `GET …/changes/?since=N`. The API authorizes, and the live server computes the answer from the **current** garbage-collected document, limited to structures introduced after N. Raw log rows are never returned.
- **Rationale**: raw rows contain text that was typed and later deleted. Viewers may use catch-up but may not see history (FR-042). The prototype confirmed that the computed result reproduces the current page exactly and omits text deleted in between.
- Large answers are cut into parts with a signed cursor. The reported version stays at N until the last part, so an interrupted client restarts safely.
- Change log retention is 7 days (setting). An older version, or one before a write made outside the log, gets the full state.

### R14. Audit, logs and metrics

- **Decision**: a `PageAuditLog` table with an allowlisted set of metadata keys. It references the page by id without a foreign key, so records survive deletion.
- Metrics are counters and histograms aggregated in process and written as structured log lines every 60 s through `@plane/logger` and the `plane` Python logger. No new dependency, and self-managed operators can collect them.
- Divergence (SC-003): when idle, clients send a hash of their state vector and content. The server compares only when state vectors match.
- Log calls in the new code take ids, counts and codes only.

### R15. Tests

- pytest for API access, internal endpoints and tasks. vitest for `apps/live` (with a real Redis for multi-server cases, as in `tests/integration/hocuspocus-v3.test.ts`) and `packages/editor`. `apps/web` has no test runner, so logic that needs tests lives in `packages/editor`, and web screens are checked with the quickstart scenarios.
- A new load script in `apps/live/tests/load/` covers SC-001, SC-002 and SC-012. It is run by hand, not in CI.

## Prototype results

A throwaway script with `yjs` 13.6.20 and `@tiptap/y-tiptap` 3.0.9 checked the parts of the design that are not standard library behaviour:

| Question | Result |
|---|---|
| Does R13's computation reproduce the current page from an old state? | Yes, content and state vector identical |
| Does it omit text typed and deleted in between? | Yes. The raw log contained it, the response did not |
| Does a server-computed restore converge with later and offline edits? | Yes, both kept, all replicas identical |
| Can deletion-only updates be recognized? | Yes, `Y.decodeUpdate(u).structs` is empty |
| Does a refused update block the client's later updates? | Yes (F10) |

Not yet measured: latency and throughput targets. They need the load tests.
