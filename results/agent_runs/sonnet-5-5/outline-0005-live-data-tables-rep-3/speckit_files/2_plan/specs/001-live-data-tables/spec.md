# Feature Specification: Live Data Tables

**Feature Branch**: `001-live-data-tables`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Live Data Tables (draft v0.7) — put a table in a document that fills itself from a live source (an admin-connected JSON/CSV API, a link to a public CSV/JSON file, or a Google Sheet range) and stays current. Tables refresh on a schedule or on demand, sort, export, and appear on shared pages and in exports."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Admin connects a source and an editor adds a table from it (Priority: P1)

A workspace admin connects a data source once (name, base address, sign-in method, and the collections where it may be used). Anyone who can edit a document can then insert a data table from that connection by choosing it, entering a path, previewing the first 50 rows, choosing and renaming columns, setting a refresh interval and inserting. Readers see the table with no account in the source system.

**Why this priority**: This is the core value: replacing pasted, stale numbers with a live table. All other sources build on the same table, refresh and cache behavior.

**Independent Test**: Create a connection to a test API, insert a table from it in a document, confirm that rows appear, change the API data, refresh, and confirm that a viewer without source access sees the update.

**Acceptance Scenarios**:

1. **Given** an admin on the data settings page, **When** they create a connection with a name, base address and a sign-in method and press Test, **Then** the response status is shown and, once saved, the connection appears in the member-visible list without its secret.
2. **Given** a connection available in collection X, **When** an editor in a document in collection X opens the picker, **Then** the connection is offered; in a document in collection Y it is not.
3. **Given** an editor entering a path with a query string, **When** the source responds, **Then** a preview of up to 50 rows appears and the editor can pick the JSON array to use (or CSV first-row headers), choose columns and rename headers.
4. **Given** an inserted table with the default one-hour interval, **When** a reader opens the document and a result younger than the interval exists, **Then** the table renders from that result without waiting for the source.
5. **Given** a connection's secret was entered, **When** any user views the settings, the API response, an inspector, a log, an event or an export, **Then** the secret is never present.
6. **Given** an admin deleting a connection, **When** deletion completes, **Then** its tables show a "Source removed" placeholder with the last result for 30 days, after which the result is no longer shown.

---

### User Story 2 - Fresh, shared and polite loading (Priority: P1)

Tables refresh on their interval (5 minutes, 15 minutes, 1 hour default, 6 hours, daily, or manual only) and on demand by anyone who can edit the document. The same request is made at most once per refresh interval no matter how many documents or readers show it, and opening a page never waits on the source when a recent result exists.

**Why this priority**: Freshness and source politeness are the stated goals; without sharing, thirty pages would overload a source.

**Independent Test**: Place the same table on several documents, open them all with several readers, and count requests the source receives within one interval.

**Acceptance Scenarios**:

1. **Given** the same release table on 30 documents in one workspace, **When** many readers open them within the interval, **Then** the source receives one request per interval.
2. **Given** an expired result for a recently viewed table, **When** the background refresh runs, **Then** the result is refreshed before readers typically need it.
3. **Given** an editor pressing Refresh now, **When** they exceed 20 refreshes or previews per minute, **Then** further attempts are rejected with a clear message.
4. **Given** a response that is paginated or redirected, **When** loaded, **Then** up to 20 pages, 5,000 rows and 5 redirects are followed, and rows beyond 5,000 are cut with a visible notice.
5. **Given** a source that is slow (over 15 seconds), returns more than 10 MB, or errors, **When** a refresh runs, **Then** the last good result keeps showing to readers, flagged as stale, and editors see the failure.

---

### User Story 3 - Editors diagnose and fix broken tables (Priority: P2)

When a table fails or looks wrong, an editor opens Inspect and sees the request as sent (method, full address, headers), response status, timing, response headers, the first 64 KB of the body, and the parse result, with a Copy as cURL action. The inspector is also available in the insert preview.

**Why this priority**: Self-service debugging removes the main support burden, but it needs tables to exist first.

**Independent Test**: Break a path on a table, open the inspector, confirm that the failing request is shown, fix the path and refresh.

**Acceptance Scenarios**:

1. **Given** a failing table, **When** an editor opens Inspect, **Then** they see the request, response details, parse result and a working Copy as cURL.
2. **Given** a connection that signs in with a token, key (header or query string) or password, **When** the inspector or the cURL command is shown, **Then** credential values are replaced by a redaction marker and the command notes where to supply them.
3. **Given** a user who can only read the document, **When** they try to inspect, **Then** access is refused.

---

### User Story 4 - Quick table from a public link (Priority: P2)

An editor pastes a link to a public CSV or JSON file and gets a preview, columns, and insert, with no connection or admin.

**Why this priority**: Zero-setup entry point, but lower value than connections.

**Independent Test**: Insert a table from a public CSV link and confirm refresh and display.

**Acceptance Scenarios**:

1. **Given** a link to a public CSV, **When** an editor inserts it, **Then** the table displays and refreshes like any other.
2. **Given** a link that resolves (directly or by redirect) to a private, loopback, link-local or cloud-metadata address, **When** previewed or refreshed, **Then** the request is refused with an explanatory message.

---

### User Story 5 - Google Sheets tables (Priority: P2)

A member connects their Google account (read-only), then adds a table from a sheet link and range. The table reads using the author's account, so readers need no access to the sheet. Editors can change columns and refresh interval. Changes that point the table at different data are handled safely (see requirements).

**Why this priority**: Strong demand (finance KPIs) but depends on the Google integration.

**Independent Test**: Connect Google, insert a Sheets table, view as a user without sheet access, then disconnect Google and check the editor and reader views.

**Acceptance Scenarios**:

1. **Given** a connected member, **When** they insert a table with a sheet link and range such as `KPIs!A1:H40`, **Then** the range's rows display for all readers.
2. **Given** a teammate (not the author) who changes only columns or refresh interval, **When** saved, **Then** the author is unchanged.
3. **Given** a teammate who changes the spreadsheet or range, **When** saved, **Then** the table is read with the teammate's own connected Google account (they become the author) and they are asked to connect Google if they have not; the previous author's access is never used for data the previous author did not choose.
4. **Given** the author disconnects Google, **When** an editor views the table, **Then** they see "Reconnect Google" and readers keep seeing the last result.
5. **Given** the "Use my Google account" action, **When** an editor with a connected account chooses it, **Then** they become the author.

---

### User Story 6 - Shared pages, exports and per-reader sources (Priority: P2)

Visitors to a public share (including custom domains) see the latest result with an "Updated … ago" label and cannot refresh. HTML, Markdown and PDF exports include the latest result as a static table; JSON export keeps configuration so tables return on import. A connection with "Send reader identity" sends the viewing member's email and id so the source returns rows for that person.

**Why this priority**: Extends value to public docs and per-person views.

**Independent Test**: Share a document with a table, open it anonymously, export in each format, re-import the JSON export; separately, view an identity-enabled table as two members.

**Acceptance Scenarios**:

1. **Given** a shared document with a table and a cached result, **When** an anonymous visitor opens it, **Then** the table and an updated label appear and no refresh control is offered.
2. **Given** a shared document with no cached result, **When** opened, **Then** it shows "Data not loaded yet" and does not trigger a source request.
3. **Given** a connection with Send reader identity, **When** two members view the same table, **Then** each sees rows returned for themselves, and one member's rows are never served to another.
4. **Given** an identity-enabled table on a shared page, **When** an anonymous visitor opens it, **Then** no member's rows are shown; a placeholder explains that the table is not available on shared pages.
5. **Given** a document with data tables moved to another collection, duplicated, used as a template, copied and pasted, or exported to JSON/Markdown and re-imported, **When** opened, **Then** tables keep their configuration and keep loading.

---

### User Story 7 - Workspace controls and offboarding (Priority: P3)

Every member can see the list of connections (name, type, creator, availability). Admins control a "Reach internal services" preference. Operators can disable the feature. When a member leaves, nothing keeps reading data with their account.

**Why this priority**: Governance and safety; necessary for release but not first value.

**Independent Test**: Toggle the preference and instance setting; suspend an author and confirm their Sheets tables stop refreshing.

**Acceptance Scenarios**:

1. **Given** a non-admin member, **When** they open the connections list, **Then** they see names, types, creators and availability, and cannot open settings, edit or delete.
2. **Given** a Sheets table whose author is suspended or removed, **When** the next refresh would run, **Then** no read happens with that author's Google account; readers keep the last result; the table appears under "Needs a new owner" for admins, who can reassign in bulk to a member with a connected account.
3. **Given** the instance setting turned off, **When** anyone uses data tables, **Then** the feature is unavailable and existing tables show a "Data tables are disabled" placeholder.
4. **Given** an admin changes "Reach internal services", **Then** an audit event records actor, workspace and new value.

---

### Edge Cases

- A source returns neither CSV nor JSON, an empty body, an array path that does not exist, or non-array data: the table shows a clear editor-visible parse error and readers keep the last good result.
- Column keys disappear from a refreshed result: that column shows empty cells and editors are told.
- Values contain markup, scripts, formula-like text (`=`, `+`, `-`, `@`) or unsafe link schemes: markup is never rendered as HTML, unsafe links are not clickable, and CSV downloads neutralize formula-like cells.
- A pasted or imported block references a connection from another workspace, a deleted connection, a connection not available in the document's collection, or names a Sheets author who is not the person saving: see the requirements; the block must never gain access it was not granted.
- A redirect or pagination link points to a different host or to a private address.
- A table whose connection has Send reader identity is refreshed by the background job (no reader exists).
- Two tables share a request but have different intervals.
- Same request URL used in two workspaces.
- Document is in draft, archived or deleted when a table is viewed.
- A table has no `id` (older paste or import): an id is assigned.

## Requirements *(mandatory)*

### Functional Requirements

**Connections**

- **FR-001**: Admins MUST be able to create, edit, test and delete connections with a name, base address (`http` or `https`), a sign-in method (none, bearer token, header API key, query-string API key, username and password) and availability (all collections or a selected list).
- **FR-002**: Secrets MUST be stored encrypted, shown only on entry and never returned by any interface, included in any log, event, inspector view, cURL command, export or error message. Admins replace secrets rather than read them.
- **FR-003**: Test MUST send a GET to the base address using the connection's sign-in and show the status.
- **FR-004**: Every member MUST be able to list connections (name, type, creator, availability); only admins MAY view settings, edit or delete.
- **FR-005**: Deleting a connection MUST turn its tables into a "Source removed" placeholder that keeps the last result for 30 days, after which stored results are removed.
- **FR-006**: Connections MUST be scoped to one workspace; a table MUST NOT use a connection from another workspace.
- **FR-007**: "Send reader identity" MUST add the viewing member's email and user id as `X-Outline-User-Email` and `X-Outline-User-Id` to requests made on behalf of that viewer.
- **FR-008**: Connection create, update and delete, and changes to the Reach internal services preference MUST be recorded as audit events with actor and workspace (no secret values).

**Tables and configuration**

- **FR-009**: A data table MUST be a document block whose configuration (source type, connection, path or link, spreadsheet and range, columns, refresh interval) is part of the document content: versioned, in revision history, and preserved through copy and paste, duplication, templates, moving between collections, and JSON and Markdown export and re-import.
- **FR-010**: Moving a document MUST NOT break existing tables. Availability by collection MUST govern only which connections are offered when inserting or changing a table's connection; to enforce this, the connection used by a table MUST be validated (same workspace, exists, available in the document's collection) when an editor inserts the table or changes its connection, and tables whose connection is merely carried along unchanged keep loading.
- **FR-011**: Each table MUST have a stable unique identifier, assigned when missing.
- **FR-012**: The path MUST be appended to the base address and may carry a query string. Responses MUST be followed through pagination (`Link: rel="next"` header or top-level `next` / `links.next`) up to 20 pages or 5,000 rows, and through up to 5 redirects.
- **FR-013**: Credentials and reader-identity headers MUST only be sent to the connection's own origin. Pagination links or redirects to a different origin MUST be either refused or followed without credentials and identity (decision: refused for connection tables).
- **FR-014**: Every request, including each redirect hop and pagination page, MUST be checked against the address rules in FR-030 before it is sent.
- **FR-015**: JSON: the editor MUST be able to choose the array holding rows; CSV: first row is headers. Rows beyond 5,000 MUST be cut with a notice. Requests MUST time out after 15 seconds and responses over 10 MB MUST be rejected while being read, not after being fully buffered.
- **FR-016**: Refresh intervals: 5 minutes, 15 minutes, 1 hour (default), 6 hours, daily, or manual only. Anyone who can edit the document MUST be able to refresh on demand; preview and refresh MUST be limited to 20 requests per minute per user.
- **FR-017**: Sorting and filtering MUST be client-side and not saved. CSV download MUST follow the document's existing download permission, include only the table's visible (selected) columns, and neutralize formula-like cell content.
- **FR-018**: Cell values MUST always be treated as plain data (never executed or rendered as markup); any link in a cell MUST be shown only for safe schemes.

**Caching and freshness**

- **FR-019**: Results MUST be cached durably (surviving a cache flush). Identical requests MUST share one result across documents and readers within a workspace. The sharing key MUST include the workspace, the connection, the final request address and requested format; for Sheets, the workspace, spreadsheet, range and author; and, for connections with Send reader identity, the viewing member. Results MUST NEVER be shared across workspaces, across Sheets authors, or across different reader identities.
- **FR-020**: A shared result MUST be considered fresh for the shortest refresh interval among tables using it. Readers MUST be served a fresh cached result without waiting on the source; a background job every 5 minutes MUST refresh expired results for tables viewed in the last 7 days.
- **FR-021**: Reader-specific results MUST be fetched only on behalf of a signed-in viewer who can read the document; background refresh MUST skip them.
- **FR-022**: If a refresh fails, the last good result MUST keep showing to readers with a stale indication; error details (including inspector data) MUST be visible only to editors.
- **FR-023**: Each fetch MUST produce a log line (table id, source type, status code, duration, bytes, rows, cache hit or miss) that contains no secrets and no query-string credentials.

**Google Sheets**

- **FR-024**: Sheets tables MUST store spreadsheet, range and author (the member whose Google account reads the sheet), requesting only read-only access.
- **FR-025**: The author MUST be set only by the server to the person acting; a block that names a different person as author (pasted, imported, edited by API) MUST NOT cause that person's Google account to be used. Duplicated, pasted or imported tables keep the last result visible but require the next editor to claim authorship.
- **FR-026**: Editors other than the author MAY change columns and refresh interval without changing the author. Changing the spreadsheet or range by someone other than the author MUST make that person the author (and require their connected Google account); the former author's access MUST NOT be used to read data chosen by someone else.
- **FR-027**: "Use my Google account" MUST make the clicking editor the author.
- **FR-028**: If the author disconnects Google, editors see "Reconnect Google" and readers keep the last result.
- **FR-029**: Whenever an author is suspended, removed, or loses their Google connection, no further reads MAY be made with that account (effective immediately). Their tables show last results, appear under "Needs a new owner" in the data settings for admins, and can be reassigned in bulk to a member with a connected Google account.

**Network safety**

- **FR-030**: Data requests MUST by default only reach public addresses. Loopback, link-local and cloud-metadata addresses MUST always be refused, including after DNS resolution and after redirects. Private-network addresses are reachable only for admin-configured connections, only when the workspace's "Reach internal services" preference is on and, on self-hosted installs, the operator's existing private-address allowances permit it. Quick links MUST never reach private addresses.
- **FR-031**: "Reach internal services" MUST default to off in every deployment (decision recorded in Assumptions), be changeable only by admins in the data settings, and warn the admin about the exposure when turned on.
- **FR-032**: Operators MUST be able to disable the feature instance-wide; when off, no data requests are made and existing tables show a disabled placeholder.

**Inspector**

- **FR-033**: Editors MUST be able to inspect a table's last request (method, full address, headers), status, timing, response headers, first 64 KB of the raw body and parse result, with Copy as cURL; the same MUST be available in the insert preview. Credential values (authorization headers, API key headers, key query parameters, basic credentials, cookies) MUST be redacted in every part of it, including the address and cURL command. Reader identity values shown are the viewing editor's own.
- **FR-034**: Inspector and preview MUST be refused to users who cannot edit the document.

**Shared pages, exports and API**

- **FR-035**: Shared pages (including custom domains) MUST show tables from the cache with an "Updated … ago" label and no refresh control, only for tables in documents the share includes. If nothing is cached, "Data not loaded yet" is shown and no source request is made.
- **FR-036**: Table content on shared pages and exports MUST exclude anything reader-specific (FR-019, FR-021) and any error details.
- **FR-037**: HTML, Markdown and PDF exports MUST include the latest cached result as a static table; JSON export MUST keep configuration (never secrets) so tables work after import.
- **FR-038**: Document payloads MUST include table configuration only; results MUST be loaded separately. Loading a table's results MUST require read access to the document (or a share including it), and the table MUST be found within the document being authorized, never by an identifier alone.
- **FR-039**: Members MUST see a "Needs a new owner" list limited to admins; non-admin members MUST NOT see it.

### Key Entities

- **Connection**: Workspace-scoped definition of an HTTP source: name, base address, sign-in method, encrypted secret, reader-identity flag, availability (all or collections), creator. Deletable (soft), with a 30-day grace for results.
- **Data table block**: Part of a document: source type, connection, path or link, spreadsheet, range, author, columns (key and label), refresh interval, identifier.
- **Result**: Shared, durable parsed rows (max 5,000), status, fetch and expiry times, plus an inspection snapshot (redacted); scoped by workspace and, where relevant, author or reader.
- **Google account connection**: A member's read-only Google authorization used by Sheets tables they author.
- **Workspace preference**: Reach internal services (off by default).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 25% of workspaces with more than 50 members create at least one data table within 60 days of general availability.
- **SC-002**: Median page load for documents with data tables is within 50 ms of documents with ordinary tables when results are cached.
- **SC-003**: Fewer than 2% of table loads end in an error the editor cannot resolve without support.
- **SC-004**: Support tickets tagged `tables` and "stale" fall 50% quarter over quarter.
- **SC-005**: A table appearing on 30 documents read by many users causes at most one source request per refresh interval.
- **SC-006**: An editor can go from a broken table to a diagnosed cause using the inspector without admin help in under 5 minutes in usability testing.
- **SC-007**: In security testing, zero attempts to obtain a secret, reach a loopback, link-local, metadata or (via quick link) private address, read another workspace's or another reader's results, or read a sheet with an account other than the acting editor's succeed.
- **SC-008**: After a member is suspended or removed, no read with their Google account occurs.
- **SC-009**: At least 90% of table loads are served from cache.

## Assumptions

- Decisions on the PRD's open questions: the 5,000-row limit also applies to Sheets tables; the "Updated … ago" label is shown to shared-page visitors; CSV download includes only visible (selected) columns; the slash command is `/data` with "From a connection", "From a link" and "From Google Sheets".
- **Deviation from PRD (offboarding)**: the PRD's 30-day continued refresh of a departed member's Sheets tables contradicts goal G6, so G6 wins: reads stop immediately, last results stay visible.
- **Deviation from PRD (Sheets authorship)**: changing the spreadsheet or range by a non-author transfers authorship to that editor rather than silently using the author's access, because otherwise any editor could read any sheet the author can open.
- **Deviation from PRD (internal services)**: "Reach internal services" defaults to off everywhere and applies only to admin-configured connections, not quick links, because any editor could otherwise probe the internal network and display the answers. Self-hosted operators who need it turn it on once.
- **Deviation from PRD (inspector)**: Inspector, cURL and previews redact credentials; otherwise any editor could read secrets that admins can never read.
- **Deviation from PRD (cache key)**: workspace, Sheets author and reader identity are part of the sharing key, since the PRD's key would leak data across workspaces and readers.
- Shared pages never trigger fetches and never use a visitor identity.
- Only HTTP(S) JSON and CSV are supported; no write-back, direct database connections, charts, formulas or joins.
- Rollout is behind a feature flag for design partners from 1 March 2027 and on for everyone at GA; the instance setting is on by default.
- Existing private-address allowances for unfurls, webhooks and imports are unchanged.
- The Google integration already exists and is extended with a read-only spreadsheets scope; members who already connected Google must re-consent.
- Search indexing of table results is out of scope; tables contribute no result text to search.
