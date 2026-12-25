# Phase 0 Research: Live Co-edit

No `NEEDS CLARIFICATION` markers remain. The repo already contains a baseline (Hocuspocus v3 server with Redis extension, per-connection `live-access` check, `PageVersion`, IndexedDB-backed Yjs provider, React-PDF export). Decisions below extend it.

## Baseline found in the repo
- `apps/live/src/lib/auth.ts`: `onAuthenticate` validates the cookie user, then calls Django `GET /api/workspaces/<slug>/pages/<id>/live-access/` and sets `connectionConfig.readOnly`. Check happens only at connect.
- `apps/live/src/extensions/`: Logger, Database (fetch/store `Page.description_binary`), Redis, TitleSync, ForceCloseHandler (cross-node close over Redis admin channel).
- `apps/api/plane/app/views/page/live.py`: permission logic (membership, private pages, guests). Denials are 404.
- `apps/api/plane/db/models/page.py`: `PageVersion` (no kind/contributors); `bgtasks/page_version_task.py` merges versions by same owner within 600 s.
- `apps/live/src/lib/pdf/`: React-PDF; `image` nodes pass `src` straight to `<Image>` (no SSRF guard). `apps/api/plane/utils/url_security.py` has a Python DNS-pinned fetch but the exporter is Node.
- No feature flag, no revocation recheck, no rate/size/editor limits, no presence sanitization, no embeds, no catch-up.

## Decisions

### D1 Feature flag
- **Decision**: Env flag `FEATURE_COEDIT` (default off) read by API (`settings/common.py`) and live (`env.ts`), surfaced to web via the existing instance/config endpoint. Phases are code-level gates under the same flag. Flag off → live server keeps current behaviour (connect-time check only, no new extensions); stored content stays plain `description_binary/html`, so turning the flag off loses nothing.
- **Rationale**: Spec FR-034 requires one flag; env matches how the repo configures features. **Alternatives**: DB-backed per-workspace flag (more infra, deferred); per-phase flags (more operational surface).

### D2 Permission evaluation entry point
- **Decision**: Extract the logic in `PageLiveAccessEndpoint` into one function (`evaluate_page_capability(user, workspace_slug, page_id) -> edit|read|none`) used by live-access, embeds, versions, export, catch-up. When "Grants" lands only this function changes.
- **Rationale**: Spec assumption; avoids divergent checks. **Alternatives**: duplicating checks per endpoint (drift risk).

### D3 Revocation within 60 s (FR-006)
- **Decision**: Two paths. (a) Live server `permission-recheck` extension re-calls `live-access?action=view` per connection every 30 s (jittered) using the connection's stored cookie; on 404 → close with `PERMISSION_REVOKED` close code and audit-log; on read_only flip → set `connection.readOnly`. (b) Django signals (project member role/active change, page access/lock/delete/archive) publish `revoke` on the existing Redis admin channel so ForceCloseHandler acts immediately. Reconnect repeats full auth (FR-007).
- **Rationale**: Bounded cost (1 call/30 s/connection, not per keystroke); push gives fast path, poll is the guarantee. Reads primary DB (already the case). **Alternatives**: per-message check (violates FR-006 and SC-004); JWT with expiry (cookie sessions are the repo model).

### D4 Limits (FR-008)
- **Decision**: Hocuspocus `beforeHandleMessage`/`onConnect` guard extension: max message bytes (default 1 MiB, also WebSocket `maxPayload`), token bucket per connection (default 100 msg/s, burst 200), editor cap per page (default 50; excess edit connections get read-only or are refused with `TOO_MANY_EDITORS`), page-size cap checked in `onStoreDocument`/before applying (existing 413 handling kept). Violations close only the offending connection.
- **Alternatives**: Proxy-level limits only (cannot see Yjs semantics, cannot protect multi-tenant node).

### D5 Authorship (FR-004)
- **Decision**: Yjs updates carry no trusted author. The server records contributors from `context.userId` in `onChange` (set in `onAuthenticate` from the cookie-verified user) into a per-document contributor set persisted with each version. Any client-supplied identity (awareness `user.id`, stateless messages) is ignored/overwritten.
- **Alternatives**: Per-update signed author in the update log (kept: `PageUpdate.author` is server-set, see D12).

### D6 Presence (FR-012..014)
- **Decision**: `awareness-sanitizer` decodes each inbound awareness message (`y-protocols/awareness`), keeps only `{user:{name,avatar,color}, cursor, selection, section}` with type/length checks, **replaces** name/avatar with server-known values from `context`, and re-encodes before broadcast; malformed → drop. For connections whose role is guest, awareness is not forwarded; they receive only an anonymous count via stateless message. Late-joiner set is the live awareness map; a Redis list (TTL 300 s) holds recent presence with the same fields. Disconnect clears awareness via Hocuspocus/y-protocols timeout (30 s outdated timeout configured).
- **Rationale**: Email never enters the awareness path. **Alternatives**: trust client payload and filter in UI (violates FR-012).

### D7 Offline editing (FR-009..011)
- **Decision**: Keep IndexedDB persistence (`use-yjs-setup`). Yjs updates are commutative and idempotent → FR-011 and merge (FR-009) hold without server code. Replay authorization is the connection's authorization (D3/FR-007): a read-only/denied connection discards inbound updates and the provider is told via stateless `update-rejected`; the editor keeps the local doc and offers copy/export. Max-age: client sends `offlineSince` in the connection token params; if `now - offlineSince > MAX_OFFLINE_AGE` (30 d default) the server opens the socket **read-only for writes** and sends stateless `offline-review-required`; the web UI shows a review/merge dialog (diff of local vs server) and, on confirmation, reconnects with `offlineReviewed=1` (UX gate only — the security gate remains permission). 
- **Alternatives**: Server-side op queue with timestamps (rewrites CRDT semantics, not needed).

### D8 Embeds (FR-015..018)
- **Decision**: New Tiptap nodes `pageEmbed {pageId, blockId?}` and `workItemEmbed {workItemId}` store **references only** (so Yjs state, `PageVersion`, snapshots contain no resolved content). Client calls `POST /api/workspaces/<slug>/pages/embeds/resolve/` with refs; Django evaluates capability per reference with D2/work-item permission, enforces depth 3, cycle detection (visited set of page ids incl. the container), total bytes (256 KiB default) and time budget (2 s), returning `{status: ok|no_access|limit|missing}`; `no_access` and `missing` are indistinguishable (generic placeholder, no title/metadata). Work items return an allow-listed field subset. Freshness: client re-resolves on a 5 s ETag poll and on the source's `updated_at` stateless hint when the source doc is open; export uses the same resolver with the exporter's identity.
- **Alternatives**: Embed content copy in Yjs (leaks, violates FR-018); live-subscribe to source Yjs doc (extra sockets, auth cost; deferred).

### D9 Versions & restore (FR-019..022)
- **Decision**: Live `versioning` extension saves a version every 5 min while changed and on document idle/unload (`afterUnloadDocument`/idle debounce) via Django (`POST .../versions/` with service secret, contributors from D5). `PageVersion` gains `kind` (`auto|idle|pre_restore|restore`), `contributors`, `restored_from`. Retention: keep ≥90 d or 100 versions whichever keeps more; a Celery beat task prunes only beyond both. Restore: browser → Django `POST .../versions/<id>/restore/` (edit permission, audit) → Django calls live internal `POST /live/internal/pages/<id>/restore` (secret key). Live (on the node owning the doc; Redis extension propagates) saves a `pre_restore` version, then applies the target state as a **new Yjs transaction** on the live doc (clear fragment, apply content from version binary into fragment) so every client converges, then records a `restore` version. A per-page Redis lock serializes concurrent restores.
- **Alternatives**: Overwrite DB and force reconnect (loses concurrent edits, slower, unsafe).

### D10 PDF export safety (FR-023..028)
- **Decision**: Pre-fetch all images in Node before rendering (`safe-fetch`): allow product-hosted assets via existing authenticated asset path; external URLs must be `https`/`http`, DNS-resolved once, **all** addresses public (reject loopback, private, link-local, CGNAT, ULA, metadata ranges, IPv4-mapped IPv6), connect to the validated IP (pinned `lookup`), manual redirect loop (max 3, re-validate each hop), size cap 10 MiB, 10 s timeout, MIME allow-list (png/jpeg/webp/gif; sharp-verified and rasterized), failure → placeholder. Rendered via data URIs so `<Image>` never fetches. Limits: render timeout 60 s, output ≤50 MiB, memory guard via page-count cap, per-workspace concurrency (Redis semaphore, default 3). Embeds resolved through D8 with the exporter's cookie identity. Published-page download/archive call the same service entry point.
- **Alternatives**: Move rendering to Python (rewrite); rely on network egress policy only (defence in depth, not sufficient).

### D11 Export templates (FR-025, FR-027)
- **Decision**: `ExportTemplate` model (workspace-scoped, admin-only CRUD, enterprise-plan gated by an existing plan/instance check). `definition` is JSON validated by a strict schema (`contracts/export-template.schema.json`): `cover`, `header`, `footer` as arrays of typed blocks (`text`, `field`, `rule`), fields limited to `page.title|date|author|page_number`, styles limited to an enum/number-range allow-list, no URLs, no images, size ≤16 KiB, nesting ≤3. Validated on save in Django and again in live before rendering; render budget enforced by block-count cap. Exporters may only pick `is_approved` templates.
- **Alternatives**: HTML/CSS templates (arbitrary resource loading, XSS, cost) — rejected.

### D12 Catch-up (FR-029..031)
- **Decision**: `update-log` extension appends each accepted Yjs update (post-authorization, server-set author) to `PageUpdate (page, seq bigserial, update bytes, author, created_at)` in batches (≤1 s) with a per-page monotonically increasing `seq` assigned in a single writer path (DB sequence per row, ordering by `seq`). Live responses expose the last persisted `seq` in a stateless `seq` message so clients can resume without gaps. `GET .../pages/<id>/updates/?since=<seq>&limit=` returns ordered updates (base64) with `next` cursor; when `since` is older than the compaction horizon or gap > 500 updates it returns `{snapshot_required: true, snapshot_url}` (full state + `seq`). Compaction folds updates older than retention into the latest snapshot. Authorization: D2 `read`; unauthorized or unknown page → identical 404; DRF throttle scope `page_catchup`.
- **Rationale**: "version" in the spec = `seq`; applying updates in order is idempotent so overlap with live is safe (FR-031). **Alternatives**: state-vector diff endpoint (stateless but needs server to load doc; kept as the snapshot fallback).

### D13 Multi-node & durability (FR-032, FR-033)
- **Decision**: Keep Hocuspocus Redis extension (+ redlock already in deps) for multi-instance sync. Durability: lower store debounce for flag-on (e.g. 2 s debounce/10 s maxDebounce), `onStoreDocument` flush on unload/SIGTERM (existing drain server), and update-log (D12) as write-ahead record acked before persistence. Reopen after eviction uses `fetch` of stored binary.
- **Alternatives**: Sticky sessions only (not durable).

### D14 Audit logging (FR-035)
- **Decision**: `lib/audit.ts` (live) and `plane.utils.logging` (api) emit structured events `{event, userId, pageId, workspaceId, outcome, at}`; never content. Events: access_denied, revocation_disconnect, offline_replay_rejected, restore, template_change, export.

### D15 i18n and UI
- **Decision**: All new strings added to `packages/i18n/src/locales/<lang>/*.json` for every locale using the `translate` skill; UI uses `@plane/propel` / `@plane/blocks` primitives and MobX stores in `apps/web/store`.
