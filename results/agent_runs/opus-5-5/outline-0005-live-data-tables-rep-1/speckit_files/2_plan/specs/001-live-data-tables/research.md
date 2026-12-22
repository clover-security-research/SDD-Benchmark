# Research: Live Data Tables

**Feature**: `001-live-data-tables` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

This document resolves the open technical questions raised while filling the plan's Technical Context. Nobody was available to answer questions, so every decision below was made by the planner from the specification, the repository's existing code and `AGENTS.md`. Each entry records the decision, why it was chosen and what else was considered.

---

## R1. Where the feature lives (core vs. plugin)

- **Decision**: Connections, the table block, result storage, fetching, the inspector, shares/exports and offboarding are **core** code (`server/`, `shared/`, `app/`). Google Sheets is a new plugin `plugins/google-sheets/` that adds the per-member Google account link (Settings → Integrations) and registers a Sheets data source through a new `Hook.DataSource` in `server/utils/PluginManager.ts`.
- **Rationale**: The block must be in the shared ProseMirror schema (`shared/editor/nodes/index.ts`) so documents, collaboration, exports and imports understand it everywhere; that cannot be optional. Google Sheets depends on `GOOGLE_CLIENT_ID`/`GOOGLE_CLIENT_SECRET`, like `plugins/google`, and follows the existing per-user linked-account pattern in `plugins/figma` (`IntegrationType.LinkedAccount` + `IntegrationAuthentication`). When the plugin is disabled, **From Google Sheets** is not offered and existing Sheets tables show their stored result with a "source unavailable" state.
- **Alternatives considered**: (a) Everything in a single plugin — rejected because the node schema and export hooks are core. (b) Sheets inside core importing `plugins/google/server/env` — rejected because core should not depend on plugin internals.

## R2. Table block representation in the document

- **Decision**: A new block node `data_table` (atom, non-editable content, `group: "block"`) in `shared/editor/nodes/DataTable.ts` with attributes: `id`, `sourceType` (`connection` | `link` | `sheets`), `connectionId`, `path`, `url`, `spreadsheetId`, `range`, `rowsPath`, `columns` (array of `{ key, label }`), `refreshInterval`, `authorId`. Rows are **never** stored in the document (FR-045). Unique ids are assigned and de-duplicated with `RepairPlugin` (`shared/editor/plugins/RepairPlugin.ts`) as `AGENTS.md` requires for repair plugins. The React node view and menus are supplied by an app-side extension (`app/editor/extensions/DataTable.tsx`), following how other app-side editor extensions are registered in `app/editor/extensions/index.ts`.
- **Rationale**: Atom block nodes version with the document, appear in revisions, survive copy/paste/duplicate/templates/moves and JSON export (FR-010) with no extra machinery. Keeping rows out of the document keeps documents small and Y.js updates cheap.
- **Alternatives considered**: Reusing the `table` node with a marker attribute — rejected because ordinary table cells are editable content and every refresh would become a collaborative edit attributed to someone. A mark or embed URL — rejected because it cannot hold structured config.

## R3. Who decides a table's configuration at load time

- **Decision**: For load, refresh, inspect and background refresh the server reads the block configuration from the **persisted document** (`Document.content`, or `Revision.content` for history) by `documentId` + `tableId`. Clients never send source configuration for these operations; only **preview** accepts a client-supplied configuration, and only from an editor of the given document. If a block is not yet in persisted content (collaboration persists on a debounce), load returns `status: "pending"` and the client retries with backoff.
- **Rationale**: Prevents a reader from pointing an existing table at another connection or sheet, and lets the server enforce collection availability (FR-007), workspace scoping and the Sheets grant (FR-037) against the real document location.
- **Alternatives considered**: Sending config from the client with a server-side "matches the document" check — more round-trip data and the same lookup cost; rejected.

## R4. Connection availability enforced on every use

- **Decision**: `DataConnection.collectionIds` is `null` (all collections) or a list. Every preview/load/refresh/background refresh calls `DataConnection.isAvailableFor(document)`: same `teamId`, not soft-deleted, and either `collectionIds === null` or `document.collectionId` is in the list. Documents with `collectionId === null` (drafts outside a collection) only use all-collection connections. A connection from another workspace resolves to **Source removed**. A restricted connection resolves to **not available in this collection**, and its stored result is hidden.
- **Rationale**: Spec deviation from PRD FR-5 (see spec Assumptions). Table config lives in editable content, so the picker alone is not a boundary.
- **Alternatives considered**: Rewriting blocks on document move — rejected; content edits are not a security boundary.

## R5. Sheets authorship grant

- **Decision**: New table `data_table_sheet_grants` (one row per `documentId` + `tableId`, upserted) holds `userId`, `spreadsheetId`, `range`, `grantedById`, `revokedAt`, `pausedAt`. Grants are created only by `dataTables.authorize` (insert, sheet/range change, **Use my Google account**, called by the editor's client) and by admin reassignment (`dataTables.reassign`). A sheet is read with a member's token only when the block's `authorId`, `spreadsheetId` and `range` exactly match an un-revoked grant for that document and table, the member is active and has a valid Google Sheets link. Copy/paste to another document, duplicates, templates and imports therefore require **Use my Google account**.
- **Rationale**: FR-037 requires the grant to be system-recorded and never inferred from content (US5-7). Matching on spreadsheet and range means changing either without re-authorizing reverts to "needs author" (FR-038), while column or interval changes keep the author.
- **Alternatives considered**: Detecting sheet/range changes in `PersistenceExtension` and re-attributing to the last editor — rejected; collaboration updates can be batched across editors and attribution would be unreliable.

## R6. Offboarding and reactivation

- **Decision**: On `users.suspend` and `users.delete` events and on deletion of the member's Google Sheets integration, a new `DataTableGrantsProcessor` (`server/queues/processors/`) sets `pausedAt` (suspension) or `revokedAt` (removal, disconnect) on that member's grants, inside a transaction. Readers keep the last stored result. Reactivation does not clear `pausedAt`; a paused grant is usable again only when `user.lastActiveAt > grant.pausedAt` and the Google token still refreshes successfully (US8-4). As a second layer, the Sheets source re-checks `user.suspendedAt`/`deletedAt` before every read, so a delayed processor job never lets a read through.
- **Rationale**: Follows spec Assumption "offboarding stops reads immediately".
- **Alternatives considered**: A 30-day grace period (PRD §12) — rejected by the spec.

## R7. Result key and sharing

- **Decision**: `resultKey = sha256(canonicalJSON({ teamId, sourceType, connectionId, finalUrl, accept, spreadsheetId, range, googleSubject, readerId }))`, where `finalUrl` is the normalized resolved request address (sorted query parameters, no fragment), `googleSubject` is the author's Google account id (Sheets only) and `readerId` is set only for reader-identity connections. Results live in `data_table_results` (PostgreSQL). `rowsPath` and column choice are **not** part of the key; they are applied when serving each table, so tables showing different columns of the same request still share one fetch.
- **Rationale**: Implements FR-026/FR-027 exactly. PostgreSQL storage survives cache flushes (FR-025); Redis is used only for locks and rate limits.
- **Alternatives considered**: Redis-only results — rejected by FR-025. Keying by table id — rejected by FR-028/SC-004.

## R8. Freshness, usage tracking and the shortest interval

- **Decision**: A `data_table_usages` table (one row per `documentId` + `tableId`) records `resultKey`, `refreshInterval`, `sourceType`, `connectionId`, `authorId`, `readerIdentity` and `lastViewedAt`, upserted on load (throttled to once per minute per table using a Redis key). A result's expiry when it is written is `fetchedAt + min(refreshInterval)` over usages with that `resultKey` whose document is not deleted; manual-only usages are ignored unless all usages are manual, in which case `expiresAt` is `null` (never expires automatically).
- **Rationale**: FR-028 (shortest interval), FR-030 (viewed in the last 7 days), FR-047 (Needs a new owner list) and document-deletion cleanup all need to know which tables use which result without scanning document JSON.
- **Alternatives considered**: Parsing all documents for blocks in the cron — too expensive.

## R9. Concurrency: one source request per refresh

- **Decision**: Refreshes run under `MutexLock.tryUsing("dataTables:refresh:" + resultKey)` (`server/utils/MutexLock.ts`). A caller that cannot acquire the lock does not wait on the source: it returns the stored result with `refreshing: true`. After acquiring the lock the refresher re-reads the result row and skips the fetch if another worker already refreshed it within the interval (unless **Refresh now**).
- **Rationale**: FR-031, edge case "Concurrent refresh", SC-004.
- **Alternatives considered**: PostgreSQL advisory locks — would hold a DB connection for up to 15 s × 20 pages.

## R10. Read-path refresh and client updates

- **Decision**: `dataTables.load` never waits on a source. When a signed-in reader loads an expired result, the server schedules `RefreshDataTableResultTask` (deduplicated by the lock) and returns the stored result with `refreshing: true`. The client store (`app/stores/DataTableResultsStore.ts`, using `KeyedCoalescedFetch`) re-polls that table with backoff (2 s, 4 s, 8 s, capped at 30 s, stopping after 2 minutes) until `fetchedAt` changes. Share visitors, exports and revision views read stored results only (FR-041, FR-044).
- **Rationale**: Polling keeps per-reader results off shared WebSocket document channels (FR-027) and needs no new socket events. Uses the repository-mandated `KeyedCoalescedFetch` for deduplication.
- **Alternatives considered**: WebSocket push to the document room — rejected because results can be per reader and documents can be viewed by people with different access.

## R11. Background refresh scheduling

- **Decision**: Add `TaskInterval.FiveMinutes` to `server/queues/tasks/base/CronTask.ts`, schedule it in `server/services/cron.ts` (`setInterval` every 5 minutes) and accept it in `server/routes/api/cron/cron.ts`. `RefreshDataTablesTask` (cron) selects usages viewed within 7 days, not manual, not reader-identity, whose result is expired, groups by `resultKey` and schedules one `RefreshDataTableResultTask` per key (partitioned with `getPartitionWhereClause`). `CleanupDataTableResultsTask` (daily) removes results unused by any live usage for 30 days, results of connections deleted more than 30 days ago, and usages of permanently deleted documents.
- **Rationale**: FR-030 asks for at least every 5 minutes; existing intervals are only hourly and daily. Installations that call `/api/cron.*` externally without the new period still get read-path refreshes (R10); this is documented in the quickstart.
- **Alternatives considered**: An hourly cron — violates FR-030. An in-process timer only — would not run for cloud deployments using external cron calls.

## R12. Outbound requests and network policy

- **Decision**: All data-table requests go through `server/utils/fetch.ts` with `redirect: "manual"` and a new `DataTableFetcher` (`server/utils/dataTables/DataTableFetcher.ts`) that:
  1. follows up to 5 redirects and up to 20 pages / 5,000 rows itself, re-validating each hop: for connection tables (signed or reader-identity) only same scheme + host + port as the base address; for quick tables every hop must be public;
  2. applies a 15 s `timeout` per request and stops reading at 10 MB per refresh using a byte counter on the body stream (limits enforced while reading, per `AGENTS.md` Security rules);
  3. passes network options per source: connection tables use `allowPrivateIPAddress: team reachInternal` and the instance `ALLOWED_PRIVATE_IP_ADDRESSES`; quick tables use `allowPrivateIPAddress: false` and `allowIPAddressList: []`; all data-table requests add a new `alwaysDenyRanges: ["linkLocal", "unspecified"]` option to `RequestFilteringAgentOptions`, checked **before** the allowlist so `169.254.169.254` and other link-local addresses are always refused.
- **Rationale**: FR-018–FR-024, edge cases on redirects, internal addresses and large sources. Manual redirects are the only way to strip credentials and enforce origin rules per hop. The existing filtering agent validates resolved IPs at connect time, which also covers DNS rebinding for direct connections.
- **Quick links and the instance allowlist**: FR-022 says quick links reach only public addresses; FR-024 says the allowlist is honored for data tables. These were reconciled as: the allowlist applies to **admin connections** (whether or not Reach internal services is on), and quick links ignore it. This keeps the guarantee in SC-008 ("zero cases where a quick link reaches a non-public address").
- **Alternatives considered**: `redirect: "follow"` — cannot enforce per-hop origin rules or strip auth.

## R13. Path resolution under the base address

- **Decision**: `resolveConnectionPath(baseUrl, path)` in `server/utils/dataTables/DataTableUrl.ts` rejects paths containing a scheme, a leading `//`, `@` before the first `/`, backslashes, control characters, or encoded `%2e%2e`/`%2f` sequences that would escape; joins with `new URL()`; then requires identical `protocol`, `hostname`, `port`, no `username`/`password`, and that the resolved pathname starts with the base pathname (with a trailing-slash boundary). The same function runs in the client preview for instant feedback (shared in `shared/utils/dataTables.ts`) and on the server as the authority.
- **Rationale**: FR-018, edge case "Path tries to leave the connection's host".

## R14. Parsing JSON and CSV

- **Decision**: Content type (`application/json`, `text/csv`, otherwise sniff first non-space byte) selects the parser. JSON: `JSON.parse` then `rowsPath` (dot path, e.g. `data.rows`; empty means root array); preview lists candidate array paths (breadth-first, depth ≤ 4) for the picker. Objects are flattened one level for columns (`a.b` keys); nested values render as JSON text. CSV: the existing dependency `@fast-csv/parse` with `headers: true`, streamed so row limits apply while parsing. Rows over 5,000 are cut with `truncated: true`. An HTML response produces the parse error "Expected JSON or CSV but received HTML".
- **Rationale**: FR-021, edge case "Unparseable response". No new dependencies.
- **Alternatives considered**: JSONPath library — unnecessary for the documented `items` / `data.rows` cases.

## R15. Secrets, redaction and the inspector

- **Decision**: `DataConnection.secret` (and `username` for basic auth) are `@Encrypted` `BLOB` columns (`server/models/decorators/Encrypted.ts`), never included in `presentDataConnection`; the presenter returns `hasSecret: boolean`. The fetcher builds each request twice from one description: a **sent** request with real credentials and a **display** request where credentials are replaced by `<redacted: connection secret>` (or `<redacted: Google access token>`). Snapshots and cURL are generated only from the display request. As defense in depth, response headers drop `set-cookie` values and the stored 64 KB body excerpt, error messages and log fields are scanned for the literal secret (and its URL-encoded and base64 basic-auth forms) and replaced. Logging (FR-049) records only table id, source type, status, duration, bytes, rows and cache hit/miss; it never logs URLs (which could carry query-string secrets), secrets or the reader's email/id.
- **Rationale**: FR-002, FR-033–FR-035, SC-008.
- **Alternatives considered**: Regex scrubbing of the real request only — fragile, and misses secrets in unusual places.

## R16. Rate limiting

- **Decision**: A dedicated `RateLimiterRedis` (via `Redis.ephemeralClient`, key prefix `dataTables`) keyed by user id, 20 points per 60 s, consumed by both `dataTables.preview` and `dataTables.refresh` (and `dataConnections.test`). Exceeding it throws `RateLimitExceededError` which the client shows as "Try again in a moment".
- **Rationale**: FR-046 needs one shared per-user budget across two endpoints; the existing `rateLimiter()` middleware keys per path. `AGENTS.md` requires `Redis.ephemeralClient` for request-path rate limits.

## R17. Shares and the public payload

- **Decision**: `presentDocument` with `isPublic: true` (`server/presenters/document.ts`) passes the data through `DataTableHelper.stripForPublic`, which replaces every `data_table` node's attributes with `{ id }` before both the JSON data and the Markdown `text` are produced (FR-043). Visitors call `dataTables.load` with `shareId`; the server uses `loadPublicShare` (`server/commands/shareLoader.ts`) to confirm the document is in the share (FR-042), reads the block from the document, and returns already-projected rows (column labels + values) and `fetchedAt`. Visitor loads never schedule refreshes. Reader-identity tables return `status: "signedInOnly"`.
- **Rationale**: Rows are projected to the chosen columns server-side for **every** caller, so hidden columns never reach readers or visitors (spec assumption on CSV download) and the client doesn't need source details to render.

## R18. Exports

- **Decision**: A new async pre-pass `DataTableHelper.inlineResults(data, { teamId, documentId })` converts every `data_table` node into an ordinary `table` node built from the stored result (projected columns), or a paragraph "Data not loaded yet" / "This table is only available to signed-in readers" / "Live data tables are disabled". It is applied in HTML, Markdown and PDF paths (`documents.export`, `ExportHTMLZipTask`, `ExportMarkdownZipTask`, `ExportDocumentTreeTask`, and `DocumentHelper.toHTML` used for PDF) and never fetches. JSON export (`ExportJSONTask`) keeps nodes unchanged (FR-044).
- **Markdown re-import (FR-010)**: The `data_table` Markdown serializer is used only where config should be kept (API `documents.info` text for signed-in users, Markdown clipboard): it emits a fenced block with info string `data-table` containing the JSON config; the parser rule turns it back into the node. Exports produced by `inlineResults` emit the static table followed by that fenced config block, so a re-import restores the live table and drops nothing users see. Per `AGENTS.md`, the serializer writes the leading blank line separately so list and blockquote prefixes apply.
- **Alternatives considered**: HTML comments — Outline's Markdown parser does not preserve raw HTML.

## R19. Feature gating and preferences

- **Decision**: New `TeamPreference.DataTables` (boolean, default `false` during beta, admin-settable in Settings → Preferences; cloud staff can enable per workspace) and `TeamPreference.DataTablesReachInternal` (boolean; when unset the server getter returns `!env.isCloudHosted`). New env `DATA_TABLES_ENABLED` (default `true`) in `server/env.ts`, exposed to the client via `server/presenters/env.ts`. When either is off, the block renders "Live data tables are disabled", no requests are made, and config is preserved. Preference changes are already recorded by the `teams.update` event; the event's `changes` contain only booleans (FR-009).
- **Rationale**: There is no generic workspace feature-flag system (`TeamFlag` is internal and hidden from clients), so a preference is the existing way to gate behavior per workspace.

## R20. Events and audit

- **Decision**: New event names `data_connections.create`, `data_connections.update`, `data_connections.delete`, written with `Event.createFromContext` and `data` containing name, sign-in type, availability and changed field names only. `secret` is excluded from `Changeset` tracking with `@SkipChangeset` (`server/models/decorators/Changeset.ts`).
- **Rationale**: FR-009.

## R21. Permissions

- **Decision**: New `server/policies/dataConnection.ts`: `read` for any non-guest team member (list only), `update`/`delete`/`test`/`readSecretFields` for admins of the same team. Table operations reuse document policies: `update` on the document for insert/preview/refresh/inspect/authorize; `read` for load; `download` for the CSV download control; admin `update` on the team for **Needs a new owner** and reassign.
- **Rationale**: FR-004, FR-005, FR-012, FR-016, FR-047.

## R22. Client UI structure

- **Decision**: Settings → Data page `app/scenes/Settings/Data.tsx` (connections list, **Reach internal services** toggle, **Needs a new owner** tab) registered in `app/hooks/useSettingsConfig.ts`; connection form in `app/scenes/Settings/components/DataConnectionForm.tsx`. Client model `app/models/DataConnection.ts` and store `app/stores/DataConnectionsStore.ts`. Editor UI in `app/editor/components/DataTable/` (`DataTableView`, `InsertDataTableDialog`, `DataTableInspector`, `DataTableMenu`), block-menu item "Data table" with search keywords `data`, `table`, `live`, `csv`, `json`, `sheets` in `app/editor/menus/block.tsx`. Rendering reuses the existing table styles from `shared/editor/styles`. Sorting and filtering are component state only (FR-015).
- **Rationale**: Mirrors existing settings scenes and editor components; reuses table styles so tables look like ordinary tables.

## R23. Google Sheets reading

- **Decision**: `plugins/google-sheets` adds a separate OAuth flow (`googlesheets.connect` / `googlesheets.callback`) with scope `https://www.googleapis.com/auth/spreadsheets.readonly`, `access_type=offline`, storing tokens in `IntegrationAuthentication` with `IntegrationService.GoogleSheets` and `IntegrationType.LinkedAccount`. Reads use `GET https://sheets.googleapis.com/v4/spreadsheets/{id}/values/{range}` through the same fetcher (public-only policy, Bearer token redacted as `<redacted: Google access token>`), refreshing tokens with `IntegrationAuthentication.refreshTokenIfNeeded`. The first row of the range is the header row; the 5,000-row limit applies. `googleSubject` (from the userinfo `sub` at link time, stored on the integration's `settings`) is part of the result key.
- **Rationale**: FR-036–FR-040, R1.
