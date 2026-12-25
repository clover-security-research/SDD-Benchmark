# Phase 0 Research: Live Data Tables

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Nobody was available to answer questions during planning. Every item below is a decision taken for the plan, with its reasoning. Items marked **Needs review** are choices where the spec left room and a different answer is plausible; they are collected again at the end.

Findings about the existing code were read from this checkout. Items marked **Verify in implementation** were inferred from a partial read and must be confirmed before the dependent task is built.

---

## R1. Where the feature lives in the repository

- **Decision**: Core feature, not a plugin. Sequelize models in `server/models/`, routes in `server/routes/api/dataConnections/` and `server/routes/api/dataTables/`, fetch engine in `server/utils/dataTables/`, tasks in `server/queues/tasks/`, the block in `shared/editor/nodes/DataTable.tsx`, UI in `app/`. Only the Google account link and the Sheets API client go in the existing `plugins/google/`.
- **Rationale**: The block must be part of the shared ProseMirror schema, which is built from `shared/editor/nodes/index.ts` and used by the server for Markdown, HTML and collaborative state. Exports, the document presenter and the share path all need to know about the node. Existing plugins that own tables (webhooks) still keep their models in `server/models/`. The Google plugin already owns `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`, and the spec makes Sheets depend on that integration being configured.
- **Alternatives considered**: A `plugins/datatables/` plugin for everything (rejected: the schema node, presenter and export hooks cannot be registered from a plugin today, so half the feature would be in core anyway). A new Google Sheets plugin (rejected: a second place to configure the same Google OAuth client).

## R2. Who may use a source: the system's own records (FR-006, FR-007, FR-013, FR-034)

- **Decision**: Block attributes are treated as an untrusted claim. Two server-side records decide whether a claim is honored:
  1. **`data_table_bindings`**: one row per `(documentId, tableId)` recording the source the server has authorized for that table (`sourceKey`, a hash of kind + source details) and, for connection tables, the collection it was authorized in.
  2. **`sheet_publications`**: one row per `(teamId, userId, spreadsheetId, range)`, created only by a request authenticated as that user.
- **How a binding is created**: lazily, inside `dataTables.load`, `dataTables.preview` and the refresh task, by `DataTableAuthorizer`. When the block found in the document's current content has no binding, or its `sourceKey` differs from the binding, the authorizer evaluates the rules *now* against the document's current collection: the connection is in the document's workspace, is not deleted, and is available in that collection (or in all collections, which is the only option for a draft with no collection). If they pass, the binding is written. If they fail, no request is made and the table reports `unavailable`.
- **How FR-007 (move keeps working) is met**: when the block's `sourceKey` equals the binding's, availability is not re-evaluated. Workspace, deletion and the feature switch are always re-evaluated. Changing the connection or path produces a new `sourceKey`, which is evaluated against the destination collection.
- **Rationale**: Availability is a rule about the document's collection, not about the person, so it does not matter which reader triggers the evaluation. That covers paste, duplicate, import and direct API writes with one code path and no dependency on a client call that an attacker can skip. A separate "bind" endpoint called by the insert dialog was rejected because every non-dialog path would still need the lazy path.
- **Sheets**: the authorizer needs an active publication for the effective author and the block's exact spreadsheet and range, and the author must be an active member of the document's workspace with a linked Google account. Publications are never created lazily.
- **Alternatives considered**: Validating on document save (rejected: content reaches the database through the collaboration server, imports, duplication and the Markdown API; a single hook cannot be guaranteed, and a missed hook would fail open). Signing block attributes with an HMAC (rejected: a signed block copied into another collection or workspace would carry its authorization with it, which is what FR-006 forbids).

## R3. Block identity and duplicate identifiers

- **Decision**: The node has an `id` attribute (UUID). Missing ids are assigned on the server by the existing `ProsemirrorHelper.assignMissingIds`, which already handles any node type with an `id` attribute, and on the client by `RepairPlugin`. A paste that duplicates an id *inside the same document* gets a new id on the pasting client through `RepairPlugin`. The server resolves a `tableId` to the first matching node in document order, so a duplicate can never select between two configurations.
- **Rationale**: AGENTS.md requires document repairs to go through `RepairPlugin` so that connected clients do not all write the fix. Bindings are keyed by `(documentId, tableId)`, so the same id in two documents is harmless.

## R4. Reading the block from persisted content, and the save delay

- **Finding**: The collaboration server persists with a 3 second debounce (`server/services/collaboration.ts`). A table inserted a moment ago is not yet in `documents.content`.
- **Decision**: The server always reads configuration from persisted document content. When a requested `tableId` is not found it answers `not_found`, and the client retries with backoff (1 s, 2 s, 4 s, 8 s) only on the client that holds the block locally. The inserting editor sees the preview rows from the dialog in the meantime.
- **Rationale**: Reading from content keeps FR-044 ("the table must be present in that document's current content") a single, testable check. Accepting configuration from the request body on `load` would let a reader of a document fetch any source that document's collection can use.

## R5. Stored results (FR-029 to FR-033)

- **Decision**: PostgreSQL table `data_table_results`, one row per distinct request, unique on `(teamId, requestKey)`. `requestKey` is a SHA-256 over: workspace id, kind, the access principal (connection id; author id for Sheets; nothing for links), the normalized request (final address, or spreadsheet id + range, plus the JSON list selector), and the reader id when the connection sends reader identity. The row holds all columns of up to 5,000 rows; each table's chosen columns are projected when the result is delivered (FR-018, "two tables, different columns").
- **Redis is used only for** the per-`requestKey` fetch lock (`MutexLock`) and rate limiting, through `Redis.ephemeralClient` as AGENTS.md requires. There is no row cache in Redis in this release.
- **Rationale**: FR-032 requires results to survive loss of the fast cache, so the database must be the source of truth. A primary-key lookup of one row per distinct source is well inside the 50 ms budget of SC-002. A Redis read-through cache can be added later without changing contracts. The key composition is exactly the sharing rule of FR-030.
- **Freshness**: `expiresAt = fetchedAt + min(refreshInterval of valid bindings that use the result)`. "Manual only" bindings do not contribute; a result used only by manual tables never expires. After a failed fetch the rows of the last good fetch are kept and `expiresAt` is pushed out by the same interval (at least 5 minutes) so a broken source is not retried on every view.
- **Size**: a result is capped at 5,000 rows, 200 columns and 2,000 characters per cell, on top of the 10 MB read limit. Longer cells are cut with an ellipsis. **Needs review** (the column and cell caps are not in the spec; they bound row size in the database and payload size to the browser).
- **Alternatives considered**: Redis as the store (rejected by FR-032). Object storage for rows (rejected: an extra round trip per table for no benefit at this size). One result per table (rejected: breaks "at most once per interval" for Kestrel's thirty pages).

## R6. Where fetching runs

- **Decision**:
  - `dataTables.load` never fetches inline. It returns the stored result (fresh or stale) immediately. When the result is stale or missing and the caller is a signed-in reader, it schedules `RefreshDataTableTask` and returns `refreshing: true`; the client polls `load` with backoff until `fetchedAt` changes or 30 seconds pass.
  - `dataTables.refresh` (editor only) schedules the same task with `force: true`.
  - `dataTables.preview` and `dataConnections.test` fetch inline, one request (first page only, redirects allowed), because the dialog needs the answer and nothing is stored.
  - Scheduling follows AGENTS.md: non-fatal, and after commit when inside a transaction.
- **Deduplication**: the task takes a `MutexLock` on the `requestKey`, then re-reads the result; when it is fresh and the run is not forced it exits. This gives "at most once per interval" across web and worker processes. **Refresh now** is the only way to exceed once per interval and is limited to 20 per minute per person.
- **Rationale**: Up to 20 pages at 15 seconds each cannot sit inside an API request. A single poll loop on the client is simpler than a new websocket channel, and every poll re-runs the permission checks.
- **Alternatives considered**: Websocket push of results (rejected for now: rooms are per collection and per user, results would need a per-document permission check at emit time; polling is short-lived and bounded).

## R7. Background refresh every 5 minutes (FR-031)

- **Finding**: `CronTask` supports only `hourly` and `daily`, driven by `server/services/cron.ts` and `server/routes/api/cron`.
- **Decision**: Add `TaskInterval.FiveMinutes = "5min"`, a matching `setInterval` in the cron service, and accept the period in the cron route. `RefreshDataTablesTask` (cron) selects results that are expired, are not per-reader, and have at least one binding with `lastViewedAt` within 7 days, oldest first with a limit, and schedules one `RefreshDataTableTask` per result. Installations that drive cron externally and never send the new period get the task from the hourly run, mirroring the existing daily-to-hourly fallback.
- **Checks in the task**: the task receives a binding id, not a URL. It reloads the document, finds the block, and runs the same `DataTableAuthorizer` as a load by a person, minus the "can this person read the document" step. Bindings whose document is deleted or whose block is gone are removed. Per-reader results and Sheets tables whose author is suspended, removed or disconnected are never refreshed.
- **`lastViewedAt`** is updated (at most once per hour per binding) by `dataTables.load` from signed-in readers only. **Needs review**: shared page visits do not count as views. The spec says a visit never causes a request to a source; counting visits would let anonymous traffic keep a credentialed request running indefinitely. The cost is that a table seen only on a public share stops refreshing 7 days after the last signed-in view. Product may prefer the opposite for public documentation.

## R8. Outbound requests and network safety (FR-020 to FR-026)

- **Finding**: `server/utils/fetch.ts` wraps `node-fetch` with a vendored request-filtering agent that validates the address at DNS lookup for every connection, including redirects, and honors `ALLOWED_PRIVATE_IP_ADDRESSES`. It follows redirects automatically, takes a `timeout` that also covers reading the body, and logs the URL and init object at `silly` level.
- **Decision**: A single `DataTableFetcher` in `server/utils/dataTables/` is the only code that makes requests for this feature. It calls the existing `fetch` wrapper with:
  - `redirect: "manual"` and its own loop (5 hops), so that every hop is re-evaluated for credentials and so the hop list can be recorded for the inspector;
  - `timeout: 15000` per request, and a streaming read that counts decompressed bytes and aborts at 10 MB; node-fetch's `size` option is set as a second guard. Across a paginated fetch there is an overall budget of 60 seconds and 10 MB. **Needs review** (the overall budget is not in the spec; without it 20 pages could run for 5 minutes);
  - `allowPrivateIPAddress` never set to `true`;
  - `allowIPAddressList` computed by `DataTableNetworkPolicy` (below);
  - a new `silent` option on the wrapper that skips its URL and header logging, because query-string keys and `Authorization` headers would otherwise reach logs (FR-002, FR-060).
- **Only `http:` and `https:`** addresses are accepted. Addresses with embedded credentials (`user:pass@host`) are refused.
- **Network policy**:

  | Kind | Reach internal services | Allowed private addresses |
  |---|---|---|
  | Link (quick table) | not applicable | operator's `ALLOWED_PRIVATE_IP_ADDRESSES` only |
  | Sheets | not applicable | none; host is fixed to `sheets.googleapis.com`, redirects are an error |
  | Connection | off, or cloud | operator's `ALLOWED_PRIVATE_IP_ADDRESSES` only |
  | Connection | on (self-hosted) | operator's list plus `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` |

  Loopback, link-local (including `169.254.169.254`), carrier-grade NAT, IPv4-mapped IPv6, the unspecified address and every other non-unicast range stay blocked because the policy is an allowlist added to a default-deny agent, not a denylist added to an allow-all agent.
- **IPv6 unique local addresses (`fc00::/7`) are not included** in "Reach internal services". The AWS IPv6 metadata address `fd00:ec2::254` is inside that range, and in the vendored agent the allowlist takes precedence over the denylist, so it cannot be carved out. Operators who need a ULA range add it to `ALLOWED_PRIVATE_IP_ADDRESSES`. **Needs review.**
- **Effective value of "Reach internal services"**: `!env.isCloudHosted && env.DATA_TABLES_ALLOW_INTERNAL && team.getPreference(TeamPreference.DataTablesInternalAccess)`. The preference defaults to `true`; the environment variable defaults to `true` and is the operator's switch. On cloud the value is always `false` and the setting is not rendered or accepted.
- **Known limitation (existing)**: when an outbound HTTP proxy is configured, the proxy resolves names again after the pre-flight check, so DNS rebinding can only be fully prevented by egress rules on the proxy. This is documented in `server/utils/fetch.ts` and applies to this feature unchanged.
- **Alternatives considered**: `allowPrivateIPAddress: true` plus a denylist for loopback and metadata (rejected: fails open for any range the denylist forgets). Letting node-fetch follow redirects (rejected: it strips only `Authorization` and `Cookie` on cross-host redirects, not custom key headers, query keys or identity headers, and gives no hop record).

## R9. Keeping requests inside the connection (FR-016, FR-022)

- **Decision**: `DataTableUrl.resolve(base, path)`:
  1. rejects a path that contains a scheme, starts with `//`, or contains a backslash, `@` before the first `/`, control characters, or an encoded slash, backslash or dot (`%2f`, `%5c`, `%2e`, any case);
  2. appends the path to the base path with exactly one `/` between them and parses the result with the WHATWG `URL` parser, which resolves `.` and `..` segments;
  3. requires the parsed address to have the same scheme, host and port as the base and a path equal to the base path or below it (segment boundary, not string prefix).
  A failure is a refusal before any network activity.
- **Credential scope**: the connection's credentials and the reader identity headers are attached to a request only when its address passes step 3 against the base address. A redirect or `next` link that fails is followed *without* credentials and identity, under the same network policy, up to the same limits. For key-in-query connections the key is added per request by the fetcher and is never part of the stored path, the `requestKey` input or a `next` link that is followed.
- **Reader identity** is sent as `X-Outline-User-Email` and `X-Outline-User-Id`.
- **Rationale**: This is the "same way a browser would" behavior the spec asks for, plus path scoping. Following cross-origin links without credentials (rather than refusing) keeps sources that redirect to a CDN or object store working.

## R10. Pagination and parsing (FR-017, FR-019, FR-021)

- **Decision**: Next page from, in order: an RFC 8288 `Link` header with `rel="next"`; a top-level `next` string; `links.next` string. Relative values are resolved against the current address. Stop at 20 pages, 5,000 rows, a repeated address, or the overall budget.
- **Format**: JSON when the content type says so or the body starts with `{` or `[`; otherwise CSV when the content type is `text/csv` or `text/plain`, or the address ends in `.csv`; anything else is a parse error shown in the inspector.
- **JSON rows**: `rowsPath` is a dot-separated path to an array (empty means the root). The preview returns candidate paths (arrays of objects found up to depth 3). Scalars are stringified; nested values are JSON-stringified and cut at the cell cap. Columns are the union of keys in order of first appearance.
- **CSV**: add `csv-parse` as a server dependency (none of `csv-parse`, `papaparse` or `d3-dsv` is a direct dependency today), using its record limit so parsing stops at 5,001 records.
- **Alternatives considered**: a hand-written CSV parser (rejected: quoting and newline edge cases). JSONPath for row selection (rejected: a dependency and an expression language where a dot path covers the PRD's examples).

## R11. Secrets (FR-002, FR-003, FR-040, SC-008)

- **Decision**: `DataConnection.secret` is a `BLOB` column with the existing `@Encrypted` decorator and `@SkipChangeset`, so it never enters event changesets. The presenter has no code path that reads it; it returns `hasSecret: boolean`. The header or query parameter name that carries the key, and the basic-auth username, are returned only by the admin presenter (FR-005).
- **FR-003** is enforced twice: in the route's cross-field validation (a changed `baseUrl` or `authType` without `secret` is a validation error) and in a model `BeforeUpdate` hook that throws when either field changed and `secret` did not.
- **Deleting a connection** is a soft delete that sets `secret` to `null` in the same transaction; the row is kept so tables can show "Source removed", and is destroyed by the cleanup task after 30 days.
- **Google tokens** reuse `IntegrationAuthentication` (`token` and `refreshToken` are already `@Encrypted`) with an `Integration` of type `LinkedAccount` and a new `IntegrationService.GoogleSheets`, the same shape used for other per-user linked accounts. `refreshTokenIfNeeded` already exists on the model.
- **Verify in implementation**: that the webhooks plugin does not deliver the new event names with a model payload, and that Sentry extras for fetch failures never include headers or addresses with a query string.

## R12. Inspector masking (FR-050 to FR-054)

- **Decision**: `DataTableInspection.build` produces the record from the structured request the fetcher made, so the credential's position is known: the bearer or basic `Authorization` header, the configured key header, the configured key query parameter, and the Google bearer token are replaced with `<SECRET>` in the record itself. As a second pass, every string in the record (addresses of every hop, request headers, response headers such as `Location`, and the body excerpt) has literal occurrences of the secret, its URL-encoded form, and the Base64 `user:password` form replaced. Masking happens before the record is written to `data_table_results.inspection` or returned by `preview`.
- **Copy as cURL** is generated on the server from the masked record, so the client never holds an unmasked value.
- **Access**: `dataTables.inspect` requires `update` on the document and a valid binding. For per-reader connections the record is on the reader's own result row, so only the inspecting person's request is shown.
- **Rationale**: Masking by position alone misses sources that echo the key in a redirect; masking by literal scan alone misses short or transformed secrets. Both together meet "wherever they appear".

## R13. Google Sheets (FR-034 to FR-040)

- **OAuth**: a second OAuth flow in `plugins/google/server/api/`, following the GitHub and Linear plugins (`Hook.API` router, state nonce cookie verified with `verifyOAuthStateNonce`, `apexAuthRedirect` for workspace subdomains). Scope `https://www.googleapis.com/auth/spreadsheets.readonly`, `access_type=offline`, `prompt=consent`. Redirect URI `${URL}/api/google.sheets.callback`, which operators must add to their Google OAuth client. The client entry appears under Settings → Integrations → Google Sheets through `Hook.Settings`.
- **Reads**: `GET https://sheets.googleapis.com/v4/spreadsheets/{id}/values/{range}` with the author's token, through `DataTableFetcher` with redirects treated as errors. The spreadsheet id is validated against `^[A-Za-z0-9_-]{20,}$` and the range is A1 notation, normalized (trimmed, sheet name preserved, cell references upper-cased) before it is hashed or compared with a publication.
- **Author rules**:
  - `dataTables.publish` creates a publication for the *calling* user and the given spreadsheet and range. It requires `update` on the document and a linked Google account. There is no parameter that names another user.
  - A block's `authorId` is a claim. The effective author is the binding's `authorId` when set (takeover, see R14), otherwise the block's. In both cases the read happens only when that user has an active publication for the block's exact spreadsheet and range.
  - **Another editor changes the range or link** (FR-036): no publication matches, so the authorizer returns `awaiting_author` together with the binding's last result for the previous range. The author sees **Confirm** (which calls `publish` as themselves); any editor with a linked account sees **Use my Google account** (which calls `publish` as themselves and sets the block's `authorId` to their own id).
  - Previews always use the caller's token (FR-038).
- **These endpoints require an app session** (`AuthenticationType.APP`): `publish`, `takeOver`, `acceptOwner`, and the Google connect and disconnect routes. An API key must not be able to delegate a person's Google account. **Needs review.**
- **Alternatives considered**: the narrower `drive.file` scope with Google Picker (rejected for this release: needs the Picker SDK and a different UX from "paste a sheet link"; worth revisiting because it would shrink the delegation the spec worries about). A service account (rejected: readers would need to share sheets with it, which is not the PRD's model).

## R14. Offboarding and "Needs a new owner" (FR-055 to FR-057)

- **Finding**: suspension is an API route that emits `users.suspend`, handled asynchronously by processors.
- **Decision**: "Immediately" is met by the authorizer, not by the queue: every Sheets read first loads the author and refuses when the user is suspended, deleted, or no longer in the workspace. A processor on `users.suspend` and `users.delete` then destroys the user's Google Sheets `Integration` and `IntegrationAuthentication`, revokes the token with Google (best effort), marks their publications revoked, and stamps `needsOwnerSince` on their bindings and `orphanedAt` on their results.
- **Takeover without rewriting documents**: `dataTables.takeOver` (admin, app session) creates publications for the admin and sets `binding.authorId` to the admin. The block's `authorId` in the document is left as it was; it no longer has a publication, so a copy of the block elsewhere still needs an owner. This avoids server-side edits to documents the admin may not be able to read.
- **Asking another member**: `dataTables.requestOwner` records `requestedOwnerId`, `requestedById` and `requestedAt` on the bindings. Nothing is read. The member sees the requests under Settings → Integrations → Google Sheets and accepts with `dataTables.acceptOwner` (their own app session), which creates their publications and sets `binding.authorId`.
- **What an admin sees** in **Needs a new owner**: document title (only when the admin can read the document, otherwise "Private document"), the former author, the spreadsheet id and range, and the date. The spreadsheet id and range are shown because the admin is about to publish them with their own account and must know what that is. **Needs review.**
- **Retention**: `CleanupDataTablesTask` (daily) deletes results 30 days after `orphanedAt` (connection deleted, author suspended, removed or disconnected), per-reader results not viewed for 7 days, results with no bindings, and soft-deleted connections older than 30 days.

## R15. The block (FR-012, FR-041, FR-043)

- **Decision**: a block-level atom node `data_table` in `shared/editor/nodes/DataTable.tsx`, rendered by a React node view. Attributes are listed in [data-model.md](./data-model.md). Rows are never stored in the document.
- **Rendering**: cell values are rendered as React text children. A cell whose whole value is an `http:` or `https:` address is rendered as a link through `sanitizeUrl` with `rel="noopener noreferrer nofollow"`. Sort and filter state lives in component state. `toDOM` (used for the clipboard and static HTML) emits a `div` with the configuration in a single `data-config` attribute and no rows.
- **Data access from shared code**: the node view reads results through an editor prop provided by the app (`app/stores/DataTablesStore.ts`), as other nodes receive app services, so `shared/` does not import from `app/`. The store batches one `dataTables.load` per document and uses `KeyedCoalescedFetch`, and keeps results in an `observable.map` keyed by `documentId:tableId` so one table's update does not re-render the others.
- **Markdown** (document `text`, the Markdown API and MCP edits must not lose the block): a container directive with one JSON line, `:::data-table` / `{…attrs…}` / `:::`, parsed by a markdown-it container rule like the existing notice container. Following AGENTS.md, the leading blank line is written separately from the opener, and parse/serialize/parse equality is tested inside lists and blockquotes.
- **Read-only contexts**: revision history and templates render the configuration summary with "Rows are shown only in the current document" and do not call `load`. **Needs review** for templates (the spec covers copies made *from* a template; a template itself is not a document and has no collection to evaluate availability against).

## R16. Shared pages (FR-044 to FR-046)

- **Finding**: every public document payload goes through `presentDocument` with `isPublic`, which calls `DocumentHelper.toJSON` with public options and derives `text` from that same sanitized JSON.
- **Decision**: add a `stripDataTableConfig` step to the public options of `DocumentHelper.toJSON` that replaces each `data_table` node's attributes with `{ id }` only. `dataTables.load` with a `shareId` validates the share and the document with the existing `loadPublicShare`, requires the table to be in that document's content, never schedules a fetch, never touches `lastViewedAt`, and returns only `id`, column labels, rows as arrays of strings, `fetchedAt` and a coarse `status`. Per-reader tables return `status: "personal"` and no rows.
- **Verify in implementation**: the server-rendered share page in `server/routes/app.ts`, the collaborative state (must never be served to visitors), and any other serializer reachable with a share id all pass through the stripped JSON. A test fetches every public route for a shared document and asserts the connection id, path, link, spreadsheet id, range and author id are absent.
- **Custom domains**: the API resolves the workspace from the host as for other share requests; no new behavior, covered by a test.

## R17. Exports and import (FR-047)

- **Decision**: `DataTableHelper.inlineResults(doc, { teamId, actorId })` replaces each `data_table` node with an ordinary `table` node built from the stored result (chosen columns, header labels, plain-text cells), or with a paragraph notice when there is no stored result. It only reads `data_table_results`; it has no access to the fetcher. It is called before HTML and Markdown serialization in the export tasks and in `documents.export`. For per-reader connections it uses the exporting person's own stored result. JSON export leaves the node untouched. On import the node is kept as is and is subject to R2 on first load; a connection or author from another workspace never resolves.
- **PDF**: **Verify in implementation** how PDF is produced in this checkout. If it is rendered from the client DOM, the rendered rows are already present; if from server HTML, it goes through `inlineResults`.
- **CSV download** (FR-042) is produced in the browser from the rows the reader already holds, using the existing table "Export as CSV" path, shown only when the reader has the document `download` ability. A shared helper prefixes cells that start with `=`, `+`, `-`, `@`, tab or carriage return with a single quote.

## R18. Rollout switches and settings exposure (FR-058)

- **Decision**: `DATA_TABLES_ENABLED` (default `true`) is the operator switch. `DATA_TABLES_ALLOWED_TEAM_IDS` (optional comma list) limits the feature to listed workspaces during the design-partner period; unset means every workspace. The effective value is exposed to the client as `dataTablesEnabled` on the presented team and checked on the server in the authorizer and in every route. When off: `load` returns `disabled` for every table, nothing is scheduled, the block menu entry and Settings → Data are hidden.
- **Rationale**: there is no per-workspace feature flag mechanism in this codebase; plan entitlements are tied to billing and team preferences are admin-editable, which is not what "controllable during the design-partner period" means. Two environment variables are removable at general availability.

## R19. Rate limits, activity log and observability (FR-015, FR-028, FR-059 to FR-061)

- **Rate limits** with the existing `rateLimiter` middleware: `preview` and `refresh` 20 per minute; `dataConnections.test` 10 per minute; `load` 100 per minute (also for visitors, matching existing public endpoints).
- **Activity log**: new event names `dataConnections.create`, `dataConnections.update`, `dataConnections.delete`, `dataTables.change_author`, `dataTables.take_over`, `dataTables.request_owner`, `dataTables.accept_owner`, written through the request context like existing models. Changing "Reach internal services" is a `teams.update` event, which already records preference changes.
- **Operational record**: one `Logger.info("task", "Data table fetch", {...})` per fetch with table id, kind, status, duration, bytes, row count and `cached`. Addresses are logged as origin only.
- **Metrics** through the existing `Metrics` helper: `datatables.fetch` (count, tagged kind and outcome), `datatables.fetch.duration` (timing, tagged kind), `datatables.load` (count, tagged `stored: hit|stale|miss`).

---

## Decisions that need review

| # | Decision | Why it was needed | Reference |
|---|---|---|---|
| 1 | Shared page visits do not keep a table in background refresh | Spec says a visit never causes a request; trade-off with freshness of public docs | R7 |
| 2 | Overall 60 s and 10 MB budget across a paginated fetch | Per-request limits alone allow a 5 minute fetch | R8 |
| 3 | "Reach internal services" covers IPv4 private ranges only, not IPv6 ULA | Cloud metadata address inside the ULA range | R8 |
| 4 | Caps of 200 columns and 2,000 characters per cell | Bound stored and delivered size | R5 |
| 5 | Publishing, takeover, accepting ownership and Google linking require an app session, not an API key | Delegation of a personal Google account | R13 |
| 6 | Admin takeover does not edit the document; the binding records the new author | Admin may not have access to the document | R14 |
| 7 | Admins see spreadsheet id and range in "Needs a new owner" | They must know what they are publishing | R14 |
| 8 | Data tables in templates and revisions show configuration only | No collection or current content to authorize against | R15 |
| 9 | Per-workspace rollout by environment allowlist | No feature-flag mechanism exists | R18 |
| 10 | `spreadsheets.readonly` scope rather than `drive.file` with Picker | Matches "paste a link" UX; broader grant | R13 |

The ten deviations from the PRD listed in the spec are carried into this plan unchanged and still await confirmation from Product, Engineering and Security.
