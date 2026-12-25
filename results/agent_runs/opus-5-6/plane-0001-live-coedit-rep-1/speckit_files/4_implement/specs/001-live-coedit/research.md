# Research: Live Co-edit

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Findings come from reading this repository and the published source of the exact pinned packages (`@hocuspocus/*` 3.4.4, `@tiptap/y-tiptap` 3.0.9, `y-indexeddb` 9.0.12). Nothing here has been run yet; the items that need a measurement are listed under [To verify while building](#to-verify-while-building).

## Part 1: What exists today

| # | Finding | Where | Consequence |
|---|---|---|---|
| F1 | Pages already sync over Yjs + Hocuspocus, with Redis fan-out between nodes. | `apps/live/src/hocuspocus.ts`, `extensions/redis.ts` | Extend it. |
| F2 | Every socket proves its own access with the user's cookie, but only once, at connect. Lock and archive are deliberately not reported. | `apps/live/src/lib/auth.ts`, `apps/api/plane/app/views/page/live.py` | Need re-checks (FR-010). |
| F3 | Hocuspocus acknowledges a change once it is in memory. Saving is debounced by 10 s. | `Database` extension; `MessageReceiver.ts` | A node crash loses acknowledged edits. Breaks FR-003. |
| F4 | `beforeHandleMessage` is awaited before a message is applied, broadcast and acknowledged. `beforeSync` is **not** awaited. | `Connection.ts`, `MessageReceiver.ts` | Only `beforeHandleMessage` can gate a change. |
| F5 | Messages on one connection are handled concurrently, not queued, once a hook awaits. | `Connection.handleMessage` | We must keep order ourselves. |
| F6 | `MessageReceiver` accepts `BroadcastStateless` from any client, including read-only ones, and relays it to everyone. `onStateless` does not see it. | `MessageReceiver.ts` | Message types need an allowlist (FR-004, FR-006). |
| F7 | A failed `onAuthenticate` reaches the client as `permission-denied` unless the error has a `reason`. `AppError` has none, so an outage and a real denial look the same. | `ClientConnection.ts`, `lib/errors.ts` | Purging local data on "denied" (FR-028) would destroy offline work during an outage. Distinct reasons are required. |
| F8 | HTML-to-Yjs conversion and the title migration run in whichever node loads the page. Each run creates new Yjs identities. | `database.ts`, `title-sync.ts` | Two nodes converting at once would duplicate the content when merged. |
| F9 | The browser store is named by page ID only, with no account. | `use-yjs-setup.ts` (`IndexeddbPersistence(docId, …)`) | Breaks FR-027. |
| F10 | After 3 failed attempts the client gives up and PATCHes the whole document over HTTP. | `use-yjs-setup.ts`, `use-page-fallback.ts` | Bypasses per-change checks; must be off in co-edit mode. |
| F11 | Every open client PATCHes `name` when the title changes, whoever changed it. | `store/pages/base-page.ts` | Must be off in co-edit mode. |
| F12 | `track_page_version` reads `page.description`. The model has `description_json`, so the task raises `AttributeError`, which is logged and swallowed. **Version capture does not work today.** | `bgtasks/page_version_task.py`, `db/models/page.py` | Confirms the spec's suspicion. See R14. |
| F13 | Two places trim history to 20 versions: that task and a nightly cleanup. | `page_version_task.py`, `cleanup_task.py` | Both must respect the new retention rule. |
| F14 | The web client calls `POST …/versions/<id>/restore/`, which the API does not have. The UI restores by clearing the editor and pasting old HTML. | `project-page-version.service.ts`, `page-root.tsx` | Use that path for the new endpoint. |
| F15 | The live PDF renderer hands any `http…` image address in the page straight to react-pdf, which fetches it from the server. **This is a server-side request forgery (SSRF) hole today.** | `lib/pdf/node-renderers.tsx` (`image`, `imageComponent`) | See R11 and R14. |
| F16 | The web export modal builds PDFs in the browser and does not use the live endpoint. | `export-page-modal.tsx` | With the flag on, switch it to the server export. |
| F17 | The API already has a well-tested blocked-address list for SSRF. | `plane/utils/ip_address.py` | Port the same list to the live server and share test vectors. |
| F18 | `LIVE_SERVER_SECRET_KEY` is in both apps' env files, but the API never reads it. Deployments ship a well-known default. `/api/*` and `/live/*` are both proxied publicly. | `.env.example`, `variables.env`, `Caddyfile.ce` | Internal endpoints must fail closed on a default secret. |
| F19 | The API sanitizer allows a fixed list of tags. Unknown tags are stripped. y-prosemirror deletes nodes that are missing from the editor schema. | `utils/content_validator.py` | A new embed node must be known everywhere before anyone can insert it. |
| F20 | There is no web service worker, no web test runner, and no published-page surface. | `apps/web`, `apps/space` | See R7, R13 and R9. |

## Part 2: Decisions

### R1. Make a change durable before anyone sees it

- **Decision**: In co-edit mode the live server handles a change in this order: validate, append it to a change log in PostgreSQL through an internal API call, and only then let Hocuspocus apply, broadcast and acknowledge it. The work happens in `beforeHandleMessage` (F4). A first-in, first-out queue per page and node keeps order (F5). While one append is in flight, new changes collect and go in the next batch (group commit).
- **Rationale**:
  - The acknowledgement then means what FR-003 says.
  - Nobody can hold a change that is not in the log. A client therefore never has a legitimate reason to submit someone else's unseen change, which makes R3 possible.
  - The same log supplies attribution, catch-up and contributor lists.
- **Cost**: one API round trip before others see a change. The 1 s target (SC-001) leaves room for this, but it must be measured.
- **Alternatives considered**:
  - *Acknowledge from memory, save sooner*: still loses acknowledged edits.
  - *Redis Streams as the log*: durability depends on how each self-hosted Redis is configured, and the bundled one is a single node.
  - *Broadcast first, log second*: faster, but peers can hold and re-submit changes that were never accepted.
  - *Give the live server its own database access*: it has none today, and this would put permission rules in two places.

### R2. Snapshots plus a log tail

- **Decision**: `Page.description_binary` stays the stored document. A new `PageCollabState` row records `head_seq` (last logged change) and `snapshot_seq` (last change included in the stored document). Loading means snapshot plus every later change. To save, a node first fetches and applies all changes after the last one it knows it has, then writes the snapshot with that number. The API ignores a snapshot older than the current one.
- **Rationale**: Existing readers (search, API, duplicate, export) keep working. Fetching the gap before saving also repairs any message Redis lost.
- **Recovery**: a Celery beat task finds pages whose tail has been waiting more than 5 minutes and asks the live server to compact them. This covers a node that died before saving.
- **First load**: conversion from HTML and the title migration become a compare-and-set. Several nodes may convert, the API keeps the first result, and all nodes use the stored one (F8).
- **Alternative considered**: merging Yjs in Python with `pycrdt`. Rejected: a new native dependency and a second implementation of the document format.

### R3. Decide access in one place, and re-check it

- **Decision**: Add `plane/utils/page_access.py` with one function that returns a person's capability for a page (`none`, `read`, `write`), based on the existing rules plus active workspace membership, project archive, lock and archive. Live access, commit, restore, history, embeds, export and catch-up all use it. It is applied at three points:
  1. **Connect**: the existing `live-access` call with the user's own cookie.
  2. **Every commit**: the API checks each submitter's session and write access in the same transaction as the append. Removed write access therefore stops changes at once.
  3. **Every 20 s**: each node re-checks all its open sessions in batches. The result can downgrade to read-only, restore write access, or close the connection.
- **Rationale**: 20 s plus two 5 s attempts is well inside 60 s. Polling also catches changes made by any code path, including bulk SQL. It covers sign-out and deactivation because the check loads the real session.
- **Outage**: if checks fail for 5 minutes after the last success, the session becomes read-only (FR-011). In practice changes stop sooner, because an unreachable API cannot log them. They wait on the device.
- **Definite and uncertain answers**: only an explicit `page_not_accessible` answer from the API counts as a denial. A bare 404, a 5xx or a timeout counts as "unavailable" and never deletes local data (F7).
- **Author identity**: the author of a change is the account that owns the submitting session. Each Yjs client ID is also bound to the first account that uses it on a page. A different account that submits new content under that ID is refused, because it could otherwise block or impersonate the real author.
- **Alternatives considered**: push-only invalidation (a missed event leaves access open; it can be added later to react faster), and signed capability tokens (cannot be withdrawn within 60 s without the same check).

### R4. One flag, owned by the API

- **Decision**: `FEATURE_COEDIT` is an API environment setting, default `0`. The live server and web client learn the mode from API responses and have no flag of their own.
- **Enforcement**: with the flag off, new endpoints return 404 and commits are refused. With it on, the old whole-document writes return 409.
- **Fail closed**: if the flag is on but `LIVE_SERVER_SECRET_KEY` is empty or a shipped default, co-edit stays off and a Django system check reports an error (F18). A known secret would expose internal endpoints.
- **Turning it off while in use**: sessions close with `mode-changed`, clients reload in the old mode, and nodes may still write final snapshots. The old read path compacts any remaining tail before serving a page. An old-mode write raises the log floor, so later catch-up requests get the full state.
- **Turning it on**: clients that do not announce the co-edit protocol version are refused with `client-upgrade-required`.
- **Alternatives considered**: a flag per phase (more combinations to test; the release order in FR-062 already separates phases), and an instance setting in the admin UI (that response is cached for 2 hours).

### R5. Client: keep unsent edits out of the network document

- **Decision**: In co-edit mode the client has two Yjs documents. The *editor document* is what the person sees. The *network document* is attached to Hocuspocus and holds only what the server has sent, plus at most one batch in flight. Local edits go to a queue in IndexedDB and are sent one batch at a time. A queue entry is deleted only when the server acknowledges it.
- **Rationale**:
  - With one document, Hocuspocus would upload the whole backlog in a single message on reconnect, before the client knows whether write access remains.
  - Refused edits stay separate, so they can be copied or discarded (FR-026) by rebuilding from the network document.
  - Batches stay under the message limit (FR-025), and "unsynced" is a real count.
- **Exactly once**: applying a Yjs change twice has no further effect, and each batch carries a stable ID that the log enforces as unique. Resending is safe.
- **Cost**: roughly double the document memory in the browser.

### R6. Local storage per account

- **Decision**: Use database names `plane-coedit:<userId>:<pageId>`, holding the document, the queue and the last position. Sign-out warns if anything is unsynced, then deletes that account's stores. An `access-denied` reply deletes that page's store. Resolved embed content is never stored.
- **Old stores**: the current store has no owner (F9). Before the flag is used, a small release starts recording the owner. On first co-edit open, an old store is imported only if its recorded owner is the current account and nobody else has used it. Otherwise it is deleted unread, because showing one person another's text is worse than losing an unowned cache.
- **Several tabs**: the Web Locks API lets one tab send entries left by a closed tab. If it is missing, duplicate sends are harmless.

### R7. No service worker

- **Decision**: Edits survive a restart and are sent when the page next loads. Starting the web app with no network at all is not added.
- **Rationale**: FR-020 requires the *edits* to survive a restart, and they do. An offline app shell affects caching and deployment for the whole product and deserves its own decision.
- **Limit to state in release notes**: a browser tab that is closed or reloaded while offline cannot show the page until the network returns.

### R8. Presence uses its own messages, not Yjs awareness

- **Decision**: Clients send only cursor, selection and section as a `presence.update` message. The server adds the identity, keeps entries in Redis with a 20 s expiry, and sends each recipient a view suited to them. Raw awareness messages are refused in co-edit mode. The client feeds the result into a local `Awareness` object, so the existing `yCursorPlugin` can draw cursors.
- **Rationale**: Hocuspocus sends identical awareness bytes to everyone and trusts what clients put in them. That fails FR-016 and FR-017.
- **Email**: presence never contains email, for anyone. That meets FR-015 and SC-007 by construction. The web client can show a colleague's email from the member list it already loads under existing rules. If a display name contains `@`, only the part before it is sent.
- **Recent activity**: a Redis sorted set of user ID and time, trimmed to 5 minutes.
- **Keep-alive**: the provider reconnects after 30 s of silence when awareness is off, so the server sends a presence heartbeat every 8 s. With each one it pings the connection, because a laptop that goes to sleep does not close it: whoever has not answered by the next heartbeat is no longer shown as present.

### R9. Embeds resolve over HTTP, per reader

- **Decision**: A new block node, `contentEmbed`, stores only `id`, `source_type` and `source_id`. The reader's browser asks the API to resolve references with that reader's own session. The live server sends only "this source changed" messages, and only to sessions that can currently read the source.
- **Placeholder**: restricted, deleted, unpublished, malformed and other-workspace sources all return the same `unavailable` result with no reason.
- **Nesting**: a resolved source contains references, not nested content. The client resolves each level separately and stops at 5 levels, 100 embeds, or a source already in its own ancestor chain.
- **Freshness**: page sources with open embeds are saved within 2 s instead of 10 s. Work item saves publish a change event. Clients also re-resolve every 30 s, which covers bulk updates and lost access.
- **Schema first**: the node is added to the editor schema, the live server and the API sanitizer in Phase 0, regardless of the flag. Only insertion is gated (F19).
- **Published pages**: no such surface exists (F20). The resolver requires an explicit audience and refuses `published` until one does. Presence is treated the same way.
- **Alternatives considered**: splicing content into the shared document (leaks to every reader, and into versions), and reusing `issue-embed-component` (it stores an entity name and has project and workspace attributes).

### R10. Restore is a new change

- **Decision**: The API checks access and asks the live server to build the change. The live server uses `updateYFragment` from `@tiptap/y-tiptap` to change the current document into the chosen version, for both title and body. It sends the change and the pre-restore content back to the API, which saves both in one transaction, only if `head_seq` has not moved. Otherwise the live server rebuilds and retries, up to 5 times.
- **Rationale**: A minimal difference keeps the identity of unchanged blocks, so simultaneous edits to them merge normally. Deleting everything and inserting the old version would discard them.
- **Known limit**: text typed at the same moment inside a block that the restore removes cannot appear in the result. When a client syncs queued edits across a restore, it keeps a copy of its earlier content and offers it to the person.
- **Embeds**: versions hold references only, so old versions resolve against today's access.

### R11. Export in a separate process, with a guarded fetcher

- **Decision**: The live server gathers content and images. A child process then renders the PDF with a stripped environment, a 512 MiB heap limit and a hard stop at 60 s. The renderer accepts only images already supplied to it as data, and never fetches.
- **External images**: a new `safe-fetch` uses Node's `http`/`https` with a custom `lookup`. It checks every resolved address and connects to the address it checked. Address literals are checked separately because `lookup` is not called for them. It allows `http` on port 80 and `https` on port 443, follows at most 3 redirects by hand with the same checks, and sends no cookies or credentials.
- **Uploaded images**: the API returns signed addresses only for assets that belong to the exported page or to a source the person can read. These come from our own API, may point to internal storage, and use a separate path that refuses redirects.
- **Image types**: PNG, JPEG, WebP and GIF, identified from content. SVG is refused because it can reference other files.
- **Diagrams**: the editor has no diagram block today. Diagrams are images or code blocks and export as such.
- **Alternatives considered**: headless Chromium (large dependency, much larger attack surface), `worker_threads` (limits do not cover native memory, and a crash can take down editing), and Celery (would need a second renderer in Python).

### R12. Templates are data, not text with placeholders

- **Decision**: A template is JSON that matches a strict schema with unknown keys refused. Content is a list of segments, each either literal text or one of seven named fields. No template string is ever parsed or evaluated. Django validates on upload and the live server validates again on export.
- **Alternatives considered**: Handlebars, Liquid or HTML/CSS templates. All need sandboxing and sanitizing that this avoids.

### R13. Testing

- **Decision**: API rules use pytest contract tests. The live server uses Vitest, with two real Hocuspocus nodes and Redis for multi-node cases, as `hocuspocus-v3.test.ts` does now. `apps/web` has no test runner, so queue, sync-state, presence and embed logic goes in `packages/editor`, which has Vitest. Web components stay thin and are checked with the scenarios in [quickstart.md](./quickstart.md).
- **Gap**: the repository's CI does not run these suites today. Reviewers must run them, or CI must be extended.

### R14. Two existing defects to fix outside the flag

- **Decision**: Fix F12 (version capture) and F15 (SSRF) as two small, separate changes ahead of Phase 0, active in both flag states.
- **Rationale**: FR-060 says flag-off behaviour stays as it is. Read literally, that would keep a security hole open and history broken. Without F12 there would also be no earlier versions to restore when the flag is first turned on.
- **Reviewer's choice**: each fix stands alone and can be dropped. Co-edit does not depend on either, because it uses its own version and export paths.

### R15. Operations

- **Decision**: Write security events and measurements as structured log lines through the existing loggers (`plane.coedit.audit`, `plane.coedit.metric`, and `@plane/logger` in the live server). Restores and long-offline merges are also stored in page history. When idle and fully synced, clients send a hash of their content, and the server counts mismatches. That measures SC-002.
- **Alternative considered**: a Prometheus endpoint. Rejected: a new dependency and an unauthenticated endpoint that no other app has.

### R16. No new runtime dependencies

`yjs`, `ioredis`, `ws`, `zod`, `sharp`, `@react-pdf/renderer`, `y-indexeddb`, `lib0` and Node built-ins cover everything. `lib0` and `y-protocols` are already installed; any package that newly imports one directly must declare it. The API uses DRF serializers for template validation.

## To verify while building

| Question | How | If it fails |
|---|---|---|
| Does commit-before-broadcast meet SC-001 with 50 people and 20 editors? | Load test at the end of Phase 0 | Increase batching; then add access caching of up to 5 s inside the commit check |
| Does `updateYFragment` run on the server without an editor view, and keep unchanged blocks? | Spike before Phase 4 | Fall back to block-level differences, matching blocks by their unique ID |
| Do editor extensions that read `provider` work with the two-document client? | Early Phase 0 test of `unique-id`, title editor and `PageRenderer` | Pass a small adapter with the provider members they use |
| Is the export process memory limit enough for 50 pages and 20 images? | Phase 5 load test | Adjust the limit; keep the process boundary |
