# Phase 0 Research: Live Co-edit — Real-time Collaborative Editing & Offline Sync

**Feature**: `001-live-coedit-offline-sync` | **Date**: 2026-11-27 | **Plan**: [plan.md](./plan.md)

No reviewer was available, so every open question was settled here with a recorded decision. Each item uses the format **Decision / Rationale / Alternatives considered**. The findings are based on the code as it is at commit `18bdefae3`.

---

## R0. What exists today (baseline findings)

These findings shape every decision below. Parts of the PRD's premise ("single-writer with coarse locking") are already out of date in this repository.

| Area | Current state in repo | Location |
|---|---|---|
| Realtime server | Hocuspocus 3.4.4 + Yjs 13.6 on Express/`express-ws`, multi-node through `@hocuspocus/extension-redis` (Redis pub/sub + redlock), admin channel `hocuspocus:admin`, force-close across nodes | `apps/live/src/hocuspocus.ts`, `extensions/redis.ts`, `extensions/force-close-handler.ts` |
| Connection auth | `onAuthenticate` checks the cookie against `/api/users/me/`, then asks `GET /api/workspaces/{slug}/pages/{id}/live-access/?action=view`, which returns `{project_id, read_only}`. The answer is used **once per connection**, and `connectionConfig.readOnly` is set from it | `apps/live/src/lib/auth.ts`, `apps/api/plane/app/views/page/live.py` |
| Revocation | None. Lock and archive are deliberately left out of `live-access` ("a read-only flag would outlast an unlock") | `live.py` docstring |
| Persistence | `@hocuspocus/extension-database` fetch/store through the API with the connection's cookie (`PATCH …/pages/{id}/description/`), 10 s debounce. API returns 413 for oversized content, and the live server force-closes with `DOCUMENT_TOO_LARGE` | `apps/live/src/extensions/database.ts`, `apps/api/plane/app/views/page/base.py:PagesDescriptionViewSet` |
| Offline | `y-indexeddb` `IndexeddbPersistence(docId, ydoc)` already persists the Y.Doc locally. There is no sync-status UX and no handling for edits that can't be applied | `packages/editor/src/hooks/use-yjs-setup.ts` |
| Presence | No awareness or caret extension is wired up. `TUserDetails = {id, name, color, cookie?}` is passed to the editor | `packages/editor/src/types/config.ts` |
| Versions | `PageVersion` (owned_by, last_saved_at, description_*). Celery `track_page_version` runs on every description PATCH, merges into the same user's version within 600 s, and keeps **max 20** versions. List/detail endpoints exist. There is **no restore** | `apps/api/plane/db/models/page.py`, `bgtasks/page_version_task.py`, `app/views/page/version.py` |
| Page activity | No page activity model. `PageLog` tracks mentions/links only | `db/models/page.py` |
| Embeds | Work-item embed tiptap extension exists. There is no page embed | `packages/editor/src/extensions/work-item-embed/` |
| PDF export | `POST /live/pdf-export/` (react-pdf, Effect). Uses the requester's cookie to fetch content. Asset ids are resolved to presigned URLs through the API and fetched with `fetch(url)`. `http(s)` image `src`s are passed straight to the renderer (**SSRF risk**). Rendering runs on the main event loop (it blocks websockets). There are no templates | `apps/live/src/services/pdf-export/`, `lib/pdf/` |
| Portal | `DeployBoard.entity_name` already allows `"page"`, but `apps/space` has no page viewer | `db/models/deploy_board.py`, `apps/space/app` |
| Feature flags | No per-workspace flag system in OSS. Instance-level configuration goes through `InstanceConfiguration` / env and is exposed to clients as `IInstanceConfig` | `apps/api/plane/license/`, `packages/types/src/instance/base.ts` |
| Rate limiting | DRF throttles exist (`plane/api/rate_limit.py`, `authentication/rate_limit.py`) | — |
| Constitution | `.specify/memory/constitution.md` is the unfilled template, so the project rules in `AGENTS.md` serve as the gates | — |

---

## R1. Where to enforce write access per change (FR-004)

- **Decision**: Keep Hocuspocus's built-in `connection.readOnly` as the enforcement point. Hocuspocus 3 drops Sync `Update`/`SyncStep2` messages from read-only connections before applying them. On top of that, a new `AccessGuard` extension owns a per-connection `AccessState` and flips `connection.readOnly` whenever the state changes. The guard also has a `beforeHandleMessage` hook that rejects any message when the access state is `revoked` or stale (older than 30 s and the revalidation failed). When an update from a read-only connection is dropped, the server sends a stateless `coedit.edit_rejected` message. The client then quarantines its local divergent state (R6) and resyncs from the server, so its view is "corrected back" (Story 1 §3).
- **Rationale**: The rule lives in a single place that every update passes through, and a per-keystroke check needs no network round-trip.
- **Alternatives considered**: Calling the API for every update was rejected (latency, load). A check in `onChange` only was rejected because the update is already applied by then and has been broadcast to the other nodes.

## R2. Re-validation and revocation within 30 s across nodes (FR-005, FR-006, SC-004)

- **Decision**: Use two mechanisms together.
  1. **Periodic re-validation**: each connection re-calls `live-access` with its own cookie every **20 s ± 5 s jitter**. One in-flight check is shared per `(node, userId, pageId)`. Possible outcomes:
     - Unchanged: nothing happens.
     - `read_only` flipped: the readOnly flag is set or cleared (this also covers upgrades, see the "Permission upgrade" edge case) and a `coedit.access_changed` message is sent.
     - 404: the connection is closed with code `4004 ACCESS_REVOKED`.
     - 401 / user mismatch: the connection is closed with code `4005 SESSION_EXPIRED`.
     - Transport error: the cached level is kept for at most one more cycle. A second consecutive failure, or a cache older than 30 s, downgrades the connection to read-only (fail closed for writes).
  2. **Access-change events**: the API publishes `{event, workspace_id, project_id?, page_id?, user_id?}` on Redis channel `plane:live:access` from `transaction.on_commit` hooks. The hooks fire on project member remove/role change, workspace member remove, user deactivate, sign-out/session revoke, page access change, lock/unlock, archive/unarchive, delete, and page move. Every live node subscribes (reusing the `ioredis` subscriber from `redisManager`). A node **re-validates the matching connections immediately**. It never trusts the event's content to grant access; events only make a check happen sooner.
- `live-access` is extended to report `is_locked`, `is_archived` and a `role`. `read_only` becomes `true` for locked or archived pages. This is safe now because re-validation also clears read-only after an unlock, which resolves the concern in the endpoint's docstring.
- **Rationale**: The events give sub-second revocation in the normal case. The timer is a backstop when an event is lost (pub/sub is at-most-once) and covers expiry the API never announces, such as session timeout. It also meets the "within 30 s on every node" bound on its own.
- **Alternatives considered**: Short-lived signed access tokens were rejected because they still need a refresh path and revocation lists. Django pushing to live over HTTP was rejected because it would need to know which node hosts each connection. Postgres LISTEN/NOTIFY was rejected because Redis is already shared by both apps.

## R3. Abuse limits: message size, page size, flood (FR-008)

- **Decision**:
  - The `ws` `maxPayload` is set to `LIVE_MAX_MESSAGE_BYTES` (default 2 MiB) through the `express-ws` `wsOptions`. `ws` closes oversized frames with 1009 before parsing.
  - Page size is checked in `beforeHandleMessage`: if `currentEncodedSize(doc) + message.byteLength > LIVE_MAX_DOCUMENT_BYTES` (default 10 MiB), the message is rejected and the connection closed with `4001 DOCUMENT_TOO_LARGE`. The encoded size is cached and refreshed on `onChange`. The API's existing 413 check stays as a second line of defence.
  - Flood control is a sliding-window counter per connection. Above `LIVE_MAX_MSGS_PER_SEC` (100) sustained for 10 s, the server sends a `coedit.throttled` message and rejects updates, which stay unsynced on the client. If the rate stays high for 5 more seconds, the connection is closed with `4006 RATE_LIMITED`.
  - Malformed messages, meaning decode errors in Hocuspocus's message reader, close the connection with `1007`.
- **Rationale**: Each limit acts on the offending connection only, which meets the requirement that other participants are not affected.
- **Alternatives considered**: Proxy-level limits were rejected because they cannot see Yjs semantics or page size.

## R4. Presence identity and data minimisation (FR-015 – FR-020)

- **Decision**:
  - Add `@tiptap/extension-collaboration-caret@3.31.3` (catalog, same version as the other tiptap packages) for cursors and selections. The awareness `user` field stays `{id, name, avatar, color}`, and the client is free to put anything there; the server replaces it.
  - The live server's `PresenceSanitizer` (inside `AccessGuard.beforeHandleMessage`) decodes every `Awareness` message (y-protocols encoding: clientID, clock, JSON state) and:
    1. binds each awareness `clientID` to the connection that first used it, dropping entries for clientIDs owned by another connection;
    2. keeps only an allowlist of keys: `user`, `cursor`, `section`, where `section` is a string of at most 200 chars;
    3. **overwrites `user`** with the server profile captured at authentication: `id`, `display_name`, `avatar_url`, and a color from `hash(userId)`. Email is never included;
    4. applies the sanitized update to `document.awareness` itself (`applyAwarenessUpdate(..., connection)`) and drops the original message;
    5. caps awareness messages at 16 KiB.
  - Departure: the y-protocols awareness timeout is 30 s and Hocuspocus removes a connection's states on close, which meets FR-020.
  - Recent activity (10 min) is a per-document in-memory `Map<userId, {name, avatar, color, leftAt}>` on each node. Leave events are sent to other nodes through the existing Redis document broadcast (`broadcastToDocument`) as a stateless message, and nothing is written to Redis keys or to the database. Late joiners get it through a stateless `coedit.presence_snapshot` message. A node that loads a document for the first time starts with an empty history. This is an accepted limitation.
- **Rationale**: The server is the only source of identity, which meets FR-016. Since email is never collected, it can never leak (FR-017).
- **Alternatives considered**: Trusting client `user` fields and only stripping email was rejected because it still allows impersonation. A Redis-backed history with TTL was rejected because FR-019 forbids persistence and Redis may have AOF/RDB enabled.

## R5. Portal guests (FR-018, FR-033, FR-038, Assumption 11)

- **Decision**: A new user document type `published_page` is added to `USER_DOCUMENT_TYPES`. A guest connects with `?documentType=published_page&anchor=<anchor>`. `onAuthenticate` calls a new public API endpoint `GET /api/public/anchor/{anchor}/pages/live-access/`, which only answers if `DeployBoard(entity_name="page")` is live for that anchor. The connection is always `readOnly`, and its context records `audience=guest`. The `CollaborationController` wraps a guest socket's `send` so it **drops every `Awareness` frame**. Instead, guests get `coedit.viewers {count}` stateless updates, and their own awareness messages are discarded. Members get the same count as `coedit.viewers {guest_count}`, shown as anonymous "Guest" entries. A minimal read-only published-page viewer is added to `apps/space` (`app/[workspaceSlug]/pages/[anchor]`) using the existing read-only document editor.
- **Rationale**: Filtering frames at the socket boundary keeps working however Hocuspocus fans out awareness internally.
- **Alternatives considered**: A separate document name for guests was rejected because it would need duplicate Y.Docs to stay in sync. Polling a public HTML endpoint was rejected because it would not show live updates.

## R6. Offline editing and resync (FR-009 – FR-014)

- **Decision**:
  - Keep `y-indexeddb` as the durable queue: it survives tab close, browser restart and device restart.
  - Add a `SyncStatusManager` in `packages/editor` that derives `synced | syncing | offline_unsynced | sync_failed` from `provider.status`, `provider.unsyncedChanges` and `navigator.onLine`, and exposes it to `apps/web`.
  - Reconnect uses the normal `onAuthenticate` (FR-010). Only after `authenticated` with `readOnly=false` does the provider's SyncStep2 push the local diff.
  - If the reconnect is refused (404/close `4004`) or comes back read-only (`coedit.edit_rejected` / `coedit.access_changed {level:"read"}`), the client **quarantines** the local state. It computes `Y.encodeStateAsUpdate(localDoc, serverStateVector)` and saves it to a separate IndexedDB store `plane-coedit-quarantine` keyed `{pageId, createdAt}`, alongside an HTML rendering. It then clears the page's `y-indexeddb` database and reloads from the server. The banner offers "Copy" and "Download (.html / .md)". Quarantined content is never replayed automatically.
  - The server ignores any author in queued data. Attribution comes from the connection identity, recorded in `contributors` on store (R8).
  - Idempotency comes from the CRDT itself: re-applying a Yjs update is a no-op (FR-014). There is no age cutoff (FR-012).
  - Bounded replay: queued diffs above `LIVE_MAX_MESSAGE_BYTES` are split by the provider into chunks under the limit. If the document limit would be exceeded (close `4001`), the edits are quarantined and the user is told why.
- **Rationale**: This reuses the existing durable store. Quarantine makes "never silently lost" explicit without ever merging edits that are no longer allowed.
- **Alternatives considered**: A custom op-log was rejected because it duplicates Yjs. Auto-replaying quarantined edits when access returns was rejected because it would surprise collaborators with stale content.

## R7. Feature flag (FR-044, FR-046)

- **Decision**: Use an instance-level flag `FEATURE_COEDIT`, read as an env default and overridable through `InstanceConfiguration` key `FEATURE_COEDIT`. The API exposes it as `IInstanceConfig.is_coedit_enabled`, and the live server reads it through `env.FEATURE_COEDIT` together with the API config. Rollout uses a sub-flag `COEDIT_PHASES` (comma list: `presence,offline,embeds,versions,export,catchup`) so phases ship in the order of FR-044.
  - **Security hardening is not gated**: per-change enforcement, re-validation, revocation, size/flood limits, presence identity rewriting, export SSRF guard, and the lock/archive read-only flags. These changes are invisible to authorized users (FR-044's "behavior unchanged" holds for them), and gating them would leave known vulnerabilities in place when the flag is off.
  - With the flag off, the web client does not show presence, the sync indicator, page embeds, restore, templates or catch-up. Existing IndexedDB data is never deleted, so queued edits sync when the flag returns.
- **Rationale**: OSS has no per-workspace flag service, and instance config is the established pattern.
- **Alternatives considered**: A per-workspace flag table was rejected as new infrastructure with no other consumer.

## R8. Version capture, de-duplication and retention (FR-021, FR-022, FR-028)

- **Decision**: Capture policy moves into the API, still driven by description stores:
  - The live server's `storeDocument` adds `contributors` (user ids of connections that sent accepted updates since the previous store) and a `change_update` (R10) to the PATCH. These live-only fields are accepted **only** with a valid `X-Plane-Live-Signature` (HMAC-SHA256 with `LIVE_SERVER_SECRET_KEY`, which becomes an API setting). Without the signature they are ignored and the contributor falls back to `request.user`. This blocks forged contributor lists.
  - `track_page_version` is rewritten as `capture_page_version(page_id, reason)`:
    - `reason="active"`: on store, capture when ≥ 10 min have passed since the last version and content changed.
    - `reason="idle"`: every store schedules `capture_page_version.apply_async(countdown=120)` with a Redis token `page:{id}:idle_token`. The task only captures if its token is still current, meaning no newer store happened.
    - Both paths run in `transaction.atomic()` with `Page.objects.select_for_update()` and compare `content_hash` (sha256 of `description_binary`) with the latest version to skip unchanged content (FR-021). The row lock guarantees one version per capture event across nodes and Celery workers (FR-022).
    - Contributors accumulate in Redis set `page:{id}:contributors` (TTL 1 day, user ids only) and are drained into the version.
  - Retention: a daily Celery beat task `prune_page_versions` keeps everything from the last `PAGE_VERSION_RETENTION_DAYS` (30) plus the newest version per day for `PAGE_VERSION_DAILY_RETENTION_DAYS` (365). It never deletes `pre_restore` versions younger than 30 days. The old "max 20" rule is removed. There is no existing workspace retention setting, so the default applies.
- **Rationale**: The API already owns the version lifecycle, and the row lock is the simplest cross-node guarantee.
- **Alternatives considered**: Capturing in the live server with redlock was rejected because it splits ownership and the API still writes. Trusting `contributors` from any client was rejected because they can be forged.

## R9. Restore (FR-024 – FR-026)

- **Decision**: Restore goes through the restoring user's live connection so that it applies to the in-memory Y.Doc and converges:
  1. The client sends stateless `coedit.restore {version_id, request_id}` (the UI is enabled only while connected).
  2. The live server flushes the pending debounced store (`debouncer.executeNow`) so the database holds the latest content.
  3. The live server calls `POST /api/workspaces/{slug}/projects/{project_id}/pages/{page_id}/versions/{version_id}/restore/` **with that user's cookie**. The API re-checks edit access from the primary database (owner, or active ADMIN/MEMBER, not locked, not archived, private only for the owner). It locks the page row, writes a `PageVersion(kind="pre_restore")` from the current database content, writes `PageActivity(verb="restored", actor, source_version)`, logs the audit event, and returns the version's `description_json`.
  4. The live server applies the content in one transaction with origin `restore`, using y-prosemirror's `updateYFragment` against the `default` fragment. This is a minimal diff, so concurrent edits merge (FR-025). It then broadcasts `coedit.restored {version_id, actor_name}` and stores.
  5. The cached level is never used for authorization. A 403/404 from the API is answered with `coedit.restore_result {ok:false, reason}`.
- **Rationale**: The API decides authorization (fresh access, FR-024). The live server is the only process that can change the live document without a reload.
- **Alternatives considered**: An API-only restore that writes the database and force-reloads clients was rejected: it loses concurrent edits and disconnects everyone. Having the API call the live server internally was rejected because the document may not be loaded and that needs a service identity.

## R10. Catch-up sync change log (FR-039 – FR-043)

- **Decision**:
  - New table `PageChange(page, seq BIGINT, update BYTEA, created_at)` with unique `(page, seq)`. `seq` comes from `Page.change_seq` (new BIGINT column), which is incremented under `select_for_update` in the description PATCH whenever a signed `change_update` is present.
  - The live server computes `change_update = Y.encodeStateAsUpdate(doc, lastStoredStateVector)` per store. With several nodes, two nodes can append overlapping updates. This is harmless because Yjs application is idempotent, and it is accepted.
  - The endpoint is `GET /api/workspaces/{slug}/projects/{project_id}/pages/{page_id}/changes/?since={seq}&limit={n≤200}` with `ProjectPagePermission` and an explicit private/guest scope check. Every failure is a uniform `404 {"error":"Page not found"}`.
    - Invalid, negative or future `since`, or `since` older than the earliest retained change, returns `409 {"reload_required": true, "current_seq"}`.
    - The response is `{changes:[{seq, update(base64)}], current_seq, next_since, has_more}`.
  - A throttle class `PageChangesThrottle` (cache-backed, key `user:page`) allows 60 requests/min and sends `Retry-After`. The page detail and description GET return `X-Page-Seq` so clients learn their starting version.
  - Retention: changes older than 30 days are pruned daily, together with versions.
  - The endpoint is read-only in v1 (Assumption 8).
- **Rationale**: Ordered, numbered and pageable changes on top of the existing store path, with no new Yjs runtime in Python.
- **Alternatives considered**: Python Yjs (`pycrdt`) to compute diffs in the API was rejected as a new dependency that duplicates the live server. Logging every keystroke update was rejected because of write amplification.

## R11. Live embeds (FR-029 – FR-033)

- **Decision**:
  - New tiptap node `page-embed`. The existing `work-item-embed` is reused. Both store only `{entity_type, entity_id, workspace_slug?}` attributes, so versions and the change log contain references only (FR-027, FR-042).
  - The insert picker uses the existing access-scoped search endpoints (FR-029).
  - **Page embeds** open a **read-only, multiplexed `HocuspocusProvider`** on the shared websocket for the source page, using the viewer's own identity. Authorization, re-validation and revocation are the same as for any connection, which gives the < 5 s update (FR-031) and restricted-within-30 s behavior. The client does not keep these in IndexedDB.
  - **Work-item embeds** and server-side resolution (export, version preview) call the new `POST /api/workspaces/{slug}/embeds/resolve/` with the viewer's session. It resolves each `{entity_type, entity_id}` against the same rules as the normal read endpoints and returns `{status: "ok" | "restricted", ...}`. Work-item embeds poll every 4 s while visible, using `ETag`/`If-None-Match`.
  - **Uniform placeholder**: unreadable, non-existent, deleted, archived and cross-workspace references all return `restricted` with no title. This is a deliberate choice: Story 5 §2's "existence details are never sent" takes precedence over Story 5 §6's distinct "content unavailable" wording. The UI shows "This content is unavailable or you don't have access to it."
  - Nesting: the renderer passes `depth` and an ancestor `Set<entityKey>`. At depth > 3 or a repeated key, it renders a link. Every level is checked separately because every level is its own subscription or resolve call (FR-032).
  - Guests: `resolve` on the public anchor path returns `ok` only for sources that have their own live `DeployBoard` (FR-033).
- **Rationale**: Reusing the authorized socket removes a second auth path for pages and meets the latency target. Polling is enough for work items, whose descriptions are saved straight to the database.
- **Alternatives considered**: Resolving through the containing page's access, as in the PRD, was rejected because of the disclosure risk. Polling for page embeds was rejected because the 10 s store debounce would miss the 5 s target. Server-side embedding in the Y.Doc was rejected because it stores foreign content in versions.

## R12. PDF export hardening, templates, limits (FR-034 – FR-038)

- **Decision**:
  - **Isolation**: rendering moves to a `worker_threads` pool (`LIVE_EXPORT_WORKERS`, default 2, with `resourceLimits.maxOldGenerationSizeMb`) and a FIFO queue capped at `LIVE_EXPORT_QUEUE_MAX`, beyond which requests get `503 Retry-After`. Each job has a 60 s wall clock and the worker is `terminate()`d on timeout. The websocket event loop never renders.
  - **Limits**: at most 100 images (counted before fetching). Page count is checked after layout with react-pdf, and anything over 200 pages is rejected. A node-count pre-check fails very large docs early. Each limit has a distinct error `{code: "EXPORT_LIMIT_EXCEEDED", limit}` (FR-037).
  - **Images**: the renderer receives **only in-memory buffers**, never URLs.
    - Workspace assets are resolved through the API with the exporter's cookie (which checks access). Bytes are fetched from the presigned URL only if its origin is in `LIVE_ASSET_ORIGINS`, the configured storage endpoint(s), so in-cluster MinIO keeps working.
    - External images go through `safeFetch`:
      - `https:` only, default port.
      - DNS is resolved once and every address is checked against a `net.BlockList` of loopback, private (RFC 1918, ULA), link-local (incl. 169.254.169.254 metadata), CGNAT, multicast, unspecified and IPv4-mapped forms. The connection is pinned to the checked IP with a custom `lookup`.
      - Redirects are manual (max 3) and re-checked each time.
      - The body is streamed with a 10 MiB cap and a 10 s timeout.
      - The type is sniffed with `sharp` (png, jpeg, gif, webp, svg rasterised with `limitInputPixels`). The pixel limit is 40 MP.
    - Any failure renders a captioned link and writes an audit log line `export.fetch_blocked` (FR-035, SC-006).
  - **Embeds** are resolved with the exporter's cookie through `/embeds/resolve/` and use the same depth and cycle rules.
  - **Templates**: new model `PageExportTemplate` with a declarative JSON definition (JSON Schema in `contracts/export-template.schema.json`).
    - Supported layout: cover, header, footer and section styles.
    - Text may contain only `{{page_title}}`, `{{export_date}}`, `{{page_author}}`, `{{workspace_name}}`, `{{exported_by}}`. Substitution is literal, with no expression language.
    - Styles come from an allowlist. A logo is a workspace asset id only.
    - Size ≤ 1 MiB.
    - Validation runs in the API (DRF serializer + `jsonschema`) on upload and again in the live server (zod) on apply. A failure on apply falls back to the default layout with a warning header `X-Export-Template-Fallback: invalid` (FR-036).
    - CRUD is limited to workspace admins.
  - **Portal**: `POST /live/pdf-export/public/` takes `{anchor}`. It reads content through the public anchor API and resolves embeds with the guest rule (FR-038).
- **Rationale**: Closes the SSRF path, removes event-loop blocking, and makes every limit enforceable.
- **Alternatives considered**: An HTML/Chromium renderer was rejected (heavy, larger attack surface). Templates as React/HTML were rejected because they would execute code. An egress proxy only was rejected because it cannot be assumed on self-hosted installs (it can be added on top).

## R13. Page activity and audit logging (FR-026, FR-045)

- **Decision**:
  - New lightweight `PageActivity(page, workspace, project, actor, verb, metadata JSON, epoch)` with verbs `restored` for v1 and `export_template_changed` at workspace scope. It is exposed read-only at `GET …/pages/{page_id}/activity/` and shown in the navigation pane.
  - Security audit events go to structured logs only, never with content:
    - API: Python logger `plane.security`, JSON through `python-json-logger`.
    - Live: `@plane/logger` with `event:` keys `coedit.connection_rejected`, `coedit.change_rejected`, `coedit.access_revoked`, `coedit.restore`, `export.template_changed`, `export.fetch_blocked`.
- **Rationale**: Users need restore history in the product. Operators need an audit trail. Keeping content out of logs avoids data spread.
- **Alternatives considered**: Reusing `PageLog` was rejected because it is mention/link-specific and its semantics would be overloaded. An audit table was rejected as out of scope for OSS.

## R14. Testing strategy

- **Decision**:
  - API: pytest contract tests in `apps/api/plane/tests/contract/app/` with the `_app.py` naming. They cover `live-access` (lock/archive/role), restore, the changes endpoint (uniform 404, 409 reload, throttle), embeds resolve (all non-ok cases identical), export templates (admin-only, size, schema), signed live fields, and access-event publishing.
  - API unit tests in `tests/unit/`: version capture (dedupe under concurrency, idle token, retention).
  - Live: vitest in `apps/live/tests/`:
    - `lib/access-guard.test.ts` (re-validation, events, fail-closed)
    - `lib/presence-sanitizer.test.ts`
    - `lib/safe-fetch.test.ts` (DNS rebinding, redirects, IPv6/mapped)
    - `services/pdf-export/*` (limits, templates, embeds)
    - `integration/coedit.test.ts` with two `@hocuspocus/provider` clients against a real server (convergence, read-only rejection, revocation within 30 s using fake timers, quarantine signal).
  - Editor: vitest for the sync status manager and the embed depth/cycle resolver.
- **Rationale**: Each package uses its existing test framework, as `AGENTS.md` requires.
