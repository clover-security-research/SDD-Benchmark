# Research: Live Data Tables

**Feature**: `001-live-data-tables` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question in the plan's Technical Context. Nobody was available to answer questions, so each decision below was made from the specification, the repository's conventions (`AGENTS.md`) and the existing code it builds on. Each entry lists the decision, the rationale and the alternatives considered.

---

## R1. Where the table configuration lives: a new ProseMirror node

- **Decision**: Add a block atom node `data_table` in `shared/editor/nodes/DataTable.tsx` (a `ReactNode` with a React `component`, like `Embed` and `Attachment`), registered in `richExtensions` in `shared/editor/nodes/index.ts`. Its attrs hold the full configuration: `id`, `source` (`connection` | `link` | `sheets`), `connectionId`, `path`, `url`, `spreadsheetId`, `range`, `sheetAuthorId` (display only), `arrayPath`, `columns` (`[{ key, label }]`), `refreshInterval` (seconds, `0` = manual).
- **Rationale**: FR-011 requires the configuration to be versioned with the document, appear in revision history, and survive copy-paste, duplication, templates, moves and JSON export/import. Storing it in the document gives all of that through the existing Y.js state, `Revision` snapshots, `documentDuplicator`, template application and the JSON exporter, with no extra persistence. Results are not in the document; they are loaded separately (FR-037).
- **Alternatives considered**:
  - *Store configuration in a `data_tables` database table and keep only an id in the document*: copy-paste, revision restore and JSON export would all need custom handling; revision history would not show configuration changes.
  - *Extend the existing `table` node with a `source` attr*: the existing table is editable cell content (`TableCell` children, `FixTablesPlugin`, column resize). A live table has no editable cells; mixing the two would break table plugins and Markdown serialization.

## R2. Stable table ids and repair

- **Decision**: `id` is assigned on insert (`uuidv4`). A `RepairPlugin` (from `shared/editor/plugins/RepairPlugin.ts`) on the `DataTable` extension repairs nodes whose id is missing **or duplicated within the document** (paste inside the same document) by assigning a new id. The server also calls an equivalent repair in `ProsemirrorHelper` when content arrives via the API, Markdown import or JSON import (similar to `ProsemirrorHelper.assignMissingIds`).
- **Rationale**: FR-019 and the edge case "Table without an id … without causing every connected client to write a change". `AGENTS.md` requires repair plugins to use `RepairPlugin`, which only responds to local changes.
- **Alternatives considered**: A plain `appendTransaction` plugin — forbidden by `AGENTS.md` for repairs, and would make every client write the change.

## R3. Markdown representation

- **Decision**:
  - *Internal Markdown* (used for `text` in the API, Markdown patch edits, MCP and diffing): serialize as a fenced block ` ```datatable ` whose body is the JSON of the attrs, and parse that fence back into a `data_table` node. The serializer writes the leading blank line separately from the opener (per `AGENTS.md`) and parse→serialize→parse tests cover nesting in lists and blockquotes.
  - *Portable Markdown export* (`commonMark: true`): data tables are first materialized into ordinary `table` nodes from stored results (see R13), so the exported file contains a plain GFM table.
- **Rationale**: Markdown edits through the API/MCP (`applyMarkdownToDocument`) must not silently delete data tables. Any configuration that arrives through Markdown is untrusted anyway, because every fetch re-validates it server-side (R6, R9).
- **Alternatives considered**: A Markdown form that loses configuration (only a static table). This would destroy live tables on any Markdown API edit.

## R4. Connections: new Sequelize model `DataConnection`

- **Decision**: New table `data_connections` and model `server/models/DataConnection.ts` (`ParanoidModel`, soft deletion), with the secret in an `@Encrypted` `DataType.BLOB` column (`server/models/decorators/Encrypted.ts`) and `@SkipChangeset` so it is never written into event `changes`. Presenter `server/presenters/dataConnection.ts` has two shapes: `list` (name, auth type, creator, availability — FR-005) and `admin` (adds base URL, header/param name, username, reader-identity flag, `hasSecret: boolean`). The secret is never presented (FR-002).
- **Rationale**: Matches how `WebhookSubscription` and `IntegrationAuthentication` store secrets today. A dedicated model keeps availability (`collectionIds`) and admin-only policies explicit. Reusing `Integration` would force a new `IntegrationType` with settings JSON that is presented to clients by the existing integration presenter, which risks leaking the secret.
- **Alternatives considered**: `Integration` with `IntegrationType.Data` — rejected for the presenter and policy reasons above.

## R5. Clearing the secret when the destination changes

- **Decision**: In `DataConnection` a `beforeSave` hook compares the previous and new `baseUrl` origins (`new URL(x).origin`, i.e. scheme, host and port). If they differ and the request does not supply a new secret in the same update, the secret is set to `null` and the connection reports `hasSecret: false` until it is re-entered (FR-003).
- **Rationale**: This rule lives in the model, so it applies to every way of updating a connection.

## R6. Address building and path containment

- **Decision**: `server/utils/DataTables/url.ts` exposes `buildConnectionUrl(baseUrl, path)`. It:
  1. Rejects any path that is not a relative path starting with `/` or `?`, or that contains `\`, `@` before the first `/`, a scheme, a leading `//`, control characters, or percent-encoded `/`, `\`, `.` or `@` (`%2f`, `%5c`, `%2e`, `%40`, case-insensitive), so the encoded variants cannot be resolved later.
  2. Joins the base path and the path as strings, then parses with WHATWG `URL`.
  3. Verifies that `result.origin === base.origin` and that the normalized `result.pathname` starts with the normalized base pathname (with a trailing `/` boundary).
- **Rationale**: FR-013 and the edge case "Path escaping the base address". Checking the parsed result (not the raw input) makes `..` segments and encoded variants safe. The same function is used by preview, fetch, background refresh and the inspector.
- **Alternatives considered**: `new URL(path, base)` only — it allows absolute URLs and `//host` to replace the origin.

## R7. Outbound requests, internal addresses and DNS rebinding

- **Decision**: A new fetcher `server/utils/DataTables/DataTableFetcher.ts` calls the existing `fetch` from `server/utils/fetch.ts` with `redirect: "manual"`, `timeout: 15_000`, and an explicit network policy per hop:
  - **Link and Sheets requests**: `allowPrivateIPAddress: false` and `allowIPAddressList: []` (the instance allowlist is not applied, FR-020 "regardless of Reach internal services").
  - **Connection requests to the connection's own host, with Reach internal services on**: `allowPrivateIPAddress: true`, `allowIPAddressList: []`, and `denyIPAddressList` containing link-local and metadata ranges (`169.254.0.0/16`, `fe80::/10`, `fd00:ec2::254/128`, `100.100.100.200/32`). Because the vendored `requestFilteringAgent` evaluates the allowlist before the deny list, the allowlist is left empty so the deny list always wins (FR-021).
  - **Connection requests with Reach internal services off, or to any other host reached by redirect/pagination**: same as link requests.
  - **Everything else in Outline**: unchanged (FR-022).

  The filtering agent validates the address actually connected to on every socket (its DNS lookup hook), and the proxy agents validate the target before connecting, so a host that changes its DNS answer between requests is still checked (edge case "Internal addresses and DNS changes"). The fetcher passes `allowPrivateIPAddress`/`denyIPAddressList` through a small extension of `fetch`'s `init` options; `fetch` already forwards per-hop options to `buildAgent`.
- **Rationale**: Reuses the vetted SSRF guard. Following redirects manually lets the fetcher apply origin rules and re-evaluate the network policy for each hop.
- **Alternatives considered**: `node-fetch` automatic redirects — cannot strip credentials per hop or change the network policy for a cross-origin hop.

## R8. Redirects, pagination, size and row limits

- **Decision**: The fetcher follows up to 5 redirects and 20 pages (stopping at 5,000 rows). For each next URL (redirect `Location`, `Link: rel="next"`, top-level `next` or `links.next`):
  - Same origin as the connection → send credentials and reader identity.
  - Different origin → **do not follow** (FR-014). The table keeps the pages already read and the result carries `notice: "crossOriginStopped"`.
  - For link tables (no credentials), a redirect is followed only if the target is a public address. A redirect to an internal address fails the request (Story 4 #3).

  The body is read as a stream with a running byte count that aborts at 10 MB (`AGENTS.md`: "enforce limits while consuming data"). The 15 s timeout covers the whole request including reading the body (`fetch` keeps the timeout signal active). The fetcher always sends `GET` only (read requests only).
- **Rationale**: FR-014, FR-016, the edge cases "Pagination or redirect to another origin" and "Source slow or huge".

## R9. Authorization at fetch time

- **Decision**: All fetch, preview, refresh, results and inspect paths go through one server command, `server/commands/dataTableLoader.ts`, which:
  1. Loads the document with `documentLoader`/`Document.findByPk` with the user (or resolves it through a share), and authorizes `read` (results), or `update` (preview, refresh, inspect, authorize).
  2. Reads the **persisted** document content (not client input) and finds the `data_table` node by `tableId`. The client never supplies the configuration for results, refresh or inspect. Preview is the only endpoint that takes a draft configuration, and it requires `update` on the document.
  3. For `connection` sources: loads `DataConnection` with `teamId = document.teamId` and verifies availability in `document.collectionId` (FR-012). Unavailable → status `unavailable`, no stored rows returned.
  4. For `sheets` sources: looks up `DataTableAuthorization` for `(teamId, documentId, tableId)`, and requires that its `spreadsheetId` and `range` equal the node's attrs, that the author user is active (not suspended or deleted), and that the author still has a Google Sheets integration (FR-031, Story 5 #6, FR-043).
  5. Checks the feature switch (R18) and the rate limit for preview/refresh (R17).
- **Rationale**: Configuration that arrives via API, paste, import or revision restore can name any connection or author. Verifying against server records on every request is the only way to make these inputs safe (Story 5 #6, edge case "Table block created through the API…").
- **Alternatives considered**: Validating configuration only when the document is saved — misses moves between collections, connection availability changes, and offboarding.

## R10. Drafts without a collection

- **Decision**: A document with `collectionId = null` (a draft that is not in a collection) can use only connections whose availability is "all collections".
- **Rationale**: Conservative reading of FR-010 and FR-012: a list of collections cannot include "no collection".

## R11. Stored results, sharing keys and freshness

- **Decision**: New table `data_table_results` (model `DataTableResult`) in PostgreSQL, keyed by `(teamId, key)` where `key` is a SHA-256 of canonical JSON:
  - connection: `{ teamId, source, connectionId, finalUrl, accept, readerId? }` — `readerId` only for reader-identity connections (FR-025);
  - link: `{ teamId, source, url, accept }`;
  - sheets: `{ teamId, source, spreadsheetId, range, authorId }`.

  A companion table `data_table_usages` (model `DataTableUsage`) records each `(teamId, documentId, tableId)` with its `resultKey`, `refreshInterval`, `lastViewedAt`. A result's freshness window is the **minimum non-zero `refreshInterval`** among usages pointing at it (FR-024, Story 2 #3). If every usage is manual, the result never expires. `expiresAt` is recomputed when a usage is created or its interval changes. Rows are stored as JSONB (max 5,000 rows), together with `status`, `error`, `notice`, `fetchedAt`, `lastSuccessAt`, `durationMs`, `bytes`, `rowCount` and a redacted `inspection` JSONB snapshot (R14). On failure, the previous rows and `lastSuccessAt` are kept, and only the status/error/inspection are updated (FR-029).
- **Rationale**: FR-028 requires results to survive loss of the fast cache, so Postgres is the store of record. SC-002 (≤50 ms over ordinary tables) is met because results are loaded with one indexed query by key, and in parallel with the document. Including `teamId`, `authorId` and `readerId` in the key follows the spec's Result sharing decisions.
- **Alternatives considered**: Redis only — violates FR-028. Per-table results without sharing — violates FR-024/SC-004.

## R12. Single-flight refreshes and the background refresher

- **Decision**:
  - **Single-flight**: every fetch for a key runs inside `MutexLock.tryUsing(\`dataTable:${key}\`)` (`server/utils/MutexLock.ts`, which uses `Redis.ephemeralClient` as `AGENTS.md` requires). A caller that does not get the lock waits briefly and re-reads the stored result. After acquiring the lock, the fetcher re-reads the row and skips the fetch if another worker refreshed it meanwhile (edge case "Concurrent refreshes"; SC-004).
  - **Stale-while-revalidate on view**: `dataTables.results` returns the stored result immediately. If it is expired (and not manual), the response says `refreshing: true` and a `RefreshDataTableTask` is scheduled. The client polls once on completion through a WebSocket event (R16) or a short follow-up request. If nothing is stored yet, the request fetches inline, bounded by the 15 s timeout (FR-023, Story 2 #1).
  - **Background**: new `TaskInterval.FiveMinutes` in `server/queues/tasks/base/CronTask.ts`. The built-in `server/services/cron.ts` runs it every 5 minutes. The `cron.:period` route accepts `fiveMinutes`, and for installations whose external cron never sends that period, the hourly call also schedules five-minute tasks (the same backward-compatibility rule used for hourly tasks). `RefreshDataTablesTask` (`CronTask`) selects results that are expired, non-manual and used by a usage with `lastViewedAt` in the last 7 days. It schedules one `RefreshDataTableTask` per key with a deterministic `jobId` so duplicate cron runs do not double-schedule. Each refresh re-runs the full authorization of R9 using the most recently viewed usage (FR-027).
  - **Reader-identity results** are never refreshed in the background (there is no reader to act for). They refresh on view.
- **Rationale**: Meets SC-003 (data never older than interval + 5 minutes while viewed) with the repository's existing cron and queue infrastructure.
- **Alternatives considered**: Bull repeatable jobs — not used anywhere in the repository, and the cron pattern already handles multiple instances.

## R13. Shared pages and exports

- **Decision**:
  - **Shared payloads** (FR-037): `presentDocument` with `isPublic: true` passes a new `DocumentHelper.toJSON` option `redactDataTables: true`. A new `ProsemirrorHelper.redactDataTables(data)` keeps only `id`, `columns` and `refreshInterval` and drops `connectionId`, `path`, `url`, `spreadsheetId`, `range`, `sheetAuthorId` and `arrayPath`. The `text` field is derived from the redacted data.
  - **Shared results** (FR-035/036/038): `dataTables.results` accepts `shareId`. It loads the share with `loadPublicShare` (`server/commands/shareLoader.ts`), verifies that `documentId` is the shared document or (with `includeChildDocuments`) is within its tree, reads the node from persisted content, and returns the stored result **without ever fetching**. Reader-identity tables return status `signInRequired`. With nothing stored, the status is `notLoaded`. Inspector data and errors are never included.
  - **Exports** (FR-039): a new `DataTableHelper.materialize(doc, { teamId, user })` replaces each `data_table` node with a standard `table` node (header row from column labels, rows from the stored result for the exporting user's key, a trailing paragraph with "Updated …" text). `DocumentHelper.toMarkdown`/`toHTML` gain an option `materializeDataTables?: { user }` that is passed by `documents.export`, `ExportMarkdownZipTask`, `ExportHTMLZipTask`, `ExportTextBundleZipTask` and `ExportDocumentTreeTask`. PDF export is not in the community edition (`documents.export` throws `IncorrectEditionError`). The enterprise renderer builds on `toHTML`, so it gets the same behavior. **JSON export is unchanged** (it already exports ProseMirror JSON, which keeps the configuration). Materialization only reads stored results and never fetches.
  - **Server-side `toDOM`** of `data_table` (used if a node reaches HTML rendering without materialization) renders a neutral `<div>` placeholder that includes no source details and no URL attributes. The node has no URL `href`/`src`, so `sanitizeUrl` is not needed, but any future link must use it.
- **Alternatives considered**: Rendering stored rows into the document content on every refresh — this would create revisions and editor attributions for background work.

## R14. Inspector snapshots and redaction

- **Decision**: The fetcher builds an `inspection` object for the **first request/response of the last attempt**: method, URL, request headers, status, timing, response headers, the first 64 KB of the body (UTF-8, truncated) and the parse result. Redaction is applied when the snapshot is built, before it is stored or returned: the bearer token, the API-key header value, the query-string key value and Basic credentials are replaced with `[redacted]` in the headers, the URL and the generated cURL command. Header and parameter names are kept. `Set-Cookie` and `Cookie` values are replaced with `[redacted]` (FR-041). For reader-identity connections, the inspection is stored with the per-reader result, so an editor only ever sees their own (Story 6 #4). `Copy as cURL` is generated on the client from the redacted snapshot. The `Logger` call for each fetch (FR-046) logs `tableId`, `source`, `status`, `durationMs`, `bytes`, `rows`, `cacheHit` and the URL **with its query string removed**.
- **Rationale**: Credentials never exist in the stored snapshot, so no later code path can leak them.

## R15. Google Sheets: account connection and authorship

- **Decision**:
  - New plugin `plugins/googlesheets` (`plugin.json`, `server/`, `client/`), enabled when `GOOGLE_CLIENT_ID`/`GOOGLE_CLIENT_SECRET` from `plugins/google/server/env.ts` are set. It follows the Figma linked-account pattern (`plugins/figma/server/api/figma.ts`): an OAuth flow with the scope `https://www.googleapis.com/auth/spreadsheets.readonly` and a state nonce (`verifyOAuthStateNonce`). It creates an `IntegrationAuthentication` (encrypted token and refresh token) and an `Integration` with `type: LinkedAccount` and `service: IntegrationService.GoogleSheets` for the user (FR-030). Disconnect uses the existing `integrations.delete`. `IntegrationDeletedProcessor` revokes the Google token.
  - Sheets reads go to `https://sheets.googleapis.com/v4/spreadsheets/{id}/values/{range}` with the author's access token, refreshed with `IntegrationAuthentication.refreshTokenIfNeeded`. They use the public-only network policy.
  - New table `data_table_authorizations` (model `DataTableAuthorization`) with `(teamId, documentId, tableId) UNIQUE`, `userId`, `spreadsheetId`, `range`. The endpoint `dataTables.authorize` (used on insert, on a spreadsheet/range change and for **Use my Google account**) verifies that the caller can edit the document, has a Google Sheets integration and can read the sheet (one test read), then upserts the row with the caller as author (FR-031–FR-033). Changing only columns/interval does not touch the record, so the author stays (FR-032). If the test read fails, the record is unchanged and the client keeps the old attrs (Story 5 #3).
  - Duplicating a document, applying a template, JSON re-import or pasting into another document produces a `(documentId, tableId)` pair with no authorization record, so the table needs **Use my Google account** before it is read. This is deliberate: a sheet is not published to a new audience without an editor of the new document taking responsibility.
- **Rationale**: The spec's Sheets decisions (Assumptions) require server-side bindings that cannot be impersonated by editing content.
- **Alternatives considered**: Extending the existing Google sign-in scope — the sign-in flow is per authentication provider, and adding a sensitive scope to sign-in would prompt every user.

## R16. Offboarding and connection deletion

- **Decision**:
  - **Immediate stop**: The R9 check requires the author to be active (`!user.isSuspended && !user.deletedAt`) at the moment of every Sheets read, which meets SC-009 without waiting for queues. In addition, `UserSuspendedProcessor` and `UserDeletedProcessor` delete the user's Google Sheets `Integration` and `IntegrationAuthentication` (revoking the token with Google, best effort).
  - **Needs a new owner**: a query over `DataTableAuthorization` joined to users who are suspended, deleted or have no Google Sheets integration. It is exposed via `dataTables.orphaned` (admin) and listed in Settings → Data. `dataTables.notifyEditors` (admin) creates a notification for each document's editors through a new `NotificationEventType.DataTableNeedsOwner` and a `DataTableNeedsOwnerNotificationsTask` (FR-043).
  - **Connection deletion**: soft delete (`ParanoidModel`). Tables whose connection is soft-deleted return status `sourceRemoved` with the stored rows while `deletedAt` is less than 30 days old (FR-007).
  - **Retention**: daily `CleanupDataTableResultsTask` deletes results whose usages were not viewed for 30 days, results of connections deleted more than 30 days ago, and results whose Sheets author has been inactive for more than 30 days. It also hard-deletes connections soft-deleted more than 30 days ago.
- **Rationale**: Matches the spec's Offboarding decision (stop immediately, show last result for 30 days).

## R17. Rate limits

- **Decision**: Add `RateLimiterStrategy.TwentyPerMinute` (`duration: 60, requests: 20`) to `server/utils/RateLimiter.ts` and apply `rateLimiter(RateLimiterStrategy.TwentyPerMinute)` to `dataTables.preview` and `dataTables.refresh`, keyed per user (the middleware keys authenticated requests by user id) (FR-045). The client maps the 429 response to "Try again in a moment.". `dataConnections.test` reuses the same limit.

## R18. Feature switch and workspace preferences

- **Decision**:
  - **Instance setting**: new env `DATA_TABLES_ENABLED` (boolean, default `true`) in `server/env.ts` (FR-044).
  - **Per-workspace flag**: there is no general feature-flag system. Add `TeamFlag.DataTables` to `server/models/Team.ts` (internal, not user-visible, set by operators) and env `DATA_TABLES_REQUIRE_FLAG` (default `false`). The feature is on for a workspace when `DATA_TABLES_ENABLED && (!DATA_TABLES_REQUIRE_FLAG || team.getFlag(TeamFlag.DataTables))`. Cloud sets `DATA_TABLES_REQUIRE_FLAG=true` for the design-partner phase and unsets it at GA. The computed boolean is exposed to the client as `team.dataTablesEnabled` in the auth payload. When it is off, nodes render a static placeholder with the last stored result and every fetch endpoint refuses.
  - **Reach internal services**: new `TeamPreference.ReachInternalServices` in `shared/types/team.ts`. Its default is computed rather than static: `!env.isCloudHosted` (FR-022), applied in `Team.getPreference` and in the client `Team` model through the value presented by the server. Only admins can change it (`teams.update` already requires admin for preferences). The existing `teams.update` event records the change with the actor (FR-008).

## R19. Events and logging

- **Decision**: Add `DataConnectionEvent` (`dataConnections.create` | `dataConnections.update` | `dataConnections.delete`) to `server/types.ts`. Write them through `createWithCtx`/`saveWithCtx`/`destroyWithCtx` so the actor is recorded. `@SkipChangeset` on the secret column keeps it out of `changes` (FR-008). The secret is never part of event `data`.

## R20. Client architecture

- **Decision**:
  - Stores/models: `app/models/DataConnection.ts` + `app/stores/DataConnectionsStore.ts` (list, admin CRUD). `app/stores/DataTableResultsStore.ts` holds results in an `observable.map` keyed by `documentId:tableId` and deduplicates fetches with `KeyedCoalescedFetch` (`AGENTS.md`).
  - Editor: `/data` block menu entry in `app/editor/menus/block.tsx` (keywords include "table"). It opens `app/components/DataTable/InsertDataTableDialog.tsx` with three tabs (From a connection / From a link / From Google Sheets), a preview grid of up to 50 rows, an array chooser for JSON, column pick/rename and an interval select. `app/components/DataTable/DataTableView.tsx` renders the table, the "Updated N minutes ago" label (`date-fns` `formatDistanceToNow`), client-side sort/filter (component state only, not saved), Download as CSV (gated by the existing `download` policy), the editor-only menu (Refresh now, Inspect, Edit, Use my Google account) and the placeholders. `app/components/DataTable/InspectorDialog.tsx` shows the snapshot and Copy as cURL.
  - Settings: `app/scenes/Settings/Data.tsx` (list for everyone; admin create/edit/test/delete; Reach internal services toggle; Needs a new owner), added to `app/hooks/useSettingsConfig.ts`. Google Sheets connect/disconnect is in the plugin's `client/Settings.tsx` under Integrations.
  - Live updates: after a background refresh, `WebsocketsProcessor` emits `dataTables.refreshed { documentId, tableId }` to the document's channel. The store refetches only if that table is mounted. The event contains no rows, so per-reader data never travels over a shared channel.
- **Rationale**: Follows existing MobX and component conventions and the performance rules in `AGENTS.md`: stable props, `useComputed` for per-row checks, no `useLocation` in persistent components.

## R21. Parsing JSON and CSV

- **Decision**: JSON: detect candidate arrays of objects or arrays up to depth 4 and offer them as `arrayPath` choices (for example `data.rows`). Flatten nested objects to dotted keys for the column list. CSV: parse with `@fast-csv/parse`, which is already a dependency (`package.json`), as a stream so the row cap and byte limit stop parsing early. The first row becomes the headers (FR-015). Content type is chosen from `Content-Type`, falling back to sniffing. All parsing runs on the server. The client receives only the parsed rows and columns. Parsing is linear in input size (`AGENTS.md` performance rule).
- **Rationale**: Server-side parsing keeps the 10 MB limit and the row cap in one place.

## R22. Testing strategy

- **Decision**: Collocated Vitest tests (`*.test.ts` next to the code, no new test directories):
  - `server/utils/DataTables/url.test.ts` — path escaping, encoded variants, origin and base-path containment.
  - `server/utils/DataTables/DataTableFetcher.test.ts` — redirects (same/cross origin, to internal), pagination stops, 10 MB abort, timeout, credential redaction and logging without credentials. Uses a local HTTP test server, so the test sets the policy explicitly.
  - `server/models/DataConnection.test.ts` — encryption, secret cleared on origin change, presenter never includes the secret.
  - `server/routes/api/dataConnections/dataConnections.test.ts` and `server/routes/api/dataTables/dataTables.test.ts` — policies (admin vs member vs guest vs share visitor), availability by collection, share inclusion, reader isolation, workspace isolation, rate limits, unchanged state after refused Sheets re-authoring.
  - `server/queues/tasks/RefreshDataTablesTask.test.ts` — due selection, manual skipped, single request for 30 usages.
  - `shared/editor/nodes/DataTable.test.ts` — Markdown round-trip in lists/blockquotes, id repair only on local change, duplicate-id repair.
  - `server/models/helpers/DataTableHelper.test.ts` — export materialization and public redaction.
  - Tests that use `vi.mock` start with `// @vitest-isolate true`.
