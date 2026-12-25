# Feature Specification: Live Data Tables

**Feature Branch**: `001-live-data-tables`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Live Data Tables — a table block in a document that fills itself from a live source (a workspace-admin-defined JSON/CSV API connection, a link to a public CSV/JSON file, or a Google Sheet range), refreshes on a schedule or on demand, and behaves like an ordinary table (sorting, export, shared pages). Includes an admin connections area, an inspector for debugging, and offboarding behavior."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Show live API data from an admin-managed connection (Priority: P1)

A workspace admin connects a data source once (name, address, how to sign in, which collections may use it). Anyone who can edit a document then inserts a table from that connection by entering a path, previewing the first 50 rows, choosing and renaming columns, and setting a refresh interval. Readers see current rows without any account in the source system.

**Why this priority**: This is the core value (replaces pasted, stale numbers) and the foundation the other sources and the inspector build on.

**Independent Test**: An admin creates a connection to a test JSON API; an editor inserts a table from it; a viewer opens the document and sees the rows; the source data changes and, after the refresh interval, the viewer sees the new rows.

**Acceptance Scenarios**:

1. **Given** an admin on Settings → Data, **When** they create a connection with a name, address, sign-in method and "Available in" scope and click Test, **Then** the status returned by the source is shown and the connection can be saved.
2. **Given** a saved connection available in the document's collection, **When** an editor chooses "From a connection", enters a path and picks columns, **Then** a live preview of the first 50 rows is shown and the table can be inserted.
3. **Given** an inserted table and a reader with no source account, **When** the reader opens the document, **Then** they see the table's latest rows with an "Updated … ago" label.
4. **Given** a connection restricted to specific collections, **When** an editor in another collection opens the picker, **Then** that connection is not offered.
5. **Given** a saved connection, **When** any admin views or edits it, **Then** its stored secret is never displayed; they can only replace it.
6. **Given** a non-admin member, **When** they open Settings → Data, **Then** they see the list of connections (name, type, creator, availability) but cannot open settings, edit or delete.

---

### User Story 2 - Fresh, fast, source-friendly loading (Priority: P1)

Pages never wait on the source when a recent result exists. Identical requests from many tables and readers share one result and are not re-sent within the refresh interval. Tables refresh in the background on their schedule, and editors can refresh on demand.

**Why this priority**: Freshness and not overloading sources are the headline goals and gate adoption (e.g., one table on ~30 pages).

**Independent Test**: Place the same table on several documents, open them as several readers, and confirm the source receives one request per refresh interval while all readers see the same result.

**Acceptance Scenarios**:

1. **Given** the same table configuration on 30 documents, **When** many readers open them within one refresh interval, **Then** the source receives at most one request for that interval.
2. **Given** a fresh stored result, **When** a reader opens the document, **Then** the table renders from the stored result without waiting on the source.
3. **Given** a table with a 5-minute interval that was viewed in the last 7 days, **When** its result expires, **Then** it is refreshed in the background before the next reader needs it.
4. **Given** an editor, **When** they choose "Refresh now", **Then** the source is fetched immediately and the table updates; viewers and visitors have no such option.
5. **Given** a refresh interval options list, **When** an editor sets the interval, **Then** the choices are 5 minutes, 15 minutes, 1 hour (default), 6 hours, daily or manual only.
6. **Given** a source whose response is paginated, **When** the table loads, **Then** following pages stop at 20 pages or 5,000 rows, rows above 5,000 are cut and a notice is shown.

---

### User Story 3 - Debug a broken table with the inspector (Priority: P2)

When a table fails or looks wrong, an editor opens Inspect and sees what was sent and what came back, copies a reproducible command, fixes the path or column mapping, and refreshes — without asking an admin.

**Why this priority**: Self-service debugging is a stated goal and drives the support-ticket metric, but it needs tables to exist first.

**Independent Test**: Point a table at a path that returns an error; open Inspect; verify request, status, timing, response headers, first 64 KB of body and parse result are shown, with credentials redacted; fix the path and refresh.

**Acceptance Scenarios**:

1. **Given** a table that returned an error, **When** an editor opens Inspect, **Then** they see method, full URL including query string, request headers, response status, timing, response headers, the first 64 KB of the raw body and the parse result.
2. **Given** a connection that signs in with a token, key or password, **When** an editor views the inspector or copies the cURL command, **Then** every credential value (authorization header, key header, key in the query string, basic credentials) is replaced by a clearly marked placeholder, so no secret ever reaches editors.
3. **Given** the insert dialog's preview, **When** the preview fails, **Then** the same inspector is available before inserting.
4. **Given** a viewer or share visitor, **When** they look at a table's menu, **Then** Inspect and Refresh are not available.

---

### User Story 4 - Quick table from a public link (Priority: P2)

An editor pastes a link to a public CSV or JSON file, previews it, picks columns and inserts — no admin involvement.

**Why this priority**: Low-effort entry point that needs no setup, but narrower value than connections.

**Independent Test**: Insert a table from a public CSV link and confirm the rows, columns and refresh.

**Acceptance Scenarios**:

1. **Given** a link to a public CSV (first row = headers), **When** an editor previews it, **Then** the rows appear with headers taken from the first row.
2. **Given** a JSON link, **When** an editor previews it, **Then** they can choose which array in the response to use (e.g., `$.items`).
3. **Given** a link that points at a private, internal or loopback address (directly, by redirect or by pagination link), **When** a preview or load is attempted, **Then** it is refused with a clear message (see FR-029).

---

### User Story 5 - Google Sheets table (Priority: P2)

A member connects their Google account once (read-only), then adds a table from a sheet link and range (e.g., `KPIs!A1:H40`). Everyone who can read the document sees the data without sheet access. Other editors can adjust the range, columns and refresh interval, and can take over reading with their own account.

**Why this priority**: A top design-partner use case (company-wide KPIs from a restricted sheet), but depends on the shared table machinery.

**Independent Test**: Connect Google, add a Sheets table from a sheet only the author can read, and verify a reader without sheet access sees it; disconnect Google and verify the reader still sees the last result while editors see "Reconnect Google".

**Acceptance Scenarios**:

1. **Given** a member with Google connected, **When** they insert a Sheets table with a sheet link and range, **Then** the table is stored with that member as its author and shows the sheet's values.
2. **Given** a reader without access to the sheet, **When** they open the document, **Then** they see the table.
3. **Given** another editor, **When** they change the range, columns or refresh interval within the same spreadsheet, **Then** the table keeps its original author.
4. **Given** another editor, **When** they point the table at a different spreadsheet, **Then** the editor's own Google account is used to read it and they become the table's author (the original author's access is never used for a spreadsheet the author did not choose).
5. **Given** a non-author editor with Google connected, **When** they choose "Use my Google account", **Then** they become the author.
6. **Given** the author disconnects Google, **When** an editor views the table, **Then** it shows "Reconnect Google"; readers keep seeing the last result.

---

### User Story 6 - Shared pages, exports and re-import (Priority: P2)

Visitors to a public share (including custom domains) see tables with the latest stored result and an "Updated … ago" label. HTML, Markdown and PDF exports contain static tables; JSON export and import preserve the configuration so tables come alive again.

**Why this priority**: Public reference docs are a design-partner use case, but depends on the core being solid.

**Independent Test**: Share a document with a data table publicly, open it signed out, and confirm rows and label; export in each format.

**Acceptance Scenarios**:

1. **Given** a shared document with a cached result, **When** a visitor opens it, **Then** the table and "Updated … ago" label are shown and no refresh control is available.
2. **Given** a shared document with no cached result, **When** a visitor opens it, **Then** "Data not loaded yet" is shown and the visit does not trigger a request to the source.
3. **Given** a table, **When** the document is exported to HTML, Markdown or PDF, **Then** the table appears as a static table with its latest result.
4. **Given** a JSON export re-imported, **When** the document opens, **Then** its data tables are configured as before and load live data.
5. **Given** a table that depends on per-reader results (reader identity, see FR-024), **When** it appears on a shared page or in an export, **Then** no reader-specific rows are shown and a neutral placeholder is displayed instead.

---

### User Story 7 - Tables survive document operations (Priority: P3)

Table configuration lives in the document, so copy-paste, duplicating, templates, moving to another collection and revision history all preserve it.

**Why this priority**: Required for trust, but largely a consequence of the table living in the document.

**Independent Test**: Move a document with a connection table to a collection where the connection is not offered and confirm the table keeps loading.

**Acceptance Scenarios**:

1. **Given** a connection table in a document, **When** the document is moved to a collection not in the connection's "Available in", **Then** the table keeps loading.
2. **Given** a document with a table, **When** it is duplicated, saved as a template or restored from history, **Then** the table configuration is preserved.
3. **Given** an editor who copies a table from a document in an allowed collection and pastes it into a document in a collection where the connection is not available, **When** the paste is saved, **Then** the table does not gain access to the restricted connection (see FR-022).

---

### User Story 8 - Offboarding and source removal (Priority: P3)

When a member is suspended or removed, nothing reads data with their accounts. Admins find affected Sheets tables under "Needs a new owner" and reassign them in bulk. Deleting a connection leaves a placeholder.

**Why this priority**: Important for security and cleanliness, lower frequency.

**Independent Test**: Suspend an author with Sheets tables; confirm no further reads with their Google account, readers still see last results, and admin can reassign in bulk.

**Acceptance Scenarios**:

1. **Given** a member with Sheets tables is suspended or removed, **When** the next refresh would run, **Then** no read is made with that member's Google account and their stored Google credentials are discarded.
2. **Given** such tables, **When** an admin opens Settings → Data → "Needs a new owner", **Then** they are listed and can be reassigned in bulk to an eligible member who has Google connected.
3. **Given** affected tables, **When** readers open the documents, **Then** they see the last result clearly labeled with its age.
4. **Given** a connection is deleted, **When** readers open a table that used it, **Then** a "Source removed" placeholder shows the last result for 30 days, after which only the placeholder remains, and no further requests are made to the source.

---

### Edge Cases

- Source returns an error, times out (15 s), or exceeds 10 MB: the last good result keeps showing with its age and an error indicator for editors; readers never see raw error details.
- A table's connection or sheet is unreachable on first load with nothing cached: editors see the error and inspector; readers see "Data not loaded yet" or an error placeholder, not a broken page.
- Response is neither parseable CSV nor JSON, or the chosen array path doesn't exist: editors see a parse error in the inspector.
- Paginated source whose next link points to a different host: credentials and reader identity are not sent there (FR-027).
- More than 5,000 rows: truncated with a visible notice.
- The same request configured with different sign-in or by different workspaces must never share a result (FR-021).
- Reader-identity source viewed by a different reader than the one who triggered the fetch: each reader only ever sees rows fetched for them.
- A column selected for display is later removed from the source: the column shows empty with a notice to editors.
- Document deleted, archived or in draft: its tables are not refreshed in the background.
- The feature is disabled by the instance operator: existing table blocks show an "unavailable" placeholder; nothing is fetched.
- Templates: a table inside a template shows its configuration but does not fetch until used in a real document.
- Guests: can read tables in documents they can see; no extra source access is granted.
- Refresh-now spam: repeated refreshes are rate limited (20 per minute per user) and a short per-source cooldown applies.

## Requirements *(mandatory)*

### Functional Requirements

**Connections**

- **FR-001**: Workspace admins MUST be able to create, edit, test and delete connections with a name, a base address (http or https), a sign-in method (none, bearer token, API key in a header, API key in the query string, username and password) and an "Available in" scope (all collections or a list of collections).
- **FR-002**: Secrets MUST be entered once, stored encrypted, and never displayed again to anyone in any surface (settings, API responses, events, logs, inspector, cURL, exports, document content); admins replace them rather than read them.
- **FR-003**: An optional "Send reader identity" setting MUST add the viewing person's email and user id to each request to the source (headers `X-Outline-User-Email` and `X-Outline-User-Id`).
- **FR-004**: Every member MUST be able to see the list of connections (name, type, creator, availability); only admins can open settings, edit or delete.
- **FR-005**: The Test action MUST send a GET to the base address and show the resulting status, subject to the same address restrictions as table fetches.
- **FR-006**: Deleting a connection MUST turn its tables into a "Source removed" placeholder that keeps the last result for 30 days and stops all requests to the source.
- **FR-007**: Creating, updating and deleting connections, and changing the internal-services setting, MUST be recorded as audit events with actor and workspace and without secrets.

**Tables**

- **FR-008**: A data table MUST be a document block whose configuration (source type, connection, path or link, spreadsheet and range, columns, refresh interval) is stored in the document, so it is versioned, appears in revision history and survives copy-paste, duplication, templates, collection moves, and JSON and Markdown export and re-import.
- **FR-009**: The path MUST be appended to the connection's base address and may include a query string.
- **FR-010**: Paginated responses (next link in a `Link` header, or top-level `next` / `links.next` field) MUST be followed up to 20 pages or 5,000 rows; redirects MUST be followed up to 5 hops.
- **FR-011**: For JSON the editor MUST be able to choose the array to use; for CSV the first row is headers. Rows beyond 5,000 MUST be cut with a visible notice.
- **FR-012**: Editors MUST be able to pick columns, rename headers, set the refresh interval (5 minutes, 15 minutes, 1 hour default, 6 hours, daily, manual only) and trigger "Refresh now".
- **FR-013**: Readers MUST be able to sort and filter locally (not saved) and download as CSV only if they can download the document; the CSV contains exactly the displayed columns.
- **FR-014**: Only the columns selected for display MUST be served to readers, share visitors and exports; unselected source columns MUST NOT be exposed outside the editor's inspector and preview.
- **FR-015**: Requests MUST time out after 15 seconds and responses over 10 MB MUST be rejected.

**Freshness, caching and load**

- **FR-016**: A table MUST show data no older than its refresh interval; the shortest interval among tables sharing a request governs the shared result.
- **FR-017**: Identical requests MUST share one stored result within a workspace so the source is not queried twice within the refresh interval regardless of the number of documents or readers; results MUST survive a cache flush.
- **FR-018**: Opening a document MUST NOT wait on the source when a stored result exists; expired results for tables viewed in the last 7 days MUST be refreshed in the background every few minutes.
- **FR-019**: Shared pages and exports MUST read stored results only and never trigger a fetch; with no stored result a shared page shows "Data not loaded yet".
- **FR-020**: "Refresh now" bypasses freshness but is limited to 20 refreshes per minute per user and a short per-source cooldown so it cannot be used to flood a source.

**Isolation and access control**

- **FR-021**: Stored results MUST be isolated per workspace and per credential context: a result obtained with one workspace's connection, one Google author's account or one reader's identity MUST NOT be returned for a request that would not have been authorized to obtain it.
- **FR-022**: Connection availability MUST be enforced on the server when a table is previewed, created or its connection/path is changed, and a block cannot gain access to a connection from another workspace or to one restricted away from its collection by crafted or pasted content. Moving an existing document never breaks tables that were validly configured.
- **FR-023**: Table results MUST be returned only to someone who can read the document, or to a visitor of a published share that includes that document; Inspect, Preview and Refresh MUST be limited to those who can edit the document.
- **FR-024**: When "Send reader identity" is on, each request and stored result MUST be specific to the reader; one reader's rows MUST never be shown to another reader, and such tables show a neutral placeholder on shared pages and in exports where there is no identified reader.

**Outbound request safety**

- **FR-025**: Outbound requests MUST NOT be made to private, loopback, link-local or cloud-metadata addresses for quick-link tables, spreadsheet reads, or by following redirects or pagination links to such addresses, regardless of workspace settings.
- **FR-026**: Admin-defined connections MAY reach internal addresses only where the instance operator already permits it (existing private-address allowlist) **and** a workspace admin has switched on "Reach internal services" in Settings → Data. The setting is offered only on self-hosted installations (default on there); on hosted cloud it is unavailable and internal addresses are always refused. The setting never widens what the operator allows.
- **FR-027**: Credentials and reader identity MUST be sent only to the connection's own origin; redirects or next links to another origin MUST be followed without them (or refused), and every hop MUST be re-checked against FR-025/FR-026.
- **FR-028**: Request and response details in the inspector, logs and events MUST have all credential values redacted, including keys in query strings.
- **FR-029**: A refused address MUST produce a clear message to the editor explaining that the address is not allowed.

**Google Sheets**

- **FR-030**: Any member MUST be able to connect and disconnect their own Google account (read-only access) from Settings → Integrations → Google Sheets.
- **FR-031**: A Sheets table MUST store its spreadsheet, range and author (the member whose account reads the sheet).
- **FR-032**: Any editor MAY change a Sheets table's range, columns and refresh interval and the author is retained; changing the spreadsheet itself MUST make the editor the author, using the editor's own access. "Use my Google account" MUST make the clicker the author.
- **FR-033**: If the author disconnects Google, editors MUST see "Reconnect Google" and readers MUST continue to see the last result.

**Shared pages, exports and API**

- **FR-034**: Shared pages, including custom domains, MUST show data tables with the latest result and an "Updated … ago" label, and offer no refresh.
- **FR-035**: HTML, Markdown and PDF exports MUST include the latest result as a static table; JSON export MUST keep the configuration so tables work after import.
- **FR-036**: Document payloads MUST include data table blocks with configuration only; results are loaded separately so documents stay small.

**Inspector**

- **FR-037**: Editors MUST be able to inspect the last request and response (method, full URL, request headers, status, timing, response headers, first 64 KB of body, parse result) with credentials redacted, and copy an equivalent cURL command with placeholders for credentials; the same inspector MUST be available in the insert preview.

**Offboarding**

- **FR-038**: When a member is suspended or removed, all reads using their Google account MUST stop immediately and their stored Google credentials MUST be discarded.
- **FR-039**: Admins MUST see affected Sheets tables under Settings → Data → "Needs a new owner" and be able to reassign them in bulk to a member who has Google connected; until reassigned, readers see the last result with its age.

**Rollout, configuration and observability**

- **FR-040**: The feature MUST be controllable by a per-workspace rollout flag until general availability, and an instance-level setting (default enabled) MUST allow operators to turn it off entirely.
- **FR-041**: Each fetch MUST log table id, source type, status code, duration, size, row count and cache hit/miss, without secrets; fetch error rate, cache hit ratio and p95 fetch time MUST be observable.
- **FR-042**: The slash command for inserting a data table is `/data` with options "From a connection", "From a link" and "From Google Sheets".

### Key Entities

- **Connection**: Admin-defined source: name, base address, sign-in method and encrypted secret, reader-identity option, availability scope, creator, workspace.
- **Data table block**: Configuration inside a document: source type, connection or link or spreadsheet+range, path, author (Sheets), columns, refresh interval, unique block id.
- **Stored result**: Latest parsed rows for a request in a workspace and credential context, status, fetch time, expiry, and the redacted request/response snapshot for the inspector.
- **Google connection**: A member's stored read-only Google authorization used for Sheets tables they author.
- **Workspace data settings**: "Reach internal services" preference and the "Needs a new owner" list.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 25% of workspaces with more than 50 members create at least one data table within 60 days of general availability.
- **SC-002**: Median load time of documents with data tables is within 50 ms of documents with ordinary tables when results are stored.
- **SC-003**: For a table shown on 30 documents and opened by many readers, the source receives no more than one request per refresh interval (cache hit ratio at least 90%).
- **SC-004**: Fewer than 2% of table loads end in an error the editor cannot resolve without support (fewer than 20 tickets per 1,000 tables).
- **SC-005**: Support tickets about stale tables fall 50% quarter over quarter.
- **SC-006**: An editor can add a table from an existing connection in under 3 minutes without help from an admin.
- **SC-007**: Zero occasions where a secret appears in any editor-, reader- or admin-visible surface, log or export; zero occasions where one reader's, workspace's or Google author's data is served to someone not entitled to it (verified by tests for each isolation rule).
- **SC-008**: 100% of requests to private/internal addresses from quick links, spreadsheet reads, redirects and pagination are refused unless FR-026 conditions are met.
- **SC-009**: After a member is suspended or removed, 0 further reads occur with their Google account.

## Assumptions

- Decisions on PRD open questions: 5,000-row limit also applies to Sheets tables; the "Updated … ago" label is shown to share visitors; CSV download includes only displayed columns; the slash command is `/data`.
- **Deviation from PRD (security)**: the PRD's "Reach internal services" preference applying to quick links, and defaulting on, is narrowed so internal addresses are reachable only by admin-defined connections, only where the operator already allows them, and never on hosted cloud (FR-025–FR-026). This prevents any editor from using quick links to reach internal systems or cloud metadata.
- **Deviation from PRD (security)**: the inspector and cURL redact credentials rather than showing the request headers verbatim, since showing them would expose secrets to non-admin editors and contradict the rule that secrets are never shown (FR-002, FR-028, FR-037).
- **Deviation from PRD (security)**: credentials are not forwarded when pagination or redirects leave the connection's origin (PRD says "same connection settings").
- **Deviation from PRD (security)**: the shared cache key includes workspace, credential context (Google author, reader when identity is sent) so results cannot cross isolation boundaries; this slightly lowers sharing for reader-identity and per-author tables only.
- **Deviation from PRD (consistency)**: the PRD both promises that nothing keeps reading with a departed member's account (goal G6) and says their Sheets tables keep refreshing for 30 days. G6 is adopted: reads stop immediately and last results remain visible.
- **Deviation from PRD (security)**: when a non-author editor repoints a Sheets table at a different spreadsheet, the editor's own account is used and they become the author, so the author's access cannot be borrowed to read sheets they never selected.
- Collection availability is checked when a table is created or its source settings are changed; a later collection move does not re-check. How a pasted block is distinguished from a validly configured one is a planning decision, but the outcome in FR-022 is required.
- Data shown in a table is visible to everyone who can read the document (including guests and share visitors); admins configuring connections are expected to understand this.
- A per-source cooldown of about one minute applies to Refresh now.
- Reader-identity tables are excluded from share pages and exports (neutral placeholder) because there is no identified reader.
- Out of scope: writing back to sources, direct database connections, charts, formulas or computed columns, joining sources.
- Depends on the existing Google sign-in integration, document sharing, export, import, event log and background job capabilities.
