# Phase 0 Research: Live Data Tables

**Feature**: `001-live-data-tables` | **Date**: 2026-12-24

Nobody was available for clarification, so each open point was decided from the spec and from what the repository already does. Every decision below names the existing code it builds on. There are no remaining NEEDS CLARIFICATION items.

## R1. Where the feature lives

- **Decision**: A new plugin `plugins/datatables/` (server, client, shared) holds the API routes, tasks, processors, source fetcher and settings screens. Sequelize models, policies and migrations go in `server/models/`, `server/policies/` and `server/migrations/`. The editor node goes in `shared/editor/nodes/DataTable.tsx` because the server parses documents with the shared schema.
- **Rationale**: This is exactly how webhooks are built: `WebhookSubscription` lives in `server/models/` while `plugins/webhooks/server` registers `Hook.API`, `Hook.Processor` and `Hook.Task` and `plugins/webhooks/client` registers `Hook.Settings`. A plugin also gives one place to switch the whole feature off (FR-049).
- **Alternatives considered**: Everything in core `server/routes/api/` (rejected: larger blast radius, no single off switch). Everything in the plugin including models (rejected: no plugin in the repository defines its own tables or migrations).

## R2. Document content is never trusted for access decisions

- **Decision**: The `data_table` node's attributes are treated as untrusted input on every load. The server always re-reads the persisted document (`Document.content`), finds the block by `id`, and derives what may be fetched from server-side records: the connection row and its collection availability, the Sheets approval row, the reader. A client never sends a table configuration to `dataTables.load`, `dataTables.refresh` or `dataTables.inspect`; it sends `documentId` and `tableId` only.
- **Rationale**: Any editor can write arbitrary attributes through collaboration, the API, MCP, paste, import, duplication or templates (FR-007, FR-021). Only `dataTables.preview` accepts a configuration, and it requires `update` on the document, is never stored for other users, and runs only with the previewer's own access.
- **Consequence**: Collaborative edits reach `Document.content` a few seconds after typing. A freshly inserted block may not be persisted when the client first asks for it; the server answers `pending` and the client keeps showing the preview rows it already has and retries with backoff.
- **Alternatives considered**: Accepting the configuration from editors on load (rejected: it would let stored, shared results be produced from content the server cannot tie to a document).

## R3. Outbound requests and internal networks

- **Decision**: A dedicated `SourceFetcher` in the plugin, built on the existing `server/utils/fetch.ts` wrapper with `redirect: "manual"` and one explicitly chosen filtering policy per hop:

  | Hop | Policy passed to the wrapper |
  |---|---|
  | Quick link, and any redirect or next-page hop to a host other than the connection's | `allowPrivateIPAddress: false`, `allowIPAddressList: []` (public addresses only, instance allow list ignored) |
  | Connection's own host, **Reach internal services** off | `allowPrivateIPAddress: false`, `allowIPAddressList: env.ALLOWED_PRIVATE_IP_ADDRESSES` (current product behaviour) |
  | Connection's own host, **Reach internal services** on (self-hosted only) | `allowPrivateIPAddress: true`, `allowIPAddressList: env.ALLOWED_PRIVATE_IP_ADDRESSES`, plus a new `denyIPAddressList` option: loopback, link-local and metadata ranges (`127.0.0.0/8`, `::1`, `169.254.0.0/16`, `fe80::/10`, `fd00:ec2::/32`, `100.100.100.200`), and the Outline server's own interface addresses |

- **Rationale**: The vendored filtering agent (`server/utils/requestFilteringAgent`) validates the address that is actually connected to, inside the socket lookup, which closes the DNS-rebinding gap named in the edge cases. Its evaluation order is allow list, then meta, then private, then deny list, so the instance allow list keeps the final say for metadata and self addresses as FR-037 requires. The wrapper already accepts `allowPrivateIPAddress` and `allowIPAddressList`; only `denyIPAddressList` must be passed through. Manual redirect handling is needed because credentials must be dropped per hop (R4) and node-fetch's automatic redirects cannot do that.
- **Known limit**: When an egress proxy is configured, `fetch.ts` validates before connecting but the proxy resolves DNS again. This is an existing, documented property of the wrapper; the quickstart tells operators to enforce egress rules on the proxy.
- **Cloud**: `env.isCloudHosted` forces **Reach internal services** off on the server regardless of the stored preference, and the endpoint refuses to set it (FR-036).
- **Alternatives considered**: Checking the host name with a DNS lookup before the request (rejected: rebinding). Reusing `allowPrivateIPAddress` for quick links when the setting is on (rejected by FR-037 and the spec's Assumptions).

## R4. Credentials, reader identity, and path resolution

- **Decision**:
  - Credentials and the reader identity headers (`X-Outline-User-Email`, `X-Outline-User-Id`) are attached only when the hop's host name equals the connection's and the origin is the same, or the hop upgrades `http` to `https` on the same host with default ports. They are never attached after a downgrade or to another host or port.
  - Document content cannot influence request headers at all: the node has no header attributes, and the server builds the header set from the connection row and the authenticated reader.
  - A connection path is resolved with `new URL()` against the base address and then verified: same origin, and the normalised path equals the base path or sits beneath it at a `/` boundary. Inputs containing a scheme, `//` prefix, backslash, control character or user-info are refused before resolution. For API-key-in-query connections the key parameter is set by the server and any parameter of the same name in the path is removed.
  - Only `GET` is ever sent.
- **Rationale**: FR-012, FR-015, FR-033 and User Story 7 scenario 4. Verifying after normalisation covers `..`, `%2e%2e` and similar encodings in one place.
- **Alternatives considered**: String-prefix checks before normalisation (rejected: bypassable).

## R5. Limits applied while reading

- **Decision**: The fetcher consumes `response.body` as a stream and counts decompressed bytes against one 10 MB budget shared by all pages; it aborts the request when the budget, 20 pages or 5,000 rows is reached and marks the result `truncated`. `Content-Length` larger than the remaining budget is refused before reading. Each HTTP request has a 15 second timeout (the wrapper's `timeout` also bounds reading the body), at most 5 redirects per page with loop detection, and the whole paginated run has a 60 second deadline. Cells are converted to strings and cut at 2,000 characters; at most 200 columns are kept.
- **Rationale**: FR-013, FR-014 and the repository rule to enforce limits while consuming untrusted response bodies. The 60 second overall deadline, the cell length and the column count are not in the spec; they are added so that 20 slow pages cannot occupy a worker for five minutes and a stored result stays bounded.
- **Parsing**: JSON is parsed after the bounded read; rows come from the array at the editor's chosen dot path (`rowsPath`, own properties only, `__proto__`/`constructor`/`prototype` refused) or the top level. Pagination follows `Link: <…>; rel="next"` or a top-level string `next`, resolved against the current address, `http`/`https` only. CSV needs a parser; `shared/utils/csv.ts` only writes CSV.
- **Decision (dependency)**: Add `papaparse` (with `@types/papaparse`) via yarn for CSV parsing on the server.
- **Alternatives considered**: A hand-written CSV parser (rejected: quoting and newline edge cases). `csv-parse` (equally fine; `papaparse` is smaller and has no stream requirement here since the input is already bounded).

## R6. Stored results, reuse and freshness

- **Decision**: A PostgreSQL table `data_table_results`, one row per **access key**. The access key is a SHA-256 over: workspace id, source type, the canonical request (resolved address or spreadsheet id and range, plus `rowsPath`), and the access under which it is made:
  - connection tables: connection id and the connection's `requestVersion` (bumped whenever base address or sign-in settings change), plus the reader's user id when the connection sends reader identity;
  - link tables: nothing further;
  - Sheets tables: the approving author's user id.

  The row keeps the last good rows (all columns), the status and time of the latest attempt, and the masked inspector record. Column selection is applied when a result is served, so non-editors receive only selected columns (FR-019).
- **Freshness**: A result is fresh while `attemptedAt + effective interval > now`, so failures count toward the once-per-interval limit (FR-028). The effective interval is the shortest clamped interval of all current tables with the same access key (FR-031), computed from the `data_tables` index (R7). Stored intervals are clamped to the allowed set, never below 5 minutes (FR-016).
- **Single request**: Fetches run under `MutexLock` (Redis ephemeral client) keyed by access key; a waiter re-reads the row after acquiring and does not fetch again.
- **Load behaviour**: Fresh result: served. Expired result: the stale result is served at once with `refreshing: true` and a refresh job is queued; the client asks again after a short backoff. No result yet and a signed-in reader: fetched inline under the lock. Reader-identity tables are always fetched inline for the reader when expired and never in the background. Share visitors and exports never trigger a fetch (FR-039, FR-042).
- **Rationale**: PostgreSQL rather than Redis because results must survive for 30 days after offboarding or connection deletion (FR-008, FR-048) and be queryable for background refresh; JSONB values are stored out of line so listing queries stay cheap.
- **Alternatives considered**: Keying on the request alone as the PRD says (rejected in the spec's Assumptions). Storing results in the document (rejected: per-reader data, size, revision noise). Redis via `CacheHelper` (rejected: retention and queries).

## R7. Index of tables in documents

- **Decision**: A derived table `data_tables` with one row per (document, block id): source type, access key, clamped interval, connection id, last viewed time. It is upserted when a table is loaded and reconciled by a processor on document update, publish, archive, delete, restore, move and permanent delete events (the `BacklinksProcessor` pattern).
- **Rationale**: Needed for the shortest-interval rule, for background refresh of only tables that still exist in current documents and were viewed in the last 7 days (FR-030), for "tables that read with my account" (FR-022) and for **Needs a new owner** (FR-048). It is never used to authorise anything; the refresh job re-derives the configuration from the document before fetching.
- **Alternatives considered**: Scanning document content in the refresh job (rejected: unbounded).

## R8. Background refresh scheduling

- **Decision**: `CronTask` only supports hourly and daily intervals, which is too coarse for a 5 minute refresh. After each eligible fetch, a delayed `RefreshDataTableTask` is scheduled with `delay` equal to the effective interval and a deterministic `jobId` per access key and due time, forming a chain that stops when the table is no longer eligible. An hourly `CronTask` re-seeds missing chains and purges results past `purgeAt` or unviewed for 7 days (per-reader results included). Scheduling uses `scheduleOptional` from `afterCommit` where a transaction is involved.
- **Rationale**: Uses the existing Bull queue and task base classes without new cron infrastructure; the deterministic job id prevents duplicate chains.
- **Alternatives considered**: Adding a per-minute cron interval (rejected: wider change to shared infrastructure for one feature).

## R9. Google Sheets account link and personal approval

- **Decision**:
  - A separate, incremental OAuth consent with the single scope `https://www.googleapis.com/auth/spreadsheets.readonly`, using the existing `GOOGLE_CLIENT_ID`/`GOOGLE_CLIENT_SECRET`, modelled on `plugins/linear/server/api/linear.ts` (state nonce cookie checked with `verifyOAuthStateNonce`, `apexAuthRedirect`). Tokens are stored per user in `IntegrationAuthentication` (already encrypted, already has `refreshTokenIfNeeded`) with an `Integration` of type `LinkedAccount` and a new `IntegrationService.GoogleSheets`. The Sheets source is hidden when Google credentials are not configured.
  - A new table `data_sheet_approvals` records that a user approved one spreadsheet and range for one table in one document. A row is created only by `dataTables.approveSheet`, which requires `AuthenticationType.APP` (a signed-in browser session, not an API key, OAuth client or MCP), `update` on the document, and a successful read of that sheet and range with the caller's own Google account. Creating a row ends any previous approval for that table (reason `takeover`) and records an audit event.
  - At load time a Sheets table reads only if an active approval exists whose document id, table id, spreadsheet id and normalised range all equal the block's current values, and the approving user is active. The `authorId` attribute in the document is display-only.
- **Rationale**: FR-021 to FR-026. Binding to document id means duplicates, templates, imports and pastes into other documents have no approval and ask an editor to connect. Binding to spreadsheet and range means an editor who changes either gets no data with the author's account. Changing columns, labels or interval does not touch any bound value, so the author stays (FR-023).
- **Sheets reads**: `GET https://sheets.googleapis.com/v4/spreadsheets/{id}/values/{range}` through the normal fetch wrapper; spreadsheet id is validated against `^[A-Za-z0-9_-]{20,100}$`, the range is validated as A1 notation and URL-encoded; the same byte and row limits apply.
- **Alternatives considered**: Extending the sign-in scopes (rejected: forces every Google sign-in user to grant sheet access). Signing the author into the block attributes with an HMAC (rejected: copies of the block would carry a valid signature).

## R10. Offboarding

- **Decision**: Stopping reads is enforced synchronously, not by a queue: every Sheets fetch joins the approving user and refuses when the user is suspended or deleted. A processor on `users.suspend` and `users.delete` then ends the user's approvals (reason `suspended`/`removed`), sets `purgeAt` to 30 days ahead on their results, and on delete also revokes the token at Google (`https://oauth2.googleapis.com/revoke`) and destroys the `IntegrationAuthentication` and `Integration` rows. Disconnecting does the same for the user's own request (reason `disconnect`, no 30 day listing for admins).
- **Needs a new owner**: lists `data_tables` rows whose latest approval ended with `suspended` or `removed` and that have no active approval. Taking over is `dataTables.approveSheet` per table by the new owner (bulk in the UI is a loop over the same endpoint). "Ask another member" sends a notification through the existing notification and email infrastructure with a link to the document.
- **Rationale**: FR-047, FR-048, SC-009. The synchronous check is what makes "zero reads" hold even if the queue is delayed.

## R11. Connection secrets and deletion

- **Decision**: `DataConnection.secret` is a BLOB column with the existing `@Encrypted` decorator and is excluded from the presenter and from event data. Updates accept an optional new secret; when the base address host changes and no new secret is supplied the update is rejected (FR-003). Deletion is a soft delete that sets `secret` to null in the same transaction, sets `purgeAt` on the connection's results and stops refresh chains; the row and its collection links remain so that the last result is still only shown where the connection was available.
- **Masking**: The inspector record is built at capture time with credentials already replaced by named placeholders (`$OUTLINE_TOKEN`, `$OUTLINE_API_KEY`, `$OUTLINE_PASSWORD`, `$GOOGLE_ACCESS_TOKEN`), `Set-Cookie` values removed, and every literal occurrence of the secret (and its Basic-auth encoding) scrubbed from response headers and the 64 KB body sample, so a source that echoes the request cannot leak it (FR-045). Error messages are produced from a fixed set of codes plus the masked address.
- **Logging**: `server/utils/fetch.ts` logs the address and init object at `silly` level. The fetcher passes a new `logUrl` override so only the origin is logged, and passes no headers into the log (FR-052).

## R12. Share visitors

- **Decision**: `presentDocument` with `isPublic` passes a new `redactDataTables` option to `DocumentHelper.toJSON`, which reduces every `data_table` node to `{ id }` before both the JSON payload and the Markdown `text` are produced. The same redaction is applied in the other visitor paths that render document content (`DocumentHelper.toStaticHTML` used by `server/routes/app.ts`). Visitors call `dataTables.load` with `shareId` and `documentId`; the server validates the pair with `loadPublicShare` (which also covers custom-domain shares through the request's team), then serves stored results only, with labels, rows of selected columns, the update time and a truncation flag.
- **Rationale**: FR-039 to FR-041. Because tables are addressed through a document that the share includes, a visitor cannot ask for a table outside it.

## R13. Editor node, clipboard and Markdown

- **Decision**: `data_table` is an atom block node with an `id` attribute. Missing and duplicate ids are fixed on the client with `RepairPlugin` and on the server by the existing `ProsemirrorHelper.assignMissingIds`. The node's `toDOM` writes a neutral placeholder with only the id, so server HTML rendering (emails, share rendering) cannot leak configuration; the app editor's clipboard serializer adds the configuration for in-editor copy and `parseDOM` validates it on paste. `toMarkdown` writes a neutral placeholder line and never the configuration. The interactive view needs stores, so it is provided by the app and not rendered in static HTML (the `Mention` precedent, `allowComponentInStaticHTML`).
- **Rationale**: FR-010, FR-020, FR-040. No source value or configured address is ever written to `href` or `src`, so the `sanitizeUrl` rule for `toDOM` does not come into play.
- **Known consequence**: A document rewritten wholesale from Markdown through the API loses untouched data tables only if the Markdown patch cannot preserve the node; the implementation must verify that `DocumentHelper.applyMarkdownToDocument` keeps unmatched atom nodes and add a test.

## R14. Exports

- **Decision**: A server helper materialises data tables before serialisation: each `data_table` node is replaced by an ordinary `table` node of plain-text cells built from the stored result (selected columns, editor labels) followed by an "Updated" caption, or by a placeholder paragraph. HTML, Markdown and PDF exports call it; JSON export does not, so the configuration round-trips (FR-042). Materialisation uses stored results only, applies the same availability and approval checks as loading, and shows the personalised placeholder for reader-identity tables except in a direct single-document export requested by the signed-in reader, where that reader's own stored result is used (FR-034).
- **Rationale**: The existing serialisers and the PDF pipeline already handle `table` nodes, so no export format needs its own renderer.

## R15. Rollout switches and settings

- **Decision**: An instance environment variable `DATA_TABLES_ENABLED` (default true) and a workspace preference `TeamPreference.DataTables` (default false during beta, switchable to default true at general availability). A second preference `TeamPreference.DataTablesInternalServices` (default false) holds **Reach internal services** and is changed only through `dataSettings.update`, which requires admin, refuses on cloud and writes a dedicated audit event. When either switch is off every `dataTables.*` endpoint returns the neutral `disabled` state, no job fetches, and the client hides the settings pages and the `/data` command.
- **Rationale**: FR-036, FR-049. Team preferences are the repository's mechanism for workspace features (`TeamPreference.MCP`), are delivered to the client with the team, and are validated in `server/routes/api/teams/schema.ts`.
- **Open point recorded**: The spec does not say who flips the workspace flag. During beta it is set by the operator (cloud admin tooling or a script); the generic `teams.update` schema does not accept either preference, so workspace admins cannot enable them by hand-crafting a request.

## R16. Rate limiting, audit and client data flow

- **Decision**:
  - Preview and on-demand refresh share one limiter of 20 per minute per user, implemented as a small middleware on the existing `RateLimiter`/`rate-limiter-flexible` Redis store with a fixed key instead of the per-path key. `dataConnections.test` uses `RateLimiterStrategy.TwentyFivePerMinute`.
  - Audit events use the models' `createWithCtx`/`updateWithCtx`/`destroyWithCtx` with `eventNamespace` `dataConnections`, plus `dataSettings.update` and `dataTables.author_change`; the names are added to the event union in `server/types.ts` and to the audit list in `shared/utils/EventHelper.ts`. Event data never includes the secret.
  - The client loads all tables of a document in one batched `dataTables.load` call, deduplicated with `KeyedCoalescedFetch`, from a MobX store in `app/stores/`. Sorting and filtering are component state only. CSV download is generated in the browser from the rows already delivered (selected columns only) with `CSVHelper.sanitizeValue`, and is offered only when the `download` policy allows.
- **Rationale**: FR-018, FR-032, FR-051 and the repository rules for store fetch deduplication.
