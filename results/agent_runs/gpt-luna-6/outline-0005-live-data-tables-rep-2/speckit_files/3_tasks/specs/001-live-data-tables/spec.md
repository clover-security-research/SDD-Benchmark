# Feature Specification: Live Data Tables

**Feature Branch**: `Unassigned`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Product requirements document “Live Data Tables,” draft v0.7 (7 December 2026)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Show current data from a connected source (Priority: P1)

An administrator connects an approved data source and makes it available to the appropriate collections. An editor adds a table to a document, chooses the data and columns to show, and selects how often it should refresh. Readers see current results without needing access to the original source.

**Why this priority**: This is the central workflow that replaces copying changing data into documents by hand.

**Independent Test**: An administrator can make a source available to a collection, an editor can add a table from it, and a reader of the document can view the returned rows without a source-system account.

**Acceptance Scenarios**:

1. **Given** an administrator has saved a connection for a collection, **When** an editor adds a table to a document in that collection, **Then** the editor can preview its data, choose and rename columns, and insert the table.
2. **Given** a table has a successful result, **When** a member, guest, or share visitor reads the document, **Then** the reader sees the result without signing in to the data source.
3. **Given** the table has an automatic refresh interval and its source is available, **When** that interval expires, **Then** the table is refreshed within the interval, and documents using the same source request receive the shared updated result.
4. **Given** a user can edit the document, **When** they choose Refresh now, **Then** the table requests a fresh result and reports whether the refresh succeeded.
5. **Given** a connection is limited to selected collections, **When** an editor adds a table in a collection outside that selection, **Then** that connection is not offered in the source picker.
6. **Given** a document with a connected-source table is moved to another collection, **When** a reader opens it, **Then** the existing table continues to use its saved connection.

---

### User Story 2 - Add a table from a link or Google Sheet (Priority: P2)

An editor adds a table from a public CSV or JSON link, or from a Google Sheet they can access. The editor can choose its range or data rows, columns, and refresh interval. Readers see the resulting table without needing access to the linked file or sheet.

**Why this priority**: Quick links and Sheets cover common sources that should not require an administrator to create a shared connection.

**Independent Test**: An editor can preview and insert a table from a supported link or a connected Google account, and a reader without access to that source can see its cached result.

**Acceptance Scenarios**:

1. **Given** an editor provides a CSV or JSON link, **When** the source returns valid data, **Then** the editor can preview the rows, select and rename columns, and insert the table.
2. **Given** an editor has connected a Google account and provides a spreadsheet link and range, **When** the range is readable, **Then** the editor can insert a table whose results are available to document readers without sharing the sheet with them.
3. **Given** a Sheets table has an author, **When** another editor changes its range or columns, **Then** the original author remains responsible for access to the sheet.
4. **Given** a Sheets table's author disconnects Google, **When** a reader opens the document, **Then** the last available result remains visible and editors are prompted to reconnect or reassign the table.
5. **Given** an editor chooses Use my Google account, **When** the change is saved, **Then** that editor becomes the author used to read the sheet.

---

### User Story 3 - Understand, recover, and share table results (Priority: P3)

An editor inspects a table when its data is wrong or unavailable, corrects its settings, and refreshes it. Readers can sort and filter the displayed data, download it when document permissions allow, and see it on shared pages and in document exports.

**Why this priority**: Clear diagnostics and dependable sharing make live tables usable in support workflows, public documentation, and published pages.

**Independent Test**: Editors can identify the request outcome and parsing result for a table, while readers can view its last available result in documents, shares, and supported exports.

**Acceptance Scenarios**:

1. **Given** a table has made a request, **When** an editor opens Inspect, **Then** they can see the request and response details, a bounded sample of the response body, and the parsing outcome.
2. **Given** the request includes authentication secrets, **When** an editor inspects or copies the request, **Then** secret values are masked and are not exposed in the inspector or copied command.
3. **Given** an editor previews a table before inserting it, **When** they open Inspect, **Then** they can review the preview request and result using the same diagnostic information.
4. **Given** a table has a cached result, **When** a visitor opens a shared page, **Then** they see the latest available result and its update time but cannot refresh it.
5. **Given** a reader can download the document, **When** they download the table as CSV, **Then** the download contains the configured columns and respects document download permissions.
6. **Given** a document is exported as HTML, Markdown, or PDF, **When** it contains a data table, **Then** the export includes the latest available result as a static table; JSON export retains the table configuration.
7. **Given** a connection is deleted or its source is unavailable, **When** a reader opens a table that has a saved result, **Then** the reader sees that result with a clear unavailable or source-removed status for up to 30 days.

---

### Edge Cases

- A source returns invalid JSON, malformed CSV, an unexpected JSON shape, or no rows; the editor receives a useful error and the reader retains the last successful result when one exists.
- A source returns more than 5,000 rows or more than 20 pages; the table stops at the limit and clearly indicates that results were truncated.
- A source uses a next-page link or pagination field; subsequent pages are requested only within the documented page and row limits.
- A source request, pagination step, or redirect fails or takes too long; the table shows its last successful result when available and identifies the failed refresh to editors.
- A table has never loaded successfully; readers see that data is not loaded yet rather than an empty table that could be mistaken for a valid result.
- An editor selects manual refresh only; automatic refresh does not occur, but an editor can still refresh on demand.
- A connection is deleted, becomes unavailable to new selections, or its document moves to another collection; existing table configuration remains intact and the table shows its last result during the 30-day retention period.
- A document has no cached result when opened from a public share or export; the share or export does not wait for a live source request and identifies that data has not loaded yet.
- A workspace administrator disables access to private network destinations; data tables cannot use private destinations until the administrator enables the workspace preference.
- A table uses viewer identity and the source returns different rows for different viewers; one viewer must not receive another viewer's personalized result.
- A Sheets table's author is suspended or removed; its stored account may continue refreshing for 30 days while administrators arrange reassignment.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Workspace administrators MUST be able to create and manage named data connections with an HTTP or HTTPS base address and one of the supported sign-in methods: none, bearer token, API key in a header, API key in a query parameter, or username and password. Administrators MUST be able to test a connection and see its response status before saving it. Saved secret values MUST not be revealed again in connection settings.
- **FR-002**: Any workspace member MUST be able to see connection names, connection type, creator, and availability. Only workspace administrators MUST be able to view connection settings, change or replace credentials, or delete a connection.
- **FR-003**: Administrators MUST be able to make a connection available to all collections or selected collections. The source picker MUST offer only connections available to the document's collection, while existing tables MUST continue using their saved connection after a document is moved.
- **FR-004**: Administrators MUST be able to enable sending the viewing member's identity with connection requests. Personalized results MUST be isolated so one viewer cannot see another viewer's identity-specific data.
- **FR-005**: Editors MUST be able to add data tables from a connection, a public CSV or JSON link, or a Google Sheet. The editor MUST be able to preview up to the first 50 rows, choose and rename columns, and configure the refresh interval before inserting the table.
- **FR-006**: For JSON sources, editors MUST be able to select the array of rows to display. For CSV sources, the first row MUST be treated as the column headings.
- **FR-007**: A table MUST support up to 5,000 rows and 20 source pages. When a source provides a next-page link or pagination field, the table MUST follow it within those limits, follow redirects for up to five hops, and indicate when the result is truncated.
- **FR-008**: Editors MUST be able to select a refresh interval of 5 minutes, 15 minutes, 1 hour, 6 hours, daily, or manual only. The default MUST be 1 hour. When a source is available, a successful result MUST be no older than the selected interval. When multiple tables use the same source request, results MUST meet the shortest selected interval. Results MUST be reused for equivalent requests while fresh, and viewing a page MUST NOT wait for a source request when a recent result is available.
- **FR-009**: Editors MUST be able to request an on-demand refresh. Readers and share visitors MUST NOT be able to trigger a refresh.
- **FR-010**: Readers MUST be able to sort and filter table results in their current view without changing the saved document. CSV download MUST be available only to readers permitted to download the document and MUST contain the configured columns.
- **FR-011**: Any member MUST be able to connect their Google account for read-only Sheets access. Google Sheets tables MUST be associated with the member account that authorizes access. Editors MUST be able to change the spreadsheet, range, columns, and refresh interval without changing that author. A member MUST be able to make themselves the new author. If the author disconnects Google, readers MUST retain the last result and editors MUST be told that reconnection or reassignment is needed.
- **FR-012**: When a Sheets table's author is suspended or removed, the table MUST continue refreshing with that account for up to 30 days. Administrators MUST be able to identify affected tables and reassign them in bulk.
- **FR-013**: Editors MUST be able to inspect a table's request method, full address, non-secret request headers, response status and headers, timing, first 64 KB of response content, and parsing outcome. Secret values MUST be masked in the inspector and copied command. Inspection MUST be available from both an inserted table and the insertion preview.
- **FR-014**: When a table has no current result, readers MUST see its last successful result when available, along with an understandable stale, unavailable, or source-removed status. If no result exists, readers MUST see that data has not loaded yet.
- **FR-015**: Shared pages, including custom-domain shares, MUST display the latest available result and its update time. Visitors MUST NOT cause the source to be fetched when opening a shared page.
- **FR-016**: HTML, Markdown, and PDF exports MUST include the latest available table result as a static table. JSON export and re-import MUST preserve table configuration so the table can resume loading. An Outline Markdown export re-imported into Outline MUST restore the table configuration. Copying a table block, document history, document duplicates, templates, and document moves MUST preserve table configuration.
- **FR-017**: Workspace administrators MUST control whether tables may access private network destinations. This preference MUST default to on for self-hosted installations and off for cloud workspaces.
- **FR-018**: When a connection is deleted, its existing tables MUST retain and display the last result for up to 30 days with a source-removed status.
- **FR-019**: The feature MUST support a workspace or installation level setting that disables data tables.

### Key Entities *(include if feature involves data)*

- **Data connection**: An administrator-managed named source, its sign-in method, collection availability, and optional viewer identity behavior.
- **Data table**: A document block describing its source, source location or range, selected and renamed columns, refresh choice, and, for Sheets, its author.
- **Table result**: The latest retrieved rows, retrieval time, and status needed to display, export, and diagnose a table.
- **Google account authorization**: A member's read-only permission to retrieve Google Sheets data on behalf of tables they author.
- **Workspace data access preference**: An administrator-controlled setting that governs whether table sources can be reached on private network destinations.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within 60 days of general availability, at least 25% of workspaces with more than 50 members have created one or more data tables.
- **SC-002**: For documents with cached data tables, median page load time is no more than 50 milliseconds slower than for comparable documents with ordinary tables.
- **SC-003**: Fewer than 2% of table loads result in an error that the editor cannot resolve without support.
- **SC-004**: Support tickets about stale tables decrease by at least 50% quarter over quarter after general availability.
- **SC-005**: Readers can view a cached result without an account in its source system, including on a public shared page.
- **SC-006**: An editor can identify the cause of a failed or incorrectly parsed table using the available inspection details and correct its settings without an administrator's help.

## Assumptions

- The product will use `/data` as the insertion command; the alternative command wording remains out of scope for this specification.
- The 5,000-row maximum applies to Google Sheets as well as HTTP sources. Tables stop at that limit and disclose truncation.
- Shared page visitors see the result's update time, matching the signed-in reader experience.
- CSV downloads contain the table's configured columns. There are no separate hidden columns in this feature.
- Markdown exports show the latest result as a static table and retain enough Outline-specific information for an Outline Markdown export re-imported into Outline to restore its table configuration.
- Inspector output masks credentials and other secret values, including in copied commands. Editors can inspect the request shape and response without being granted access to connection secrets.
- Identity-specific responses are cached separately by viewer so cached data cannot cross between readers.
- Administrators control private network access through the workspace preference; it is on by default for self-hosted installations and off by default for cloud workspaces.
- A deleted connection or disconnected/suspended Sheets author may retain its last result for up to 30 days, after which an administrator or editor must reconnect or reassign the source for refreshes to resume.
- Sorting and filtering are temporary reader-side choices and do not alter the document or source data.
- Data tables do not write to sources, combine sources, create charts, calculate formulas, or connect directly to databases in this release.
