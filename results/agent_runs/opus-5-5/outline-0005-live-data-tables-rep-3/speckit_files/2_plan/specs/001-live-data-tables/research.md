# Research: Live Data Tables

**Feature**: `001-live-data-tables` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

All "NEEDS CLARIFICATION" items from the Technical Context are resolved below. Nobody was available to answer questions, so each decision was made from the specification, the repository's conventions (`AGENTS.md`, `docs/ARCHITECTURE.md`) and the existing code paths named in each entry.

---

## R1. Where the feature lives in the monorepo

- **Decision**: Implement as core code (not a plugin) across `shared/` (editor node, types, CSV/JSON parsing, masking and cURL helpers), `server/` (models, commands, routes, tasks, processors, policies, presenters) and `app/` (settings scene, stores, models, editor components). Only the Google Sheets OAuth piece is added to the existing `plugins/google` plugin, because it already owns `GOOGLE_CLIENT_ID`/`GOOGLE_CLIENT_SECRET` and the Google OAuth client.
- **Rationale**: The table block must be in the shared ProseMirror schema (`shared/editor/nodes/index.ts`) so the collaboration server, Markdown/HTML export and the API can read it; connections are workspace-admin objects with policies and events, like API keys and webhooks. Plugins in this repo add providers to an existing core capability (`Hook.API`, `Hook.UnfurlProvider`); there is no core "data source" capability for them to extend yet.
- **Alternatives considered**: A new `plugins/data-tables` plugin — rejected because the schema node, export transforms, share loading and policies would need new plugin hooks for no benefit; an embed (`shared/editor/nodes/Embed.tsx`) — rejected because embeds are iframes, cannot be exported as static tables and cannot be sorted/filtered locally.

## R2. Editor node shape and identifiers

- **Decision**: Add an atom block node `data_table` (`shared/editor/nodes/DataTable.tsx`, extends `ReactNode`) whose attributes hold the full configuration (see [data-model.md](./data-model.md#2-data-table-block-prosemirror-node-data_table)). The rows are **not** stored in the document. Identifier repair (missing or duplicated `id` within the document) uses `RepairPlugin` from `shared/editor/plugins/RepairPlugin.ts`, as required by `AGENTS.md`. On the server, `ProsemirrorHelper.assignMissingIds` already assigns ids to nodes whose spec declares an `id` attribute; it is extended to also replace duplicated `data_table` ids so API and import writes are repaired.
- **Rationale**: Configuration in content gives versioning, revision history, copy-paste, duplication, templates and JSON export/import for free (FR-011). An atom node keeps collaborative editing simple (attribute changes only).
- **Alternatives considered**: Storing configuration in a separate table referenced by id — rejected because copy/paste, revisions and templates would need bespoke synchronisation; making the node a real `table` with live cells — rejected because readers would write rows into Y.js state and every refresh would create a revision.

## R3. Markdown and export representation

- **Decision**:
  - Internal Markdown (`node.toMarkdown`, used by the API `text` field, Markdown import and round trips) serialises the node as a fenced block with info string `datatable` containing the configuration as JSON. `parseMarkdown` maps that fence back to the node. Per `AGENTS.md`, the leading blank line is written separately from the opener so lists and blockquotes indent correctly.
  - Exports (HTML, Markdown zip, PDF, TextBundle) run a new `DataTableHelper.materialize(doc, { teamId, purpose: "export" })` transform first. It replaces each `data_table` node with an ordinary `table` built from the latest cached result (visible columns only, labels as headers, cell text only). For Markdown exports, the static table is preceded by the `datatable` fence so the file can be re-imported. The Markdown parser treats a `datatable` fence that is immediately followed by a table as one block and drops the snapshot table. That is a single linear token pass with an output array (no `splice` and no repeated scans), as `AGENTS.md` requires.
  - Personalized tables (connection sends reader identity) become a paragraph "Personalized table not exported". Tables without a result become "Data not loaded yet".
  - JSON export (`ExportJSONTask`) keeps the ProseMirror JSON unchanged, so the node and its configuration survive and work again after import (Sheets tables need re-authorization per FR-040, because the authorization record is keyed by document).
- **Rationale**: Satisfies FR-011, US6-AS4 and FR-030 (exports read cache only). The spec requires both a static table in Markdown exports and preserved configuration after Markdown re-import, and the fence-plus-snapshot pair meets both.
- **Alternatives considered**: HTML comments carrying JSON — rejected because the Markdown pipeline does not preserve raw HTML reliably and comments are invisible to users; exporting only the static table — rejected because it loses configuration.

## R4. Outbound HTTP, SSRF and network reach

- **Decision**: A new `server/utils/DataFetcher.ts` performs all source requests through the existing `server/utils/fetch.ts` wrapper. It uses the request-filtering agent and proxy agents, so DNS resolution is validated for every connection, including through a proxy. Specifics:
  - `redirect: "manual"`. Each hop is validated: `http`/`https` only, at most 5 hops, IP rules re-applied by the agent at connect time, and the origin compared with the connection's base origin. Credentials and reader identity headers/params are **removed** for any hop or page on a different origin. Pagination stops at a cross-origin `next` link (FR-014).
  - **Link (quick) tables** call `fetch` with `allowIPAddressList: []` and `allowPrivateIPAddress: false`, so the instance-wide `ALLOWED_PRIVATE_IP_ADDRESSES` is **not** inherited. Only public unicast addresses are reachable (FR-007, FR-010).
  - **Connection tables** use `allowIPAddressList = env.DATA_CONNECTIONS_ALLOWED_IP_ADDRESSES` only when the workspace preference `dataReachInternal` is on, and `[]` otherwise.
  - The vendored `server/utils/requestFilteringAgent/index.ts` gains an `alwaysDenyIPAddressList` option that is evaluated **before** `allowIPAddressList`. Today the allow list takes precedence over every other check, so an operator CIDR such as `0.0.0.0/0` or `169.254.0.0/16` would otherwise re-open loopback or metadata. `DataFetcher` always passes loopback (`127.0.0.0/8`, `::1/128`), link-local (`169.254.0.0/16`, `fe80::/10`), unspecified addresses and known metadata endpoints (`169.254.169.254`, `fd00:ec2::254/128`, `100.100.100.200/32`). The option is unused by existing callers, so FR-010 behaviour is unchanged.
  - The connection base address is validated at save time (`http`/`https`, host present, no userinfo, no fragment). On cloud (`env.isCloudHosted`), internal reach is limited to the operator gateway list, and the service's own infrastructure ranges are excluded because the operator does not list them (FR-009).
- **Rationale**: Reuses the hardened fetch, which already validates targets for proxy agents and supports timeouts. Manual redirects are needed because node-fetch's automatic redirects forward headers, including `Authorization`, to other origins.
- **Alternatives considered**: Reusing `ALLOWED_PRIVATE_IP_ADDRESSES` for connections — rejected by FR-010 (must not widen it) and because it would let quick tables reach the same ranges; following redirects automatically and filtering afterwards — rejected because credentials would already have been sent.

## R5. Path joining for connection tables

- **Decision**: `DataConnectionHelper.buildUrl(baseUrl, path)` rejects paths that are absolute URLs, start with `//` or `\\`, contain a scheme, `@`, backslashes or control characters, or contain `..`/`.` segments (raw or percent-encoded as `%2e`) that would leave the base path. It joins with string concatenation on the normalized base path, then parses with `new URL()` and asserts that `protocol`, `hostname`, `port` and the `pathname` prefix (segment-aligned) equal the base. The query string from the path is kept. Query-parameter sign-in is appended after the join.
- **Rationale**: FR-013 and the "Path escapes the base address" edge case. Checking after parsing catches encodings the regex misses.
- **Alternatives considered**: `new URL(path, base)` alone — rejected because it resolves `//host` and absolute URLs away from the base.

## R6. Response size, time and row limits

- **Decision**: 15 s timeout per request through `fetch`'s `timeout` (which also limits body reading). Bodies are read from the stream with a running byte counter shared across all pages of one fetch, and reading is aborted at 10 MB (`AbortController`). Truncation after buffering is not used (per `AGENTS.md` "enforce limits while consuming data"). Rows are capped at 5,000, with `truncated: true` recorded on the result. At most 20 pages are fetched.
- **Rationale**: FR-014, FR-015 and FR-016.
- **Alternatives considered**: `response.buffer()` with a size check — rejected because the whole body would be buffered first.

## R7. Parsing JSON, CSV and Sheets values

- **Decision**: `server/utils/dataTable/parse.ts` (pure, unit-testable) for JSON and CSV, plus `shared/utils/dataTable/jsonPath.ts` for the restricted path syntax, which the client also uses in the array picker:
  - **JSON**: `rowsPath` is a restricted JSONPath subset (`$`, `$.a.b`, `$.a[0].b`). Candidate arrays for the preview picker are discovered by walking the first page to depth 4. Object rows are flattened one level using dotted keys (`owner.name`), and cell values are coerced to `string | number | boolean | null`. Nested arrays and objects deeper than that are stringified as JSON text.
  - **CSV**: parsed on the server with the existing `@fast-csv/parse` dependency (already used by `server/converters/CsvConverter.ts`), fed from the byte-limited stream. The first row becomes the headers, and duplicate or blank headers are de-duplicated as `Column 2` and so on.
  - Format detection uses the `Content-Type` header, falling back to sniffing (leading `{`/`[` means JSON).
  - **Sheets**: the Google Sheets API `values.get` with `valueRenderOption=FORMATTED_VALUE`. The first row becomes the headers.
- **CSV download**: reuse `CSVHelper.escapeCSVField`/`sanitizeValue` from `shared/utils/csv.ts`. Its formula guard does not currently cover a leading tab or carriage return, which the spec lists. Extend the guard to prefix `'` before a leading `\t` or `\r` (the control-character strip keeps both) and add test cases to `shared/utils/csv.test.ts`. This also hardens existing callers.
- **Rationale**: Deterministic and secret-free parsing that can be shared by preview and refresh.
- **Alternatives considered**: Full JSONPath libraries — rejected because they are large and some evaluate script expressions.

## R8. Result caching, sharing and freshness

- **Decision**:
  - **Result key** = `sha256(canonicalJSON({ teamId, sourceType, connectionId, finalUrl (with secret query params removed), format, rowsPath, spreadsheetId, range, sheetsUserId, readerId }))`. `readerId` is set only for connections with `sendReaderIdentity`. Columns and refresh interval are **not** part of the key, so tables that only differ in their column picks share one result (FR-025). Column projection is applied when results are served, and hidden columns are never sent to readers.
  - **Durable store**: Postgres table `data_table_results` (one row per key, upserted). **Fast cache**: Redis via `Redis.ephemeralClient` (request-path cache per `AGENTS.md`), with TTL = effective interval + 10 min. Losing Redis falls back to Postgres (FR-027).
  - **Usage tracking**: `data_table_usages` (one row per `teamId + documentId + tableId`) stores `resultKey`, `refreshInterval` and `lastViewedAt`. It is upserted when results are requested, and `lastViewedAt` is throttled to one write per 10 min. The effective interval for a key is `min(refreshInterval)` over usages viewed in the last 7 days, excluding manual (0). If every usage is manual, the result never auto-refreshes (FR-026, US2-AS6).
  - **Single flight**: a Redis lock `data-table:fetch:<key>` (`MutexLock` on the ephemeral client, non-blocking acquire, 30 s expiry). Readers that find a stale result get the stale rows immediately, and a `RefreshDataTableTask` is scheduled (deduplicated by Bull `jobId = key`). The source therefore sees at most one automatic request per interval (FR-024, SC-006). "Refresh now" bypasses the freshness check but still takes the lock and is rate-limited.
  - **No result yet**: the endpoint schedules the refresh and returns `status: "pending"`. The client polls with backoff (1 s, 2 s, 4 s, then every 5 s, for up to 60 s). Results are personal for personalized tables, so a WebSocket broadcast to the document room would be wrong.
- **Rationale**: Meets FR-024 to FR-028 and SC-002/SC-005, and keeps the request path free of outbound calls.
- **Alternatives considered**: Including columns in the key — rejected because it reduces sharing for the same request; fetching inline on page load when stale — rejected by FR-024.

## R9. Background refresh scheduling (≥ every 5 minutes)

- **Decision**: Add `TaskInterval.FiveMinutes = "five-minutes"` to `server/queues/tasks/base/CronTask.ts`, a `setInterval` for it in `server/services/cron.ts`, a stagger window entry, and accept the new period in `server/routes/api/cron/cron.ts` (`/api/cron.five-minutes`). Installations that drive cron externally and never call the new period fall back to running it on the hourly trigger, mirroring the existing hourly-to-daily fallback, and a startup warning is logged. The new `RefreshDataTablesTask` (CronTask) selects result keys whose `expiresAt < now` and whose usages were viewed in the last 7 days. It excludes personalized keys (FR-028), connections that are removed or unavailable, and Sheets authorizations that are invalid. It then schedules `RefreshDataTableTask` per key with `jobId` de-duplication, and `limit` bounds the batch.
- **Rationale**: Existing cron intervals are daily and hourly only. FR-028 requires at least every 5 minutes.
- **Alternatives considered**: Bull repeatable jobs — rejected because the repo schedules everything through `CronTask` and the cron route.

## R10. Authorization model

- **Decision**: New policies `server/policies/dataConnection.ts` and `server/policies/dataTable.ts` (cancan style):
  - `listDataConnections` on `Team`: member (not guest, not viewer-only external) of the team.
  - `read/update/delete/test` on `DataConnection`: `actor.isAdmin && actor.teamId === connection.teamId`.
  - `createDataConnection` on `Team`: admin.
  - The data-table actions reuse document policies: `update` on `Document` for preview, refresh, inspect, authorize and settings changes; `read` on `Document` for results; `download` on `Document` for CSV.
  - `useDataConnection(document)`: `connection.teamId === document.teamId` and either `connection.availableInAll`, or `document.collectionId` is in `connection.collectionIds`. A draft without a collection requires `availableInAll` (FR-019).
  - `TeamPreference.DataReachInternal` is changed only by admins through `teams.update`, which already requires admin.
- **Rationale**: Matches FR-003, FR-018 and FR-033. The availability check runs on every load and refresh, not only in the picker.
- **Alternatives considered**: Per-connection membership tables — rejected because a `collectionIds UUID[]` column is enough and mirrors simple availability semantics. Validation drops collection ids not in the team.

## R11. Secrets and masking

- **Decision**: `data_connections.secret` is a `BLOB` column with the existing `@Encrypted` decorator (`server/models/decorators/Encrypted.ts`). The presenter never includes it and exposes `hasSecret: boolean` only. Updates take an optional `secret`. Omitting it keeps the stored value, a new value replaces it, and `null` clears it (only valid with `authType = none`). Basic auth stores `username` in plain text and `password` as the secret.

  `DataFetcher` builds a `RequestSnapshot` in which every secret occurrence is replaced by the literal `<connection secret>` **before** the snapshot leaves the fetcher. That covers the header value, the query parameter value, the base64 of `user:password` for basic auth, and occurrences in the response headers and the first 64 KB of the body. Logs (`Logger`) receive only `{ tableId, sourceType, status, durationMs, bytes, rows, cache }` (FR-045). Error messages are mapped to fixed user-facing strings. Upstream error text is put into the snapshot only after masking.

  The cURL command is built client side from the masked snapshot (`shared/utils/dataTable/curl.ts`), so the placeholder remains.
- **Rationale**: FR-002, FR-034 to FR-036 and SC-007. Masking at capture time guarantees that stored snapshots hold no plain-text secrets.
- **Alternatives considered**: Masking at presentation time — rejected because the stored snapshot would then contain secrets.

## R12. Reader identity

- **Decision**: When `sendReaderIdentity` is on, requests send `X-Outline-User-Email` and `X-Outline-User-Id` (same origin only). The result key includes `readerId`. Results are fetched only in that reader's own `dataTables.results` or `dataTables.refresh` call. They are never fetched in the background (FR-028), on shares (placeholder "Sign in to view this table") or in exports (placeholder). The inspector loads the snapshot for the caller's own key only.
- **Rationale**: US7 and FR-036.
- **Alternatives considered**: Signed JWT identity assertion — deferred, because headers match the PRD and can be strengthened later without changing the contract.

## R13. Google Sheets integration and author binding

- **Decision**:
  - Add `IntegrationService.GoogleSheets = "google-sheets"` with `IntegrationType.LinkedAccount`. A per-user `Integration` (`userId` set) has an `IntegrationAuthentication` that stores the encrypted access and refresh tokens. Only the `https://www.googleapis.com/auth/spreadsheets.readonly` scope (plus `openid email`) is requested, through a new router in `plugins/google/server/api/googleSheets.ts` (`Hook.API`). It is registered only when Google credentials are configured, and it uses the existing OAuth state helpers (`server/utils/oauthState.ts`). Token refresh uses `IntegrationAuthentication.refreshTokenIfNeeded`.
  - Server-side authorization record `data_table_sheet_authorizations` (`teamId, documentId, tableId, userId, integrationId, spreadsheetId, range`). The author's account is used only when the record exists for **this** `documentId` and `tableId`, the block's `authorId` equals the record's `userId`, and the spreadsheet and range match exactly. The user must also be active (not suspended, not deleted) and the integration must exist (FR-038, FR-040). Copies, templates, imports and moves to another document produce a different `documentId`, so they show "Use my Google account" automatically.
  - `dataTables.authorize` (requires `update` on the document and a connected Google integration for the actor) upserts the record and sets `authorId` in the document content. The content change uses `documentCollaborativeUpdater` / `DocumentHelper.applyToState` under the row lock, per the `AGENTS.md` server-content replacement rule. Column and interval edits leave `authorId`, `spreadsheetId` and `range` untouched, so the record keeps matching (FR-039). Changing the spreadsheet or range client side clears nothing on the server, but the mismatch stops reads until re-authorized (US5-AS4).
- **Rationale**: Prevents any editor from pointing the author's token at arbitrary sheets (spec assumptions).
- **Alternatives considered**: Trusting `authorId` in content — rejected by FR-038; asking for the broad `drive.readonly` scope — rejected (least privilege).

## R14. Offboarding and connection removal

- **Decision**:
  - Extend `UserSuspendedProcessor` and `UserDeletedProcessor` to mark the user's sheet authorizations `suspendedAt = now` and to delete the user's `GoogleSheets` integration. In addition, `DataFetcher` checks `user.isSuspended`/`deletedAt` at fetch time, so requests stop even before the processor runs (FR-042, SC-008).
  - "Needs a new owner" lists authorizations with `suspendedAt` set, or whose user is deleted (`dataTables.needsOwner`, admin only).
  - `dataTables.reassign` (admin) checks that the target has a connected Google integration, then in a transaction creates new authorizations and updates each document's block `authorId` through the collaborative updater. It notifies the new owner through a new `NotificationEventType.DataTablesReassigned` (in-app plus email, using an existing template pattern) (FR-043).
  - Deleting a connection soft-deletes it (`ParanoidModel`). Tables resolve it with `paranoid: false`, show "Source removed" and serve the last result. The daily `CleanupRemovedDataConnectionsTask` deletes results whose connection was deleted more than 30 days ago (FR-006). A connection id from another workspace resolves to "Source removed", with no lookup outside `teamId`.
- **Rationale**: FR-006, FR-042, FR-043 and SC-008.
- **Alternatives considered**: 30-day grace refreshing — rejected by the spec assumptions.

## R15. Shares and exports reading cached results only

- **Decision**: `dataTables.results` accepts either `documentId` (authenticated, `read`) or `shareId + documentId` (unauthenticated allowed). The share path calls `loadPublicShare({ id: shareId, documentId, teamId })` from `server/commands/shareLoader.ts`, which already throws when the document is not part of the share (FR-032). Requested `tableIds` must exist in that document's current content. Shares never schedule fetches (FR-030), and the editor-only error, inspect and refresh fields are omitted. The share path uses `rateLimiter(RateLimiterStrategy.OneHundredPerMinute)`.
- **Rationale**: US6-AS1/2/3/5.
- **Alternatives considered**: Embedding results in the share document payload — rejected by FR-031 (results loaded separately, which keeps document payloads unchanged and fast).

## R16. Rate limiting

- **Decision**: Add `RateLimiterStrategy.TwentyPerMinute` to `server/utils/RateLimiter.ts` and apply it with `rateLimiter(...)` to `dataTables.preview`, `dataTables.refresh` and `dataConnections.test`. The middleware keys on the user id for sessions, so the limit is per user. For `dataTables.results`, the route-level limit is `OneHundredPerMinute`. Fetches that the results call **triggers** additionally consume a `RateLimiterRedis` bucket per `userId` (60/min) and per result key (10/min) before scheduling. When a bucket is exhausted the call serves the cached result without scheduling (FR-046).
- **Rationale**: Matches the existing middleware, and the extra buckets stop readers from forcing fetch storms.
- **Alternatives considered**: Rate limiting only at the route — insufficient for source protection.

## R17. Rollout flags

- **Decision**: `env.DATA_TABLES_ENABLED` (boolean, default `true`) is an operator kill switch, exposed in `env.public` so the client hides insert entry points. `TeamPreference.DataTables` (boolean, default `false` during beta, so the workspace is opted in by an admin) is the per-workspace beta flag. When either is off, every `dataConnections.*` and `dataTables.*` route returns 404/`ValidationError` except `dataTables.results`, which serves cached rows without fetching. The node renders the last result as a static table, or the "Data tables are turned off" placeholder.
- **Rationale**: FR-044 and the "Feature disabled" edge case. The repo has no generic feature-flag service, and team preferences are the established per-workspace switch.
- **Alternatives considered**: An env list of beta team ids — rejected because it needs a deploy for each partner.

## R18. Client architecture

- **Decision**:
  - **Models**: `app/models/DataConnection.ts`, plus `DataConnectionsStore` in `app/stores/DataConnectionsStore.ts`, registered in `RootStore`.
  - **Results**: `DataTableResultsStore` fetches results per document with `KeyedCoalescedFetch` keyed by `documentId` or `shareId`, per the `AGENTS.md` fetch-deduplication rule. It exposes an `observable.map` keyed by `tableId`, so each table node observes only its own entry.
  - **Settings**: the scene is `app/scenes/Settings/DataConnections.tsx`, with a row in `app/hooks/useSettingsConfig.ts` under the workspace group, visible to members with the list policy. The "Reach internal services" toggle lives in the same scene and is shown to admins only.
  - **Editor**: the node view is `app/editor/components/DataTable/*`. It includes the table rendered as text cells, the "Updated …" label, local sort/filter state in component state (not saved), the menu (Refresh now, Inspect, Settings, Download CSV), and the insert dialog (source tabs Connection / Link / Google Sheets, preview of 50 rows, array picker, column picker, interval). The inspector is a dialog that offers "Copy as cURL".
  - **Discovery**: block menu entries "Data table" with keywords `data table csv json sheet api` (spec assumption on discoverability).
- **Rationale**: Follows the MobX and React rules in `AGENTS.md`.
- **Alternatives considered**: Reusing `TableFilterPlugin` — rejected because it persists filter attributes in content and data-table filtering must not be saved (FR-020).

## R19. Testing approach

- **Decision**: Vitest, collocated `*.test.ts`. Server: route tests (`server/routes/api/dataConnections/dataConnections.test.ts`, `server/routes/api/dataTables/dataTables.test.ts`) using the factories in `server/test/factories.ts` (add `buildDataConnection`, `buildDataTableResult`, `buildSheetAuthorization`), with outbound HTTP stubbed by `vi.mock("@server/utils/fetch")` (isolated test files) or by a local `http.createServer` test source for the `DataFetcher` limit and redirect tests. `DataFetcher` unit tests cover redirect/pagination origin stripping, private-IP refusal through `request-filtering-agent` mocks, byte and row limits, and masking. Shared: parse, curl, csv-escape and url-join tests. Editor: node Markdown round-trip tests inside lists and blockquotes, plus `RepairPlugin` duplicate-id tests. Any test using `vi.mock` starts with `// @vitest-isolate true`.
- **Rationale**: `AGENTS.md` testing section, plus SC-007 automated verification.
- **Alternatives considered**: An end-to-end-only approach — rejected because the security invariants need unit coverage. The `verify-outline` skill is used for UI verification in the quickstart.
