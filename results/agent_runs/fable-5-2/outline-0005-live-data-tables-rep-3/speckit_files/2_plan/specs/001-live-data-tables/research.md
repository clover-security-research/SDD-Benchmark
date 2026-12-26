# Phase 0 Research: Live Data Tables

**Feature**: `001-live-data-tables` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every open point below was decided from the specification and from what already exists in this repository. There are no remaining `NEEDS CLARIFICATION` items. Decisions that a product owner may want to revisit are marked **(review)**.

## R1. Where the feature lives in the codebase

- **Decision**: Build the feature in core (`server/`, `app/`, `shared/`), not as a plugin. Only the Google OAuth consent flow for Sheets is added to the existing `plugins/google/` plugin.
- **Rationale**: The block is a ProseMirror node, and every node lives in `shared/editor/nodes/`. Serving results touches document loading, shares, exports, policies and the cron service, all of which are core. The Google client id and secret are already owned by `plugins/google/server/env.ts`, and the plugin is only registered when they are set, which gives the Sheets source a natural on/off switch.
- **Alternatives considered**: A `plugins/datatables/` plugin (rejected: plugins cannot register editor nodes, document presenters or export pre-passes without new hook types). A separate service (rejected: the repository is a single Koa application with a worker).

## R2. Outbound requests and address rules (FR-015, FR-017 to FR-021)

- **Decision**: All source requests go through one new server class, `DataTableFetcher`, built on the existing `server/utils/fetch.ts` wrapper. It always calls with `redirect: "manual"` and follows redirects itself.
  - The wrapper's filtering agent (`server/utils/requestFilteringAgent/`) validates the resolved IP address when the socket connects, so the rule applies to the address actually contacted (FR-020) and a name that resolves differently between check and use is covered.
  - `allowPrivateIPAddress: true` is **never** passed. The default call uses the operator allowlist `env.ALLOWED_PRIVATE_IP_ADDRESSES`, exactly as the rest of the product does (FR-017).
  - **Reach internal services** is implemented by extending `allowIPAddressList` for that one call with the IPv4 private-network ranges `10.0.0.0/8`, `172.16.0.0/12` and `192.168.0.0/16`, and only when all of these hold: the source is an admin-created connection, the workspace preference is on, and `env.isCloudHosted` is false (FR-018, FR-019). Loopback, link-local (`169.254.0.0/16`, which contains the common metadata address), carrier-grade NAT (`100.64.0.0/10`, used by some providers for metadata) and unspecified addresses are never added.
  - IPv6 unique-local addresses (`fc00::/7`) are **not** opened by the preference, because at least one cloud provider serves instance metadata inside that range and the allowlist takes precedence over any deny list in the agent. Operators who need an IPv6 internal source use the instance allowlist. **(review)**
  - Per request: 15 second timeout through the wrapper's `timeout` option (which also bounds body reading), `GET` only, `http:` and `https:` only, at most 5 redirects counted by the fetcher, each hop re-validated for scheme and site rules before it is requested.
  - The body is read from the response stream with a running byte counter over the decoded bytes and the request is aborted at 10 MB; nothing partial is parsed or stored.
- **Rationale**: Reuses the one audited SSRF control instead of adding a second. Manual redirects are the only way to apply site rules and the redirect cap per hop.
- **Alternatives considered**: Resolving DNS first and then fetching (rejected: time-of-check/time-of-use gap). `allowPrivateIPAddress: true` for the preference (rejected: opens loopback, link-local and metadata). Passing `follow: 5` to node-fetch (rejected: no per-hop site check, credentials would follow the redirect).
- **Known limit**: When the instance sends traffic through an HTTP proxy, the proxy resolves names again. `server/utils/fetch.ts` already documents that only egress rules on the proxy fully prevent rebinding in that deployment. The plan does not change this; the quickstart calls it out for operators.

## R3. Keeping credentials on the connection's site (FR-021, FR-033)

- **Decision**:
  - A connection table's address is built on the server as `new URL(path, base)` after the path passes validation: it must start with a single `/`, and must not contain a backslash, a scheme, `//` at the start, user-info, or control characters. After construction the fetcher asserts `url.origin === base.origin` and that username and password are empty. The base address's own path is kept as a prefix; `..` segments may not climb above it.
  - Credentials and reader-identity headers are added by the fetcher only when the request origin equals the base origin. For connection tables a redirect to another origin ends the fetch with a `redirect_off_site` error; a pagination link to another origin ends pagination with the rows gathered so far and a `truncated` notice.
  - For the query-string sign-in method, the server appends the secret parameter last and rejects a path that already contains that parameter name. Editors cannot set request headers at all, so `Authorization`, the configured key header, `X-Outline-User-Email` and `X-Outline-User-Id` can only come from the server.
  - Reader identity comes from `ctx.state.auth.user` on the request that triggered the fetch, never from the body or the block.
- **Rationale**: Site is defined in the spec as scheme, host and port; `URL.origin` is exactly that.
- **Alternatives considered**: Allowing cross-site redirects but stripping credentials (rejected by the spec for connection tables: the fetch stops).

## R4. Pagination (FR-014)

- **Decision**: After each page the fetcher looks, in order, for an RFC 8288 `Link` header with `rel="next"`, a top-level `next` string, then `links.next`. Relative values are resolved against the current address. The loop ends at 20 pages, at 5,000 rows, when the next address repeats one already requested, or when there is no next link. CSV responses paginate through the `Link` header only.
- **Rationale**: These are the three forms named in the spec. Remembering visited addresses stops simple loops before the page cap.
- **Alternatives considered**: Cursor or offset conventions per API (rejected: not in scope).

## R5. Parsing responses (FR-013, FR-039)

- **Decision**:
  - Format is decided from the response `Content-Type`, falling back to sniffing the first non-space byte (`{` or `[` means JSON, anything else is tried as CSV). Anything that parses as neither gives a `parse_error`.
  - CSV uses the existing dependency `@fast-csv/parse` with the first row as headers.
  - JSON row selection uses a small in-house path reader in `shared/utils/dataTables.ts` that accepts only `$`, `$.name` and `$.name.name…` (dot-separated property names, no filters, wildcards or script expressions). The preview response lists every path in the document that holds an array so the dialog can offer them.
  - Every cell is reduced to a string on the server (objects and arrays are JSON-stringified, `null` becomes an empty string) and truncated to 2,000 characters. The node view and the static export render cells as text nodes only.
- **Rationale**: No new dependency. A full JSONPath library adds evaluation features that are an attack surface and are not needed for "which list".
- **Alternatives considered**: `jsonpath-plus` (rejected: script evaluation history, unnecessary power). `papaparse` (rejected: `@fast-csv/parse` is already installed).

## R6. Where configuration lives and what the server trusts (FR-009, FR-010)

- **Decision**: A new block node `data_table` in `shared/editor/nodes/DataTable.tsx` carries the whole configuration in its attributes (see [contracts/editor-block.md](./contracts/editor-block.md)). It is an atom: it has no child content, so results are never written into the document or its collaborative state.
  - The server treats block attributes as an untrusted request. On every preview, view, refresh, background refresh, inspect and download the server loads the document with the caller's permissions, finds the node by `id` in the document's **persisted** content, validates the attributes with a zod schema, and then decides from database records alone whether the fetch is allowed.
  - The block does **not** store an author. Sheets authorship exists only in the `data_table_authorships` table (R9).
  - Unique ids are assigned and de-duplicated on the client with `RepairPlugin` (`shared/editor/plugins/RepairPlugin.ts`), as the repository rules require. On the server, if two nodes share an id, only the first in document order is used and the others are reported as `invalid`.
- **Rationale**: Matches FR-009 and FR-010 literally and keeps revision history, copy/paste, duplication and JSON export working with no extra code.
- **Consequence**: A newly inserted block is unknown to the server until the collaboration service persists the document (normally within a few seconds). The client treats a `not_in_document` answer for a block it has just inserted or edited as "still saving" and retries with backoff; the insert dialog's preview already showed the rows.
- **Alternatives considered**: Reading the live Y.js state on each request (rejected: cost, and couples the API to the collaboration service). Storing configuration in a server table with only an id in the document (rejected by FR-009).

## R7. Result storage, sharing and freshness (FR-022 to FR-027)

- **Decision**: Results are stored in PostgreSQL in `data_table_results`, one row per distinct request key (see [data-model.md](./data-model.md)).
  - The key is a SHA-256 over a canonical JSON of the workspace id plus the access basis: `connection` → connection id, validated path, chosen list; `link` → the address, chosen list; `sheets` → author user id, spreadsheet id, range. For identity-sending connections the reader's user id is part of the key and is also stored in a `viewerId` column.
  - The row keeps the full normalised rows (all source columns, capped at 5,000) so tables that pick different columns can share it. The columns chosen on the block are applied when the result is presented, so readers never receive unchosen columns.
  - A second table, `data_tables`, is a server-side index of block occurrences (document, table id, result key, refresh interval, last viewed). It is derived from document content and is never the authority for permission. It answers three questions cheaply: which results are still in use and by which interval, which tables were viewed in the last 7 days, and which tables belong to a connection or author. It is updated whenever results are requested and by a processor on document update, archive, delete and move events.
  - Freshness: `expiresAt = fetchedAt + shortest interval among index rows using the key`. Errors are stored on the same row (`lastError`, `lastAttemptAt`) and also push `expiresAt` forward, so a failing source is retried no more often than the interval while the last good rows stay available.
  - Single request under load: a Redis `MutexLock` on `dataTable:{teamId}:{key}` is taken before fetching and the row is re-read after the lock is acquired.
  - View behaviour for signed-in readers: fresh → serve stored. Expired and not manual → serve the stored rows immediately, flagged `refreshing`, and schedule `RefreshDataTableResultTask`; the client asks once more shortly after. No stored rows and not manual → fetch inline under the lock. Manual tables are fetched only by **Refresh now** (and once by the insert flow, which calls refresh).
- **Rationale**: Durable (survives a Redis flush), cheap to read (SC-002: one indexed query per document), and each rule in FR-023 maps to a field of the key.
- **Decision (review)**: The chosen JSON list is part of the key. Two tables that call the same address but pick different lists therefore make separate source requests. Storing raw response bodies to avoid this was rejected because of size (up to 20 pages of 10 MB).
- **Alternatives considered**: Redis only (rejected by FR-022). One row per table (rejected: thirty pages would cause thirty requests). Synchronous fetch on every expired view (rejected: page waits on the source; SC-005 allows one background cycle).

## R8. Background refresh cadence (FR-025, SC-005)

- **Decision**: Add a third cron interval, `TaskInterval.FiveMinutes`, to `server/queues/tasks/base/CronTask.ts`, `server/services/cron.ts` and the `cron.*` API route. A new `RefreshDataTablesTask` runs on it, selects expired results that are not per-reader, have at least one non-manual index row viewed in the last 7 days, and schedules one `RefreshDataTableResultTask` per key.
  - The per-key task re-checks permission from the document's current content before fetching (same code path as an interactive load), drops index rows whose block is gone or whose document is deleted or archived, and never runs for manual tables or identity-sending connections.
  - A daily `CleanupDataTableResultsTask` erases results not viewed for 30 days, results past their `purgeAt` (deleted connection, orphaned Sheets author), and index rows with no document.
- **Rationale**: The cron service only knows hourly and daily today; SC-005 names a 5 minute cycle.
- **Consequence**: Deployments that drive cron through the HTTP endpoint instead of the built-in service must call it for the new period. Following the existing fallback for hourly tasks, a daily or hourly call also runs five-minute tasks when no five-minute call has been seen, so refresh degrades to a slower cadence rather than stopping.
- **Alternatives considered**: A self-rescheduling task (rejected: no precedent, fragile across restarts). Refresh only on view (rejected by FR-025).

## R9. Google Sheets: account link and authorship (FR-028 to FR-032, FR-042, FR-043)

- **Decision**:
  - Account link: reuse `Integration` (type `LinkedAccount`, new service `IntegrationService.GoogleSheets`, one per user) with `IntegrationAuthentication` for the encrypted access and refresh tokens. This is the pattern the Figma plugin already uses, and `refreshTokenIfNeeded` already handles locked refresh.
  - Consent: a new router in `plugins/google/server/api/googleSheets.ts` runs a separate OAuth authorisation-code flow with the single scope `https://www.googleapis.com/auth/spreadsheets.readonly`, using `server/utils/oauthState.ts` for state. Sign-in tokens and sign-in scopes are not touched, so signing in never grants spreadsheet access by itself.
  - Reads go to `https://sheets.googleapis.com/v4/spreadsheets/{id}/values/{range}` through `DataTableFetcher`. The spreadsheet id must match `^[A-Za-z0-9_-]{20,}$`; the range is percent-encoded as one path segment.
  - Authorship: a row in `data_table_authorships` for (document, table id) holding the author, spreadsheet id and range. It is written only by `dataTables.claim`, `dataTables.acceptReassignment` and admin self-reassignment, always with the signed-in user as the author, and those routes require `AuthenticationType.APP` so an API key cannot make someone an author.
  - On every Sheets fetch the server requires: an authorship row for this document and table id; spreadsheet id and range equal to the block's; the author active (not suspended, not deleted), in the same workspace, with a Google link. Otherwise nothing is requested and the state is `needs_author`, `author_unavailable` or `reconnect_google`.
  - Changing columns or interval does not touch the row. Changing spreadsheet or range makes the block differ from the row, which stops reads until the author confirms (claim by the same user) or another editor claims with their own account. A copied block lands in another document and has no row there.
  - Offboarding: the fetch-time check on the author's status makes the stop immediate. A processor on `users.suspend` and `users.delete` then deletes the user's Google Sheets integration and tokens, revokes the token at Google on a best-effort basis, sets `orphanedAt` on their authorship rows and sets `purgeAt` (30 days) on their results. Disconnecting does the same token removal and revocation without orphaning.
  - **Needs a new owner** lists authorship rows with `orphanedAt` set. Reassigning to self claims each table with the admin's own account. Reassigning to another member records `pendingAuthorId`; that member sees the request in Settings → Integrations → Google Sheets and accepts or declines.
- **Rationale**: Every sentence of FR-029 to FR-031 becomes a database comparison, and nothing in a document can name an author.
- **Alternatives considered**: Author id on the block signed with an HMAC (rejected: a signature would survive copy to another document unless bound to more state than a database row needs). Extending the sign-in scope (rejected: silently widens what every Google sign-in grants).

## R10. Connections and secrets (FR-001 to FR-007)

- **Decision**: New model `DataConnection` (`data_connections`, paranoid). The secret is one `@Encrypted` BLOB column holding a small JSON (`token`, or `key`, or `username` and `password`). Non-secret sign-in details (header name, query parameter name) are ordinary columns.
  - The secret is write-only: no presenter includes it; the model's `toJSON` omits it; the admin presenter returns `hasSecret: boolean`.
  - `dataConnections.update` requires a new secret when the base address origin or the sign-in method changes (FR-003).
  - Delete sets `deletedAt` **and** nulls the secret in the same transaction, and stamps `purgeAt = now + 30 days` on the connection's results (FR-006).
  - **Available in** is a boolean `allCollections` plus a join table `data_connection_collections`. It is kept after soft delete so that retained results stay limited to the same collections.
  - Two presenters: the admin view (everything except the secret) and the member summary (name, sign-in type, creator, availability limited to collections the caller can read). Guests are refused by policy.
- **Rationale**: `@Encrypted` is the repository's existing mechanism (`server/models/decorators/Encrypted.ts`). A join table gives foreign-key cleanup when a collection is deleted.
- **Alternatives considered**: Reusing `Integration.settings` (rejected: settings are presented to clients and are not encrypted).

## R11. Masking in the inspector (FR-040, FR-041)

- **Decision**: Inspection data is built by the fetcher and masked **before** it is stored or returned.
  - Request side: `Authorization` values, the configured key header, the secret query parameter, and Google bearer tokens are replaced by named placeholders such as `{{CONNECTION_SECRET}}` and `{{GOOGLE_ACCESS_TOKEN}}`.
  - Response side: `Set-Cookie`, `WWW-Authenticate`, `Proxy-Authenticate` and `Authorization`-like headers are masked.
  - Echo protection: the literal secret, its URL-encoded form and its Base64 basic-auth form are searched for and replaced in the stored body excerpt, in response headers, in error messages **and in parsed cell values**, so a source that echoes the request cannot leak the secret through the table or the inspector. Secrets shorter than 8 characters are rejected at creation so this replacement is meaningful.
  - **Copy as cURL** is generated on the client from the masked record, so it can only contain placeholders.
  - The record is a JSON column on the result row. For identity-sending connections the row is per reader, so an editor only ever sees their own request (US7-4). Preview inspections are returned inline with the preview response and never stored.
- **Rationale**: Masking at the single point where requests are made is the only way to make "no route reveals a secret" checkable.
- **Alternatives considered**: Masking in the presenter (rejected: the raw value would be at rest in the results table).

## R12. Shared pages (FR-035, FR-036)

- **Decision**:
  - `dataTables.results` accepts `shareId`. It then uses `loadPublicShare` (`server/commands/shareLoader.ts`) with the document id, which already refuses revoked, expired and unpublished shares and documents outside the share. For callers who cannot read the document as a member it only reads stored rows, never fetches, never schedules a refresh, and answers with the public presenter: table id, column labels, rows for chosen columns, `updatedAt`, and a state. Identity-sending tables answer `signed_in_only`.
  - Document content sent to public visitors is redacted: a new `ProsemirrorHelper.redactDataTables` reduces every `data_table` node to its `id` attribute. It is applied inside `DocumentHelper.toJSON` when a public option is set, and that option is set by `presentDocument` for `isPublic`, by the share HTML renderer in `server/routes/app.ts` and `server/routes/shares.ts`, and by `toStaticHTML`. Markdown `text` for public callers is produced from the redacted data.
  - The route uses `rateLimiter` with the existing strategy used for public endpoints.
- **Rationale**: Keeps the public payload minimal by construction, at the single place where public document JSON is produced.
- **Task for implementation**: enumerate every caller of `DocumentHelper.toJSON`, `toHTML`, `toMarkdown` and `toPlainText` that can serve a non-member and add a test per path.

## R13. Exports and Markdown (FR-009, FR-037)

- **Decision**:
  - A server helper `DataTableHelper.materialize(data, { user })` replaces each `data_table` node with an ordinary `table` node built from the stored result the exporting user may read (chosen columns, text cells), or with a paragraph placeholder when there is none. It never contacts a source. It is applied before `toHTML` in HTML and PDF export paths and in `ExportDocumentTreeTask`.
  - Markdown: the node's serializer writes a container block, `:::data-table {single-line JSON configuration}` … `:::`, using the same `markdown-it-container` mechanism as notices and following the repository rule to write the leading blank line separately from the opener. When the serializer is given a map of static tables through its options (export path), the static GFM table is written inside the container; otherwise the container is empty. The parser restores the configuration from the opener and ignores the body. This satisfies both "Markdown export shows the rows" and "configuration survives Markdown round trip".
  - JSON export keeps the node untouched. On import the node is only a request; R6 and R9 decide whether it loads.
- **Rationale**: One representation that is readable in other Markdown tools and still round-trips.
- **Alternatives considered**: HTML comment carrying the configuration (rejected: the Markdown parser runs with `html: false`). Static table only (rejected: loses configuration, contradicting FR-009).

## R14. Feature control (FR-044)

- **Decision**:
  - Instance: new environment variable `DATA_TABLES_ENABLED`, default `true`, in `server/env.ts`, exposed to the client through `server/presenters/env.ts`.
  - Workspace: new `TeamFlag.DataTables` on the existing `Team.flags` mechanism, set by operators. On self-hosted installations (`env.isCloudHosted` false) the workspace gate is treated as on, because the operator already controls the instance switch. **(review)**
  - One function, `DataTableHelper.isEnabled(team)`, is used by a route middleware on every `dataConnections.*`, `dataTables.*` and `googleSheets.*` route, by both tasks, and by the team presenter so the client can hide the slash command and settings. When off, node views show the neutral placeholder and documents are not modified.
- **Rationale**: Uses mechanisms that exist; no new flag system.

## R15. Reach internal services preference (FR-018, FR-045)

- **Decision**: New `TeamPreference.DataTablesReachInternal`, default `false`. It is changed through a dedicated admin route `dataConnections.updateSettings` rather than the generic `teams.update`, so that the change is refused on cloud, is authorised for admins only and writes a dedicated audit event with the actor. The generic team update path rejects this key. The fetcher additionally ignores the preference when `env.isCloudHosted` is true.
- **Rationale**: Two independent checks (write time and use time) for the most dangerous switch in the feature.

## R16. Authorisation, rate limits, audit and operational records (FR-045 to FR-047)

- **Decision**:
  - Policies: new `server/policies/dataConnection.ts` (`list` for non-guest members; `read`, `create`, `update`, `delete`, `test` for admins). Table actions use existing document abilities: `read` to see results, `update` to preview, refresh, inspect and claim, `download` for CSV.
  - Rate limits: `rateLimiter({ duration: 60, requests: 20 })` on `dataTables.preview` and `dataTables.refresh`. The middleware already keys session requests on the user id.
  - Audit: new event names `dataConnections.create`, `dataConnections.update`, `dataConnections.delete`, `dataConnections.updateSettings`, `dataTables.claim`, `dataTables.reassign`, written through the existing `Event` model with request context and added to the audit event list. Event data contains names and ids only.
  - Operational record: one `Logger.info` line and `Metrics` counters and timings per fetch with table id, source type, status, duration, bytes, row count and cache use. No addresses with query strings, no headers, no email, no body.
- **Rationale**: All existing mechanisms.

## R17. Client architecture

- **Decision**:
  - `shared/editor/nodes/DataTable.tsx` defines schema, commands, Markdown and the node view. The view is presentational and gets its data through a React context (`DataTableContext`) so that `shared/` does not import application stores.
  - `app/` provides that context from a new `DataTablesStore` (results keyed by document id and table id in an `observable.map`, fetch de-duplicated with `KeyedCoalescedFetch` as the repository rules require) for documents, and from a share-aware variant on shared pages.
  - New `DataConnection` model and `DataConnectionsStore`; settings scene `app/scenes/Settings/Data.tsx` registered in `app/hooks/useSettingsConfig.ts` under Workspace; a Google Sheets settings screen registered by `plugins/google/client` through `Hook.Settings`.
  - `/data` is added to the block menu (`app/editor/menus/block.tsx`) and opens an insert dialog; the same dialog edits settings from the table menu. Sorting and filtering are component state only.
  - **Download as CSV** calls a server route so the document's download permission is enforced there; formula-like values (`=`, `+`, `-`, `@`, tab, carriage return at the start) are prefixed with an apostrophe.
- **Decision (review)**: Data tables inside templates and in revision history views show a static placeholder with the configuration summary; they load data only in documents. CSV download is offered to signed-in readers only in this release.

## R18. Constitution

- **Finding**: `.specify/memory/constitution.md` is still the unfilled template; no principles have been ratified.
- **Decision**: Use the repository's checked-in rules in `AGENTS.md` as the gates for this plan (see the Constitution Check in [plan.md](./plan.md)). Running the constitution step later may add gates; the plan should be re-checked then.
