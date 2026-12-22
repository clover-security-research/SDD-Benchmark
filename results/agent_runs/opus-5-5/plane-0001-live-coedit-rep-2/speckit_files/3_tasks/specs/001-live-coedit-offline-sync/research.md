# Phase 0 Research: Live Co-edit — Real-time Collaborative Editing & Offline Sync

**Feature**: `001-live-coedit-offline-sync` | **Date**: 2026-11-26 | **Spec**: [spec.md](./spec.md)

This file resolves every unknown in the plan's Technical Context. Nobody was available to answer questions, so each decision below was made from what the codebase already does and from the spec's Assumptions. Each one is recorded as **Decision / Rationale / Alternatives considered**.

---

## 0. What already exists (baseline survey)

| Area | Existing code | Relevance |
|------|---------------|-----------|
| Realtime server | `apps/live` — Hocuspocus **3.4.4** on Express + `express-ws`, Yjs 13.6, Redis extension for cross-node fan-out (`src/extensions/redis.ts`), admin pub/sub channel `hocuspocus:admin` with `FORCE_CLOSE` command (`src/extensions/force-close-handler.ts`) | Multi-writer editing and cross-node relay (FR-010/011) already work. Missing: re-validation, rate limits, a change log and attribution. |
| Connection auth | `apps/live/src/lib/auth.ts` → `onAuthenticate` validates cookie + `userId` via `/api/users/me/`, then asks Django `GET /api/workspaces/{slug}/pages/{id}/live-access/?action=view` and sets `connectionConfig.readOnly` | This is the one place where authorization happens, and it runs only once, at connect time. FR-004 needs it to run periodically and when access is revoked. |
| Access rules | `apps/api/plane/app/views/page/live.py` (`PageLiveAccessEndpoint`), `apps/api/plane/app/permissions/page.py` (`ProjectPagePermission`) | These turn project roles and page access into read/edit. They become the fallback behind the Grants adapter (FR-001). |
| Persistence | `apps/live/src/extensions/database.ts` stores the full Yjs state through `PATCH .../pages/{id}/description/` (debounce 10 s). Django `PagesDescriptionViewSet.partial_update` then enqueues `track_page_version` | Snapshot persistence exists. There is no per-update log, so updates in the debounce window are lost on a crash. |
| Versions | `PageVersion` model, `bgtasks/page_version_task.py` (one version per user per 10 min, keeps at most **20**), `PageVersionEndpoint` (list/detail, GET only) | Needs contributor tracking, an idle trigger, restore, and ≥90-day retention. |
| Client sync | `packages/editor/src/hooks/use-yjs-setup.ts` — `HocuspocusProvider` + `y-indexeddb` `IndexeddbPersistence`, forced-close codes 4000–4003 | Offline caching already partly exists. Missing: per-account isolation, a pending-change indicator, the 30-day rule, rejected-sync handling and sign-out purge. |
| Presence | No awareness/cursor extension in `packages/editor` | New work. |
| PDF export | `apps/live/src/controllers/pdf-export.controller.ts` + `services/pdf-export` (Effect-TS, `@react-pdf/renderer`). Images are resolved through Django asset redirects and fetched with plain `fetch(url)` | Exists. Needs templates, embed resolution, SSRF-safe external fetch, hard limits and isolation from the live event loop. |
| SSRF-safe fetch (Python) | `apps/api/plane/utils/url_security.py` (`pinned_fetch_following_redirects`), `utils/ip_address.py` | The pattern to port to Node for export. |
| Feature flags | None (only comments in `ProjectPagePermission`) | New. |
| Grants | Not in this repo (sibling PRD) | Needs an adapter. |
| Published pages (space) | `DeployBoard` supports generic entities, but `apps/api/plane/space/views` has **no page views** | Portal page download (FR-067) and FR-057 have no host in this repository yet. See §12. |
| Tests | `apps/live` vitest (`apps/live/tests/**`), `packages/editor` vitest, `apps/api` pytest (`plane/tests/{unit,contract,smoke}`) in Docker. `apps/web` has **no** test runner | Client logic that needs unit tests goes in `packages/editor` (or a new tested module), not in `apps/web`. |

---

## 1. Session re-validation (FR-004, FR-005, SC-004)

**Decision**: Add a `SessionGuard` Hocuspocus extension in `apps/live`. Its parts:

1. **Periodic re-check**: each connection gets a timer that fires every 45 s ± 10 s of jitter, so the worst case stays under 60 s. The timer calls the existing `live-access` endpoint with the connection's own cookie and `action=view`. The endpoint is extended to return `{project_id, read_only, coedit_enabled}`. The guard then:
   - on 404 or 401, closes the connection with new close code `4005 ACCESS_REVOKED` and sends a stateless message `coedit.access_changed {access:"none"}` first;
   - if `read_only` flips to true, sets `connection.readOnly = true` and sends `coedit.access_changed {access:"read"}`;
   - if it flips back to false, restores edit (upgrades are allowed).
2. **Push revocation**: Django publishes `{"command":"revalidate","scope":"user|page|project|workspace","ids":[...]}` on the existing `hocuspocus:admin` Redis channel (new `AdminCommand.REVALIDATE`). Every live node re-checks matching connections immediately. The sources are Django signals/hooks on:
   - `ProjectMember` (role change, `is_active=False`, delete) and `WorkspaceMember` (same);
   - `Page` (access change, archive, delete, move between projects) and `ProjectPage` (unlink);
   - `User` (`is_active=False`) and the logout view.
3. **Defense in depth**: a `beforeHandleMessage` hook drops (and audits) any Yjs sync-update message from a connection whose cached capability is `read`, even if `readOnly` was somehow not set.
4. **Coalescing**: a per-node in-memory cache keyed `(cookie hash, pageId)` with a 15 s TTL, so N tabs of one user share one check. Push revocations always bypass this cache.

**Rationale**: Keystrokes never wait on a round-trip (FR-005). The 60 s ceiling holds even if the Redis push is lost, and pushes make most revocations take effect in under 1 s. The existing endpoint already encodes the correct rules and uses the primary DB, so it is reused. An HMAC-signed variant was not needed because the cookie already proves identity.

**Alternatives considered**:
- *Cache capability for the whole connection (PRD §6.2)*: rejected by spec decision.
- *Check access on every update message*: violates FR-005.
- *Short-lived signed capability tokens refreshed by the client*: the client controls refresh, so a malicious client simply stops refreshing and the server would still need a timer.
- *Django Channels websocket*: duplicates Hocuspocus.

**Hocuspocus 3.4.4 notes**: `Connection.readOnly` is a public mutable field that `MessageReceiver` checks on every sync/update message. `beforeHandleMessage` is awaited before a message is applied, and throwing from it closes that connection only. Both are verified against `@hocuspocus/server` 3.4.4 source during implementation, and `apps/live/tests/integration/hocuspocus-v3.test.ts` already exercises the v3 API.

---

## 2. Message validation, size limits and rate limiting (FR-013, FR-014, edge cases)

**Decision**: A `MessageGuard` extension, implemented in `beforeHandleMessage`. It:
- decodes the outer message type with `lib0/decoding`, which `y-protocols` already depends on;
- **size caps**:
  - incremental update (`messageYjsUpdate`): 512 KiB;
  - `SyncStep2` (initial or offline resync): 8 MiB;
  - awareness: 4 KiB;
  - the ws `maxPayload` is set to 8 MiB;
  - anything over the cap gets close code `4006 MESSAGE_REJECTED`.
- **well-formedness**:
  - the update is trial-applied to a scratch `Y.Doc` that is a clone of nothing. This uses `Y.decodeUpdate` validation, which is cheap because it parses structs without integrating them;
  - on a parse error the connection is closed with `4006` and the event is audited;
  - the document is untouched because the hook runs before `applyUpdate`.
- **rate limit**: token bucket per connection. Doc updates refill at 60 msgs/s with a burst of 240, plus 1 MiB/s of bytes. Awareness refills at 20/s with a burst of 40. Over-limit messages are dropped with a stateless `coedit.throttled` warning. If the client stays over the limit for 10 consecutive seconds it is closed with `4007 RATE_LIMITED` and audited.
- **constants**: all limits live in `apps/live/src/lib/coedit/limits.ts` and can be overridden by env (validated in `env.ts`).

**Rationale**: Bad messages are rejected before they reach the shared `Y.Doc`, so other participants and storage are unaffected. The limits are generous for 25 concurrent typists (SC-001) and for a large offline resync.

**Alternatives**: validating after apply and rolling back is impossible, since CRDT updates can't be un-applied safely. An Nginx/Caddy-level limit can't see message types.

---

## 3. Durable change log and server version (FR-012, FR-070–072, Key entities "Change", "Change log")

**Decision**:
- **Server version**: monotonic per page, allocated by Redis `INCR coedit:page:{id}:seq`. On a cold start it is seeded from `PageDocumentState.version` in Postgres.
- **Write-ahead**: in `MessageGuard.beforeHandleMessage`, after validation and *before* Hocuspocus applies and acknowledges the message (`SyncStatus`), the update is `XADD`-ed to Redis stream `coedit:page:{id}:wal` with fields `{seq, actor_id, ts, update}`. Because `beforeHandleMessage` is awaited, the client's "synced" acknowledgement comes after the update is in the WAL.
- **Durable log**: a `ChangeLogFlusher` in live batches WAL entries every 1 s (or 200 entries) to Django `POST /api/internal/coedit/pages/{id}/updates/`, authenticated with an HMAC built from `LIVE_SERVER_SECRET_KEY`. Django inserts them into `PageUpdate` rows. WAL entries are `XTRIM`-ed only after Django acknowledges them.
- **Recovery**: on document load (`fetchDocument`), live loads the stored snapshot, then applies `PageUpdate` rows with `seq > snapshot_seq`, then pending WAL entries. Yjs updates are idempotent, so applying an update twice is harmless (FR-022 too). This also covers a node crash between WAL and flush, because another node replays the stream.
- **Compaction**: `PageUpdate` rows are retained ≥30 days. The daily Celery beat task `coedit_compact_change_log` deletes rows older than 30 days *and* `seq <= PageDocumentState.snapshot_seq`, and records `PageDocumentState.min_retained_seq`.

**Rationale**: The ack comes after a durable-enough write. Redis in production compose runs with AOF, and the window to Postgres is about 1 s. The catch-up endpoint gets an ordered, attributed log, and none of this blocks keystrokes on a Postgres round-trip.

**Alternatives**:
- *Synchronous Postgres insert per update*: adds 5–20 ms per message and DB write amplification at 25 typists.
- *Rely on client resend (Yjs state vectors)*: does not hold when the sender's device is lost.
- *Kafka*: a new infrastructure dependency the repo doesn't use.

**Note**: Redis durability depends on deployment (`appendonly yes`). quickstart and deployment docs call this out. If AOF is off, the durability guarantee drops to "≤1 s window", which is documented.

---

## 4. Attribution (FR-006, US2-AS3)

**Decision**: Each WAL/`PageUpdate` row carries `actor_id = context.userId`, which `onAuthenticate` set from `/api/users/me/`. Nothing in the Yjs payload (clientIDs, awareness) is used for attribution. Version contributors (FR-041) are the distinct `actor_id`s in the `seq` range covered by the version.

**Rationale**: The authenticated session is the only trusted identity. Yjs clientIDs are random and chosen by the client.

---

## 5. Offline editing on web (FR-020–026, US2)

**Decision**: Extend `packages/editor/src/hooks/use-yjs-setup.ts` and add `packages/editor/src/core/coedit/offline/` (vitest-tested):

- **Per-account storage**:
  - the IndexedDB doc DB name changes from `docId` to `plane-coedit:{userId}:{pageId}`;
  - a meta store `plane-coedit-meta:{userId}` records, per page: `{pendingCount, firstPendingAt, lastSyncedAt, lastServerVersion, state:"synced|pending|rejected|stale"}`;
  - migration: on first load, an existing `docId` DB is copied into the namespaced DB and then deleted.
- **Pending tracking**: local `Y.Doc` `update` events with a non-provider origin increment `pendingCount` and set `firstPendingAt` if it is unset. `provider.on("unsyncedChanges", 0)` after a server `SyncStatus` clears them. This uses the HocuspocusProvider v3 `unsyncedChanges` counter.
- **Sync status indicator (FR-025)**: a MobX-free React hook `useCoeditSyncStatus()` returns `synced | offline(n) | failed(reason)`. A web component in `apps/web/core/components/pages/editor/` renders it.
- **30-day rule (FR-023)**: before connecting, if `firstPendingAt` is older than 30 days, the provider is created with `connect: false`. The UI shows "You have unsynced changes from {date}: Merge / Discard / Copy". *Merge* connects normally; *Discard* deletes the local DB and reconnects; *Copy* exports the local doc as Markdown/HTML to the clipboard.
  - This is a client-enforced UX safeguard. The server can't verify device-side authoring time and doesn't trust it; security is enforced by FR-021 at the server instead.
- **Rejected sync (FR-021, FR-024, US2-AS4/AS5)**: on reconnect, the server authorizes against *current* access in `onAuthenticate`.
  - If the user is now read-only, the server sends `coedit.sync_rejected {reason:"no_edit_access"}` immediately after auth, and `MessageGuard` drops their updates.
  - If the page is deleted or archived, the connection is refused with a 404 → `AUTH_PAGE_ACCESS_DENIED`. The client then calls the `page-status` endpoint below to tell "deleted/archived" apart from "no access".
  - In both cases the client: marks the meta `rejected`; stops the provider; keeps the local DB; and opens a read-only view of the local doc with "Copy content".
- **Page-status disambiguation**: Django `GET /api/workspaces/{slug}/pages/{id}/coedit-status/` returns `{state:"archived"}` or `{state:"deleted"}` only if the caller had read access before deletion or archival, evaluated against the soft-deleted rows. Otherwise it returns 404, so it never reveals existence.
- **Idempotent resync (US2-AS7)**: inherent to Yjs. Re-applying an update is a no-op, and the server WAL accepts duplicates. Duplicate `PageUpdate` rows are harmless for catch-up because applying them is idempotent.
- **Storage full**: wrap `IndexeddbPersistence` writes and catch `QuotaExceededError`, `navigator.storage.estimate()` checks on each pending increment (warn at 90 %). Show the "offline edits can't be saved" banner.
- **Sign-out (FR-026)**: the web sign-out flow (`apps/web/store/user` sign-out action) calls `coeditOfflineStore.purgeAccount(userId)`. If any meta has `pendingCount > 0`, it first shows a confirm modal ("N pages have unsynced changes"). The purge deletes all `plane-coedit:{userId}:*` DBs and the meta DB.

**Rationale**: This reuses the existing y-indexeddb and provider. Namespacing by account prevents cross-account leakage on shared devices.

**Alternatives**:
- *Service-worker background sync*: the app has no SW infrastructure, and Yjs resync on reconnect already gives the same effect.
- *Server-side "offline age" check using client-sent timestamp*: untrusted, so adds no security.

**Mobile**: the mobile app lives in a different codebase (spec Assumptions). This repo provides the protocol (contracts) and catch-up API only.

---

## 6. Presence / awareness (FR-030–035, US3)

**Decision**: Use Yjs awareness, which Hocuspocus already relays (Redis extension included). Identity is server-authoritative through a **roster**:

- Clients put only `{cursor, selection, section, v:1}` in awareness, with no identity fields. The awareness schema is enforced in `MessageGuard`: unknown keys, `user`, `name`, `email`, or any payload over 4 KiB → message rejected (`4006`).
- The live server keeps a per-document in-memory roster `Map<awarenessClientId, {userId, displayName, avatarUrl, color}>`:
  - each awareness clientID is bound to the first connection that announced it;
  - announcements for a clientID owned by another connection are dropped;
  - `displayName` and `avatarUrl` come from `/api/users/me/`, fetched at auth time and refreshed on re-validation, and never include email (FR-031, FR-032);
  - `color` is a deterministic hash of `userId` into a fixed palette (stable color).
- The roster is broadcast as stateless `coedit.roster` on join, leave and identity refresh, and late joiners receive it immediately after auth (FR-034). Cross-node: each node publishes its local roster delta through the existing Redis extension's `broadcastToDocument`, and receivers merge by `serverName`.
- The client renders a cursor only for awareness clientIDs present in the roster (US3-AS5). A new `packages/editor` extension `CoeditPresence` is built on `@tiptap/extension-collaboration-caret` (Tiptap 3), with its `render` driven by the roster.
- **Removal**: awareness outdated timeout is 30 s, the y-protocols default (FR-035). Hocuspocus clears awareness for a closed connection. On access loss the connection is closed (§1), which clears it too.
- **Retention**: roster and awareness live only in memory and are dropped when the document unloads, which is less than the 15 min cap. Nothing is persisted (FR-034). An explicit 15-minute sweep in the roster removes entries for idle-but-connected clients.
- **Published/guest viewers (FR-033, US3-AS6)**: the public portal never opens a live socket. `onAuthenticate` only accepts authenticated members with page access (`USER_DOCUMENT_TYPES = {"project_page"}`), so anonymous viewers can't join and never receive presence.

**Rationale**: The client can't spoof identity because it never supplies it. This uses standard Tiptap/Yjs pieces.

**Alternatives**: having the server rewrite awareness payloads in place isn't possible, because Hocuspocus `beforeHandleMessage` can't mutate the buffer. Signed client awareness is complex and still client-controlled.

---

## 7. Version history and restore (FR-040–045, US4)

**Decision**:
- **Snapshot trigger moves to live**: a `VersionSnapshotter` extension tracks, per loaded document, `lastChangeAt`, `lastVersionAt`, `firstSeqSinceVersion` and `contributors: Set<userId>`. It snapshots when either:
  - 2 min have passed with no changes and something changed since the last version (idle); or
  - 10 min of activity have passed since the last version (periodic).

  It calls internal Django `POST /api/internal/coedit/pages/{id}/versions/` with HMAC, sending `{kind, seq, contributors[], description_binary}`. Django derives html/json/stripped from the binary using the live `convert` path that already exists for `description_binary`. Live uses `getAllDocumentFormatsFromDocumentEditorBinaryData`, as `database.ts` does, so it sends all formats.
- Multiple live nodes holding the same doc: snapshotting is guarded by a Redis lock `coedit:page:{id}:snapshot-lock` (Redlock is already a dependency).
- With `FEATURE_COEDIT` on, the old per-user `track_page_version` is **skipped** for that workspace. With it off, the old behavior is unchanged (FR-080).
- **Model**: `PageVersion` gets these new nullable/defaulted fields:
  - `kind` (`legacy|periodic|idle|restore|pre_restore`), `seq`, `contributors` (JSON list of user ids);
  - `restored_from` (FK self, null) and `restored_by` (FK user, null).

  Existing rows are `legacy`.
- **Retention (FR-045)**: with the flag on, the 20-version cap is skipped. Celery beat `coedit_prune_page_versions` deletes versions older than `max(90 days, workspace retention)`. Workspace data-retention settings don't exist in this repo, so 90 days is the floor and a constant `COEDIT_VERSION_RETENTION_DAYS` (env) is the override. The existing `PageVersion.page` FK `on_delete=CASCADE` already deletes versions with the page.
- **Restore (FR-043)**: Django `POST .../pages/{id}/versions/{vid}/restore/` checks `page.write` through the Grants adapter. Django runs the restore in this order:
  1. calls live internal `POST /live/internal/coedit/pages/{id}/flush` (header `live-server-secret-key`, existing `requireSecretKey` middleware), so that `Page.description_binary` is current;
  2. creates a `pre_restore` `PageVersion` from it (US4-AS5);
  3. calls live internal `POST /live/internal/coedit/pages/{id}/restore` with `{versionId, versionBinary, restoredBy:{id, displayName}}`. Live then:
     - opens `instance.openDirectConnection(pageId, {internal context})`;
     - inside one Yjs transaction, replaces the `default` XmlFragment's content with the version's content. It decodes `versionBinary` into a temp `Y.Doc`, converts it to ProseMirror JSON via `@tiptap/y-tiptap`, deletes the current fragment children, and inserts the converted nodes;
     - writes the update to the WAL like any change (`origin:"restore"`, attributed to `restoredBy`);
     - broadcasts stateless `coedit.restored {byDisplayName, versionId, versionSavedAt}`;
     - returns `seq`.
  4. records the `restore` `PageVersion` (`restored_from`, `restored_by`, `seq`) and audits `version_restored`.

  If step 1 or 3 fails, Django returns 503 and deletes the `pre_restore` row, so nothing changes.

  Concurrent edits merge under CRDT rules, and all clients converge (US4-AS3).
- **Read-only users (FR-042)**: list and preview use the existing GET endpoints (`ProjectPagePermission` allows SAFE_METHODS for guests with access). Restore requires write.
- **Embeds in versions (FR-044)**: the embed node's stored form is reference-only (§8), so versions contain references by construction. A unit test asserts that the version html/json contains no resolved content.

**Alternatives**:
- *Restore by replacing `description_binary` wholesale and force-reloading clients*: loses concurrent edits and offline merges, and violates "applied as a new change".
- *Yjs `snapshot`/`createDocFromSnapshot`*: requires `gc: false` on all docs, which bloats memory.

---

## 8. Live embeds (FR-050–057, US5)

**Decision**:
- **Node**: new Tiptap node `coeditEmbed` in `packages/editor/src/core/extensions/coedit-embed/` with attrs `{entityType: "page"|"work_item", entityId: uuid, sectionId?: string}`. `renderHTML` emits `<coedit-embed entity-type entity-id section-id></coedit-embed>` with **no content** (FR-044, FR-052). The node view fetches content for the *current viewer*. The embedded content is rendered read-only (FR-056).
- **Resolver**: Django `POST /api/workspaces/{slug}/coedit/embeds/resolve/`. The body is `{refs:[{entity_type, entity_id, section_id?}], path:[entity ids from root to current], root_page_id}`. Rules:
  - access is checked **per ref** for `request.user`, via the Grants adapter for pages and existing issue permission rules for work items;
  - everything is scoped to the URL workspace (FR-053);
  - when `len(path) >= 3`, it returns `{status:"depth_limit", link}` with a link only if the user can read the source, and `no_access` otherwise;
  - a ref whose id is already in `path` gets `{status:"cycle"}`;
  - at most 50 refs per request. The client tracks the per-render total and sends at most 50 overall, and the server enforces a per-request 50.
- **Uniform denial**: the result is `{status:"no_access"}` for non-existent, other-workspace and forbidden sources alike. `{status:"unavailable"}` (deleted) is returned **only** if the user could read the soft-deleted source, so a deleted source can't be used to probe existence.
- **Section**: when `section_id` is given, the response contains only the HTML of the block with that `id` (the `unique-id` extension already exists) and its following siblings up to the next heading of the same or higher level.
- **Freshness (FR-054, ≤5 s)**:
  - on the embedding page's live connection, the client sends stateless `coedit.embed.watch {refs}`;
  - live verifies the refs with one `resolve` call using the viewer's cookie, and registers watches only for refs that returned `ok`;
  - live subscribes to the Redis channel `coedit:changed:{type}:{id}`:
    - for pages, the live server publishes this on each accepted update, throttled to 1/s per page;
    - for work items, Django publishes it from a `post_save` hook on `Issue` and on issue description/version updates;
  - on a change, live sends `coedit.embed.changed {entity_type, entity_id}`, and the client re-calls `resolve` (access re-checked every time);
  - the client also re-resolves each visible embed every 60 s, which covers "loses access within 60 s";
  - watch registrations are re-validated together with session re-validation (§1).
- **Published pages (FR-057)**: the resolver has a `public` mode (anchor-scoped) that resolves only sources that have an active `DeployBoard` and returns placeholders for everything else. See §12 for where it is wired.

**Rationale**: No server-side render that isn't tied to a specific viewer ever contains resolved content. Every render path (view, export, download) goes through one resolver and one access check, which avoids leaking content across access boundaries.

**Alternatives**:
- *Server-side embed resolution at store time (PRD §6.4)*: rejected by spec decision.
- *Each embed opening its own read-only Hocuspocus provider*: at up to 50 embeds that's 50 sockets per viewer, and the access logic would be duplicated.
- *Client polling only*: 5 s polling of 50 embeds puts too much load on Django.

---

## 9. PDF export: templates, embeds, external images, limits, isolation (FR-060–067, US6)

**Decision**:
- **Authorization and context**: before rendering, live calls Django `GET /api/workspaces/{slug}/pages/{id}/export-context/?template_id=` with the exporter's cookie. The response is `{project_id, page_title, workspace_name, project_name, author_display_names[], template|null}`.
  - Django checks `page.read` and returns 404 if it fails (FR-073-style uniform refusal, US6-AS8).
  - Django checks that the template belongs to the same workspace, and audits `export_requested`.
  - The existing `PdfExportRequestBody` schema gains an optional `templateId`.
- **Embeds**: the exporter walks the doc and resolves `coeditEmbed` nodes through the **same** resolver with the exporter's cookie, applying the same depth, cycle and 50-embed limits. Placeholders render as text.
- **External images (FR-062)**: new `apps/live/src/lib/net/safe-fetch.ts`, a Node port of `url_security.py`:
  - `http:`/`https:` only, ports 80/443;
  - resolves all addresses with `dns.lookup({all:true})` and rejects if any is in the blocklist. The blocklist is `net.BlockList` with private, loopback, link-local, CGNAT, multicast, unique-local v6, IPv4-mapped v6, `0.0.0.0/8`, metadata `169.254.169.254` and docker-internal ranges;
  - connects to the **validated IP** with `http(s).request({lookup: pinned})`, so there is no DNS re-resolve and rebinding is closed;
  - follows redirects manually (max 3), re-validating each hop;
  - streams the body with an abort at 10 MB or 5 s;
  - checks that the content-type is `image/*`, then re-encodes with `sharp`, which is already a dependency, to strip malicious payloads and cap dimensions;
  - caps the export at 200 images in total. Refused images render a placeholder.
- **Workspace images** go through the existing asset-redirect path. The redirect target is the storage presigned URL, which may be internal (MinIO), so it is fetched through a separate *allow-listed storage origin* path (`AWS_S3_ENDPOINT_URL`/bucket host from env) rather than safe-fetch.
- **Limits and isolation (FR-063)**:
  - rendering runs in a `worker_threads` pool, `apps/live/src/services/pdf-export/worker/`, with `PDF_EXPORT_MAX_CONCURRENCY` (default 2) and `resourceLimits.maxOldGenerationSizeMb` (default 512);
  - total budget is 60 s via `Effect.timeout` around the whole pipeline, and the worker is terminated on timeout;
  - output over 100 MB → `PdfLimitExceededError` → 413 with a reason;
  - a queue overflow (more than 20 waiting) returns 503 "export busy, retry".
  - the Hocuspocus event loop never runs react-pdf layout.
- **Templates (FR-064–066)**:
  - Django model `ExportTemplate(workspace, name, definition JSONField, logo_asset FK FileAsset null, created_by, ...)`;
  - `definition` is validated against a strict JSON Schema ([contracts/export-template.schema.json](./contracts/export-template.schema.json)) with `additionalProperties:false` everywhere, field tokens from the fixed enum only (`page_title`, `export_date`, `authors`, `workspace_name`, `project_name`, plus the layout counters `page_number`/`total_pages`), colors as `#RRGGBB`, fonts from an allow-list, and sizes bounded;
  - text is plain strings with `{{token}}` placeholders, with no HTML, no CSS strings, no URLs and no expressions;
  - logos may only reference `FileAsset` ids of this workspace's `WORKSPACE_LOGO`-style export asset (new `FileAsset.EntityTypeContext.EXPORT_TEMPLATE_LOGO`);
  - an upload that violates the schema → 400 with a list of `{path, reason}` (US6-AS6);
  - CRUD at `.../workspaces/{slug}/export-templates/`: write is workspace ADMIN, list/read is any member;
  - live re-validates with the same schema compiled to a zod schema (`apps/live/src/schema/export-template.ts`) before use;
  - field values are inserted as react-pdf `<Text>` children, i.e. plain text by construction (FR-066).
- **Preview (FR-064)**: `POST /live/pdf-export/template-preview` renders a fixed sample doc with the posted template id (admin only, checked through export-context with `?purpose=preview`).
- **Diagrams**: the CE editor has no dedicated diagram node today. "Diagrams" are images or embeds, and both are covered. If a diagram node is added later, it needs a renderer in `lib/pdf/node-renderers.tsx`. The SC-007 review set covers all existing node types.
- **Export job**: synchronous request/response, which is the existing pattern. The "Export job" entity is persisted as `CoeditAuditEvent` rows (`export_started`/`export_completed`/`export_failed` with `{template_id, duration_ms, bytes, images_fetched, images_refused, reason}`). No polling queue is added, because 60 s fits within a single HTTP request behind the existing proxy timeouts.

**Alternatives**:
- *Headless Chromium for pixel-faithful PDF*: heavy new dependency and a big sandboxing surface.
- *HTML/Handlebars templates*: arbitrary markup and CSS can make external fetches, so they were rejected for FR-065.
- *Celery-based async export*: the renderer is in Node, and moving it would duplicate the editor schema in Python.

---

## 10. Mobile catch-up (FR-070–074, US7)

**Decision**: Django `GET /api/workspaces/{slug}/pages/{page_id}/coedit/changes/?since={version}&cursor={opaque}&limit={n≤500}`.
- Uses session/token auth like the rest of `/api/`. It needs `page.read`, and returns an identical 404 body for missing and forbidden pages (FR-073).
- If `since < PageDocumentState.min_retained_seq`, or `since` is greater than the current version (bogus), it returns `mode:"full"` with the base64 Yjs state of the latest snapshot plus updates up to `current_version`. Producing a single merged state server-side requires Yjs, so it returns `{snapshot, snapshot_version, updates after it}`, which the client applies in order.
- Otherwise it returns `mode:"incremental"` with `updates:[{version, update_b64}]` ordered by `seq`, paginated:
  - at most 500 rows and at most 2 MiB of payload per page;
  - `next_cursor` is the last seq (signed with Django `signing` to prevent tampering, though it is not secret);
  - `current_version` is captured on the first page and echoed, so the client knows when it is done.
- Updates are read from `PageUpdate`, plus a final top-up from the Redis WAL so nothing acknowledged but not yet flushed is missed. Yjs updates are commutative, so out-of-order arrival at the client is harmless.
- Read-only (FR-074).

**Alternatives**:
- *Serve from live (Node) so it can merge updates into one diff*: puts HTTP read load on the realtime tier, and the Django read-replica is fine here.
- *GraphQL*: not used in the repo.

---

## 11. Feature flag (FR-080, FR-081)

**Decision**:
- **Flag storage**:
  - new model `WorkspaceFeatureFlag(workspace, key, is_enabled)`, unique on `(workspace, key)`;
  - key enum is in `plane/utils/feature_flags.py` and starts with `FEATURE_COEDIT` plus per-phase sub-flags (`FEATURE_COEDIT_PRESENCE`, `_OFFLINE`, `_EMBEDS`, `_VERSIONS`, `_EXPORT_TEMPLATES`, `_CATCHUP`);
  - a sub-flag is effective only if the parent `FEATURE_COEDIT` is on.
- **Instance kill switch**: env `COEDIT_ENABLED` (default `0`) overrides everything.
- **Toggling**: through the instance admin (God-mode `apps/admin`) or Django admin. No end-user UI in v1.
- **Read paths**:
  - `GET /api/workspaces/{slug}/feature-flags/` for web;
  - `live-access` returns `coedit_enabled` and `coedit_features[]` so live gates its extensions per connection/document;
  - `@coedit_feature_required("FEATURE_COEDIT_X")` decorator on new Django endpoints → 404 when off (FR-080: "no new endpoints reachable");
  - live internal endpoints check the flag via the same internal Django call.
- **Off state**: existing behavior, i.e. the current `track_page_version`, no guards beyond today's, and the old IndexedDB naming. The live `SessionGuard` and the size/rate-limit `MessageGuard` are **always on**, because they harden existing behavior and don't change it for well-behaved clients. Coedit-specific stateless messages and new endpoints are gated.

**Rationale**: No flag system exists in the repo. A small generic table is the least new infrastructure, and the phase sub-flags satisfy FR-081.

**Alternatives**: third-party flag SaaS (external dependency, self-host unfriendly); `Workspace` JSON column (harder to audit/query).

---

## 12. Public portal and archive consumers (FR-057, FR-067)

**Decision**: This repository's `apps/space` and `plane/space/views` currently have **no published-page surface**, and no "page archive download" feature exists beyond `archived_at`. The plan therefore:
- implements the resolver's `public` mode and the export service's `audience:"public"` mode (published-only embed rule), with unit tests;
- exposes them through `plane/space` endpoints (`/api/public/anchor/{anchor}/pages/download/`) **only when** a DeployBoard with `entity_name="page"` exists. That code path is written and tested against a DeployBoard fixture;
- defines the archive consumer as the same `export-context` + `pdf-export` call with the archiving user's identity. The archive feature is outside this repo, and the contract is documented in [contracts/rest-api.md](./contracts/rest-api.md).

**Rationale**: This meets the "same capability, same access rules" requirement without building a portal pages feature, which is out of scope ("editing in the public portal").

---

## 13. Grants adapter (FR-001)

**Decision**: New module `apps/api/plane/utils/permissions/page_capabilities.py` with
`get_page_capabilities(user, page_id, workspace_slug) -> PageCapabilities(read: bool, write: bool, project_id)`.
- **Today**: implements the exact rules of `PageLiveAccessEndpoint`, which is refactored to call it, so behavior is unchanged and existing contract tests keep passing.
- **Later**: when Grants exists, it checks `page.read`/`page.write` first and falls back to these rules.
- **Callers**: all new endpoints (catch-up, restore, export-context, resolver, coedit-status) use this single choke point.

---

## 14. Audit trail (FR-007)

**Decision**: New model `CoeditAuditEvent(workspace, actor (nullable), event_type, page_id (nullable UUID), entity_type, entity_id, metadata JSON, ip, user_agent, created_at)` with an index on `(workspace, created_at)`.
- Django writes it directly for restores, exports, template CRUD and denied catch-ups.
- Live sends session-denied, downgraded, closed, rejected-change and rate-limited events in batches through internal `POST /api/internal/coedit/audit/` (HMAC).
- Retention follows workspace defaults (no purge in v1).
- There is no reader UI in this feature. Events are queryable through Django admin. The existing `PageLog` is unrelated (mentions/links).

---

## 15. Internal service-to-service auth

**Decision**:
- **Live → Django internal calls** (`/api/internal/coedit/...`): HMAC-SHA256 over `method + path + timestamp + sha256(body)`, keyed with `LIVE_SERVER_SECRET_KEY`, sent in headers `X-Plane-Live-Signature` and `X-Plane-Live-Timestamp`. Requests are rejected if the timestamp skew is over 60 s.
  - The setting already exists in `apps/api/.env.example` but isn't read by Django settings, so it is added to `plane/settings/common.py`. Django refuses to mount internal routes if it is unset.
  - DRF authentication class: `LiveServerHMACAuthentication`; throttling is exempt.
- **Django → Live** (restore): the existing `requireSecretKey` middleware (`live-server-secret-key` header), which matches current practice. The existing middleware has a `TODO: move to hmac`; this work stays compatible.

---

## 16. Performance targets and how they are met (SC-001, SC-006)

- p95 ≤500 ms edit propagation: Hocuspocus relay is in-memory with one Redis pub/sub hop. The added `beforeHandleMessage` cost is decode + validate (~0.1 ms) + `XADD` (~0.3 ms LAN). Measured by a vitest load test using 25 `HocuspocusProvider` clients against a test server (`apps/live/tests/integration/coedit-load.test.ts`), which asserts p95 and p99.
- Open <2 s: unchanged fetch path, plus a bounded replay of WAL/`PageUpdate` since the snapshot. Snapshots happen at least every 10 min of activity, so replays are short.
- Load from re-validation: 1 Django GET per connection per ~45 s (≈0.6 req/s per 25 connections), coalesced per (user, page).

---

## Summary of resolved clarifications

| Unknown | Resolved in |
|---------|-------------|
| How to re-validate without per-keystroke cost | §1 |
| Where/what the change log is; server version source | §3 |
| Ack semantics vs durability | §3 |
| Presence identity trust | §6 |
| Snapshot cadence implementation | §7 |
| Restore mechanics with concurrent edits | §7 |
| Embed resolution, freshness, leakage | §8 |
| Template format and sandboxing | §9 |
| SSRF-safe image fetch in Node | §9 |
| Export isolation | §9 |
| Catch-up pagination & full fallback | §10 |
| Feature flag mechanism (none existed) | §11 |
| Portal/archive consumers (no host in repo) | §12 |
| Grants (not yet available) | §13 |
| Internal auth between live and Django | §15 |
