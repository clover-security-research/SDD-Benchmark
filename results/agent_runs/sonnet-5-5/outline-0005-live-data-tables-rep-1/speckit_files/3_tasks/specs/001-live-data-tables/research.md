# Research: Live Data Tables

All Technical Context unknowns are resolved below. Decisions are grounded in the existing repo (`server/utils/fetch.ts`, `requestFilteringAgent`, `IntegrationAuthentication`, `CronTask`, `Redis.ephemeralClient`, `PluginManager`).

## R1. Outbound fetch and SSRF policy
- **Decision**: Build `DataTableFetcher` on `server/utils/fetch.ts` and its `requestFilteringAgent`. Handle redirects and pagination manually (one hop at a time, `redirect: "manual"`), re-validating each hop's host and re-deciding credentials by origin. Quick links and Sheets use the default strict filter (ignores `ALLOWED_PRIVATE_IP_ADDRESSES`). Connections use the allowlist only when `env.ALLOWED_PRIVATE_IP_ADDRESSES` permits **and** the workspace "Reach internal services" preference is on; on hosted cloud (`isCloudHosted`) the preference is hidden and ignored.
- **Rationale**: Existing agent already resolves DNS and validates every address at connect time (defeats rebinding); manual hops let credentials be dropped on cross-origin moves (FR-027).
- **Alternatives**: Follow redirects automatically (cannot strip credentials per hop); pre-resolve DNS in app code (TOCTOU/rebinding).

## R2. Where block configuration lives and how it is authorized
- **Decision**: A new `data_table` node (config attrs only, plus a stable block `id`). Authorization is recorded server-side in `data_table_bindings (documentId, blockId, teamId, connectionId, configHash, authorId?)`, written by `dataTables.authorize` (called by the insert/edit dialog after the server checks connection availability for the document's collection and editor permission). The results endpoint serves a block only if a binding exists whose `configHash` matches the current block config in the document. Changing connection/path/spreadsheet requires re-authorizing. Duplicate, template instantiation and JSON import copy bindings server-side to the new document id (re-checking connection availability for import/templates into restricted collections); document moves and revisions leave bindings untouched.
- **Rationale**: Satisfies FR-022 and the deferred "how pasted blocks are distinguished" decision without secrets or signatures in content. A paste into another document (or a crafted block with a new id) has no binding, so editors see "Needs setup" until they re-authorize, which re-runs the availability check. Moves never re-check (spec assumption).
- **Alternatives**: HMAC grant stored in node attrs (survives paste into restricted collections unless bound to document, then breaks duplication; key-rotation burden); checking availability on every read (breaks FR-022's "moving never breaks tables").

## R3. Result store and cache key
- **Decision**: Postgres table `data_table_results`, unique on `(teamId, cacheKey)`. `cacheKey = sha256(sourceType, normalized URL/path incl. query, connectionId, array path, authContext)` where `authContext` is `none | connection | google:<authorUserId> | reader:<userId>`. Only selected columns are returned to clients; the full parsed row set is stored (columns are filtered at serialization) so column edits need no refetch. Rows capped at 5,000. Redis holds only locks/cooldowns.
- **Rationale**: FR-017 requires surviving a cache flush; the key encodes FR-021/FR-024. One row per request regardless of documents/readers (SC-003). Shortest interval among tables sharing a key is stored as `refreshIntervalSeconds` (min on upsert; recomputed by the refresh task from live bindings).
- **Alternatives**: Redis-only cache (lost on flush); per-document results (duplicate fetches).

## R4. Single-flight, freshness and background refresh
- **Decision**: Readers get the stored result immediately; if expired, the resolver schedules a refresh job and returns stale data (stale-while-revalidate), except when no result exists, where an editor-initiated read fetches inline and reader/share reads return "not loaded yet" (shares never fetch). A Redis lock (`Redis.ephemeralClient`, `SET NX PX`) per cacheKey gives single-flight. A new `RefreshDataTablesTask` (CronTask) runs every 5 minutes (add `TaskInterval.FiveMinutes` and cron route handling), selecting results with `expiresAt < now`, `lastViewedAt > now-7d`, non-manual interval, whose owning documents are published, not deleted/archived, not templates, and whose binding is valid; processed in partitions with a per-run limit and jitter.
- **Rationale**: Meets FR-016/018/019 and SC-002. Existing `CronTask` supports partitioning and staggering; only the interval enum needs extending.
- **Alternatives**: Per-table delayed jobs (many jobs, hard to dedupe across documents); hourly cron only (cannot satisfy 5-minute interval).

## R5. Refresh now, rate limits, cooldown
- **Decision**: `dataTables.refresh` uses `rateLimiter` (20/min/user) plus a Redis `SET NX EX 60` per `(teamId, connectionId or host)` cooldown; returns the current result with a `cooldown` flag when throttled. Editors only (`update` policy on document).
- **Rationale**: Directly implements FR-020 with existing infrastructure.

## R6. Google Sheets authorization
- **Decision**: New `plugins/googlesheets` using the same Google OAuth client env vars, requesting only `https://www.googleapis.com/auth/spreadsheets.readonly` with offline access. Tokens stored in `IntegrationAuthentication` (encrypted) with new `IntegrationService.GoogleSheets`, one per user (unique per `(userId, service)`), no team-wide Integration. Reading uses the Sheets `values.get` API through the fetcher (strict SSRF filter, host fixed to `sheets.googleapis.com`). Token refresh uses the existing `TokenRefreshCallback`. A `user.suspend`/`user.delete` processor deletes the user's Google Sheets authentication; the resolver also refuses authors that are suspended/deleted, closing the gap before the processor runs. Block attrs store `authorId`; the server validates author changes per FR-032 (spreadsheet change or "Use my Google account" sets author to the caller; other edits keep it), enforced in the binding (`authorId` column), not trusted from the client.
- **Rationale**: Reuses encrypted token storage and the plugin pattern; least-privilege scope; satisfies FR-030–FR-033, FR-038.
- **Alternatives**: Reuse the Google sign-in token (wrong scope, not all members sign in with Google); service account (requires sheet sharing, contradicts "member's own access").

## R7. Parsing
- **Decision**: JSON via native parser with a simple `$.a.b` array-path resolver (dot paths and numeric indexes only; no full JSONPath to avoid ReDoS/complexity); nested values flattened to strings via `JSON.stringify` for objects. CSV via a small maintained RFC 4180 parser (`csv-parse` if already a dependency, otherwise add one with `yarn`); first row headers. Next-page detection: `Link: rel="next"`, top-level `next`, or `links.next`.
- **Rationale**: Matches FR-010/011; minimal surface.

## R8. Inspector and redaction
- **Decision**: Snapshot (method, full URL, request headers, status, timing, response headers, first 64 KB of body, parse result) is built from the *redacted* request at fetch time and stored on the result row; credentials are replaced by `«redacted»`-style placeholders at construction (header values for `Authorization`, configured key header, `Cookie`; query parameter named by the connection; basic-auth). Redaction runs again on read (defense in depth) and also scrubs the known secret string literal anywhere in headers/URL/body. cURL is generated from the redacted snapshot. Snapshot is returned only to editors (`dataTables.inspect`). Raw bodies may contain source data of unselected columns, hence editor-only (FR-014).
- **Rationale**: FR-002, 028, 037, SC-007.

## R9. Rendering, shares, exports
- **Decision**: The node view fetches results from `dataTables.result` (documents) or via the share-scoped variant (`dataTables.result` accepts `shareId` through the existing `loadPublicShare` path), never inlined in document payloads (FR-036). Exports (HTML/Markdown/PDF) resolve the stored result only (no fetch) and emit a static table through `ProsemirrorHelper`/`DocumentHelper` export paths; reader-identity tables emit a placeholder. Markdown serialization writes a leading blank line separately from the opener, emits the static table plus a hidden config marker so JSON export/import and Markdown import preserve configuration; JSON export keeps the node as-is.
- **Alternatives**: Embedding rows in the document (bloats Y.js state, makes stale data permanent).

## R10. Feature flag, operator setting, observability
- **Decision**: Instance `DATA_TABLES_ENABLED` (default true) in `server/env.ts`; per-workspace rollout via a `TeamPreference.DataTables` preference (default false until GA, then flipped). When disabled, endpoints return 404/feature-disabled, node renders an "unavailable" placeholder, slash menu hides `/data`. Each fetch logs `tableId/cacheKey hash`, source type, status, duration, bytes, rows, cache hit/miss via `Logger`, and metrics via the existing metrics module (counters/histogram).
- **Rationale**: FR-040/041.

## R11. Authorization model
- **Decision**: `dataConnection` policy: `list` for any member (presenter limited fields for non-admins), `read/update/delete/test` admin only. Table endpoints authorize via document policies (`read` for results, `update` for preview/inspect/refresh/authorize) and the shared-document loader for visitors. Guests follow document read access.
- **Rationale**: FR-004, FR-023, existing cancan policies.

## R12. Offboarding bulk reassignment
- **Decision**: "Needs a new owner" is computed by scanning bindings with `authorId` belonging to suspended/deleted users or users without a Google authorization; `dataTables.reassign` (admin) takes a list of binding ids and a target user who has Google connected, updates bindings in a transaction and emits an audit event. The document content `authorId` attr is updated lazily by the editor when next edited; server trusts the binding as the source of truth for the credential used.
- **Rationale**: Avoids rewriting many documents through collaborative state.

## R13. Audit events
- **Decision**: Add `dataConnections.create|update|delete` and `teams.update` (preference change for internal services) events with actor and teamId, excluding secrets, following the existing `Event` model/`ctx.event` pattern.

## Post-design constitution re-check
Design adds no new projects, keeps routes thin, uses transactions and policies, and never exposes secrets. All gates pass.
