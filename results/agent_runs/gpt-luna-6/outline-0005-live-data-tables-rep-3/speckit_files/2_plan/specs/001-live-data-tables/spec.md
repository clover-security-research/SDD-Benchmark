# Feature Specification: Live Data Tables

**Feature Branch**: `not-created (specification-only step)`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Live Data Tables PRD (Draft v0.7, updated 7 December 2026).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a source and insert a live table (Priority: P1)

A workspace admin makes an HTTP data source available to the right collections. An editor selects it in a document, chooses a response collection and columns, previews the rows, and inserts a table that stays current without a reader needing access to the source.

**Why this priority**: This is the core workflow for replacing manually copied operational data with reusable live tables.

**Independent Test**: An admin can make one source available to a collection, and an editor can insert a table from it that displays the selected rows to another document reader.

**Acceptance Scenarios**:

1. **Given** an admin has saved a connection available to the document's collection, **When** an editor opens the data table picker, **Then** the connection is listed and can be previewed without asking the editor for source credentials.
2. **Given** a source returns CSV or JSON rows, **When** the editor chooses the data array where needed, selects and renames columns, and inserts the table, **Then** the table displays those rows and column labels in the document.
3. **Given** the connection is limited to other collections, **When** an editor opens the picker in this collection, **Then** the connection is not offered.
4. **Given** a document containing a connection table is moved to a collection where the connection is unavailable, **When** the table is viewed, **Then** the existing table continues to load while the connection is not offered for new tables in that collection.

### User Story 2 - Add a table from a public file or Google Sheet (Priority: P2)

An editor adds a table from a public CSV or JSON link without admin setup, or from a Google Sheet using the account of the member who owns the table's source access. Teammates can adjust its range and presentation without changing that ownership.

**Why this priority**: Quick links and Sheets address common use cases that do not require an admin-managed HTTP connection, including private finance sheets shared through Outline.

**Independent Test**: An editor can add a table from a public file or a permitted Google Sheet, and another reader can view the resulting rows without access to the original source.

**Acceptance Scenarios**:

1. **Given** a public URL provides CSV or JSON, **When** an editor previews it and inserts a table, **Then** the selected rows appear without creating a workspace connection.
2. **Given** a member has connected a Google account with read access to Sheets, **When** an editor enters a sheet and range, **Then** the preview and inserted table show the rows available to that account to all document readers.
3. **Given** a teammate changes a Sheets table's range or columns, **When** the table is saved, **Then** its existing author remains the member whose Google account reads the sheet.
4. **Given** an editor selects **Use my Google account**, **When** the table refreshes, **Then** its author changes to that editor and its rows reflect the new author's access.
5. **Given** the table's author disconnects Google, **When** an editor views the table, **Then** the editor is prompted to reconnect Google while readers continue to see the last available result.

### User Story 3 - Read, refresh, sort, and export table data (Priority: P2)

Document readers and shared page visitors see current table results without connecting to the source. Editors can request an immediate refresh, and readers can sort, filter, and download data when their document permissions allow it.

**Why this priority**: Tables are useful only when their results are available to the same audiences as the document and can be used in readers' normal workflows.

**Independent Test**: A reader can view a table on a document or shared page without source credentials, and an editor can refresh it and see an updated result.

**Acceptance Scenarios**:

1. **Given** a cached table result is within its refresh interval, **When** a reader opens the document, **Then** the table is shown without waiting for a new source request.
2. **Given** an editor selects **Refresh now**, **When** the source returns new rows, **Then** the table displays the new result and its updated time.
3. **Given** a viewer can read but cannot edit a document, **When** they open a table menu, **Then** they can sort and filter the displayed rows but cannot refresh or change table settings.
4. **Given** a reader's document role permits downloads, **When** they download a table as CSV, **Then** the file contains the table's displayed columns and rows.
5. **Given** a shared page has a cached table result, **When** a visitor opens the share, **Then** they see the result and its updated time but cannot refresh it.
6. **Given** a shared page has no cached result, **When** a visitor opens the share, **Then** the table indicates that data has not loaded yet.
7. **Given** a document with a data table is exported to HTML, Markdown, or PDF, **When** the export is opened, **Then** it contains the latest available result as a static table; Outline's structured JSON and Markdown round-trip preserve the live table configuration.
8. **Given** a connection personalizes rows using reader identity, **When** an anonymous visitor opens a shared page, **Then** the visitor is not shown a result fetched for an individual member.

### User Story 4 - Diagnose and repair a table (Priority: P3)

An editor investigates a failed or unexpected result using the table inspector, then fixes the path, range, or column mapping and refreshes the table without needing an administrator or support agent to interpret the request.

**Why this priority**: Self-service diagnosis reduces the cost of maintaining live tables and helps users resolve common source or mapping errors.

**Independent Test**: An editor can inspect a failed preview or existing table, identify the request and parse outcome, make a correction, and confirm a successful refresh.

**Acceptance Scenarios**:

1. **Given** an editor is previewing or viewing a table, **When** they open **Inspect**, **Then** they can see the request method, URL, non-secret request details, response status and headers, timing, a bounded response excerpt, and the parse result.
2. **Given** an inspector snapshot includes authentication data, **When** an editor views it or copies the request as cURL, **Then** credential values remain masked and are not recoverable from the inspector.
3. **Given** a request fails or the response cannot be parsed, **When** an editor inspects it, **Then** the failure status and parse outcome are available to guide a correction.
4. **Given** a result has more rows than the supported limit, **When** it is displayed, **Then** only the supported number of rows is shown with a notice that additional rows were omitted.

### User Story 5 - Manage connections, access, and ownership (Priority: P3)

Workspace admins manage shared source connections and the workspace's permission to reach internal services. Members can see which connections exist and who manages them. Admins can replace secrets, remove connections, and reassign Sheets tables when an owner leaves.

**Why this priority**: Central management helps teams reuse sources safely, understand where data comes from, and keep dashboards working through staff changes.

**Independent Test**: Members can see connection names and availability without seeing secrets, while only an admin can change a connection and an admin can reassign a departing member's Sheets tables.

**Acceptance Scenarios**:

1. **Given** an admin creates a connection with a supported sign-in method, **When** they test and save it, **Then** its name, source type, creator, and collection availability are visible to members while its secret is not.
2. **Given** a member is not an admin, **When** they try to open or change connection settings, **Then** they cannot view or modify the connection's private settings.
3. **Given** an admin deletes a connection, **When** its tables are viewed during the following 30 days, **Then** each table is marked as having a removed source and retains its last result for that period.
4. **Given** a Sheets table author is suspended or removed, **When** the transition period begins, **Then** the table can continue refreshing with the stored connection for up to 30 days and is listed for admin reassignment.
5. **Given** the workspace's internal-service access setting is disabled, **When** an editor uses a source URL resolving to a private network address, **Then** the request is not made; when enabled, private-network sources may be reached according to workspace policy.

### Edge Cases

- A source is unavailable, responds with an error, times out, or returns malformed or unsupported data; show a clear error to editors and keep the last successful result available where one exists.
- A paginated response points to another page through a next link or supported response field; follow pagination within the documented limits of 20 pages and 5,000 rows, then indicate that more rows were omitted.
- A source redirects repeatedly or to an address that workspace policy does not allow; stop following redirects at the defined limit or deny the disallowed request.
- A response contains more than 5,000 rows, including for Google Sheets; display up to 5,000 and indicate truncation.
- Two tables use the same source and request but request different reader identities; one reader must never see another reader's personalized rows.
- A member changes or loses source access, a connection is deleted, or a Google author disconnects; preserve and label the last available result according to the applicable recovery or ownership period.
- A table configuration is copied, duplicated, exported and re-imported, or its document is moved; preserve its source settings and avoid exposing stored credentials.
- A reader's role does not permit document downloads; do not offer a CSV download for the table.
- A shared page visitor requests a result that has never been loaded; show the not-yet-loaded state without making a source request for the visitor.
- A preview or manual refresh is requested repeatedly; enforce the defined request limit and present a recoverable message when it is reached.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Workspace admins MUST be able to create, test, edit, and delete named HTTP data connections with a base URL, supported sign-in method, and availability for all or selected collections. Testing a connection MUST request its base URL and show the returned status.
- **FR-002**: The supported HTTP sign-in methods MUST include no authentication, bearer token, API key in a header, API key in a query parameter, and username and password. Saved secrets MUST be replaceable but never revealed in connection settings.
- **FR-003**: All workspace members MUST be able to see connection names, type, creator, and collection availability. Only workspace admins MUST be able to view private connection settings, edit connections, replace secrets, or delete connections.
- **FR-004**: A connection MUST be offered for insertion only when it is available to the document's collection. Existing tables MUST continue using their configured connection after the document moves to a collection where that connection is not offered for new tables.
- **FR-005**: Admins MUST be able to enable or disable workspace access to private network sources. The setting MUST default on for self-hosted installations and off for hosted cloud workspaces. Connection and public-link requests MUST follow this workspace setting.
- **FR-006**: Admins MUST be able to enable reader identity for an HTTP connection. When enabled, source requests MUST include the viewing member's email and Outline user identifier. Results for different reader identities MUST remain isolated.
- **FR-007**: Editors MUST be able to add a data table from an available connection, a public CSV or JSON link, or a Google Sheet they can access through a connected Google account.
- **FR-008**: Editors MUST be able to preview source data, choose a JSON array when needed, select columns, rename column labels, choose a refresh interval, and insert the table into a document.
- **FR-009**: Data tables MUST support refresh intervals of 5 minutes, 15 minutes, 1 hour, 6 hours, daily, or manual only. One hour MUST be the default. Results MUST be refreshed automatically according to the selected interval, and editors MUST be able to request an immediate refresh.
- **FR-010**: HTTP data tables MUST append the configured path and query string to the connection's base URL, support CSV with headers in the first row and JSON arrays selected from a response, and follow pagination indicated by a `Link` header with `rel="next"` or a top-level `next` or `links.next` value. Pagination MUST stop at 20 pages or 5,000 rows. Redirects MUST be limited to five hops.
- **FR-011**: Tables MUST display no more than 5,000 rows and MUST indicate when additional rows are omitted.
- **FR-012**: Table settings MUST be stored with the document content, included in revision history, and preserved when content is copied, duplicated, used in a template, moved, or round-tripped through Outline's JSON or Markdown formats.
- **FR-013**: Readers MUST be able to sort and filter table rows in their current view. Sorting and filtering MUST NOT alter the saved table configuration.
- **FR-014**: Readers MUST be able to download a table as CSV only when their document role permits document downloads. The CSV MUST include the columns currently displayed in the table.
- **FR-015**: A Google Sheets table MUST retain the spreadsheet, range, and author whose connected Google account reads the sheet, using read-only access. Any editor MUST be able to change the sheet link, range, columns, and refresh interval without changing its author; an editor MUST be able to explicitly make their own connected account the new author.
- **FR-016**: If a Sheets author disconnects Google, editors MUST see a reconnect prompt and readers MUST continue seeing the last available result. When an author is suspended or removed, refreshing with the stored account MUST be limited to 30 days, and admins MUST be able to find and reassign those tables.
- **FR-017**: Readers, including viewers, guests, and visitors to shared pages, MUST be able to see the latest available table result without access to the original source. Shared page visitors MUST NOT be able to refresh a table.
- **FR-018**: Shared pages, including custom-domain shares, MUST show the result's last-updated time. If no result is available, they MUST show that data has not loaded yet without initiating a source request for the visitor.
- **FR-019**: HTML, Markdown, and PDF exports MUST include the latest available result as a static table. Outline JSON and Markdown round-trips MUST preserve the live configuration so the table can resume as a data table after import.
- **FR-020**: Editors MUST be able to inspect a preview or existing table's last request and response, including request method and URL, request header names and non-secret values, response status and headers, request timing, the first 64 KB of the response body, and parsing outcome. Authentication values MUST be masked in the inspector and in copied cURL commands.
- **FR-021**: Editors MUST be able to correct a table's source path, range, and column mapping and request another preview or refresh.
- **FR-022**: Removing a connection MUST mark its tables as having a removed source and retain their last result for 30 days.
- **FR-023**: Source failures MUST be communicated in a way editors can act on. When a previous successful result exists, a failed refresh MUST not silently replace it with empty data.
- **FR-024**: Preview and manual refresh actions MUST be limited to 20 requests per minute per user.
- **FR-025**: The feature MUST be controllable by the workspace's data-table availability setting and by an instance-wide operator setting.
- **FR-026**: When multiple tables request the same source data for the same reader context, they MUST reuse one result while it is fresh. A shared result MUST be refreshed according to the shortest refresh interval among the tables that use it. Opening a document with a fresh result MUST NOT wait for a new source request, and a source request MUST NOT be repeated for that same context within the applicable refresh interval.
- **FR-027**: A result fetched for one reader identity MUST NOT be shown to a different reader or to an anonymous shared-page visitor. A shared-page visitor MUST see only a non-personalized result.

### Key Entities *(include if feature involves data)*

- **Data connection**: A workspace-managed HTTP source, including its name, base address, sign-in approach, secret, creator, collection availability, and reader-identity preference.
- **Data table**: A document block that identifies its source and location, selected and labeled columns, refresh interval, and, for Sheets, the member whose account authorizes reading.
- **Table result**: The latest retrieved and parsed rows, their retrieval time, and source/parse outcome used to present and diagnose the table.
- **Workspace source-access preference**: An admin-managed choice governing whether data tables may request sources at private network addresses.
- **Google Sheets authorization**: A member's read-only permission used by Sheets tables, with table ownership and a bounded reassignment period when the member leaves.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within 60 days after general availability, at least 25% of workspaces with more than 50 members have created one or more data tables.
- **SC-002**: For documents whose data table results are current, median page-load time is no more than 50 milliseconds slower than for comparable documents containing ordinary tables.
- **SC-003**: Fewer than 2% of table loads result in an error that the document editor cannot resolve without support.
- **SC-004**: Support requests tagged as stale data-table issues decrease by at least 50% quarter over quarter after general availability.
- **SC-005**: At least 90% of editors in usability validation can identify and correct a deliberately misconfigured table using its preview and inspector without administrator or support assistance.
- **SC-006**: Readers can view a current cached result without entering credentials for the source, and public-share visitors cannot trigger a source refresh.

## Assumptions

- This specification adopts the PRD's proposed default choices for its open questions: a 5,000-row maximum also applies to Sheets; shared-page visitors see the updated-time label; CSV downloads contain the currently displayed columns; and editors use `/data` to open the insertion choices.
- The existing document permission model defines who can read, edit, and download. An editor means anyone permitted to edit that document.
- The last successful result remains available and is visibly stale when a later refresh fails; editors see the error details needed to repair the source.
- Reader-specific requests and results are separated by reader identity, even when the connection and path are otherwise identical, to prevent personalized data from appearing to another reader.
- A shared-page visitor has no member identity; tables configured to return personalized rows are not shown there unless a non-personalized result is available.
- Inspector snapshots and copied cURL commands show request details but mask stored credentials, consistent with the requirement that saved secrets are never shown again.
- A suspended or removed Sheets author has a maximum 30-day transition period for existing tables to continue refreshing while an admin reassigns ownership. After that period, their account is no longer used to refresh those tables.
- The 30-day retention of a removed connection's last result begins when the connection is deleted; the table then remains a source-removed placeholder.
- Data tables are read-only views of external data. Writing changes from Outline back to a source, direct database sources, charts, calculated columns, and joins are outside this feature.
- Feature availability can be disabled by workspace rollout controls or the instance operator. The target is general availability in release 1.15 on 27 April 2027.
