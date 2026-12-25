# Research: Live Data Tables

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Findings about this repository come from reading the current code. Dependencies were not installed, so nothing was run. Three statements about outside behaviour come from general knowledge and must be confirmed during implementation: how `ipaddr.js` compares addresses of different families (R12), the list of metadata addresses (R13), and Google revoking access per OAuth client (R16).

Nobody was available for questions, so choices the spec leaves open are decided here and marked **Assumption**.

## R1. Where the code lives

- **Decision**: Connections, tables, results and approvals are core (`server/`, `shared/`, `app/`). Google Sheets is a new plugin, `plugins/googlesheets`, which registers a source provider through a new `Hook.DataTableProvider`.
- **Rationale**: The editor schema, exports, shares and offboarding all need the core parts. Sheets needs its own OAuth credentials and settings page, like `plugins/figma`, and disappears when credentials are absent.
- **Alternatives considered**: Reusing `Integration` for connections. It has one `collectionId`, a generic update route that accepts `settings`, and lifecycle hooks aimed at third-party apps. Rejected, because a secret-bearing model needs a narrow surface.

## R2. The document is a request, never a permission

- **Decision**: One command, `dataTableResolver`, is the only way to turn a table block into something that can be fetched or shown. It takes a document and table ID, reads the block from `document.content`, validates it with Zod, and checks workspace, availability, approvals and account state. Load, background refresh, inspect, CSV, share and export all call it. Preview and approve take settings from the caller and use the same checks.
- **Rationale**: FR-015, FR-016 and FR-049 fail if any one path skips the check. Content can be written through collaboration, REST, MCP, import and paste, so checking on write alone cannot work.
- **Consequence**: Clients send only `documentId` and table `id` to load rows, never a URL or path.

## R3. Approvals

- **Decision**: `data_table_approvals` records that a document may use a source, keyed by document and a SHA-256 hash of the source.
  - **Connection**: connection ID and normalized path. Written when an editor adds the table, or when a saved table is processed or loaded, *only if* the connection is available to the document's collection at that moment. A later move or narrowing leaves the row in place (FR-017). A new path has a new hash, so needs current availability.
  - **Sheet**: spreadsheet ID and normalized range, plus the approving member. Written only by that member's own interactive session, through `dataTables.approve`.
  - **Link**: none needed. Links are public by definition.
- **Account holder is not stored in the document.** The spec's Data table entity lists it among the settings; it is resolved from the approval instead. This makes US3 scenario 5 impossible by construction, and editors still see the holder in the table's settings. One holder exists per document, spreadsheet and range.
- **Assumption**: A reader's load may record a connection approval. The content was written by an editor and availability is checked first, so it grants nothing that opening the table did not already allow.
- **Assumption**: "A draft or a document outside any collection" means the document has no `collectionId`. A draft that already belongs to a collection uses that collection's connections, as creating it there was itself authorized.
- **Alternatives considered**: Signing settings in the document. Signatures can be copied between documents and cannot be revoked.

## R4. Server-side projection of tables

- **Decision**: `data_tables` holds one row per table block, maintained by a `DataTablesProcessor` on document events and upserted on load. It carries the interval, last view, current result and state.
- **Rationale**: The scheduler, the shortest-interval rule (FR-040) and **Needs a new owner** need to query tables without scanning document JSON. It is an index only: R2 still reads the document before every fetch.
- **Alternatives considered**: Redis sets of recent views. Lost on eviction, and unable to serve the ownership list.

## R5. Stored results

- **Decision**: Postgres table `data_table_results`, unique on `(teamId, key)`. `key` is an HMAC-SHA-256 (with `SECRET_KEY`) over a canonical JSON of:
  - connection: kind, connection ID, connection `version`, normalized path, row list, and the reader's user ID when identity is sent;
  - link: kind, normalized URL, row list;
  - sheet: kind, holder's user ID, Google account ID, spreadsheet ID, normalized range.
- Rows hold **all** source columns; the server cuts them to the chosen columns when answering (FR-020). Tables with different columns therefore share a result, and tables with different row lists do not (FR-041).
- `version` increases whenever base URL, sign-in, secret or identity setting changes, so old results stop matching.
- **Rationale**: The last good result must survive for 30 days. Redis deployments may evict. `CacheHelper` also has no way to keep a good value alongside a failure.
- **Note**: PostgreSQL JSONB rejects `\u0000` and lone surrogates, so cells are cleaned before saving.
- **Alternatives considered**: Object storage (extra round trip, and signed URLs would bypass column filtering).

## R6. One request at a time

- **Decision**: A lease on the result row. `UPDATE … SET "leaseId", "leaseExpiresAt" WHERE "leaseExpiresAt" IS NULL OR < now()` decides who loads. The save matches on `leaseId`, so a worker that lost its lease cannot overwrite a newer result. The lease lasts 90 seconds (60-second load limit plus margin). The Bull `jobId` is the result ID, which removes most duplicates before that.
- **Alternatives considered**: `MutexLock` in Redis. No fencing, and the outcome must be written to Postgres regardless.

## R7. Where loads run

- **Decision**: Loads run in the worker on a new Bull queue, `dataTables`, with its own concurrency (`WORKER_CONCURRENCY_DATA_TABLES`, default 5) and at most 2 concurrent loads per source site. `BaseTask` gains an overridable queue. Loads use one attempt; retry timing belongs to R9. Preview and **Test** run in the web process because their results must not be stored.
- **Rationale**: `taskQueue` has 10 slots by default. Ten slow sources at 60 seconds each would stall emails and exports.
- **Finding**: `REQUEST_TIMEOUT` defaults to 10 seconds, shorter than the 15-second source limit. Preview and Test need the existing `timeout()` middleware, set to 20 seconds. Preview fetches the first page only.

## R8. Scheduling

- **Finding**: `CronTask` supports only hourly and daily. `POST /api/cron.minute` is accepted today but silently runs the *daily* tasks.
- **Decision**: Add `TaskInterval.Minute`, driven by the `cron` service and by `cron.minute`. `RefreshDataTablesTask` runs each minute, selects due tables viewed in the last 7 days (oldest due first, up to 500), and queues loads. A minute-based `jobId` prevents duplicates when several cron processes run.
- **Rationale**: One minute of scheduling delay plus queue time fits inside the 5-minute allowance of SC-005.
- **Upgrade note**: Installations that call the cron endpoint externally must call `cron.minute` every minute for background refresh. Any that rely on `cron.minute` running daily tasks must call `cron.daily`. Both belong in the release notes.
- **Alternatives considered**: A delayed job per table. A Redis flush would lose every schedule.

## R9. Freshness and failures

- **Decision**: Freshness is computed when read: `fetchedAt` plus the shortest interval among tables using the result. After a failure, `retryAfter` is set to now plus that interval, or 5 minutes for manual-only. Readers and the scheduler respect `retryAfter`; **Refresh now** does not. Failure fields sit beside the rows and never replace them.
- A signed-in view of a stale or missing result queues a load. A visitor's view only updates `lastViewedAt`; the next minute sweep does the load (FR-059).
- Manual-only tables load once when first opened by a signed-in reader, then only on **Refresh now**.

## R10. Telling the browser about new rows

- **Decision**: Polling. `dataTables.info` returns `loading: true` while a load is running; the client asks again after 2, 4, 8, then 15 seconds, for up to 90 seconds. While the tab is visible it also asks again when the result expires.
- **Rationale**: Works the same for readers and visitors, and needs no fan-out to every document sharing a result.
- **Alternatives considered**: WebSocket events. Lower latency, but shared pages have no socket, so polling would be needed anyway.

## R11. The gap between inserting and saving

- **Finding**: Collaboration saves content 3 to 10 seconds after an edit (`debounce: 3000`, `maxDebounce: 10000`). A new or changed table is not in `document.content` immediately.
- **Decision**: `dataTables.info` echoes a `settingsKey`, computed by a shared function, to signed-in readers. Until it matches the block on screen, or while the table is not found, the client keeps the preview rows it already has and retries for up to 30 seconds. Rows for old settings are never shown under new settings.

## R12. Outbound requests

- **Findings in `server/utils/fetch.ts`**:
  - It logs the URL and `init`, including headers, at `silly` level. That would log secrets.
  - `node-fetch` puts the full URL in error messages, including a key in the query string.
  - It follows redirects itself and keeps custom headers such as `X-Api-Key` across sites.
  - `allowPrivateIPAddress` allows loopback and link-local as well as private ranges. The deny list cannot fix this: a CIDR of one IP family compared with an address of the other throws, is logged and is treated as no match, so `::ffff:127.0.0.1` gets through.
  - With a proxy configured, the address is checked and then resolved again by the proxy.
- **Decision**: Extend `fetch` with three options, leaving defaults unchanged (FR-037):
  - `addressFilter`, a callback that decides on each resolved address and replaces the built-in rules, used by both direct and proxy agents;
  - `sensitive`, which suppresses request logging and strips URLs from errors;
  - `pinAddress`, which makes proxy agents connect to the address that was checked, keeping the original host for TLS and the `Host` header.
- A new `DataSourceClient` calls it with `redirect: "manual"` and handles redirects, pages, limits and credentials. Rules are in [contracts/source-requests.md](./contracts/source-requests.md).
- **Trade-off**: A proxy that only allows requests by host name will refuse pinned addresses. FR-036 requires the checked address to be the one connected to, so this is accepted and documented for operators.

## R13. Address rules

- **Decision**: `DataSourceAddressPolicy` first unwraps IPv4-mapped IPv6, then applies:

| Address | Link, Sheets, or any site other than the base URL's | Connection's own site, internal reach on |
|---|---|---|
| Public unicast | allow | allow |
| RFC 1918, `100.64.0.0/10`, `fc00::/7` | deny | allow |
| Loopback, link-local, unspecified, multicast, broadcast, reserved | deny | deny |
| NAT64, 6to4, Teredo | deny | deny |
| Metadata outside link-local: `168.63.129.16`, `100.100.100.200`, `192.0.0.192`, `fd00:ec2::254`, `fd20:ce::254` | deny | deny |
| Any address on this server's own network interfaces | deny | deny |

- Hosts that belong to Outline (`env.URL`, `COLLABORATION_URL`, workspace subdomains and custom domains) are also refused by name.
- Internal reach is on only when the installation is not Outline cloud, `DATA_TABLES_ALLOW_PRIVATE_NETWORK` is not `false`, and the workspace preference is on. `ALLOWED_PRIVATE_IP_ADDRESSES` is never consulted.
- **Assumption**: "The Outline server itself" covers every port on its own addresses. A service on the same host is reachable if it has its own container address.

## R14. Keeping secrets out of what editors see

- **Decision**: `SecretRedactor` is built for each load with the values actually sent. It replaces raw, percent-encoded, form-encoded, JSON-escaped and Base64 forms (all three alignments). It runs on the decoded body **before** parsing, again on parsed cells, and on URLs, headers and errors before they are stored. Body redaction happens before cutting to 64 KB, so a secret split by the cut is not partly shown.
- `Set-Cookie`, `Cookie` and `Authorization` values are always replaced.
- **Rationale**: Any editor may choose the path. A source with an echo endpoint would otherwise return the secret as table rows, not only in the inspector (FR-002, SC-009).
- **Residual risk**: A source that returns the secret transformed (reversed, hashed, encrypted) cannot be detected. The connection form already advises least-privilege credentials.
- **Copy as cURL**: single-quoted POSIX arguments, with `--globoff`, `--path-as-is` and `--url`. Basic sign-in uses `--user`, and a query key uses `--get --data-urlencode`, so the editor fills in the plain secret rather than an encoded one.

## R15. Parsing

- **Decision**: CSV uses `@fast-csv/parse`, already a dependency, with the delimiter detection now inside `CsvConverter` extracted for reuse. JSON uses `JSON.parse` after the byte limit. The row list accepts a small path grammar (`$`, `.name`, `['name']`, `[0]`) written in-house. No new dependency.
- Rows may be objects (columns in first-seen order), arrays or scalars. Nested values become JSON text. Duplicate CSV headers get ` (2)`, ` (3)`. A path may only read own properties.
- **Alternatives considered**: A JSONPath library. Filters and script expressions are unneeded, and evaluating them on untrusted input adds risk.

## R16. Google Sheets access

- **Decision**: A `LinkedAccount` integration per member with an `IntegrationAuthentication`, following `plugins/figma`. Scope: `spreadsheets.readonly` plus `openid email` to label the account. The OAuth state carries the member's ID, and the callback requires it to equal the signed-in member as well as passing the nonce check.
- Credentials: `GOOGLE_SHEETS_CLIENT_ID` and `GOOGLE_SHEETS_CLIENT_SECRET`, falling back to the sign-in pair. `include_granted_scopes` is not used, so sign-in consent is unchanged.
- **Finding** (corrected during implementation): Google's documentation describes grants as belonging to the API project, "even if the grants were requested from different clients", and developers report that revoking a token of one client also ends the grants of other clients in the same Google Cloud project. A separate client is therefore not enough: revoking could still end that person's sign-in grant, which `ValidateSSOAccessTask` checks. Disconnect always deletes the stored tokens, and also calls Google's revoke endpoint only when the Sheets client is in a different Google Cloud project than the sign-in client, read from the project number that client IDs start with.
- **Finding**: `refreshTokenIfNeeded` returns the old token if refreshing fails. The provider must detect `invalid_grant` itself and mark the account as needing reconnection.
- Ranges must name the tab and columns (`KPIs!A1:H40` or `KPIs!A:H`). Named ranges are refused, because a sheet editor could redefine one to expose cells the holder never approved.
- Cells are read with `values.get` and `FORMATTED_VALUE`, so readers see what the sheet shows.

## R17. Offboarding

- **Finding**: `UserSuspendedProcessor` and `UserDeletedProcessor` run later, on a queue. That is too late for "immediately".
- **Decision**: `User` model hooks for suspension and deletion revoke Sheets approvals, delete Sheets tokens and mark affected tables in the same transaction. In addition, the Sheets provider re-reads member, approval and integration directly before each request, and again before saving; a result that arrives after revocation is discarded.
- `data_tables.previousHolderId` keeps the ownership list working once approvals are gone.
- Disconnecting keeps approvals, so reconnecting the same Google account resumes. Suspension deletes them, so a reactivated member must approve again.

## R18. Public content

- **Decision**: `DataTableHelper.toPublic` reduces each block to `id` and `columns`. It must be applied at every public exit found in the code:

| Exit | Location |
|---|---|
| Shared document JSON, and Markdown for older API versions | `server/presenters/document.ts` (`isPublic`) |
| Shared page as Markdown (`.md` or `Accept`) | `server/routes/app.ts` (`renderShare`) |
| Bot HTML, cached for an hour | `server/routes/app.ts` (`renderShareContent`) |
| HTML used by exports and all emails, including those to share subscribers | `ProsemirrorHelper.toHTML`, `toStaticHTML` |
| Search on shared pages | `documents.text`, which feeds `searchVector` |

- **Finding**: `documents.text` is the serialized Markdown and is indexed for search, including public search. If settings were in it, a visitor could confirm an internal host name by searching for it. `DocumentUpdateTextTask` and the other writers of `text` therefore leave settings out. The code that reloads a document from `text` only runs when `content` is missing.
- The cached bot HTML key gains the newest `fetchedAt` of the page's results.

## R19. Exports

- **Decision**: Rows are loaded first through the resolver, then passed to the serializers as a map of table ID to rows. HTML exports write a placeholder element and swap in an escaped table string after rendering. Markdown writes a table inside a settings comment; see [contracts/data-table-block.md](./contracts/data-table-block.md).
- **Rationale**: Turning 5,000 rows into ProseMirror nodes would mount them all in jsdom while holding the process-wide export lock.
- **Finding**: PDF export is not in the community edition (`documents.export` returns an edition error). It renders from the same HTML, so `toHTML` covers it; it cannot be tested in this repository.
- JSON export needs no change: it writes `content` as is.

## R20. Rate limits

- **Finding**: The `rateLimiter` middleware counts API keys by address and key, and is off when `RATE_LIMITER_ENABLED=false`. FR-044 asks for a limit per person.
- **Decision**: Preview, refresh and test use a small limiter keyed on user ID in `Redis.ephemeralClient`, always on, 20 a minute each. `dataTables.info` uses the existing middleware at 300 a minute per person or visitor address.

## R21. Switches

- **Decision**: `DATA_TABLES_ENABLED` (default `true`) turns the feature off for the installation. `TeamPreference.DataTables` switches it per workspace: off by default in beta, on from general availability. `TeamPreference.DataTablesInternalNetwork` (default on) is **Reach internal services**; `teamUpdater` rejects it on Outline cloud.
- The block stays in the editor schema in every state. Removing it would delete settings from documents.
- `EDITOR_VERSION` gets a major bump, which makes older clients reload before they can connect and drop an unknown block.

## R22. Large tables on screen

- **Decision**: `@tanstack/react-table` for sort and filter, `@tanstack/react-virtual` for rows. Both are already dependencies. The block reserves its height while loading, and its code loads only when a document has a data table (SC-003).

## R23. Templates, comments and collection overviews

- **Assumption**: `/data` is offered only in documents. Templates keep a table that came from a document and show a placeholder in the template editor, because approvals belong to documents. Comments and collection overviews do not get the block menu item; a block pasted into a collection overview shows a placeholder and loads nothing.

## R24. Ownership requests

- **Assumption**: The person asked must be able to read the document, both when asked and when accepting. They see the exact spreadsheet and range before accepting. Admins may take over a table in a document they cannot open; its title is replaced by "Private document", with the spreadsheet and range still shown because they are approving those cells.
