# Phase 0 Research: Live Co-edit

No `NEEDS CLARIFICATION` remained after reading spec.md; the items below record the technical decisions (made without
user input) and the repo facts they rest on.

## Repo facts relied on
- `apps/live` already runs Hocuspocus v3 with Database, Redis, Logger, TitleSync and ForceClose extensions; `onAuthenticate` calls `GET /workspaces/<slug>/pages/<id>/live-access/` with the user's own cookie on every connection and sets `connection.readOnly`.
- `onStateless` already refuses page events from read-only connections.
- `apps/live` already has a PDF exporter (`@react-pdf/renderer`, `lib/pdf`, `services/pdf-export`).
- `plane.utils.url_security.pinned_fetch_following_redirects` + `ip_address.is_blocked_ip` give DNS-rebinding-safe fetching.
- `PageVersion` stores snapshots (binary/html/json). No feature-flag system or `FEATURE_COEDIT` exists yet. The constitution is an unfilled template.

## Decisions

### D1. Feature flag
- **Decision**: `plane/utils/feature_flags.py::is_enabled("FEATURE_COEDIT", workspace)` reading instance env `FEATURE_COEDIT` (global default) plus `FEATURE_COEDIT_WORKSPACES` (comma-separated slugs override). `live-access` returns `coedit_enabled`; the live service and web read it from there. Flag off ⇒ today's behavior (single-writer path, new endpoints 404).
- **Rationale**: no flag infrastructure exists; env-based is the smallest thing that satisfies FR-007 and self-managed rollout.
- **Alternatives**: DB-backed workspace flag (needs migration + admin UI, deferred); third-party flag service (new dependency).

### D2. Authorization freshness (FR-003/005/006, SC-005)
- **Decision**: Keep per-connection `live-access` call on join/reconnect (never reuse prior capability). Cache result per `(userId, pageId)` in-process + Redis for ≤15 s to meet <10 ms join checks under load. An interval in `capability-guard` re-validates every open connection every 30 s (jittered, batched per document); worst case revocation ≈ 45 s < 60 s. Django publishes a Redis `capability_changed` admin command on role change, member removal/deactivation, page lock/archive/delete/access change (signals); live nodes re-validate affected connections immediately and downgrade (`connection.readOnly = true`) or close with code 4403.
- **Rationale**: Hocuspocus has no built-in revalidation; per-keystroke API calls would break latency. Reuses the existing Redis admin-command channel.
- **Alternatives**: cache for whole connection (rejected in spec); validate on every update (too slow); JWT capability tokens (cannot be revoked within 60 s).

### D3. Read-only enforcement
- **Decision**: Use Hocuspocus `connection.readOnly` (drops sync-update messages server-side) plus an `onChange`/`beforeHandleMessage` guard that rejects when `context.capability != edit` and closes on repeated violations. Awareness messages from read-only connections are limited to cursor fields.

### D4. Message limits (FR-008)
- **Decision**: `maxPayload` on the ws server (e.g. 2 MB per frame), token bucket per connection and per user (Redis counter across nodes), close with 4429 on persistent violation; offline replay has a separate larger cap (10 MB, configurable).
- **Alternatives**: edge/proxy-only limits (don't cover per-user).

### D5. Presence privacy (FR-009–012)
- **Decision**: Server-side awareness sanitizer (`presence.ts`, `beforeBroadcastStateless`/awareness `onAwarenessUpdate` rewrite) allow-lists `{name, color, avatar, section, cursor, selection}`; any other field (incl. email) is dropped. Guest/public-viewer connections are never given workspace awareness and are not broadcast. Late-join history lives in Redis list with 24 h TTL, same field allow-list, filtered by current access at read time.
- **Rationale**: Clients cannot be trusted to omit email; filter at server.

### D6. Offline replay (FR-013–018)
- **Decision**: Client persists Yjs updates in IndexedDB (`y-indexeddb`, already a Yjs ecosystem standard; mobile uses its own store with the same update format). Replays arrive over the normal sync protocol after a fresh `onAuthenticate`; identity is `context.userId` only (Yjs updates carry no trusted author; any author metadata in payload is ignored). Yjs updates are idempotent, satisfying FR-014. Size gate before apply; update age is carried in a `replay_meta` stateless message (client-claimed `oldestChangeAt`, used only for the age gate, never for attribution); if >30 days it is parked in `PageUpdateReview` hold (see data-model.md) and not applied. Permission-revoked → connection is readOnly → update dropped and a `replay_rejected` stateless message is sent; client keeps its local copy.
- **Alternatives**: CRDT author attribution from payload (rejected: untrusted).

### D7. Embeds (FR-019–023)
- **Decision**: Embed node stores only `{type: page|issue, id}`. Resolver in `apps/live/src/lib/embeds` and API `POST /embeds/resolve/` evaluate the viewing user's access via Django (`plane/utils/embed_access.py`) per embed, with depth ≤3, visited-set cycle detection, max 50 embeds/page, and a uniform placeholder `{state:"unavailable"}` for no-access/deleted/archived/missing (indistinguishable). Resolution is never persisted into page binary/HTML/versions. Used identically by live view, late join, snapshots, and export.
- **Rationale**: Uniform placeholder prevents existence leaks (FR-021).

### D8. Versioning (FR-024–028, 41)
- **Decision**: Extend `PageVersion` with `kind` (auto|idle|pre_restore|restore), `contributors` (JSON user ids), `restored_from`, `created_by`. A `versioning` extension snapshots at most every 5 min of activity and 30 s after idle (debounced in `onStoreDocument`), guarded by a Redlock key `page-version:<id>` so one node writes (FR-041). Restore: acquire lock → save pre-restore version → apply restored state as a Yjs transaction on the live document (new update, not replacing doc) → broadcast `restored` stateless event. Retention: ≥90 days, hard-deleted with page via cascade; Celery task prunes only beyond retention.
- **Alternatives**: replace Y.Doc wholesale (breaks concurrent editors; rejected).

### D9. Export (FR-029–035)
- **Decision**: Keep `@react-pdf/renderer` in `apps/live`; add per-viewer embed resolution and an image fetcher in the live service that mirrors `url_security` rules (resolve → block private/link-local/loopback/metadata IPs → pin IP → manual redirect re-validation, 5 MB, image MIME allow-list, ≤30 images, 5 s each); only public hosts or the product's own asset domain. Exports run in a bounded concurrency pool (per-user 2, per-workspace 5, global cap) with 60 s timeout and 50-page cap; failures return a clear error. Published pages: `apps/space` endpoint calls export with a guest viewer identity (no embeds beyond published content).
- **Alternatives**: headless Chromium (new heavy dependency, larger SSRF surface); Celery worker export (kept as follow-up if isolation needs it).

### D10. Templates (FR-031/032/034)
- **Decision**: `ExportTemplate` JSON validated by a strict zod schema (blocks: header/footer/cover/section styles; text fields with only `{{title}}`, `{{date}}`, `{{author}}` tokens; fixed style properties allow-list; size ≤64 KB; no URLs except product asset IDs). Validated on save (API, server-side mirror of the schema) and again at render; renderer maps schema → react-pdf elements, never `eval`s. Admin-only create/update; enterprise plan check via existing plan-gating helper.

### D11. Catch-up (FR-036–039)
- **Decision**: New table `PageUpdateLog(page, seq, update_binary, user, created_at)`; live `onStoreDocument` appends incremental updates with monotonically increasing `seq` (Postgres sequence per page via `SELECT … FOR UPDATE` on `Page` counter). Endpoint `GET /api/workspaces/<slug>/pages/<id>/changes/?since=N&limit=` (limit ≤200) is read-only (GET only), checks auth + read access per request, returns 404 for both missing and forbidden, 400 for malformed/future `since`, `has_more`+`next_since`, and `reset_required: true` if `since` precedes the compaction horizon. Compaction keeps 30 days.

### D12. Durability / multi-node (FR-040–042)
- **Decision**: Existing Redis extension fan-out + DB persistence; reduce `debounce` window risk by persisting update log entries synchronously on `onChange` for acknowledged edits (batched ≤250 ms) so a node crash loses no acknowledged edits; Hocuspocus unloads idle docs and re-fetches from DB.

### D13. Audit (FR-043)
- **Decision**: `CoeditAuditEvent` model + `POST /internal/coedit-audit/` used by live (service-authenticated with the existing `LIVE_SERVER_SECRET_KEY`) and direct writes from Django views.

### D14. UI strings
New keys under `packages/i18n/src/locales/<lang>/` (editor/pages namespace) for presence, restore notices, offline rejection, embed placeholders, export errors; synced to all locales per `translate` skill.
