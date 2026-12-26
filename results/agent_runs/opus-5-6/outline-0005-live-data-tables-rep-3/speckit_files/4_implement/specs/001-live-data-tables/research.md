# Research: Live Data Tables

Phase 0 output for [plan.md](./plan.md). Every technical unknown is resolved here. File references were read in this checkout at `a172a1775`.

## R1. Where a table's configuration, permission and rows live

**Decision**: Four separate things, each with one owner.

| Thing | Where | Trusted? |
|---|---|---|
| Configuration (what is wanted) | `data_table` block attributes in the document | No |
| Permission (what may be read) | `data_table_grants` rows, written only by the server | Yes |
| Rows and masked inspection details | `data_table_results`, keyed by access scope | Yes |
| Where tables are and when they were viewed | `data_tables`, an index derived from document content | Rebuildable |

One class, `DataTableAccess`, turns (document, block attributes, viewer) into either an access scope or a denial. The info, refresh, inspect, download, export, share and scheduled paths all call it before reading a stored result or making a request.

**Rationale**: Content can be written by the editor, the API, MCP, paste, import, duplication and revision restore. Checking each writer would miss one; checking the single point of use cannot (FR-008, FR-034).

**Alternatives considered**: Validating attributes on document save (many writers, and collaborative saves skip model hooks in `documentCollaborativeUpdater`). Storing configuration only in the database (breaks FR-013: revisions, copy-paste and JSON export).

## R2. The Sheets author

**Decision**: The active grant decides whose Google account is used. The block's `authorId` attribute is descriptive only. A grant matches when it is for this document and table id, the same spreadsheet, and a range that contains the block's range. The newest match wins.

**Rationale**: Naming a member in content then has no effect (US2-5). Takeover does not need a document edit, so an admin can take over a table in a document they cannot open. Restoring an old revision works if a grant still covers that range.

**Details**
- Ranges are parsed to sheet title plus column and row bounds; `A:H` is unbounded in rows. Named ranges are refused, because their target can be changed later. A range without a sheet name is resolved to the title Google returns, then stored.
- A grant for a different sheet or range does not remove the old one, so the current table and undo keep working. A takeover of the same source revokes the previous author's grant in the same transaction.
- Grants can only be made by the account owner in a browser session (`AuthenticationType.APP`), not with an API key or OAuth token.
- **Known limit**: Google addresses ranges by sheet title. Someone who can edit the spreadsheet could rename tabs so that an approved title points at another tab.

**Alternatives considered**: Author from the block (any editor could name someone else). A signature inside the block (cannot be revoked, and is copied with the block).

## R3. Copies of Sheets tables

**Decision**
- **Duplicate**: `documentDuplicator` copies a grant only if the source document and table have an active grant owned by the person duplicating.
- **Paste**: clipboard HTML carries the source document id. If the author pastes, the client calls `dataTables.approve` with that origin, and the server checks that the author holds an active grant there covering the same source.
- **Template or import**: no grant; the table asks for an account.

**Rationale**: Without the origin check, a crafted block or template could make an author publish a private sheet just by copying it.

## R4. Recording connection permission (FR-009)

**Decision**: When the connection is available in the document's collection, `DataTableAccess` allows the table and records a grant for (document, table, connection, normalized path). When it is not available, an existing grant with the same four values is required. Grants are recorded on load and by `DataTablesProcessor`, never while the connection is unavailable. Drafts without a collection can use only connections available everywhere.

**Consequence**: A table nobody has opened, whose document moves before the processor runs, is not yet permitted. This errs on the safe side.

## R5. Result storage

**Decision**: PostgreSQL. Rows are gzipped JSON in a `BLOB`; inspection details are `JSONB`. The unique key is `(teamId, scopeKey)`, where `scopeKey` is a SHA-256 of a canonical scope:

| Source | Scope parts |
|---|---|
| Connection | connection id, `settingsVersion`, resolved URL, and reader id if personalized |
| Link | normalized URL |
| Sheets | author's user id, Google account id, spreadsheet id, range |

`settingsVersion` increases when the address, sign-in, secret or identity setting changes, so older results are unreachable rather than shown as current.

The row location is not part of the key, because FR-032 counts identical *requests*. A result holds one dataset per row location in use, and a fetch parses the response for each. A new row location counts as expired and causes one fetch.

**Rationale**: The last good result must survive 30 days. `Redis.ephemeralClient` is for data that can be lost.

**Alternatives considered**: Redis (evictable, 10 MB values). File storage (extra round trip, harder atomic replacement). Row location in the key (asks the source twice for one request).

## R6. One request per interval

**Decision**: A lease on the result row, claimed with one conditional `UPDATE … WHERE lease expired AND (due OR forced)`. The holder fetches; everyone else returns the stored result. A result is due at `fetchedAt` plus the shortest non-manual interval among indexed tables using it. After a failure, `nextAttemptAt` backs off from 1 minute, doubling to at most 1 hour. **Refresh now** skips the due time and backoff but joins a running fetch.

Before storing, one transaction locks the connection or author row `FOR SHARE`, repeats the access check, confirms the lease and writes. Suspension takes `NO_KEY_UPDATE` on the user, which conflicts with `SHARE`, so a fetch in progress cannot store a result afterwards (FR-046).

**Rationale**: `MutexLock` would work while Redis is up, but the lease already belongs with the row and cannot be lost by eviction. `CacheHelper.getDataOrSet` proceeds without a lock when it cannot get one, which would break SC-004.

## R7. Loading without waiting

**Decision**: `dataTables.info` returns stored rows at once. If they are due, it queues `FetchDataTableTask` and returns `isRefreshing: true`. The client polls after 2, 4, 8, 16 and 30 seconds, then asks again at `expiresAt` while the page is visible. Visitors never queue a fetch.

- Task properties are the index row id, trigger and, for personalized tables, the session user's id. The task reads the document and checks access again. No URL or secret enters Redis.
- `info` maps to `Scope.Read` in `shared/helpers/AuthenticationHelper.ts`; a verb such as `load` would need write scope.
- Block attributes come from saved content, which trails collaborative edits by seconds. A block not yet saved returns `pending`. Signed-in responses include `sourceKey`, so the client can tell that a reply describes an older configuration.
- A manual or personalized table with no result is loaded once on first view; otherwise its readers would never see rows.

**Alternatives considered**: WebSocket push (one result can serve many documents and rooms). Fetching in the request (`REQUEST_TIMEOUT` defaults to 10 seconds, and FR-031 forbids waiting).

## R8. Scheduled refresh

**Decision**: Add `TaskInterval.Minute` to `CronTask`, run it from `server/services/cron.ts`, and accept `/api/cron.minute`. `RefreshDataTablesTask` selects due results for tables viewed in the last 7 days and queues fetches. Manual and personalized tables, and archived or deleted documents, are excluded in SQL.

**Rationale**: Existing intervals are hourly and daily, which cannot meet a 5-minute interval (SC-008). `getStaggerDelay` uses a modulo of the window, so the minute interval must return a delay of 0 explicitly. Installations driven by an external scheduler must add the new call; without it, tables still refresh when viewed.

## R9. Outbound requests

**Decision**: A new `DataTableClient` makes every request, through `server/utils/fetch.ts`, with `redirect: "manual"`, `GET` only, and its own loops for redirects and pages. See [contracts/outbound-requests.md](./contracts/outbound-requests.md).

Existing behavior that has to be handled:

| Finding | Handling |
|---|---|
| `validateIPAddress` checks the allow list before the deny list, and `allowPrivateIPAddress` also allows loopback, link-local and mapped IPv6 | Add an optional `validateAddress` callback to the filtering options. Data tables supply a complete policy. Default behavior is unchanged. |
| Behind a proxy, the target is validated but the proxy resolves the name again | Add an opt-in `pinAddress` that connects to the validated address and keeps the original host for TLS and the `Host` header. |
| `fetch` logs the URL and options at `silly`, and node-fetch errors contain the URL | Add `logUrl: false`. The client maps errors to codes and never passes messages on. |
| `node-fetch` decompresses transparently | Count bytes of the decompressed stream while reading, across all pages. |

**Address policy**

| Address | Link | Connection, internal access off | Connection, internal access on |
|---|---|---|---|
| Public | Allowed | Allowed | Allowed |
| Private (RFC 1918, `fc00::/7`, `100.64.0.0/10`) | Refused | Refused | Allowed for the connection's own origin |
| Loopback, link-local, metadata | Refused | Refused | Only if in `ALLOWED_PRIVATE_IP_ADDRESSES`, own origin |
| Unspecified, multicast, reserved | Refused | Refused | Refused |

"On" means self-hosted, operator setting on, and workspace preference on. Mapped and translated IPv6 forms are unwrapped to IPv4 first. Metadata includes addresses outside link-local: `fd00:ec2::254`, `100.100.100.200`, `192.0.0.192` and `168.63.129.16`.

Limiting internal access to the connection's *origin* is slightly tighter than the spec's "host". It stops a redirect from reaching another port on that machine.

**Alternatives considered**: Checking the name before calling `fetch` (DNS can change in between). `allowPrivateIPAddress: true` (allows metadata). A new HTTP library (loses proxy support and the vetted agent).

## R10. Keeping secrets out of everything else

**Decision**: `SecretMasker` is built per request from the secret values. It replaces raw, URL-encoded, Base64, Base64URL, JSON-escaped and HTML-escaped forms with labels such as `{{API key}}`. It runs on the URL, headers, body, errors **and rows**, before anything is stored or returned.

- The body is masked before it is cut to 64 KB, with a margin, so a secret crossing the limit is not half visible.
- `Set-Cookie` values are always replaced.
- A redirect to another origin that contains a secret or the reader's identity in any of these forms is refused.
- Secrets use the existing `@Encrypted` decorator with `@SkipChangeset`, so they stay out of events.
- Very short secrets will mask unrelated text. That is safe, and the form recommends longer ones.

## R11. Google Sheets account

**Decision**: A new plugin, `plugins/googlesheets`, stores the account as a `LinkedAccount` `Integration` with an `IntegrationAuthentication`, as Figma does. It uses the existing `GOOGLE_CLIENT_ID` and secret, a separate callback, and the scopes `openid email spreadsheets.readonly`. It registers its fetcher through a new `Hook.DataTableSource`, so core code does not import a plugin.

Differences from the Figma pattern, each needed:
- **Refresh errors**: `refreshTokenIfNeeded` swallows failures and returns the old token. The plugin uses its own refresh, which marks the account as needing reconnection on `invalid_grant`.
- **Deletion**: `integrations.delete` soft-deletes and leaves credentials. The `Integration` `AfterDestroy` hook will delete the authentication and revoke grants for this service, whichever route deletes it. The foreign key cascades to the integration row.
- **Offboarding**: `User` hooks do the same in the transaction that suspends, deletes or demotes to guest. The existing processors run later, which is not "immediately".
- **No call to Google's revoke endpoint**: it ends every permission the person gave this client, including Outline sign-in.
- **Permissions**: `integrations.delete` refuses viewers, who are non-guest members, so the plugin has its own disconnect route.

Disconnecting ends grants. After reconnecting, the author confirms each table with one click. If Google revoked the access, grants stay and reconnecting is enough.

## R12. Last result after access ends

**Decision**: When a connection is deleted or an author is disconnected, suspended or removed, `lastUsedAt` is set to now on the affected results. For 30 days, `DataTableAccess` returns `frozen`: stored rows may be read, no request may be made, and reads do not extend the period. An author who explicitly withdraws a table ends it at once, because withdrawal means the rows should no longer be shown.

`CleanupDataTableResultsTask` deletes results unused for 30 days and results of deleted workspaces.

## R13. Markdown editing (FR-055)

**Decision**: Internal Markdown writes a table as `[[data-table:<id>]]` on its own line. After any Markdown is applied, `restoreDataTables` fills in attributes from the previous document by id. An unknown id is dropped. Exports use `commonMark: true` and never contain this token.

**Rationale**: `applyMarkdownToDocument` re-parses whole documents in replace mode and whole blocks in patch mode. A reference survives both, cannot be used to forge settings, and is short for MCP clients.

## R14. Exports

**Decision**
- **Markdown, TextBundle, OKF, share `.md`**: replace each block with a normal `table` node before serializing.
- **HTML and PDF**: render a marker, then substitute table HTML built from escaped strings. `ProsemirrorHelper.toHTML` runs one job at a time in jsdom, and 5,000 rows as nodes would hold up other exports.
- **Server-rendered share HTML**: placeholder only, because `renderShareContent` caches for an hour.
- **JSON**: configuration unchanged; no rows or grants.

`toHTML`, `toStaticHTML` and `toMarkdown` strip source details themselves, so a caller that forgets to supply rows gets "Data not loaded yet", not a path. PDF export is not in the community edition; it renders from the same HTML.

## R15. Shared pages

**Decision**: `DocumentHelper.toJSON` gains `removeDataTableSources`, used whenever `presentDocument` or `presentCollection` is public. It keeps the id and column labels only. Rows arrive as arrays in column order, so original field names are not sent. Visitors call `dataTables.info` with a `shareId`, checked by `loadPublicShare` each time.

## R16. Editor block

**Decision**: An atom block `data_table` in `richExtensions`, with a React component in `shared/`, as `Mentions.tsx` already does with stores. Dialogs live in `app/`. The `/data` item opens them through an app extension.

- `EDITOR_VERSION` goes to 18.0.0. An older client does not know the node and would delete it from the shared document; a major bump makes the server refuse such clients.
- `RepairPlugin` gives new ids to duplicates. It changes the locally added copy and keeps the original, so the original keeps its grant.
- The menu item is hidden in templates, collection overviews and comments. A block that arrives there shows a placeholder.
- Rows are drawn with the existing table styles and `@tanstack/react-virtual`. All rows are drawn when printing.

## R17. Parsing

**Decision**: `JSON.parse` for JSON and the installed `@fast-csv/parse` for CSV. No new dependencies. A JSON row list is addressed by JSON Pointer. A value counts as a next-page link only if it starts with `http://`, `https://`, `/` or `?`, so cursor tokens are not mistaken for paths. Column keys are field names or header text, numbered when repeated. Cells become text; nested values become compact JSON.

## R18. Limits per user (FR-021)

**Decision**: A small post-authentication limiter keyed by user id, one bucket for previews and one for refreshes, using `RateLimiterRedis` on `Redis.ephemeralClient`. Connection tests use the preview bucket.

**Rationale**: `rateLimiter()` does nothing when `RATE_LIMITER_ENABLED` is off, scales with a multiplier, and keys API keys by address and credential. FR-021 is a fixed limit per person.

## R19. Availability and rollout

**Decision**: `DATA_TABLES_ENABLED` (default on) stops everything. Before general availability a workspace also needs `TeamFlag.DataTables`; a single constant removes that condition at release. `DATA_TABLES_INTERNAL_ACCESS_ENABLED` (default on) is the operator override for internal access. The client learns availability from team policies.

`TeamPreference.DataTablesInternalAccess` is refused by `teamUpdater` on cloud and also ignored by the address policy, so a value already in the database has no effect.

## R20. Measures

**Decision**: `Metrics` gains `distribution`. Emit `data_tables.fetch` (source type, outcome), `data_tables.fetch_duration`, and `data_tables.load` (stored or not). These give the error rate, stored share and 95th percentile in FR-058. Each fetch also writes one structured log line with the FR-057 fields.

## R21. Approval and transfer requests

**Decision**: One table, `data_table_requests`, for both "approve this sheet or range" (FR-043) and "take over this table" (FR-047), with a notification modelled on document access requests.

Accepting an approval creates the grant and updates the block in one transaction, under a document row lock, through `DocumentHelper.applyToState`. It acts as the requester, who must still be able to edit, and fails if the table changed since the request. Accepting a transfer only creates a grant.
