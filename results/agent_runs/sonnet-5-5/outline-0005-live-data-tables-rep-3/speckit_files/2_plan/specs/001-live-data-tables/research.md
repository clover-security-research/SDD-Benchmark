# Research: Live Data Tables

All unknowns in the Technical Context were resolved by reading the repository. No NEEDS CLARIFICATION remain. Decisions made without anyone to ask are marked **(autonomous decision)**.

## R1. Outbound request safety

- **Decision**: Build `DataTableFetcher` on `server/utils/fetch.ts`, which already resolves DNS, validates every address through `requestFilteringAgent`, and supports `allowPrivateIPAddress`, a timeout and an abort signal. Follow redirects and pagination manually (`redirect: "manual"`), so each hop is validated and counted against the origin rules (FR-013, FR-014). Always pass a `denyIPAddressList` covering loopback (127.0.0.0/8, ::1), link-local (169.254.0.0/16, fe80::/10) and metadata addresses (169.254.169.254, fd00:ec2::254).
- **Rationale**: In `requestFilteringAgent`, `allowIPAddressList` takes precedence over the private/meta checks, so an operator allowance in `ALLOWED_PRIVATE_IP_ADDRESSES` could otherwise unlock loopback or metadata. FR-030 requires those to be refused always. Verify during implementation that the deny list wins over the allow list. If it does not, add a pre-check in the fetcher instead of changing shared behavior for other callers.
- **Private-range reach**: `allowPrivateIPAddress` is true only when the table uses an admin connection and the workspace preference is on. The operator allowances (`ALLOWED_PRIVATE_IP_ADDRESSES`) keep their existing semantics. Quick links always pass `false` and an empty allow list.
- **Alternatives**: A new HTTP client (rejected: duplicates the vetted DNS-rebinding defenses). Letting the HTTP library follow redirects (rejected: cannot enforce per-hop origin and credential rules).

## R2. Streaming limits

- **Decision**: Read `response.body` as a stream with a running byte counter. Abort and destroy at 10 MB. Cap the inspector body copy at 64 KB while reading. Stop pagination at 20 pages or 5,000 rows, keeping a `truncated` flag. A 15 s `timeout` covers the whole fetch of one page. A page that times out marks the refresh failed.
- **Rationale**: AGENTS.md requires enforcing limits while consuming data. `Content-Length` is only an early hint.
- **Alternatives**: `response.text()` then check size (rejected: buffers everything).

## R3. Parsing and cell safety

- **Decision**: JSON: the editor chooses an array path (dot path, validated against a strict pattern; no expressions). Rows are normalized to flat records of string, number, boolean or null. Nested values are JSON-stringified. CSV: first row headers, parsed with a library already in the dependency tree if present, otherwise a small bounded parser (see R6). Cell values stay plain data in the API. The renderer sets `textContent` and renders links only when `sanitizeUrl` accepts the scheme. CSV download prefixes a `'` to cells starting with `=`, `+`, `-`, `@`, tab or carriage return.
- **Alternatives**: Allowing JSONPath expressions (rejected: attack surface and not required).

## R4. Durable, shared cache

- **Decision**: New Postgres table `data_table_results` (durable across Redis flush), keyed by a sha256 `sharingKey` and `teamId`. The key hashes the workspace, connection id, final request URL and format. For Sheets it adds spreadsheet, range and author id. For identity connections it adds the viewer's user id. Freshness is computed at read time as `fetchedAt + min(interval of tables using the key)`. Because documents only carry config, `minIntervalMs` is stored on the result row and updated whenever a table registers interest (see R5). Concurrent fetches for one key use a Redis lock (`Redis.ephemeralClient`, `SET NX PX`). A loser waits briefly and reads the winner's row.
- **Rationale**: Postgres meets the durability requirement; Redis is allowed only for ephemeral locks and limiters per AGENTS.md. Including workspace, author and reader in the key fixes the PRD's cross-tenant leak (spec Assumptions).
- **Alternatives**: Redis-only cache (rejected: not durable). Storing rows in the document (rejected: FR-038 says payloads carry configuration only).

## R5. Registering interest and the 7-day active window

- **Decision**: When a reader loads results, the endpoint upserts `lastViewedAt` on the result row (throttled to one write per hour per row). The 5-minute job refreshes rows that are expired and viewed within 7 days, skipping identity rows (FR-021) and rows whose Sheets author is not eligible (R8). The interval for a key is `minIntervalMs`, recalculated by `DataTableHelper` when a document with a table is saved, by scanning the document for tables that resolve to the key. For simplicity, the result endpoint also lowers `minIntervalMs` to the requesting table's interval if smaller. It never raises it, and a nightly cleanup recomputes it from live documents. **(autonomous decision)**
- **Alternatives**: A registry table of tables per document (rejected for v1: more write paths to keep consistent with collaborative edits).

## R6. CSV parsing dependency

- **Decision**: Check `package.json` for an existing CSV parser at implementation start and reuse it. If none exists, add a minimal dependency with `yarn add`. In either case, feed it from the capped stream and stop after 5,001 rows.
- **Rationale**: Hand-rolled CSV quoting is error-prone. A well-known parser is safer.

## R7. Scheduling every 5 minutes

- **Decision**: `CronTask` only supports `TaskInterval.Hour` and `Day`, and `server/services/cron.ts` drives them with `setInterval`. Add `TaskInterval.FiveMinutes = "fiveMinutes"` to `CronTask.ts`, a stagger window for it, and a third `setInterval(…, 5 * Minute.ms)` in `cron.ts`. Extend `CronTask.test.ts`. `RefreshDataTablesTask` is a `CronTask` on that interval with a per-run limit and a Redis lock so overlapping runs do not double-fetch.
- **Alternatives**: Using the hourly job (rejected: breaks the 5-minute interval), a BullMQ repeatable job (rejected: not the repo's pattern).

## R8. Google Sheets authorship and tokens

- **Decision**: Store the Sheets read token as a per-user record in a `data_table_sheet_owners` table (encrypted access and refresh tokens, scope, state `connected` or `disconnected`) rather than overloading login `UserAuthentication`. Connect via incremental authorization with scope `https://www.googleapis.com/auth/spreadsheets.readonly` from a new route in `plugins/google`. The Google plugin is currently enabled only when `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` are set, which stays the condition for Sheets. Members who previously signed in with Google must re-consent for the new scope (spec Assumptions).
- **Authorship rule**: Only the server writes `authorId`. Incoming block attrs are sanitized on paste, import and API/collaboration writes, and `authorId` is stripped unless it equals the acting user and was set by the claim endpoint. Concretely, a table's author lives in the document node as `authorId`, but the fetcher only uses it when a `data_table_sheet_owners` row for that user exists, the user is active, and a server-side `claims` record shows that user claimed that exact `(documentId, tableId, spreadsheet, range)`. The claim record is written by `dataTables.claim`. If a document edit changes spreadsheet or range, the claim no longer matches. The table becomes "needs claim" and readers keep the last result. This is enforced regardless of what the client writes in the node. **(autonomous decision)** The claim endpoint is the only way to become author, and it is called by the editor UI after saving a spreadsheet or range change, and by "Use my Google account".
- **Rationale**: The node is client-writable (collaboration, paste, import), so trust cannot rest on node attrs. A server-side claim bound to the exact sheet and range prevents using someone else's access for data they did not choose (FR-025, FR-026).
- **Alternatives**: Trusting the node's `authorId` (rejected: forgeable). Per-user login tokens in `UserAuthentication` (rejected: scope bleed into login flows).

## R9. Offboarding

- **Decision**: A processor on user suspend, delete and Google disconnect events marks the user's owner record `disconnected` and deletes stored tokens in the same transaction. The fetcher checks owner state and user status before every Sheets read, so no read happens even if the processor lags. "Needs a new owner" is a query: claims whose owner is not eligible. The bulk reassign endpoint is admin-only and requires the target member to have a connected owner record.

## R10. Reader identity

- **Decision**: For identity connections, the fetch runs only inside the results endpoint for a signed-in viewer with read access to the document, with `X-Outline-User-Email` and `X-Outline-User-Id`. The key includes the viewer id. The refresh job skips them. Shared-page responses omit them with a `reason: "identity"` placeholder.

## R11. Secrets and inspector redaction

- **Decision**: `@Encrypted` BLOB column for the connection secret. Presenters never emit it, and the model's `toJSON` is not used for responses. A single `redact.ts` produces the replacement marker `[REDACTED]` for authorization, API-key header values, key query params, basic credentials and cookie headers. Admin-supplied header and query-param names are redacted by name. The same redaction is used for log lines, event data, error messages, the inspector snapshot (stored already redacted, so no secret is ever persisted) and cURL. Identity header values shown to editors are their own. The inspector snapshot is stored per result and served only to editors.

## R12. Shares, exports and API payloads

- **Decision**: Results are loaded by `dataTables.results` with `{ documentId, tableId }` (or `shareId` plus `documentId` for public pages). The endpoint authorizes the document (or share and inclusion) first, then confirms the table exists in that document's content, never looking up a result by an identifier alone (FR-038). Exports (HTML, Markdown, PDF) are produced by a server step in `DocumentHelper`/`ProsemirrorHelper` that replaces each table with a static table from the latest cached non-identity result. JSON export keeps node attrs (without author claims), so import recreates tables unchanged.
- **Alternatives**: Embedding results in the document payload (rejected by FR-038).

## R13. Connection availability, move, copy, import

- **Decision**: Availability is validated only when an editor inserts the table or changes its connection (FR-010). The server check lives in `dataTables.preview` and the insert flow's connection validation endpoint. A pasted or imported block that references a connection from another workspace is rejected at load time by the results endpoint (the connection must belong to the document's workspace). Other states, such as deleted connection, render the placeholder. The block never gains access: availability is not consulted at load.
- **Note**: A tampered node cannot reach a connection from another workspace because the fetcher scopes connection lookup by `teamId`.

## R14. Feature flag and instance switch

- **Decision**: `DATA_TABLES_ENABLED` environment variable (default true) read through `server/env.ts`. When false, all `dataTables` and `dataConnections` endpoints refuse requests, the fetcher never runs, and the editor shows a "Data tables are disabled" placeholder (config is exposed to the client via the existing public env mechanism). The design-partner rollout flag is a team-level feature flag handled by the existing flag mechanism, if present. Otherwise it is out of scope for engineering and left to operations.

## R15. Workspace preference

- **Decision**: Add `TeamPreference.DataTablesReachInternal` (default false) to `shared/types/team.ts`, `teams.update` schema and the defaults. Changes emit an audit `Event` (`teams.update` data includes the new value) with actor and workspace. Admin-only. The UI shows a warning on enabling.

## R16. Audit events

- **Decision**: New event names `data_connections.create|update|delete` recorded through `Event.createFromContext` with the connection id and name only (never secrets).

## R17. Client architecture

- **Decision**: MobX `DataConnectionsStore` (list available to every member; settings view only for admins) and a `DataTableResultsStore` using `KeyedCoalescedFetch`. `DataTableView` is a node view that renders from the store and sorts and filters client-side. Memoized rows have stable props. Slash command `/data` offers "From a connection", "From a link" and "From Google Sheets".
