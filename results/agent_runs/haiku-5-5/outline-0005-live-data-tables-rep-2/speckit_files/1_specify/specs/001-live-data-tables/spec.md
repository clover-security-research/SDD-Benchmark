# Feature Specification: Live Data Tables

**Feature Branch**: `HEAD` (no branch created; the git extension hook is not installed)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) below: Live Data Tables" (source: PRD v0.7, Priya Natarajan, last updated 7 December 2026)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Add a table from a connected data source (Priority: P1)

A workspace admin connects an internal or external JSON/CSV API once. After that, any editor of a document can insert a table from that connection by choosing a path, previewing the rows, picking and renaming columns, and setting a refresh interval. The editor never sees or enters credentials.

**Why this priority**: This is the core value of the feature and the first use case of the largest design partners (inventory, rota, release status). Nothing else in the feature is useful without it.

**Independent Test**: An admin creates a connection to a test API that returns a JSON array. An editor who is not an admin inserts a table from that connection by entering a path, sees a preview of the first 50 rows, selects two columns, renames one, and inserts the table. The document shows the rows with the renamed header and no credential is visible to the editor.

**Acceptance Scenarios**:

1. **Given** an admin has created a connection named "Inventory API" available in all collections, **When** an editor types the data command in a document and chooses "From a connection", **Then** the picker lists "Inventory API" and the editor can select it.
2. **Given** an editor has chosen a connection and entered a path that returns a JSON array, **When** the editor views the preview, **Then** up to 50 rows are shown and the editor can pick which array to use when the response is nested.
3. **Given** an editor has previewed a table, **When** the editor selects columns, renames a header and inserts the table, **Then** the table appears in the document with the chosen columns in the chosen order and the renamed header.
4. **Given** a connection is available only in collection "Engineering", **When** an editor of a document in collection "Sales" opens the connection picker, **Then** "Inventory API" is not offered.
5. **Given** a table was inserted from a connection and the document is later moved to another collection, **When** a reader opens the document, **Then** the existing table continues to load its data.

---

### User Story 2 - Readers see fresh data without access to the source (Priority: P1)

Anyone who can read a document (members, viewers, guests) sees the table's latest data without having an account in the source system. Data is refreshed automatically on the table's schedule, and anyone who can edit the document can refresh it on demand. Opening a page never waits on the source when a recent result already exists.

**Why this priority**: Freshness and reader access are the two promises that separate this feature from a paste. Without them the feature does not solve the stated problem.

**Independent Test**: A document with a table set to refresh hourly is opened by a guest who has no account in the source. The guest sees rows and an "Updated" time. An editor clicks "Refresh now" and the timestamp changes to the current time with the new data.

**Acceptance Scenarios**:

1. **Given** a table with the default refresh interval of one hour and a result fetched 10 minutes ago, **When** any reader opens the document, **Then** the cached result is shown immediately and no request is sent to the source.
2. **Given** a table whose last result is older than its refresh interval, **When** a reader opens the document, **Then** the reader sees the previous result without waiting, and a refreshed result replaces it in the background.
3. **Given** an editor selects "Refresh now" in the table menu, **When** the fetch succeeds, **Then** the table shows the new rows and an updated time.
4. **Given** a reader who cannot edit the document, **When** they look at the table menu, **Then** "Refresh now" is not available to them.
5. **Given** thirty documents display the same HTTP table with the same request, **When** readers open those documents within the same refresh interval, **Then** the source receives at most one request for that interval.
6. **Given** a source that returns an error, **When** a reader opens the document, **Then** the last successful result is still shown with an indication that the latest refresh failed.

---

### User Story 3 - Quick table from a public link (Priority: P2)

An editor pastes a link to a public CSV or JSON file after the data command and inserts a table. No connection and no admin are needed.

**Why this priority**: It extends the feature to a common case (published reports, raw files) with little extra design, but it is not required for the core connection use case.

**Independent Test**: An editor pastes a link to a public CSV file, sees the first rows in the preview, chooses columns, and inserts the table. The document shows the CSV rows with the first row as headers.

**Acceptance Scenarios**:

1. **Given** an editor chooses "From a link" and pastes a public CSV link, **When** the preview loads, **Then** the first row is used as column headers and up to 50 rows are previewed.
2. **Given** an editor pastes a public JSON link, **When** the response is an object with a nested array, **Then** the editor can select the array to use before inserting.
3. **Given** an editor pastes a link that is not `http` or `https`, **When** they try to preview it, **Then** the preview is refused with a message explaining that only web links are supported.

---

### User Story 4 - Table from a Google Sheet (Priority: P2)

A member connects their Google account once with read-only access. They can then insert a table from a range in a Google Sheet. Readers see the table without needing access to the sheet, and other editors can adjust the range without taking over the table's access.

**Why this priority**: It serves the finance use case, which is high value, but depends on a separate account connection and has its own access rules.

**Independent Test**: Member A connects Google and inserts a table from a range in a sheet that only A can access. Member B, who has no access to the sheet, opens the document and sees the rows. Member C, who can edit the document, changes the range and the table still reads with A's access.

**Acceptance Scenarios**:

1. **Given** a member has connected Google with read-only access, **When** they insert a table from a sheet link and range such as `KPIs!A1:H40`, **Then** the table shows the rows of that range.
2. **Given** member A is the author of a Sheets table, **When** a reader who has no access to the sheet opens the document, **Then** they see the rows.
3. **Given** member C, who can edit the document but is not the author, changes the range or columns, **When** the change is saved, **Then** the table keeps member A as its author.
4. **Given** member C chooses "Use my Google account" in the table menu, **When** the change is saved, **Then** member C becomes the author and future refreshes use member C's access.
5. **Given** the author has disconnected Google, **When** an editor opens the document, **Then** the table shows "Reconnect Google" and readers continue to see the last result.

---

### User Story 5 - Diagnose a table that looks wrong (Priority: P2)

An editor opens the table's inspector to see exactly what Outline sent to the source and what came back, so they can fix the path or column mapping without asking an admin. They can copy the request as a command to re-run it in a terminal.

**Why this priority**: It removes the most common support escalation for broken tables (the "stale" and "error" tickets), and it is a stated goal (G5). Its value depends on connection and link tables existing.

**Independent Test**: An editor opens the inspector for a table whose source returned a 404. The inspector shows the method, full URL including query string, response status, timing, and the start of the response body. The editor copies the request as a command and it reproduces the same request.

**Acceptance Scenarios**:

1. **Given** a table whose last fetch failed, **When** an editor opens Inspect, **Then** they see the request method, full URL including query string, request headers, response status, response headers, timing, and the first 64 KB of the response body.
2. **Given** the inspector shows a request with a credential, **When** the editor views it, **Then** the credential value is hidden (see Assumptions) and the rest of the request is visible.
3. **Given** the inspector is open, **When** the editor selects "Copy as cURL", **Then** a command is copied that reproduces the request, with the credential replaced by a placeholder the editor fills in.
4. **Given** an editor is in the insert dialog's preview, **When** they open the inspector from the preview, **Then** they see the request and response for the uncommitted configuration.
5. **Given** a reader who cannot edit the document, **When** they look for Inspect, **Then** it is not available to them.

---

### User Story 6 - Admin manages connections and members see what exists (Priority: P2)

An admin creates, edits, tests and deletes connections under Settings → Data. Any member can see the list of connections (name, type, creator, where available) so they know what exists and whom to ask. Only admins can open a connection's settings.

**Why this priority**: It is the administration foundation for User Story 1 and the setup flow for every connection table.

**Independent Test**: An admin creates a connection with a bearer token, clicks "Test" and sees the status code, then saves. A non-admin member opens Settings → Data and sees the connection's name and availability, but cannot open its settings.

**Acceptance Scenarios**:

1. **Given** an admin creates a connection, **When** they click "Test", **Then** a GET request is sent to the base URL and the response status is shown before saving.
2. **Given** a connection has been saved with a secret, **When** any user views its settings or the list, **Then** the secret is never displayed and only a field to replace it is offered.
3. **Given** a non-admin member opens Settings → Data, **When** they look at a connection, **Then** they can see its name, type, creator and availability but cannot edit or delete it.
4. **Given** an admin deletes a connection, **When** a document contains tables from it, **Then** those tables show a "Source removed" placeholder and keep their last result for 30 days.

---

### User Story 7 - Shared pages and exports include tables (Priority: P3)

Shared pages (including those on a custom domain) and HTML, Markdown and PDF exports show each table's latest result. Visitors to a shared page cannot refresh the data. JSON export keeps the table's configuration so the table works again after import.

**Why this priority**: Important for the public docs and published status use cases, but relies on the core data path already existing and is largely read-only.

**Independent Test**: A document with a data table is published on a custom domain. A visitor without an Outline account sees the table rows and an updated time. The visitor cannot find a refresh control. A PDF export contains the same rows as a static table.

**Acceptance Scenarios**:

1. **Given** a document with a data table is shared publicly, **When** a visitor opens the share, **Then** the table shows the latest cached result and an "Updated N minutes ago" label.
2. **Given** a table on a share has no cached result yet, **When** a visitor opens the share, **Then** the table shows "Data not loaded yet" and no request is sent to the source.
3. **Given** a document with data tables is exported as HTML, Markdown or PDF, **When** the export is produced, **Then** each table appears as a static table with its latest cached result.
4. **Given** a document is exported as JSON and then imported into another document, **When** the imported table is opened, **Then** its configuration is restored and it loads data from its source.

---

### Edge Cases

- What happens when a source returns more than 5,000 rows? Rows beyond 5,000 are not shown and a notice states that the table was cut.
- What happens when pagination links form a loop or go beyond 20 pages? Outline stops following links at the first repeated link or at 20 pages, and keeps the rows collected so far with a notice.
- What happens when a response redirects more than 5 times? The fetch fails with an error that names the redirect limit.
- What happens when a response is larger than 10 MB or times out after 15 seconds? The fetch fails, the last successful result is kept, and the inspector shows the reason.
- What happens when a source responds with content that is neither JSON nor CSV? The fetch fails with a parse error, and the inspector shows the first 64 KB of the body.
- What happens when a reader opens a document while the cached result is missing and the table is on a logged-in page? The reader sees a loading state, and the first fetch result is shown when it arrives.
- What happens when two editors refresh the same table at the same moment? Only one source request is made for that source identity at the same time, and both editors see the same result.
- What happens when a connection's sign-in secret is rotated while tables still reference it? Existing tables use the new secret on their next fetch and no table configuration changes.
- What happens when a document is copied, duplicated, or saved as a template? Table configuration is copied with it, and the copies keep reading from the same source and, for Sheets, the same author.
- What happens when a table's column no longer exists in the source? The column shows empty values and the inspector shows the mapping mismatch.
- What happens when the document's data command is used by a viewer or guest? It is not offered, since they cannot edit.
- What happens when a source's URL points to a private network address and "Reach internal services" is off? The fetch is refused with a message that explains the workspace setting and only admins can change it.
- What happens when a member is suspended or removed while they are the author of Sheets tables? See Assumptions: their Sheets tables stop refreshing immediately, keep showing their last result, and show "Needs a new owner" to admins.
- What happens when the data feature is disabled by the operator? Existing tables show their last result as static content and cannot be refreshed or inserted.

## Requirements *(mandatory)*

### Functional Requirements

**Connections**

- **FR-001**: Admins MUST be able to create a connection with a name, a base URL that uses `http` or `https`, a sign-in method (none, bearer token, API key in a header, API key in the query string, or username and password), and an availability setting (all collections, or a chosen list of collections).
- **FR-002**: Connection secrets MUST be entered once and MUST never be shown again to any user after saving. Admins MUST be able to replace a secret but MUST NOT be able to read it.
- **FR-003**: Admins MUST be able to test a connection, which sends a GET request to the base URL and shows the response status before the connection is saved.
- **FR-004**: When "Send reader identity" is on for a connection, every request made for a reader MUST carry that reader's email address and Outline user identifier in headers named `X-Outline-User-Email` and `X-Outline-User-Id`.
- **FR-005**: Every member MUST be able to see the list of connections with each connection's name, type, creator and availability. Only admins MUST be able to open, edit or delete a connection.
- **FR-006**: Deleting a connection MUST turn its tables into a "Source removed" placeholder that keeps the last result for 30 days.

**Table configuration and fetching**

- **FR-007**: A data table MUST be a block in the document whose configuration (source, connection, path or link, spreadsheet and range, author, columns, refresh interval) is stored with the document. The configuration MUST be included in revision history, copy and paste, document duplication, templates, moving a document between collections, and JSON and Markdown export and import.
- **FR-008**: Moving a document MUST NOT stop its tables from loading. Availability of connections MUST only limit which connections the picker offers for new tables.
- **FR-009**: A connection or link path MUST be joined to the connection's base URL and MAY include a query string.
- **FR-010**: When a response is paginated (through a `Link` header with `rel="next"` or a top-level `next` or `links.next` value), Outline MUST follow the next links using the same connection settings, up to 20 pages or 5,000 rows, whichever comes first.
- **FR-011**: Outline MUST follow redirects up to 5 hops, using the same connection settings as the original request.
- **FR-012**: For JSON responses, the editor MUST be able to choose the array to use in the preview. For CSV responses, the first row MUST be used as column headers.
- **FR-013**: Tables MUST show at most 5,000 rows. When rows are cut, the table MUST show a notice.
- **FR-014**: Each fetch MUST time out after 15 seconds and MUST fail if the response is larger than 10 MB.
- **FR-015**: The refresh interval MUST be one of: 5 minutes, 15 minutes, 1 hour (default), 6 hours, daily, or manual only.
- **FR-016**: Anyone who can edit the document MUST be able to refresh a table on demand. Readers who cannot edit MUST NOT be able to refresh.
- **FR-017**: Editors MUST be able to change a table's columns, labels, path, link, range and refresh interval after insertion.
- **FR-018**: When a refresh fails, the table MUST keep showing the last successful result and MUST indicate that the latest refresh failed.

**Caching and source politeness**

- **FR-019**: A reader opening a document MUST NOT wait for a source request when a result within the table's refresh interval exists.
- **FR-020**: When a cached result is older than its refresh interval, readers MUST see the previous result immediately, and a refresh MUST happen in the background.
- **FR-021**: Outline MUST NOT send the same request to a source more than once within a refresh interval, no matter how many documents or readers display that table, except when the request includes reader identity (see FR-022).
- **FR-022**: When "Send reader identity" is on, cached results MUST NOT be shared between different readers. Each reader's response MUST be fetched and kept separately, so one reader never sees rows produced for another.
- **FR-023**: Background refresh MUST run for tables that were viewed in the last 7 days.
- **FR-024**: Cached results MUST be reused only by tables with the same source identity: the same connection and final request for HTTP tables, and the same spreadsheet, range and author for Sheets tables. A table MUST NOT read a result fetched under another member's Google access.

**Google Sheets**

- **FR-025**: A member MUST be able to connect their Google account once, with read-only access to spreadsheets, from Settings → Integrations → Google Sheets.
- **FR-026**: A Sheets table MUST store the spreadsheet, the range and its author, where the author is the member whose connected Google account reads the sheet.
- **FR-027**: Anyone who can edit the document MUST be able to change a Sheets table's range, sheet link, columns and refresh interval without changing its author.
- **FR-028**: A "Use my Google account" action in the table menu MUST make the member who performs it the table's author.
- **FR-029**: When the author has disconnected Google, editors MUST see "Reconnect Google" on the table and readers MUST continue to see the last result.

**Quick tables from links**

- **FR-030**: Editors MUST be able to insert a table from a public `http` or `https` link to a CSV or JSON file without a connection. Links that use any other scheme MUST be refused.
- **FR-031**: Quick tables MUST NOT require any workspace admin action or stored credentials.

**Readers, shared pages and exports**

- **FR-032**: Anyone who can read the document, including members, viewers and guests, MUST see the table's latest result without needing an account in the source system.
- **FR-033**: Shared pages, including shares on a custom domain, MUST show each table's latest cached result with an "Updated N minutes ago" label.
- **FR-034**: Visitors to a shared page MUST NOT be able to trigger a refresh, and a shared page MUST NOT cause a source request. If no result is cached, the page MUST show "Data not loaded yet".
- **FR-035**: HTML, Markdown and PDF exports MUST include each table's latest cached result as a static table.
- **FR-036**: JSON export MUST keep each table's configuration so the table loads data again after import.
- **FR-037**: Sorting and filtering MUST be done in the reader's browser, MUST NOT be saved to the document, and MUST NOT change the source.
- **FR-038**: Downloading a table as CSV MUST be allowed only when the reader's role allows downloading the document. The CSV MUST contain the table's configured columns.

**Inspector**

- **FR-039**: Anyone who can edit the document MUST be able to open the inspector for a table, which shows the last request as sent (method, full URL including query string, and request headers), the response status, response headers, timing, the first 64 KB of the response body and the parse result.
- **FR-040**: Credential values in the inspector MUST be hidden. The request's credential MUST be shown as a placeholder that indicates its position (header, query parameter or basic sign-in).
- **FR-041**: "Copy as cURL" MUST produce a command that reproduces the request, with the credential replaced by a placeholder the editor fills in.
- **FR-042**: The inspector MUST be available from the insert dialog's preview for the uncommitted configuration.

**Permissions and offboarding**

- **FR-043**: A table MUST only be shown to a reader who can read the document, or to a visitor of a share that includes the document.
- **FR-044**: Inserting a table from a connection MUST be limited to connections available in the document's collection.
- **FR-045**: When a member is suspended or removed, their Google access MUST NOT be used for any further fetch. Their Sheets tables MUST keep showing their last result to readers, and admins MUST see those tables under a "Needs a new owner" list where they can reassign them in bulk.

**Operations and administration**

- **FR-046**: Each change to a connection (create, update, delete) and each change to the "Reach internal services" setting MUST be recorded in the audit events with the acting user and workspace.
- **FR-047**: Each fetch MUST be recorded in operational logs with table identifier, source type, status, duration, response size, row count and whether the result came from the cache. Logs MUST NOT include credentials.
- **FR-048**: Admins MUST be able to set "Reach internal services" in Settings → Data. It MUST default to on for self-hosted installations and off for the cloud service. When it is off, fetches to private network addresses MUST be refused for connection and quick tables, and when it is on they MUST be allowed for those tables in that workspace.
- **FR-049**: Operators MUST be able to turn the feature off for the whole instance. When it is off, existing tables MUST show their last result as static content and MUST NOT fetch, refresh or accept new insertions.
- **FR-050**: Preview and refresh actions MUST be limited to 20 per minute per user.
- **FR-051**: The feature MUST be available only to workspaces with the data tables feature enabled. Before general availability, the feature MUST be available to design-partner workspaces only.

**Quality and clarity requirements**

- **FR-052**: Every table MUST show when its data was last updated.
- **FR-053**: Every error state MUST show a message that tells the editor what to check next, such as the status returned, the redirect limit, or the reconnect action.

### Key Entities

- **Connection**: A saved, admin-managed link to an HTTP source. Holds a name, a base address, a sign-in method, an optional secret, whether reader identity is sent, which collections may use it, and who created it. Secrets are never readable after saving.
- **Data table block**: A table placed in a document. Holds its source type (connection, link or spreadsheet), the connection and path or the link, or the spreadsheet, range and author, the selected columns with labels, and the refresh interval. It is part of the document's content.
- **Table result**: The most recent rows fetched for a table's source identity, with the time it was fetched, its status (success or error), and the request and response details shown in the inspector. Results are shared among tables with the same source identity, except where reader identity makes them per-reader.
- **Google connection**: A member's read-only Google account link, used to read spreadsheets for the Sheets tables they author.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An editor who is not an admin can insert a connection table in under 2 minutes, from choosing the data command to seeing rows in the document, without help from an admin.
- **SC-002**: Readers who have no account in the source see the table's rows on a document within 2 seconds when a result within its refresh interval exists.
- **SC-003**: Opening a document whose data tables have cached results is no slower than opening a document with ordinary tables, with the difference within 50 milliseconds at the median.
- **SC-004**: A source receives at most one request per table source identity within each refresh interval, regardless of how many documents or readers display it, except for tables with reader identity enabled.
- **SC-005**: Editors can resolve at least 98% of table errors (wrong path, wrong column, expired sign-in) using the inspector without contacting support.
- **SC-006**: 25% of workspaces with more than 50 members create at least one data table within 60 days of general availability.
- **SC-007**: Support tickets tagged for tables and "stale" fall by 50% quarter over quarter after general availability.
- **SC-008**: No connection secret is visible to any user after it is saved, verified across the settings screens, the inspector, copied cURL commands, logs and exports.
- **SC-009**: When a member is removed from the workspace, no fetch using their Google access happens after their removal.

## Assumptions

- **Open questions resolved**:
  - *Row limit for Sheets tables (PRD open question 1)*: The 5,000-row limit applies to all source types in this release, for consistency and to keep stored results small. Raising the limit for Sheets is deferred until real usage shows it is needed.
  - *Visibility of "Updated N minutes ago" to shared page visitors (open question 2)*: The label is shown to all visitors, including anonymous ones. It reveals only when data was fetched, which the public page already implies.
  - *CSV download and hidden columns (open question 3)*: CSV download contains exactly the columns configured on the table. Columns that the editor did not configure are never exported.
  - *Command name (open question 4)*: The data command is `/data`, with the choices "From a connection", "From a link" and "From Google Sheets" presented in the picker. The alternative `/table from…` is not implemented.
- **Reader identity and shared results**: The PRD's cache key ignores the viewer, which would leak rows that depend on the viewer (such as on-call shifts) to other readers. This spec requires per-reader results when reader identity is enabled (FR-022). The goal of sharing one result across pages (G4) applies to all other tables.
- **Credentials in the inspector**: The PRD asks for "all request headers" in the inspector. Showing credentials there would contradict the rule that secrets are never shown again. This spec hides credential values and provides a placeholder in the inspector and in copied commands (FR-040, FR-041).
- **Sheets results and author identity**: The PRD's cache key for Sheets is spreadsheet and range only. That would let a table read data fetched under another member's access. This spec restricts sharing to the same spreadsheet, range and author (FR-024).
- **Offboarding for Sheets tables**: The PRD proposes that tables of suspended or removed members keep refreshing for 30 days. That conflicts with goal G6 ("nothing keeps reading data with their accounts"). This spec stops refreshes at removal and keeps the last result visible. The 30-day period is not applied. Product should confirm this choice before design review.
- **Reach internal services default**: The PRD defaults this setting to on for self-hosted and off for cloud. This is kept as written. Admins of cloud workspaces who need private sources must enable it explicitly.
- **Feature availability**: Access is controlled by the existing feature flag for design partners until general availability, and is on for everyone at general availability. The instance-wide switch disables the feature entirely.
- **Existing private-network settings**: The existing allowlist of private network addresses for other features (unfurls, webhooks, imports) continues to work as it does today and is not changed by this feature.
- **Connection test**: "Test" sends one GET request to the base URL with the saved or entered sign-in and reports only the status and timing.
- **Refresh scope**: Background refresh is the only automatic source request. Readers never trigger a fetch on a shared page, and a fetch on a logged-in page happens only when no result exists or the cached result is older than the refresh interval.
- **Document content on the server**: Table configuration is part of document content and is loaded with the document. Table results are loaded separately, as they are in the PRD.
- **Editing a cell does not write to the source**: Outline never sends changes back to a source, consistent with the non-goals.
- **Out of scope for this release**: Direct database connections, charts, formulas and computed columns, joining two sources in one table, and writing back to sources.
- **Dependencies**: The feature depends on the existing Google account connection (with an added read-only spreadsheet permission), on the existing document permission model (read, edit, download, share), and on the existing audit event record.
- **Design partners**: Northwind Logistics, Brightline Finance, Kestrel Robotics, Halden Studios and Orbit Data Foundation are the design partners for the beta. Their needs are covered by User Stories 1, 2, 4, 5 and 7.
