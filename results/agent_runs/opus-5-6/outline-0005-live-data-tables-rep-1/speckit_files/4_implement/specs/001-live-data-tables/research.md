# Research: Live Data Tables

Decisions behind [plan.md](./plan.md). No item is left as NEEDS CLARIFICATION. File references were checked against commit `a172a1775`. Dependencies are not installed in this checkout, so nothing here was confirmed by running code; items to confirm during implementation are listed in [To verify](#to-verify-during-implementation).

## R1. How a table is stored in a document

**Decision**: Add one leaf block node, `data_table`, to `richExtensions`. Its attributes hold the configuration only; rows are never document content. `source` is one object attribute that is replaced as a whole; `columns`, `rowPath` and `interval` are separate attributes. See [document-format.md](./contracts/document-format.md).

**Rationale**: Revision history, restore, templates, duplication and JSON export already carry node attributes (FR-010). A single `source` attribute means two concurrent edits cannot combine one connection with another's path.

**Alternatives considered**: A database row referenced by id (loses versioning and restore). An embed (its URL is the only state, and public pages would reveal it). A native `table` filled with rows (writes a revision at every refresh and puts rows in search).

**Consequence**: Editors with an older schema drop or reject unknown nodes. `shared/editor/version.ts` therefore needs a **major** bump, which `EditorVersionExtension` uses to disconnect old clients. The schema ships before the insert UI is enabled, so that no collaboration server from the previous release receives the node during a rolling deploy.

## R2. Permission to use a source

**Decision**: Hold permission in `data_table_grants`, outside the document. A grant is per **document and source selection** (connection and path, or author, spreadsheet, sheet and range), not per table id. Only explicit user actions create one:

| Action | Rule |
| --- | --- |
| `dataTables.authorize` | The caller can update the document and, for connections, the connection is available in its collection. For Sheets, the caller's own linked account is used. |
| Copying (R3) | The caller could view the original, which has an active grant. |
| Import (R10) | The importer is entitled to the source. |
| Approving a request | The author approves in person. |

Nothing creates a grant while loading, saving or indexing a document. Quick links need no grant: any editor may add one, and they reach only public addresses.

**Rationale**: Content can be written through the API, collaboration, paste, restore or import, so attributes prove nothing (FR-011). Because table ids are not part of a grant, duplicate ids cannot break or widen access. Grants survive removal of a table, so restoring a revision works only while access is still approved.

**Alternatives considered**: Signing the attributes (cannot be withdrawn, and a signature can be copied to another document). A record per table id (ids can be duplicated or forged). Creating a grant when an entitled editor opens a document: this lets an attacker write a source into a document and wait for someone with more access to open it.

## R3. Copying without giving extra access

**Decision**:

- `dataTables.load` gives signed-in readers a short-lived `copyToken`, bound to that user, the source document, the grant and the table's current configuration. The clipboard HTML carries it. Paste removes it from the content and sends it to `dataTables.claim`.
- `claim` checks again that the user can read the original and that its grant is active, then creates a grant in the destination.
- `documentDuplicator`, creating a document from a template, and `templates.duplicate` copy grants on the server in the same transaction. A template applied in the editor uses `claim` with `sourceTemplateId`.
- If the copier could **not edit** the original, the new grant is **restricted** to the row list, columns and range they could see. For a restricted grant, `inspect` omits the body and the unselected column names, and preview is refused.

**Rationale**: FR-012 requires copies made by viewers to keep working. The copier becomes an editor of the copy, and without the restriction could show hidden columns or read the raw response, contrary to FR-016. The token proves that this person saw the original, so pasting content crafted by someone else grants nothing.

**Interpretation**: FR-006 requires availability for new use; FR-012 requires copies to keep working. A copy with an unchanged source follows FR-012. Changing its connection or path requires availability.

**Alternatives considered**: Searching all grants the user can view at paste time (crafted clipboard content could then use the victim's access). Refusing copies by viewers (contradicts FR-012).

## R4. Which configuration the server uses

**Decision**: Clients send only `documentId`, table id and `occurrence` (position among nodes with the same id). The server reads the configuration from the **persisted** document, revision or template on every request. Clients never send source settings to `load` or `refresh`.

After an edit, collaboration takes a few seconds to persist. The response includes a `configHash`; until it matches the local node, the client keeps the previous or preview rows and retries with backoff. A repair in the editor (`RepairPlugin`) gives duplicated nodes new ids on the next local edit.

**Rationale**: This gives FR-016 (unselected columns are never sent), FR-033 and the "table is removed while a page is open" edge case one enforcement point.

**Alternatives considered**: Letting editors send inline settings to hide the delay (adds a second trust path for a few seconds of latency).

## R5. Storing results

**Decision**: Store results in PostgreSQL (`data_table_results`), with the merged, redacted pages gzip-compressed in `BYTEA`. Cache the projected rows in Redis through `CacheHelper`, keyed by result id, fetch time and projection hash. Read the Redis copy only after authorization.

**Identity of a result**: `sourceKey` + `accessVersion` + `userId`.

- `sourceKey` is a SHA-256 of a canonical list: team, type, then connection and path, or link URL, or Google account id, spreadsheet, sheet and range.
- `accessVersion` is the connection's `settingsVersion`, which increases when its base URL, sign-in, secret or identity setting changes. Name and availability changes do not affect it.
- `userId` is set only for identity connections.

**Rationale**: Results must last at least 30 days (FR-038, FR-045), which rules out Redis alone. The row list, columns and interval are not part of the key, so tables making the same request share one fetch. A settings change makes old results unreachable without a cleanup race.

**Consequence**: After a settings change, a table has no result until the next fetch. Showing rows obtained with old settings would conflict with FR-032, and could show shared rows after identity was turned on.

**Alternatives considered**: File storage (a second lifecycle to clean up). Storing only selected columns (every column change needs a fetch, and tables could not share).

## R6. Fetching once, and staying fresh

**Decision**:

- Fetches run in `RefreshDataTableTask`. The job contains the result id, document id and trigger only, because failed jobs log their data.
- The task uses `MutexLock.tryUsing` and checks freshness again inside the lock. If the lock service is unavailable it does not fetch.
- Freshness is the shortest scheduled interval in `data_tables` for that `sourceKey`, over documents that are not archived or deleted. Manual-only tables are ignored in that calculation.
- After a successful shared fetch, the task schedules a delayed job for the expiry time. Its job id includes the result id and expiry, so chains do not multiply. When it runs, it checks that a table was viewed in the last 7 days. An hourly `CronTask` repairs lost chains.
- `attempts: 1`. After a failure, the next automatic attempt waits for the longer of the interval and `Retry-After` (capped at 24 hours). Refresh now is not held back by either.
- A Refresh now during a running fetch joins it.
- Clients poll `load` with backoff while `refreshing` is true, and again at expiry while the page is visible.

**Rationale**: Cron runs only hourly and daily, and some installations trigger it externally, so a five-minute interval cannot depend on it. The default Bull retries would break the interval rule. Polling avoids a new WebSocket event that would have to be filtered per person.

**Alternatives considered**: A minutely cron period (external cron setups would silently miss it). `CacheHelper.getDataOrSet` (continues without the lock on failure, blocks readers on expiry, and keeps no last good value). Fetching in the web process (a slow source would hold requests; only previews do this).

**First load**: A manual-only table with no result is fetched once when a signed-in reader opens it. Shares, exports and revisions never fetch.

## R7. Outbound requests

**Decision**: Add `server/utils/dataSources/`, built on the existing `server/utils/fetch.ts`, with `redirect: "manual"`. Our own loop decides on every hop which credentials and which address rules apply. Rules are in [source-requests.md](./contracts/source-requests.md).

Findings in existing code that the design must handle:

1. **`allowPrivateIPAddress: true` opens everything**, including loopback and metadata. Listing private ranges in `allowIPAddressList` is also wrong: that list is checked before the deny list, and `fc00::/7` contains the metadata address `fd00:ec2::254`. Add a `privateRanges` option to the vendored `requestFilteringAgent`, checked after operator-allowed addresses and a fixed list of blocked addresses. Compare only ranges of the same IP family, since mixing them logs a warning for every address.
2. **Omitting `allowIPAddressList` falls back to the operator's list.** Quick links must pass `[]` explicitly (FR-022).
3. **Proxies resolve DNS again.** `fetch.ts` notes that proxied requests are open to DNS rebinding. Add a `pinAddress` option that sends the validated IP to the proxy and keeps the original `Host` and TLS server name (FR-025). A proxy that allows only listed hostnames will need `NO_PROXY` or rules by address; this goes in the operator notes.
4. **`fetch` logs the URL and headers** at the `silly` level. Add an option to turn that off for these calls.
5. **`node-fetch` errors contain the full URL**, and blocked-address errors contain the resolved IP. Map every error to a fixed code before it is logged, stored or shown.
6. `node-fetch` strips only some headers across hosts and knows nothing about named API-key headers or query parameters. This is the reason for the manual loop.

**Redirects and next links**: A redirect to the same origin must stay beneath the base path. A redirect to another origin is followed without secrets or identity and only to public addresses. Next links on a connection must stay on its origin and beneath its path. If one does not, fetching stops, the rows so far are kept, and the table shows that rows are missing; the same applies to the 20-page and 5,000-row limits. A failed page or an exceeded time or size limit fails the whole refresh.

**Alternatives considered**: `undici` or a new HTTP client (loses the shared proxy and filtering code). Validating the address before calling `fetch` (open to rebinding).

## R8. Removing secrets from output

**Decision**: Redact in the fetch layer, before anything is stored. Build matchers for each secret in raw, percent-encoded, form-encoded, JSON-escaped, HTML-escaped and Base64 forms, and for the `username:password` pair. Apply them to URLs, request and response headers, `Location` and `Link`, the body, and parsed cell values and column names. Replace with labelled placeholders such as `{{API_KEY}}`. Always replace `Authorization`, `Cookie` and `Set-Cookie` values.

Redact the body **before** cutting it to 64 KB, so a secret on the boundary is not half shown. The username is treated as a secret because only admins may see sign-in details. The full URL is shown to editors, as FR-054 requires.

**Rationale**: A source can echo a secret into a row, which would reach readers and exports (SC-009), so redacting only the inspector is not enough.

**Limitation**: A source can transform a secret in ways that cannot be recognised, for example by encrypting it. Short secrets can also match ordinary text, and are still redacted.

## R9. Google Sheets account and requests

**Decision**: Add a `plugins/googlesheets` plugin, modelled on `plugins/figma`:

- An `Integration` of type `LinkedAccount` with an `IntegrationAuthentication` holds the encrypted tokens. It uses the existing `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` with its own callback, `/api/googlesheets.callback`.
- Scopes are `openid email` and `spreadsheets.readonly`, with `access_type=offline` and `prompt=consent`, and without `include_granted_scopes`. The callback checks that the Sheets scope was granted, since users can decline it.
- A new `Hook.DataSource` lets core code call the plugin.
- Data is read with `spreadsheets.get`, `ranges` and a field mask that returns formatted values and the numeric `sheetId`. The returned `sheetId` must match the approved one.

**Rationale**: `getByDataFilter` accepts a numeric sheet id, but needs a write scope ([documentation](https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/getByDataFilter)). `spreadsheets.get` accepts the read-only scope. Sheet names can be renamed or swapped, so checking the id prevents reading a sheet that was not approved.

**Do not revoke tokens at Google.** Google revokes the combined authorization for the user and project, "even if the grants were requested from different clients" ([documentation](https://developers.google.com/identity/protocols/oauth2/web-server)). That would invalidate the member's Outline sign-in tokens, and `ValidateSSOAccessTask` could then end their sessions. Disconnecting deletes the stored tokens instead, and the settings page links to Google's own permissions page.

**Reconnecting**: Grants record the Google account id. Reconnecting the same account makes existing approvals work again; a different account needs new approval. `refreshTokenIfNeeded` hides refresh failures and returns the old token, so the plugin detects `invalid_grant` and 401 itself and reports "Reconnect Google".

**Ranges**: Stored as numeric sheet id plus row and column bounds. "Within the approved range" is then a comparison of bounds. Named ranges are not supported.

## R10. Import

**Decision**: Imported nodes keep their settings.

- **Connection**: a grant is created when the connection exists in the importer's team and is available in the destination collection.
- **Sheets**: a grant is created when the importer is the author, has the account linked, **and already has an active grant covering that spreadsheet and range**. Otherwise the author sees a one-click approval.
- **Quick link**: loads without a grant.

**Rationale**: An import file can be written by anyone. If the importer's id alone were enough, a crafted file could publish any sheet that person can open. FR-053 permits loading only when the importer is entitled; this adds a check and does not widen access.

## R11. Shared pages

**Decision**: Before any public rendering, replace each `data_table` node with a copy holding only its id. Put this in `ProsemirrorHelper.redactDataTables`, and call it from every public route:

| Output | Place |
| --- | --- |
| Shared document and collection JSON | `presentDocument`, `presentCollection` (public branch) |
| Search-engine HTML | `DocumentHelper.toStaticHTML` |
| `.md` and `Accept: text/markdown` | `renderShare` in `server/routes/app.ts` |
| Page description and search text | `leafText` returns an empty string |
| Emails to share subscribers | `ShareDocumentUpdatedEmail`, through `toHTML` |

`toHTML` always redacts, since no HTML output needs the settings.

`isPublic` in the existing routes means "this caller cannot read the document", so a member who opens a share link for a document they can read still receives its settings, as FR-051 allows. Rows on a share link always follow visitor rules.

A test places canary values in every attribute and checks every public response for them.

**Row data**: `renderShareContent` caches HTML for an hour by the document's `updatedAt`. Rows are inserted **after** that cache is read, otherwise they would be stale and could remain after access ends.

Visitors call `dataTables.load` with a `shareId`, which goes through `loadPublicShare`. It returns rows, columns, update time and notices, never fetches, and records the view so background refresh continues (FR-035).

## R12. Exports

**Decision**: Load stored results into a map before rendering, and pass it as an option to `toHTML` and `toMarkdown`. HTML output renders a placeholder that is replaced with an escaped `<table>` string after serialization. Markdown writes a pipe table, wrapped in comment markers with the settings for signed-in users.

Thread the exporting user through `ExportDocumentTreeTask` for identity tables. Without a user, identity tables show the notice. When `toHTML` receives no map, it loads shared results itself, so the PDF exporter, which is not in this repository, gets rows by default. Emails pass `false` and show a short placeholder.

**Rationale**: HTML export mounts an editor in jsdom under a process-wide lock. Adding 5,000 rows of nodes there could block other exports for a long time.

## R13. Reach internal services

**Decision**: Add `TeamPreference.ReachInternalServices`. `Team.getPreference` returns a default that depends on hosting: on for self-hosted, off for cloud.

**Rationale**: `teamUpdater` saves a preference only when it differs from `getPreference`. With a static default of `false`, turning it off on a self-hosted instance would look unchanged and be ignored. The API presents the effective value so the client does not need its own rule.

The team is reloaded before every outbound request, so a change takes effect at once. On cloud, only addresses the operator has allowed can be reached, whatever the preference.

## R14. Offboarding

**Decision**: `User` model hooks delete the member's Sheets integration and tokens in the same transaction as suspension or deletion. `UserSuspendedProcessor` and `UserDeletedProcessor` repeat it as a backstop. Before every Google request, the fetcher checks that the author is active, is still a member or admin, and has a linked account.

Needs a new owner is a query over `data_tables` for Sheets tables whose author is suspended, deleted or no longer a member, so no table can be missed (SC-011). Demotion to viewer or guest is treated the same way, because such users can no longer hold a Google link.

Admins can take over only tables in documents they can edit. Others appear as "A document you can't access", with the option to ask a member who can edit it.

**Rationale**: Existing processors run after the event and could leave a gap. Queued jobs are covered by the check before each request.

## R15. Limits, metrics and flags

- **Rate limits**: the `rateLimiter` middleware can be turned off, scaled by `RATE_LIMITER_MULTIPLIER`, and is keyed by address for API keys. Refresh and preview use a separate limiter keyed by user id, 20 per minute each (FR-036). If Redis is down, the request is refused.
- **Metrics**: `Metrics` has no timing method. Add `timing()` for the 95th-percentile fetch time (FR-061).
- **Operator switch**: `DATA_TABLES_ENABLED`, default on, sent to the client. The schema stays registered when it is off (FR-058).
- **Preview period**: `TeamFlag.DataTables` limits the feature to design partners on cloud, and is removed at general availability.

## R16. Parsing

- Reuse `@fast-csv/parse` and `shared/utils/rfc6902/pointer.ts` (JSON Pointer for the row list). No new dependency is needed.
- Use the `JSON.parse` reviver's `context.source`, available in the supported Node versions, to keep integers beyond 2^53 exact.
- Show nested values as compact JSON text. Give blank and repeated headers distinct names in a stable order.
- `CSVHelper.sanitizeValue` already neutralizes formulas, but misses values that begin with whitespace, tab or carriage return, and it changes plain negative numbers. Fix both, with tests, as other exports use it.

## To verify during implementation

1. How the installed `y-prosemirror` compares object attributes. If it compares by reference, unrelated edits would rewrite them; store `source` and `columns` as JSON strings instead.

   **Result (T005)**: Mixed, so JSON strings are used. Unchanged nodes at the start or end of a document are matched by a deep comparison, but `updateYFragment` sets attributes with `!==`. With edits both above and below an unchanged table, a test recorded a rewrite of an object `source` and no rewrite of a string. The server always builds nodes from JSON, so this happens there on ordinary edits.
2. That `dd-trace` leaves query strings out of outgoing HTTP spans. If not, turn off that instrumentation for these requests, since an API key can be in the query (FR-060).

   **Result (T006)**: The client plugin removes the query from `http.url` by default. With `DD_TRACE_OTEL_SEMANTICS_ENABLED` it keeps the query and only hides values that look like credentials, which would miss a custom parameter name. `server/logging/tracer.ts` now removes all query values from client spans.
3. That `http-proxy-agent` and `https-proxy-agent` permit the address pinning in R7.

   **Result (T006)**: Yes. `HttpsProxyAgent.connect` takes the `CONNECT` target from `opts.host` and the TLS name from `opts.servername`, so they can differ. `HttpProxyAgent.connect` writes the header again from `req.path`, which can hold the address while the `Host` header keeps the name.
4. Load time of the largest allowed result (10 MB) from the database on a cold cache.
