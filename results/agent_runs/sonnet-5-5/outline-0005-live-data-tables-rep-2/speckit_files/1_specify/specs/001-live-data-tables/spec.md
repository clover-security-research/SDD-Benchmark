# Feature Specification: Live Data Tables

**Feature Branch**: `001-live-data-tables`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the Live Data Tables PRD (v0.7): tables in a document that fill themselves from a workspace-admin-connected JSON/CSV API, a link to a public CSV/JSON file, or a Google Sheets range; refresh on a schedule or on demand; shown to every reader including shared-page visitors; exportable; with an inspector for editors."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Admin connects a source and an editor adds a live table (Priority: P1)

A workspace admin registers a data source once (name, address, sign-in method, and the collections that may use it). Anyone who can edit a document then inserts a table from that connection by choosing it, entering a path, previewing the first 50 rows, choosing and renaming columns, setting a refresh interval and inserting. The table keeps itself current.

**Why this priority**: This is the core value (replace pasted, stale numbers) and the foundation for every other source type.

**Independent Test**: Create a connection to a test API, insert a table from it in a document, change the data at the source, and confirm the document shows the new data after the refresh interval or an on-demand refresh.

**Acceptance Scenarios**:

1. **Given** an admin on the data settings page, **When** they create a connection with a name, address, sign-in method and availability, test it and save, **Then** the connection appears in the list and its secret is never displayed again.
2. **Given** a connection available in the document's collection, **When** an editor inserts a table from it with a path including a query string, **Then** a live preview of the first 50 rows is shown and the inserted table renders the same data.
3. **Given** a connection not available in the document's collection, **When** an editor opens the picker, **Then** that connection is not offered.
4. **Given** a table with a one-hour interval, **When** a reader opens the page, **Then** they see data no older than one hour without waiting on the source if a recent result exists.
5. **Given** an editor, **When** they choose "Refresh now", **Then** the table is re-fetched and shows the new result and updated time.
6. **Given** a paginated source (next-page header or next-page field), **When** the table loads, **Then** following pages are fetched up to 20 pages or 5,000 rows, and rows beyond 5,000 are cut with a visible notice.
7. **Given** a JSON response, **When** the editor previews it, **Then** they can choose which array in the response supplies the rows; for CSV the first row supplies headers.

---

### User Story 2 - Readers, shared-page visitors and exports see the table without source access (Priority: P1)

Everyone who can read the document (members, viewers, guests) sees the table without any account in the source system. Visitors to a public share (including custom-domain shares) see the latest result with an "Updated … ago" label and cannot refresh. HTML, Markdown and PDF exports contain the latest result as a static table; JSON export keeps the configuration so tables work again after import.

**Why this priority**: Goal G3 and the public-docs use case depend on it; it is what makes the feature valuable beyond editors.

**Independent Test**: Insert a table, then view it as a viewer, a guest and an anonymous share visitor, and export in each format.

**Acceptance Scenarios**:

1. **Given** a document with a data table, **When** a viewer or guest opens it, **Then** the table renders and can be sorted and filtered locally (not saved).
2. **Given** a public share including the document, **When** a visitor opens it, **Then** the table shows the latest cached result and its update time, with no refresh control.
3. **Given** no result has ever been cached, **When** a share visitor opens it, **Then** the table shows "Data not loaded yet".
4. **Given** a reader whose role may download the document, **When** they download the table as CSV, **Then** it is permitted; a reader without download permission cannot.
5. **Given** a document with data tables, **When** exported as HTML, Markdown or PDF, **Then** each table appears as a static table with its latest result; **When** exported as JSON and re-imported, **Then** tables are live again.
6. **Given** a table whose data cannot be refreshed, **When** readers open the page, **Then** they keep seeing the last good result.

---

### User Story 3 - Editors debug their own tables with the inspector (Priority: P2)

An editor opens "Inspect" on a table, or in the insert preview, to see the request Outline sent, the response status, timing, response headers, the first 64 KB of the body and the parse result, and can copy the request as a cURL command, so they can fix the path or column mapping themselves.

**Why this priority**: Goal G5; reduces support load, but depends on tables existing.

**Independent Test**: Break a table's path, open the inspector as an editor who is not an admin, and verify the details shown let them find the problem, without exposing any secret.

**Acceptance Scenarios**:

1. **Given** a failing table, **When** an editor opens the inspector, **Then** they see method, full address with query string, request headers, status, timing, response headers, first 64 KB of body and parse result.
2. **Given** a connection with credentials, **When** a non-admin editor opens the inspector or copies as cURL, **Then** every credential (secret header values, bearer/basic tokens, secret query-string values) is masked, so secrets entered by an admin are never revealed to anyone.
3. **Given** the insert dialog preview, **When** the editor opens the inspector, **Then** the same information is available before inserting.
4. **Given** an editor without edit rights on the document, **When** they try to inspect, **Then** access is denied.

---

### User Story 4 - Quick table from a link to a public file (Priority: P2)

An editor pastes a link to a public CSV or JSON file, previews, picks columns and inserts, with no admin involvement.

**Why this priority**: Zero-setup entry point; limited value on its own compared to authenticated sources.

**Independent Test**: Insert a table from a public CSV link and verify rendering and refresh.

**Acceptance Scenarios**:

1. **Given** a public CSV link, **When** an editor inserts a table from it, **Then** the preview and inserted table show the rows with the first row as headers.
2. **Given** a link that resolves to a private, loopback, link-local or cloud-metadata address and the workspace has not enabled internal access, **When** an editor previews or inserts, **Then** the request is refused with a clear message.

---

### User Story 5 - Google Sheets tables for company-wide numbers (Priority: P2)

A member connects their Google account (read-only) once. In a document an editor adds a table from a sheet link and a range; the table reads the sheet with the Google account of the table's author, so readers need no access to the sheet. Other editors can change range, columns and interval without changing the author; "Use my Google account" transfers authorship to whoever clicks it.

**Why this priority**: Key partner need (finance KPI sheet), but depends on the table and refresh machinery.

**Independent Test**: Connect Google, add a Sheets table, view it as a reader without sheet access, then have another editor change the range.

**Acceptance Scenarios**:

1. **Given** a member with a connected Google account, **When** they add a table from a sheet link and range, **Then** they are recorded as the table's author and readers see the data.
2. **Given** a table authored by member A, **When** editor B changes the range, **Then** the author remains A.
3. **Given** editor B clicks "Use my Google account" and has Google connected, **Then** B becomes the author.
4. **Given** the author disconnects Google, **When** an editor views the table, **Then** they see "Reconnect Google" while readers keep seeing the last result.
5. **Given** an editor changes the sheet link or range, **When** the editor cannot themselves open that spreadsheet with their own Google account, **Then** the change is refused (FR-026), so authorship cannot be used to read sheets the editor has no access to.

---

### User Story 6 - Per-reader rows with reader identity (Priority: P3)

An admin enables "Send reader identity" on a connection so the source receives the viewing person's email and Outline user id and returns personalized rows (for example on-call shifts).

**Why this priority**: Important for one partner, but it constrains caching and sharing, so it is later.

**Independent Test**: Two members view the same table and each sees rows for themselves; neither sees the other's rows through cache.

**Acceptance Scenarios**:

1. **Given** a connection with reader identity on, **When** two different members open the same table, **Then** each sees only the rows the source returned for them.
2. **Given** such a table on a public share or in an export, **When** an anonymous visitor views or the export runs, **Then** no identity is sent, and no personalized result from a signed-in reader is ever shown to anyone else.

---

### User Story 7 - Admin governance, internal access and offboarding (Priority: P3)

Every member can see the list of connections (name, type, creator, availability); only admins open, edit or delete them. Admins control a workspace "Reach internal services" preference. Deleting a connection turns its tables into a "Source removed" placeholder retaining the last result for 30 days. When a member who authored Sheets tables leaves, their tables are listed under "Needs a new owner" for bulk reassignment.

**Why this priority**: Governance and safety; needed for GA but not for the first dogfood.

**Independent Test**: Delete a connection, suspend a Sheets author, toggle the preference, and observe each outcome.

**Acceptance Scenarios**:

1. **Given** a non-admin member, **When** they open the data settings, **Then** they see the list but cannot open, edit or delete a connection.
2. **Given** a connection is deleted, **Then** its tables show "Source removed" with the last result for 30 days, after which the placeholder shows no data.
3. **Given** "Reach internal services" is off, **When** any table or test targets a private address, **Then** it is refused; when on, private addresses are permitted only for that workspace's own tables and tests, except that metadata and link-local addresses stay blocked (FR-016).
4. **Given** a Sheets author is suspended or removed, **Then** their Google access is no longer used for reading data (FR-028), the tables keep their last result, and admins see the affected tables under "Needs a new owner" and can reassign them in bulk.
5. **Given** a document is moved to a collection where the connection is not available, **Then** existing tables keep loading, while the picker no longer offers that connection.

---

### Edge Cases

- Source slow or unreachable: request ends after 15 seconds; the last good result stays visible and the editor sees the error and can inspect.
- Response over 10 MB, non-JSON/CSV content, selected array missing, or empty result: clear error or empty-state message; no partial hidden failure.
- Redirect chains: followed up to 5 hops; a redirect or next-page link to a different host must not carry the connection's credentials or reader identity; every hop is checked against the same internal-address rules as the first request.
- A path that tries to escape the connection's base address (absolute address, `//host`, `@host`, `..` traversal) is rejected.
- A document or table is copied, duplicated, templated or imported: the table keeps its configuration but must receive a fresh table identity so tables in different documents never collide; references to connections or authors the new context cannot use do not grant access (FR-024).
- Table block references a connection from another workspace or one that does not exist: table shows an error, never data.
- Thirty documents showing the same source: the source is requested at most once per refresh interval.
- Different tables sharing the same request but different refresh intervals: the shortest interval governs freshness.
- Table viewed by no one for over 7 days: background refresh stops until viewed again.
- Rate limit on preview and refresh (20 per minute per user) exceeded: friendly message, retry later.
- Feature disabled by the operator: block renders as an unavailable placeholder showing the last result if any, creation entry points are hidden, and no outbound requests are made.
- Column keys vanish from the source: renamed/removed columns are flagged rather than silently shifting data.

## Requirements *(mandatory)*

### Functional Requirements

**Connections**

- **FR-001**: Admins MUST be able to create, edit, test and delete a connection with a name, an `http`/`https` base address, a sign-in method (none, bearer token, header API key, query-string API key, username and password) and availability (all collections or a chosen list).
- **FR-002**: Connection secrets MUST be entered once, stored encrypted, and never returned by any interface (including to admins, audit events and logs); admins replace rather than read them. Leaving the secret blank on edit keeps the existing one.
- **FR-003**: "Test" MUST send a GET request to the base address and show the resulting status, subject to the same internal-address rules as table fetches.
- **FR-004**: Every member MUST see the list of connections (name, type, creator, availability); only admins MAY open settings, edit or delete.
- **FR-005**: Deleting a connection MUST turn its tables into a "Source removed" placeholder that keeps the last result for 30 days, then shows no data.
- **FR-006**: "Send reader identity" MUST add the viewing person's email and Outline user id to requests for that connection, and MUST only be honoured for the signed-in person actually viewing; anonymous share visitors, exports and background refreshes MUST NOT send any identity and MUST NOT display or reuse personalized results (see FR-020).

**Tables**

- **FR-007**: A data table MUST be a document block whose configuration (source type, connection, path or link, spreadsheet and range, columns, refresh interval) is stored in the document, versioned with it, visible in revision history, and preserved through copy-paste, duplication, templates, moving between collections, and JSON/Markdown export and re-import.
- **FR-008**: Moving a document to another collection MUST NOT stop existing tables from loading; availability only controls what the picker offers.
- **FR-009**: A table's path MUST be appended to the connection's base address, MAY include a query string, and MUST NOT be able to address a different host or location outside the base address.
- **FR-010**: Pagination (next-page header or `next` / `links.next` field) MUST be followed up to 20 pages or 5,000 rows, redirects up to 5 hops, using the same sign-in, with the safeguards in FR-017 and FR-018 applied to every hop.
- **FR-011**: JSON responses MUST let the editor pick the array of rows; CSV uses the first row as headers; rows beyond 5,000 MUST be cut with a visible notice.
- **FR-012**: Refresh interval options MUST be 5 minutes, 15 minutes, 1 hour (default), 6 hours, daily, or manual only; editors MUST be able to "Refresh now".
- **FR-013**: Sorting and filtering MUST be client-side and unsaved; CSV download MUST follow the document's existing download permission.
- **FR-014**: Editors MUST be able to pick columns and rename headers; the insert preview shows the first 50 rows.
- **FR-015**: Each fetch MUST time out after 15 seconds and accept at most 10 MB.

**Safety of outbound requests**

- **FR-016**: Outbound requests MUST be refused when the destination (after name resolution, on every redirect and next-page hop) is a private, loopback, link-local or cloud-metadata address unless the workspace's "Reach internal services" preference is on. Even when on, cloud-metadata and link-local addresses MUST remain blocked.
- **FR-017**: Connection credentials and reader identity MUST only be sent to the connection's own base host; they MUST NOT be forwarded to a redirect or next-page destination on a different host (such hops are refused for connection tables).
- **FR-018**: "Reach internal services" MUST be a workspace setting changeable only by admins, recorded as an audit event, defaulting to on for self-hosted installations and off for the hosted cloud service. The instance-wide private-address allow list used by other features remains unchanged and is not widened by this feature.
- **FR-019**: Quick-link tables and Sheets tables MUST be subject to the same address rules; Sheets reads MUST only go to the Google Sheets service.

**Caching and freshness**

- **FR-020**: Results MUST be shared across all documents and readers using the identical request within a workspace, so the source is requested at most once per refresh interval. Cached results MUST be isolated per workspace, and results from connections with reader identity MUST be isolated per viewing person (never shared across people or served to anonymous visitors).
- **FR-021**: A shared result's freshness MUST follow the shortest refresh interval among tables using it. Page opening MUST NOT wait on the source when a recent result exists; a background process MUST refresh expired results for tables viewed in the last 7 days.
- **FR-022**: Shared pages and exports MUST read cached results only and MUST show "Data not loaded yet" on shares when none exist. A share visitor MUST only be able to load tables that are actually in a document included in that share.
- **FR-023**: The "Updated … ago" label MUST show the age of the data being displayed.

**Authorization of table configuration**

- **FR-024**: The server MUST re-validate a table's configuration at fetch and preview time rather than trusting the document content: the referenced connection MUST belong to the document's workspace and MUST NOT be exposed to a table solely because its identifier appears in a pasted, imported or copied block. Connection tables MUST only be inserted or have their connection changed (through the picker) by editors for collections where the connection is available; existing, unchanged tables keep loading (FR-008).
- **FR-025**: Preview, refresh and inspect MUST be limited to people who can edit the document, and preview and refresh MUST be rate limited to 20 per minute per user.

**Google Sheets**

- **FR-026**: Sheets tables MUST store spreadsheet, range and author; any editor MAY change range, link, columns and interval while the author stays unchanged; "Use my Google account" MUST make the clicker the author. An editor MUST NOT be able to point a table at a spreadsheet using someone else's Google account unless that editor can themselves access that spreadsheet with their own Google account (checked when the spreadsheet or range is changed).
- **FR-027**: If the author's Google connection is gone, editors MUST see "Reconnect Google" and readers MUST keep seeing the last result.
- **FR-028**: Offboarding MUST honour goal G6: when a member is suspended or removed, their Google access MUST stop being used for refreshes. The affected tables MUST keep showing their last result and appear under "Needs a new owner" for admins to reassign in bulk.

**Inspector**

- **FR-029**: The inspector (also available in the insert preview) MUST be available to editors and show method, full address, request headers, status, timing, response headers, first 64 KB of the body and parse result, with "Copy as cURL".
- **FR-030**: The inspector and cURL output MUST mask all credentials and MUST NOT include reader identity of anyone other than the viewer; stored request snapshots MUST NOT contain secrets in clear text.

**Exports and payloads**

- **FR-031**: HTML, Markdown and PDF exports MUST include each table's latest cached result as a static table; JSON export MUST keep configuration.
- **FR-032**: Document payloads MUST include data table blocks with configuration but not results, which are loaded separately. Configuration shown to readers MUST NOT include secrets.

**Operations**

- **FR-033**: The feature MUST sit behind a feature flag until general availability and MUST be disable-able entirely by instance operators (default enabled), disabling all outbound fetches.
- **FR-034**: Connection create/update/delete and "Reach internal services" changes MUST be recorded as audit events with actor and workspace. Each fetch MUST log table id, source type, status, duration, bytes, rows and cache hit/miss, without secrets or URLs' query secrets.

### Key Entities

- **Data Connection**: Admin-managed source: name, base address, sign-in method and encrypted secret, send-reader-identity flag, availability (all or list of collections), creator, deletion state.
- **Data Table (document block)**: Configuration within a document: unique table id, source type, connection reference, path or link, spreadsheet and range, author (Sheets), columns (key, label), refresh interval.
- **Data Table Result**: Cached outcome of a distinct request within a workspace (and, where applicable, per viewer): rows (max 5,000), status, request/response snapshot with credentials masked, fetched and expiry times.
- **Workspace Preference "Reach internal services"**: Admin-controlled flag with environment-dependent default.
- **Google Authorization**: A member's read-only Google connection used by tables they author.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 25% of workspaces with more than 50 members create at least one data table within 60 days of general availability.
- **SC-002**: Median page load for documents with data tables is within 50 ms of documents with ordinary tables when a recent result exists.
- **SC-003**: Fewer than 2% of table loads end in an error the editor could not resolve without support.
- **SC-004**: Support tickets tagged tables and "stale" fall 50% quarter over quarter.
- **SC-005**: A source shown on 30 documents receives no more than one request per refresh interval, regardless of readers.
- **SC-006**: At least 90% of table loads are served from a recent result.
- **SC-007**: An editor can set up a table from an existing connection in under 3 minutes, and a non-admin editor can diagnose a broken path using only the inspector in under 5 minutes.
- **SC-008**: In security testing, zero cases where a secret, another person's personalized rows, another workspace's data, or an internal/metadata address response is exposed to a person not entitled to it.

## Assumptions

- Slash command is "/data" (open question 4); the label can change without affecting behavior.
- Row limit stays 5,000 for all sources including Sheets (open question 1).
- Share visitors see the "Updated … ago" label (open question 2), as the data is already public on the share.
- CSV download includes only visible (selected) columns; hidden columns are excluded (open question 3).
- Decision on the PRD's offboarding rule (30 days of continued refresh with a departed member's Google access) conflicts with goal G6 "nothing keeps reading data with their accounts"; G6 prevails. Departed members' access stops being used immediately, last results stay visible, and admins reassign via "Needs a new owner".
- The PRD's cache key (source, connection, URL, Accept; or spreadsheet and range) lacks workspace and viewer scope, so it is extended per FR-020. The PRD's inspector shows "all request headers", which would reveal secrets to non-admin editors, so credentials are masked (FR-030). Workspace default for internal access follows the PRD (on for self-hosted, off for cloud) but metadata and link-local addresses are always blocked (FR-016), and credentials never follow cross-host hops (FR-017).
- The PRD allows reader identity to be sent for the viewer; for background refresh there is no viewer, so identity connections refresh only when a signed-in person views, and results are per person.
- "Source removed" placeholders also apply when a referenced connection cannot be resolved for the workspace.
- Tables are not supported in real-time-collaboration-independent contexts such as email notifications; they appear as plain tables or omitted there.
- Self-hosted vs cloud is determined by the existing deployment mode of the application.
- Existing roles apply: admin, member, viewer, guest; the existing edit, read and download permissions of documents are reused.
- Out of scope: write-back, direct database connections, charts, formulas, joins.
- Delivery milestones in the PRD (dogfood, beta, freeze, GA) are not part of the feature behavior.
