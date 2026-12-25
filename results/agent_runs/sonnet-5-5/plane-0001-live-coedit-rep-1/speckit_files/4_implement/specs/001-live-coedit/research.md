# Research: Live Co-edit

All Technical Context items were resolvable from the repository; no NEEDS CLARIFICATION remain.

## Repository findings (what already exists)

- `apps/live`: Hocuspocus server (`hocuspocus.ts`), Redis extension (multi-node fan-out), Database extension
  (store/fetch of `description_binary`, debounce 10 s), `ForceCloseHandler` (cluster-wide close), `onStateless`
  (already drops stateless events from read-only connections), PDF exporter (`@react-pdf/renderer`, Effect).
- `apps/api/plane/app/views/page/live.py`: `live-access` endpoint — per-connection check with the user's cookie,
  returns `{project_id, read_only}`, 404 on denial, reads the primary DB. Contract tests exist.
- `packages/editor`: `use-yjs-setup.ts` with `HocuspocusProvider` + `y-indexeddb`, forced-close codes 4000–4003,
  `work-item-embed` extension.
- `PageVersion` model and read-only `PageVersionEndpoint`; no restore, no retention, no audit.
- **Not present**: a "Grants" model (spec assumes it from a sibling PRD), a `FEATURE_COEDIT` flag, any awareness
  filtering, update log / server version counter, export templates, SSRF protection in the PDF image fetch
  (`services/pdf-export/pdf-export.service.ts` calls bare `fetch(url)`).
- `plane.utils.url_security` / `ip_address` provide pinned-IP, redirect-aware, size-capped fetching in Python.

## Decisions

### D1 — Keep Hocuspocus/Yjs; Django remains the sole access authority
- **Decision**: Live server asks Django (`live-access`) for capability; no access logic duplicated in Node.
- **Rationale**: Already implemented and tested; avoids policy drift; Grants will plug in behind that endpoint.
- **Alternatives**: Embedding permission SQL in Node (drift, two sources of truth); JWT capability tokens (cannot
  express revocation within 30 s without a denylist).

### D2 — Grants dependency
- **Decision**: Introduce a single Python function `get_page_capability(user, workspace_slug, page_id)` used by
  `live-access`, versions, embeds, export, and sync. Today it wraps the existing role/owner/private/guest rules;
  when Grants lands it delegates to it. Assumption recorded: Grants is *not* in this checkout.
- **Rationale**: One seam; the feature is deliverable now and swaps cleanly later.
- **Alternatives**: Block on Grants (stalls rollout); build Grants here (out of scope).

### D3 — Revocation ≤ 30 s
- **Decision**: Per-connection capability cached ≤ 10 s in-process; a revalidator re-checks every connection on a
  15 s timer (jittered, batched per document, de-duplicated per user+page); Django publishes
  `access_changed {pageId|userId|workspaceId}` on Redis (from signals on member/role/page access/lock/delete
  changes) for immediate re-check. On deny: send force-close message + close with a new code 4004 (existing
  `ForceCloseHandler`/close-code pattern); on downgrade: set `connection.readOnly = true` in place.
- **Rationale**: Worst case ≈ 10 s cache + 15 s timer < 30 s; common path stays at cache speed (SC-004).
- **Alternatives**: Cache for connection lifetime (rejected by spec FR-006); check on every message (too costly).

### D4 — Write enforcement
- **Decision**: Connections get `readOnly` from `live-access`; additionally a `beforeHandleMessage` extension
  rejects Sync-Update messages from read-only connections, oversize frames (default 1 MiB update / 20 MiB doc),
  and rates over a token bucket (default 50 updates/s, burst 200); repeat offenders are closed (4005). Identity is
  taken only from the authenticated context, never from message content; awareness `user` fields are overwritten.
- **Rationale**: Hocuspocus readOnly already drops writes; the explicit guard adds logging/audit (FR-043) and limits.

### D5 — Presence
- **Decision**: Yjs awareness; server-side `awareness-filter` rebuilds each state as
  `{user:{id,name,avatar,color}, cursor, selection}` from the authenticated context + size cap (1 KiB), ignoring
  client-supplied identity. Stale states drop via the y-protocols 30 s awareness timeout plus on socket close.
  Guests (published pages via `apps/space`) are not given sockets in this feature; the portal stays read-only HTTP,
  so FR-014 is satisfied by construction, with an anonymous count endpoint deferred.
- **Alternatives**: Separate presence service (extra infra); trusting client awareness (spoofable).

### D6 — Offline resync
- **Decision**: Reuse `y-indexeddb` for device persistence. The Yjs merge is idempotent (FR-019). On reconnect the
  normal socket path re-runs `onAuthenticate` (access re-check). Client stores `lastSyncedAt`; if offline age >
  30 days (server-published `OFFLINE_MAX_AGE_DAYS`), the client holds queued updates in a *review* state and only
  sends after explicit confirmation. If denied, the client keeps the local doc and shows a "copy out" dialog.
- **Rationale**: Age enforcement is advisory on the client but the server cannot see offline age for the socket
  path; for the HTTP sync path (D9) the server enforces it from `created_at` supplied in the request and rejects
  `stale` unless `confirmed=true` accompanies it.
- **Alternatives**: Custom op queue (re-invents CRDT); server-only enforcement (impossible for socket handshake).

### D7 — Embeds
- **Decision**: New TipTap node `pageEmbed` storing only `{type: "page"|"issue", id}`; content resolved at render
  time by `POST /embeds/resolve/` with the *viewer's* credentials, returning content or a typed placeholder
  (`no_access`, `unavailable`, `cycle`, `depth`, `limit`). Server renders limits: depth 3, cycle set, ≤ 20 embeds /
  page, ≤ 256 KiB resolved total. Snapshots, versions and exports store/serialize the reference node only and
  re-resolve per viewer. The existing `work-item-embed` is the pattern to follow.
- **Alternatives**: Y.Doc subdocuments (leaks content through sync); copying HTML (violates FR-023).

### D8 — Versions, restore, audit, retention
- **Decision**: Snapshot every 5 min of active editing and on idle (Database extension `onStoreDocument`
  already debounced; add timer + `afterUnloadDocument`). Restore = Django authorises (edit capability), then calls
  the live server's internal endpoint, which (a) stores a pre-restore snapshot, (b) computes the Yjs update that
  transforms the current doc into the target state (delete-all + insert-from-target within one transaction, so
  concurrent edits converge via CRDT), applies it to the in-memory doc (broadcast across nodes via Redis), and
  persists. Audit row written by Django. Retention Celery beat task: delete automatic versions > 90 days except the
  latest 50 and restore points.
- **Alternatives**: Replacing `description_binary` and force-reloading clients (loses concurrent edits, disconnects).

### D9 — Mobile catch-up
- **Decision**: Append-only `PageUpdateLog(page, server_version bigserial-per-page, update bytes, author)` written by
  the live server (batched with store). `GET .../sync/?since=N&limit=` returns ordered updates, `has_more`, and
  `410 Gone` with `{"reset": true}` when `N` is below the compaction floor. `POST .../sync/` accepts queued updates
  through the same validator (size, rate, author = session user, access re-check) and applies them via the live
  server's internal apply endpoint so socket clients see them. Compaction merges log entries older than the version
  retention window into a base state.
- **Alternatives**: Poll `description_binary` (no deltas); global change feed (leaks scope).

### D10 — PDF export hardening and templates
- **Decision**: (a) Replace `fetch(url)` with a fetcher that resolves DNS, blocks private/link-local/metadata
  ranges (port the logic of `plane.utils.ip_address.is_blocked_ip`), pins the IP, refuses redirects off the allowlist
  (workspace storage host + admin-approved `EXPORT_IMAGE_ALLOWED_HOSTS`), checks magic bytes with `sharp`, caps
  bytes (10 MiB), pixels (40 MP), count (100), time (10 s/file, 60 s total). (b) Export goes through a bounded
  queue (default concurrency 4 per live node, queue depth 50, run in a worker thread/child process pool so the
  event loop serving websockets is not starved; separate deployment role possible). (c) Templates are JSON validated
  by a `zod` schema (header/footer/cover blocks of text + the three fields `{{title}} {{date}} {{author}}`,
  style tokens from an allowlist, ≤ 20 KiB), stored in Django (`PageExportTemplate`), admin-only, enterprise-gated.
  Embeds are resolved with the exporting user's credentials (D7). Portal/Vault call the same endpoint.
- **Alternatives**: Headless Chromium (heavier SSRF/sandbox surface); Handlebars-style templates (logic execution).

### D11 — Feature flag
- **Decision**: `FEATURE_COEDIT` read from env (`apps/api` settings, `apps/live/env.ts`) and exposed to the web app via
  the instance/config endpoint; Django `utils/feature_flags.py::is_coedit_enabled(workspace)` is the only reader.
  When off: `onAuthenticate` keeps today's behaviour, new endpoints return 404, new extensions are not registered,
  editor hides new UI. Per-phase sub-flags (`FEATURE_COEDIT_EMBEDS`, etc.) are *not* introduced (YAGNI); phases are
  gated by code merge order.
- **Alternatives**: DB-backed per-workspace flags (no existing infra in this repo).

### D12 — Observability
- **Decision**: Structured `@plane/logger` events (`coedit.access_denied`, `edit_rejected`, `revocation_applied`,
  `restore`, `template_changed`, `export_failed`) and Django `PageAuditEvent` rows for restore/template/denial;
  counters exposed via the existing OTLP setup (`plane/utils/otlp_endpoints.py`) / Node logger fields.
