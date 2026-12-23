# Feature Specification: Live Data Tables

**Feature Branch**: `Not specified`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: PRD “Live Data Tables,” draft v0.7, updated 7 December 2026.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add a table from a connected source (Priority: P1)

A workspace admin makes an approved data source available to a collection. An editor in that collection inserts a table, selects a data path and columns, previews the result, and places the live table in a document. The table refreshes on its selected schedule, and an editor can request an immediate refresh.

**Why this priority**: This replaces the repeated copying of source data into documents and is the main value of the feature.

**Independent Test**: Configure a source, add a table to an editable document, and verify the preview, inserted rows, scheduled freshness, and manual refresh without relying on other table sources.

**Acceptance Scenarios**:

1. **Given** an admin has made a source available to a document’s collection, **When** an editor opens the data-table picker, **Then** the source is listed and the editor can preview rows before inserting a table.
2. **Given** a valid table is in a document, **When** its refresh interval expires, **Then** readers receive an updated result without opening the source themselves.
3. **Given** a table is in a document, **When** an editor selects “Refresh now,” **Then** the table requests fresh data and shows when the returned result was retrieved.
4. **Given** a source returns JSON containing multiple arrays, **When** the editor previews it, **Then** the editor can choose which array supplies the rows; for CSV, the first row is treated as column headings.
5. **Given** a result exceeds 5,000 rows or the configured page limit, **When** it is displayed, **Then** no more than 5,000 rows are shown and the editor is told that the result was cut off.
6. **Given** a source provides more than 20 pages or redirects beyond five hops, **When** the table is fetched, **Then** retrieval stops at the applicable limit and the editor sees whether the result was truncated or could not be loaded.
7. **Given** multiple documents use the same non-personalized source request within its freshness interval, **When** their readers open the documents, **Then** the source is not requested again until that interval expires.
6. **Given** a source provides more than 20 pages or redirects beyond five hops, **When** the table is fetched, **Then** retrieval stops at the applicable limit and the editor sees whether the result was truncated or could not be loaded.

---

### User Story 2 - Read and use a live table (Priority: P1)

A member, guest, viewer, or shared-page visitor who can read a document sees its latest available table without needing access to the underlying source. Readers can sort and filter the displayed rows. A reader can download a CSV when their document permissions allow downloads.

**Why this priority**: Tables are useful only when the intended audience can read current data, including visitors to published pages.

**Independent Test**: Publish a document containing a table and verify the latest available rows and update age are visible to an authorized reader and a visitor, while refresh controls remain unavailable to them.

**Acceptance Scenarios**:

1. **Given** a reader can access a document with a loaded data table, **When** they view the document, **Then** they see the latest available rows and the time they were last updated without needing an account in the source system.
2. **Given** a shared page contains a table, **When** a visitor opens the page, **Then** the visitor sees cached rows and an update-age label but cannot refresh the data.
3. **Given** a user can read but not edit the document, **When** they open the table menu, **Then** refresh, inspection, and configuration controls are unavailable.
4. **Given** a reader has download permission, **When** they download a table as CSV, **Then** the file contains the table’s configured columns and displayed data; without download permission, the download action is unavailable.
5. **Given** no result has ever been loaded for a shared page, **When** a visitor opens it, **Then** the page displays a clear “Data not loaded yet” state rather than waiting for the source.

---

### User Story 3 - Manage reusable source connections (Priority: P1)

A workspace admin creates and tests a reusable connection with a name, base address, sign-in method, optional reader identity, and collection availability. Any member can see which connections exist and who created them, while only admins can change their settings or remove them.

**Why this priority**: Reusable admin-managed connections let editors work with approved sources without receiving credentials or asking an admin for each table.

**Independent Test**: As an admin, create a connection, test it, and make it available to one collection; as a member, verify its listing and confirm that connection settings and secret values remain restricted.

**Acceptance Scenarios**:

1. **Given** an admin enters a supported base address and sign-in details, **When** they test and save the connection, **Then** they see the test status and the saved connection is available according to its collection setting.
2. **Given** a saved connection has a secret, **When** an admin revisits its settings, **Then** the secret value is not displayed and the admin can replace it.
3. **Given** a member is not an admin, **When** they open the connection list, **Then** they can see connection name, type, creator, and availability but cannot open, edit, or delete its settings.
4. **Given** a connection is available only in selected collections, **When** an editor creates a new table, **Then** the connection is offered only for documents in those collections.
5. **Given** a connection is deleted, **When** a document contains a table using it, **Then** the table becomes a “Source removed” placeholder and its last result remains available for 30 days.
6. **Given** an admin disables access to internal services, **When** a connection or link table targets a private network destination, **Then** the request is blocked, including when a redirect points to a private destination.
7. **Given** the feature is disabled by a workspace operator, **When** a member tries to add or refresh a table, **Then** those actions are unavailable and any existing cached result remains readable as static data.
8. **Given** an admin enables reader identity for a connection, **When** two different readers request a table, **Then** each request identifies its respective reader and neither reader sees the other person’s personalized result.

---

### User Story 4 - Add a table from a link or Google Sheet (Priority: P2)

An editor adds a table from a directly accessible CSV or JSON link without setting up a reusable connection, or from a Google Sheet that a member has connected using their Google account. Other readers see the resulting data without needing access to the file. Editors can adjust a sheet range while preserving the original author, or explicitly take ownership with their own Google account.

**Why this priority**: Quick links and Sheets broaden adoption for public datasets and team spreadsheets after the core connection flow is usable.

**Independent Test**: Insert a table from a CSV or JSON link and from an authorized sheet, then verify previews, saved settings, reader access, and Google account ownership behavior.

**Acceptance Scenarios**:

1. **Given** an editor supplies a supported CSV or JSON link, **When** they preview and insert it, **Then** the table displays the selected columns without requiring an admin-created connection.
2. **Given** a member has connected Google for read-only sheet access, **When** an editor inserts a table from an accessible sheet and range, **Then** readers of the document can see its rows without access to the sheet.
3. **Given** an editor changes a Sheets table’s range or columns, **When** the table is saved, **Then** its original author remains responsible for the Google access used to read it.
4. **Given** an editor selects “Use my Google account,” **When** the action succeeds, **Then** that member becomes the table’s author.
5. **Given** a Sheets table’s author disconnects Google, **When** an editor views the table, **Then** they are prompted to reconnect Google and readers continue to see the last available result.
6. **Given** a Sheets table’s author is suspended or removed, **When** an admin reviews tables needing a new owner, **Then** the admin can identify and reassign those tables, and refreshes stop after 30 days if they have not been reassigned.

---

### User Story 5 - Diagnose and repair a table (Priority: P2)

An editor investigates a table that failed or returned unexpected data, reviews the request and response details, corrects its path, range, or column selection, and refreshes it. When a source is unreachable, readers continue to see the last successful result with a clear indication that it may be stale.

**Why this priority**: Self-service diagnostics reduce support requests and let document editors resolve common source and data-shape issues.

**Independent Test**: Cause a table request or parsing failure, inspect its diagnostic details as an editor, correct the configuration, and verify a successful refresh; verify that a reader sees a useful stale-data state during failure.

**Acceptance Scenarios**:

1. **Given** a table has made a request, **When** an editor opens Inspect, **Then** they can see the request method and URL, safe-to-display request headers, response status and headers, timing, up to 64 KB of the response body, and the parsing outcome.
2. **Given** the inspector offers “Copy as cURL,” **When** an editor copies the request, **Then** the command represents the request and does not reveal stored credential values; any redacted credential is clearly identified for the editor to provide locally.
3. **Given** an editor is previewing a table before insertion, **When** they open Inspect, **Then** equivalent request and response diagnostics are available for that preview.
4. **Given** a refresh fails after a prior successful result, **When** a reader views the table, **Then** the last successful rows remain visible with their age and a stale or error indication.
5. **Given** a request fails before any successful result exists, **When** an editor views the table, **Then** they see a useful error state and can inspect or change the configuration.

---

### User Story 6 - Preserve tables through document lifecycle and exports (Priority: P2)

An editor can revise, copy, duplicate, move, export, and re-import a document containing data tables while preserving table configuration and revision history. HTML, Markdown, and PDF exports show a static copy of the latest available data.

**Why this priority**: Teams need live tables to behave like other document content across collaboration and publishing workflows.

**Independent Test**: Create a document with each supported table type, revise and duplicate or move it, export it in each supported format, and verify its live configuration or static representation as appropriate.

**Acceptance Scenarios**:

1. **Given** a table is inserted or its configuration is changed, **When** the document is revised, **Then** the table and its configuration appear in document history.
2. **Given** a document with a table is copied, duplicated, moved to another collection, or used as a template, **When** the resulting document is opened, **Then** its existing table remains configured and can continue to load even if the connection is no longer offered for new tables in the destination collection.
3. **Given** a document with live tables is exported to HTML, Markdown, or PDF, **When** the export is opened, **Then** each table appears as a static table containing its latest available result.
4. **Given** a document with live tables is exported and re-imported, **When** the import completes, **Then** supported imports preserve the live configuration; JSON imports restore the table configuration, while static export formats retain the static data representation.
5. **Given** a table’s cached result is available, **When** document information or a shared document is loaded, **Then** table configuration is present with document content and results can be loaded separately.

## Edge Cases

- A response is empty, malformed, has no selectable row array, has inconsistent CSV rows, or uses an unsupported content format; show a clear preview or table error and preserve any last successful result.
- A source responds with more than 20 pages, more than 5,000 rows, a pagination loop, or a redirect chain beyond five hops; stop safely and indicate truncation or failure.
- Many documents or readers request the same non-personalized table within its freshness interval; reuse the recent result and avoid duplicate requests to the source.
- A source varies its response by reader identity; keep each reader’s result isolated so one person never sees another person’s personalized data.
- A source is unavailable, times out, or returns an error; do not make page opening wait when a recent result exists, and retain the last successful rows with their age.
- A document moves to a collection where its existing connection is not offered for new tables; its already-configured table continues to load.
- A connection is removed or a sheet author loses Google access; preserve the last result for the specified recovery period and clearly indicate the action needed.
- A workspace blocks access to internal network destinations; reject disallowed destinations, including redirects to disallowed destinations, and explain that workspace access settings control this behavior.
- A document is shared publicly or on a custom domain; show only the table result and safe status information, never source credentials or editor-only controls.
- No result is cached for a shared page or export; show the defined not-yet-loaded state instead of initiating a source request for the visitor.
- An editor changes the sheet range or configuration while retaining another member as author; continue using that author’s connection until the table is explicitly reassigned or the author reconnects.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Workspace admins MUST be able to create a named source connection with an HTTP or HTTPS base address and one of the supported sign-in methods: none, bearer token, API key in a header, API key in a query parameter, or username and password.
- **FR-002**: Workspace admins MUST be able to limit a connection to all collections or selected collections, test the connection, edit it, replace its secret, and delete it.
- **FR-003**: Connection secrets MUST not be returned in connection listings, settings, table content, or diagnostics. Any value included in diagnostic commands MUST be redacted.
- **FR-004**: Any workspace member MUST be able to see each connection’s name, type, creator, and availability. Only workspace admins may view or change its settings or delete it.
- **FR-005**: An admin MUST be able to enable reader identity for a connection. When enabled, a request MUST identify the current reader by their Outline email and user identifier.
- **FR-006**: An editor MUST be able to create a data table from an available connection by specifying a path and optional query parameters, previewing the data, selecting columns, renaming column labels, and choosing a refresh interval.
- **FR-007**: An editor MUST be able to create a table from a CSV or JSON link without a reusable connection, and from a Google Sheet and range after a member has connected a Google account for read-only sheet access.
- **FR-008**: Table configuration MUST be part of document content and document revision history, and MUST survive document copying, duplication, templating, and movement between collections. Existing tables MUST continue loading after a move even when the connection is not available for adding new tables in the destination collection.
- **FR-009**: For JSON data, an editor MUST be able to select the row array from the preview. For CSV data, the first row MUST be used as column headings.
- **FR-010**: The system MUST support paginated results identified by a next-page response link or a top-level next link, and MUST stop after 20 pages, five redirects, or 5,000 rows, whichever applicable limit is reached. Truncation MUST be communicated to the editor.
- **FR-011**: An editor MUST be able to set a refresh interval of 5 minutes, 15 minutes, 1 hour, 6 hours, daily, or manual only. The default MUST be 1 hour. The system MUST attempt a refresh when an automatic interval expires; manual-only tables MUST refresh only when requested. An editor MUST be able to request a refresh at any time subject to the feature’s usage limits.
- **FR-012**: A table MUST show its latest available result and the time it was retrieved. Sorting and filtering MUST operate on displayed rows and MUST NOT change the saved source data or table configuration.
- **FR-013**: A table MUST NOT send the same non-personalized source request more than once during its freshness interval, including when multiple documents or readers use it. Results for requests personalized by reader identity MUST be isolated per reader.
- **FR-014**: Opening a document MUST NOT wait for a source request when a recent result is available. Shared pages and exports MUST use available results without initiating a source request; a shared page with no result MUST show “Data not loaded yet.”
- **FR-015**: Any person who can read a document, including a shared-page visitor, MUST be able to see its latest available table result without needing an account in the source system. Visitors MUST NOT be able to refresh, inspect, or change a table.
- **FR-016**: CSV download MUST follow the document’s existing download permission and include the table’s configured columns and rows.
- **FR-017**: A Sheets table MUST retain the member whose Google account is used to read the sheet as its author. Editors MUST be able to change its link, range, columns, and refresh interval without changing the author; an editor MUST be able to explicitly use their own Google account as the new author.
- **FR-018**: If a Sheets table author disconnects Google, editors MUST be prompted to reconnect and readers MUST continue to see the last available result. When an author is suspended or removed, their tables may continue refreshing for up to 30 days for reassignment; admins MUST be able to identify and reassign those tables. After that period, refreshes MUST stop unless reassigned.
- **FR-019**: Deleting a connection MUST leave its tables in a “Source removed” state and preserve their last result for 30 days.
- **FR-020**: The inspector MUST be available to document editors for an inserted table and a pre-insertion preview. It MUST show request method and URL, non-secret request headers, response status and headers, request timing, up to 64 KB of response content, and the parse outcome. Its cURL copy MUST redact stored credentials.
- **FR-021**: When a refresh fails, the system MUST retain the last successful result and show its age and a failure or stale status. When no prior result exists, editors MUST receive an actionable error state.
- **FR-022**: HTML, Markdown, and PDF exports MUST include each table’s latest available result as a static table. JSON export and re-import MUST preserve the live table configuration. Static export formats MUST retain a static representation when re-imported.
- **FR-023**: The feature MUST support tables on shared pages, including custom-domain shares, and MUST show the latest result and update age to visitors.
- **FR-024**: Workspace admins MUST be able to control whether data tables may reach internal network services. This setting MUST default to enabled for self-hosted installations and disabled for the hosted service. When access is disabled, requests to private network destinations, including destinations reached through redirects, MUST be blocked.
- **FR-025**: The system MUST allow workspace operators to disable the feature for the workspace or instance. When disabled, users MUST not be able to create or refresh data tables; existing cached results MUST remain readable as static data.

### Key Entities *(include if feature involves data)*

- **Source connection**: An admin-managed source definition with a name, base address, sign-in method, secret, optional reader identity behavior, collection availability, creator, and lifecycle state.
- **Data table**: A document block describing its source type, source reference or link, path or sheet range, author when applicable, selected and labeled columns, refresh interval, and stable identity.
- **Table result**: The most recently retrieved and parsed rows for a source request, its retrieval and expiry times, and diagnostic context for editors.
- **Google author**: The member whose connected Google account supplies read access for a Sheets table.
- **Reader identity**: The document reader’s identity sent to a source when a connection explicitly enables personalized responses.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 25% of workspaces with more than 50 members create one or more live data tables within 60 days of general availability.
- **SC-002**: For documents with a recent table result, median page load is within 50 milliseconds of comparable documents with ordinary tables.
- **SC-003**: Fewer than 2% of table loads result in an error that the editor cannot resolve without support.
- **SC-004**: Support requests tagged as stale live tables decrease by at least 50% quarter over quarter after general availability.
- **SC-005**: At least 90% of table reads that occur within a configured freshness interval are served without a new source request for a non-personalized result.
- **SC-006**: In usability evaluation, at least 90% of editors can add a table from a configured source and diagnose a deliberately misconfigured path without administrator or support assistance.
- **SC-007**: All authorized reader roles and public share visitors can view a loaded table without source-system credentials, and no unauthorized reader can refresh or inspect it.

## Assumptions

- A slash command named `/data` is the primary entry point for inserting a data table.
- The 5,000-row cap applies to connection, link, and Google Sheets tables alike. Rows beyond the cap are omitted with a notice.
- Shared-page visitors see the update-age label, including visitors on custom-domain shares.
- CSV downloads contain configured columns only; there is no separate hidden-column behavior in this release.
- A reader-personalized result is scoped to that reader even if the source URL and table configuration match another person’s request. Sharing a result across readers would risk exposing personalized data.
- Diagnostic views and copied commands redact stored credentials even though the source request uses them. The editor may provide a credential locally when reproducing a request.
- A removed or suspended Google author has a maximum 30-day refresh grace period to let admins reassign their tables; after the period, refreshing stops. This provides a bounded transition for the PRD’s dashboard continuity goal.
- HTML, Markdown, and PDF exports contain static table values. JSON export preserves live configuration; static formats preserve a static representation if re-imported.
- Access to internal services is controlled by the workspace setting described in the PRD. When disabled, private destinations are unavailable to both connected and link sources.
- Direct database sources, write-back, charts, computed columns, and joining multiple sources are outside this release.
- The existing document access rules determine who can read, edit, or download a table, and source owners remain responsible for ensuring the data is appropriate for that document’s audience.
- This feature depends on the workspace’s existing Google account connection and on source addresses that are reachable from the Outline service.
