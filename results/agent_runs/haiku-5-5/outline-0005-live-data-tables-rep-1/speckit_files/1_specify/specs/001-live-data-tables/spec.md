# Feature Specification: Live Data Tables

**Feature Branch**: `001-live-data-tables` (name only; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Live Data Tables" (PRD Draft v0.7, 7 December 2026)

## User Scenarios & Testing *(mandatory)*

Terms used in this specification:

- **Source**: an external service or file that holds the rows, reached over the web (a JSON or CSV endpoint, a public file link, or a Google Sheets range).
- **Connection**: a saved source that a workspace admin sets up once, with its address and sign-in, and that editors can then use without credentials.
- **Data table**: a table block inside a document that fills itself from a source and refreshes on a schedule.
- **Result**: the rows most recently loaded for a data table, plus the record of the request that produced them.
- **Author** (Google Sheets tables only): the member whose connected Google account reads the sheet.

### User Story 1 - Admin connects a source once (Priority: P1)

A workspace admin opens Settings → Data, creates a connection with a name, an address, and a sign-in method, checks that the address responds, chooses which collections may use it, and saves. Other members never see the secret.

**Why this priority**: Every connection-based table depends on a connection. It is the smallest slice that unlocks the main value (G2: set up once, use everywhere).

**Independent Test**: As an admin, create a connection to a test endpoint that requires a bearer token, run the test, save, and confirm the connection appears in the list for members while its secret cannot be read back.

**Acceptance Scenarios**:

1. **Given** an admin on Settings → Data, **When** they create a connection with a name, an `https` address, and a bearer-token sign-in, and run Test, **Then** the result shows the HTTP status the address returned, and nothing is saved until they save.
2. **Given** a saved connection, **When** an admin opens its settings, **Then** the secret is not displayed; the form shows only that a secret is set and allows it to be replaced.
3. **Given** a member who is not an admin, **When** they open Settings → Data, **Then** they see every connection's name, type, creator, and availability, but cannot open, edit, or delete any connection.
4. **Given** an admin enters an address that does not use `http` or `https`, **When** they try to save, **Then** saving is refused with a message that names the allowed schemes.

---

### User Story 2 - Editor adds a table from a connection and readers see live data (Priority: P1)

An editor types `/data` in a document, chooses a connection available in the document's collection, enters a path, checks a live preview of the first 50 rows, chooses and renames columns, sets the refresh interval, and inserts the table. Anyone who can read the document then sees the rows, can sort them, and can download them as CSV if their role allows downloads.

**Why this priority**: This is the core value of the feature: a table that is current without copy-pasting, used by people without access to the source (G1, G2, G3).

**Independent Test**: With one connection set up, insert a table from it into a document, confirm the preview and the inserted table show the same rows, then open the document as a different member and as a viewer and confirm the rows are visible and sortable.

**Acceptance Scenarios**:

1. **Given** an editor in a collection that a connection is available in, **When** they type `/data`, choose "From a connection", and pick that connection, **Then** the picker lists only connections available in that collection.
2. **Given** a path that returns a JSON object, **When** the editor enters the path and selects the array to use (for example `$.data.rows`), **Then** the preview shows the first 50 rows of that array with its fields offered as columns.
3. **Given** a CSV response, **When** the editor previews it, **Then** the first row is used as column headers.
4. **Given** an inserted table, **When** a viewer opens the document, **Then** they see the table without needing an account in the source, and can sort it by any column without the sort being saved to the document.
5. **Given** a viewer whose role allows downloads, **When** they download the table, **Then** they receive a CSV of the configured columns with the renamed headers; **Given** a role that cannot download the document, **Then** no download is offered.

---

### User Story 3 - Quick table from a public link (Priority: P2)

An editor pastes a link to a CSV or JSON file after `/data` and chooses "From a link". They preview, choose columns, and insert. No connection or admin is needed.

**Why this priority**: Covers the smallest use case (a public file) with no admin set-up, and extends the feature beyond connections.

**Independent Test**: Paste a link to a public CSV file into a new table, confirm the preview, insert it, and confirm a reader sees the rows.

**Acceptance Scenarios**:

1. **Given** a link to a public CSV file, **When** an editor previews and inserts it, **Then** the table shows the file's rows under the header row.
2. **Given** a link that is not `http` or `https`, **When** the editor tries to preview it, **Then** the preview is refused with a message explaining the link must be a web address.

---

### User Story 4 - Editor diagnoses and fixes a broken or wrong table (Priority: P2)

When a table shows an error or unexpected data, an editor opens the table menu and chooses **Inspect**. They see the request exactly as it was sent, the response status and timing, the first 64 KB of the body, and the parse result. They can copy the request as a cURL command, fix the path or columns, and refresh.

**Why this priority**: Reduces support load and lets editors fix their own tables (G5, success metric on unresolved errors).

**Independent Test**: Create a table with a deliberately wrong path, open Inspect, confirm the full URL and headers, the status, and the body are shown; copy as cURL; correct the path; refresh; confirm the table now shows rows.

**Acceptance Scenarios**:

1. **Given** a table whose last fetch returned HTTP 404, **When** an editor opens Inspect, **Then** they see the method, the full URL including query string, every request header, the status, timing, response headers, and the first 64 KB of the raw body.
2. **Given** a table that uses a connection with a secret, **When** an editor opens Inspect or copies the request as cURL, **Then** the secret value is masked and the cURL command contains a clearly marked placeholder where the secret goes.
3. **Given** the editor corrects the path, **When** they choose Refresh now, **Then** the table shows the new result and Inspect shows the new request.
4. **Given** a viewer or shared-page visitor, **When** they look for Inspect, **Then** it is not offered.
5. **Given** the insert dialog's preview, **When** the editor opens Inspect there, **Then** they see the same information for the preview request before inserting.

---

### User Story 5 - Tables stay fresh without hammering sources (Priority: P2)

Each table refreshes on its chosen interval (5 minutes, 15 minutes, 1 hour by default, 6 hours, daily, or manual only). Readers do not wait for a source when a stored result exists. When many documents show the same source request, the source receives one request per interval. Editors can choose Refresh now.

**Why this priority**: Keeps data current (G1) and keeps pages fast and polite to sources (G4). Without it, tables would be stale or slow.

**Independent Test**: Put the same source request into three documents, open all three with several readers, and count the requests the source receives over one refresh interval.

**Acceptance Scenarios**:

1. **Given** a stored result for a table, **When** a reader opens the document, **Then** the stored result is shown immediately, with an "Updated N minutes ago" label, and no wait for the source.
2. **Given** a table with a 1-hour interval whose result is 70 minutes old, **When** a reader opens the document, **Then** the old result is shown at once and a background refresh starts, so the next reader sees a result under one hour old.
3. **Given** three documents and many readers that all use the same request to the same source, **When** one refresh interval passes, **Then** the source receives at most one request for that request.
4. **Given** an editor who chooses Refresh now, **When** they confirm, **Then** the table fetches from the source and shows the new result; more than 20 preview or refresh requests per minute from one user are refused with a retry message.
5. **Given** a table that a reader has viewed in the last 7 days, **When** its result passes its interval, **Then** the result is refreshed in the background without any reader action.
6. **Given** a source that fails on refresh, **When** readers open the table, **Then** they see the last successful result labelled with its age, and editors also see the error and its time.

---

### User Story 6 - Google Sheets tables (Priority: P3)

A member connects their Google account once (read-only). In a document, an editor types `/data`, chooses "From Google Sheets", pastes a sheet link and a range such as `KPIs!A1:H40`, and inserts. The table reads the sheet with the author's account, so readers without access to the sheet still see the rows. Any editor can later change the range, columns, or interval, and can take over authorship with **Use my Google account**.

**Why this priority**: High value for finance-style dashboards, but it depends on per-member Google connections and more involved ownership rules, so it follows connection and link tables.

**Independent Test**: As member A (with sheet access), insert a Sheets table; open the document as member B and as a viewer with no sheet access; confirm both see the rows. Disconnect A's Google account and confirm editors see "Reconnect Google" while readers still see the last result.

**Acceptance Scenarios**:

1. **Given** a member who has not connected Google, **When** they choose "From Google Sheets", **Then** they are told to connect Google first, with a link to Settings → Integrations → Google Sheets.
2. **Given** a Sheets table authored by member A, **When** editor B changes the range, columns, or interval, **Then** the author stays member A and the table keeps loading with A's access.
3. **Given** editor B, **When** they choose **Use my Google account** from the table menu, **Then** B becomes the author and later refreshes use B's Google account.
4. **Given** member A disconnects Google, **When** an editor opens the document, **Then** the table shows "Reconnect Google" to editors and the last result to readers.

---

### User Story 7 - Shared pages and exports show the latest data (Priority: P2)

On a public share (including a custom domain) the table shows the latest stored result with an "Updated N minutes ago" label. Visitors cannot refresh. HTML, Markdown, and PDF exports include each table's latest result as a static table. JSON export keeps the table's configuration so it becomes live again after import.

**Why this priority**: Public docs and exported runbooks are a stated need (Orbit Data Foundation), and 18% of shared pages contain a table.

**Independent Test**: Publish a document with a connection-backed table that has a stored result; open the share in a private window, export to HTML and JSON, re-import the JSON, and confirm the configuration is preserved and the HTML shows the stored rows.

**Acceptance Scenarios**:

1. **Given** a public share with a stored result, **When** a visitor opens it, **Then** they see the rows and an "Updated N minutes ago" label, and no refresh control.
2. **Given** a public share with no stored result for a table, **When** a visitor opens it, **Then** the table shows "Data not loaded yet" and nothing is fetched on the visitor's behalf.
3. **Given** a document export to HTML, Markdown, or PDF, **When** it is produced, **Then** each data table appears as a static table with its latest stored result, or "Data not loaded yet" if none exists; no source is contacted during export.
4. **Given** a JSON export re-imported into a workspace, **When** the document opens, **Then** its data tables show their configuration and load live results.

---

### Edge Cases

- A connection is deleted: its tables show a "Source removed" placeholder and keep the last result for 30 days, after which the result is removed and the placeholder shows no rows.
- A document is moved to a collection where a table's connection is not available: the table keeps loading; only the picker for new tables is affected.
- A table references a connection from another workspace (for example, a pasted table): it shows "Source unavailable" and reveals neither the connection's name nor its address.
- The source responds with HTML, a broken JSON document, or CSV with no header row: the table shows a parse error with the response body available in Inspect.
- The source is slower than 15 seconds or returns more than 10 MB: the fetch stops, is recorded as an error, and the last successful result is kept.
- Pagination returns more than 5,000 rows or more than 20 pages: the table keeps the first 5,000 rows and shows a notice that rows were cut.
- A next-page link or redirect points to a different host than the connection's address: credentials are not sent to that host; pagination stops at that link and the table shows a notice that results may be incomplete. Redirects are followed up to 5 hops.
- A source address resolves to a private network address: the table loads only when **Reach internal services** is on; loopback and link-local addresses (including cloud metadata addresses) are refused in every case.
- Two readers see a table from a connection that sends reader identity: each sees only rows returned for their own identity, and one reader's result is never shown to another.
- A shared-page visitor opens a table from a connection that sends reader identity: they see "Not available on shared pages" because no reader identity exists.
- A member is suspended or removed while they are the author of Sheets tables: those tables stop reading with that member's Google access immediately, keep their last result for readers, and are flagged "Needs a new owner" for editors and admins.
- A table block is missing its identifier (for example, after pasting from an external source): an identifier is assigned on insert and repaired if missing, so the table keeps loading.
- Operators turn the feature off: existing tables show "Data tables are turned off" to readers and editors, and their configuration stays in the document so nothing is lost when the feature is turned back on.
- An editor chooses a sort, then refreshes: the sort is not saved, and the view resets to the document's stored order.

## Requirements *(mandatory)*

### Functional Requirements

**Connections (admins and members)**

- **FR-001**: Workspace admins MUST be able to create, edit, test, and delete a connection. A connection has a name, a base address that uses `http` or `https`, a sign-in method (none, bearer token, API key in a request header, API key in the query string, or username and password), and an availability setting (all collections, or a chosen list of collections).
- **FR-002**: Connection secrets MUST be stored encrypted, MUST NOT be displayed after they are saved, and MUST be replaceable by an admin without reading the previous value.
- **FR-003**: Test MUST send a single request to the base address and show the status returned and whether the source was reachable, without saving the connection.
- **FR-004**: Admins MAY turn on **Send reader identity** for a connection. When it is on, every request for that connection MUST carry the viewing reader's email address and user identifier in request headers, so the source can return rows for that person.
- **FR-005**: Every member MUST be able to see the list of connections (name, type, creator, and availability) in Settings → Data. Only admins MUST be able to open, edit, or delete a connection, and no member MUST be shown a secret.
- **FR-006**: Deleting a connection MUST turn its tables into "Source removed" placeholders that keep the last result for 30 days, after which the stored result is removed.

**Data tables (editors)**

- **FR-007**: A data table MUST be a block in the document. Its configuration (source, connection, path or link, sheet and range, columns, and refresh interval) MUST be part of the document content, so it is versioned, appears in revision history, and is kept by copy-paste, duplication, templates, moves, and JSON or Markdown export and import.
- **FR-008**: Moving a document to another collection MUST NOT stop its existing tables from loading. Collection availability MUST only limit which connections the picker offers for new tables.
- **FR-009**: For a connection table, the path MUST be appended to the connection's base address, and MAY include a query string.
- **FR-010**: When a source response is paginated (through a "next" link in response headers or in the response body), the table MUST follow the next links up to 20 pages or 5,000 rows, whichever is reached first. Redirects MUST be followed up to 5 hops.
- **FR-011**: Credentials MUST NOT be sent to any host other than the host of the connection's base address. A next link that points to a different host MUST NOT be followed; the table MUST show a notice that results may be incomplete.
- **FR-012**: For JSON responses, the editor MUST be able to choose, in the preview, the array of rows to use (for example `$.items` or `$.data.rows`). For CSV responses, the first row MUST be used as column headers.
- **FR-013**: A table MUST show at most 5,000 rows. When rows are cut, the table MUST show a notice saying how many rows were left out.
- **FR-014**: A source that does not respond within 15 seconds, or returns more than 10 MB, MUST be treated as an error. The error MUST be recorded and the last successful result MUST be kept.
- **FR-015**: Editors MUST be able to choose which columns to show, set the header label for each, and see the result in a live preview of the first 50 rows before inserting.
- **FR-016**: The refresh interval MUST be one of: 5 minutes, 15 minutes, 1 hour (default), 6 hours, daily, or manual only.
- **FR-017**: Any user who can edit the document MUST be able to choose Refresh now on a table. Preview and Refresh now requests MUST be limited to 20 per minute per user.
- **FR-018**: Sorting and filtering MUST happen in the reader's browser and MUST NOT be saved to the document.
- **FR-019**: CSV download of a table MUST follow the document's existing download permission. The download MUST contain only the configured columns, using the renamed headers, and MUST NOT contain fields that the editor did not choose.

**Freshness, caching, and sharing of results**

- **FR-020**: When a stored result exists, readers MUST see it immediately, without waiting for the source. The result MUST show its age ("Updated N minutes ago"). If the result is older than the table's refresh interval, a refresh MUST start in the background.
- **FR-021**: Within one refresh interval, the same request to the same source MUST NOT be sent more than once, however many documents or readers display it. Concurrent requests for the same result MUST be shared, not repeated.
- **FR-022**: Tables that a reader has viewed in the last 7 days MUST be refreshed in the background when their result passes its interval, using the same rules as an on-demand refresh.
- **FR-023**: If a refresh fails, the last successful result MUST remain available to readers, labelled with its age. Editors MUST also see that the latest refresh failed and when.
- **FR-024**: For a connection with **Send reader identity** on, results MUST be kept separately for each reader, and a result MUST NOT be shown to a reader other than the one it was fetched for.
- **FR-025**: For Google Sheets tables, a stored result MUST only be used by tables whose author is the same member whose Google account fetched it.

**Google Sheets (members and editors)**

- **FR-026**: Any member MUST be able to connect their own Google account, with read-only access to spreadsheets, from Settings → Integrations → Google Sheets. Disconnecting it MUST be possible at any time.
- **FR-027**: A Sheets table MUST store the spreadsheet, the range, and its author, where the author is the member whose connected account reads the sheet.
- **FR-028**: Any editor MUST be able to change a Sheets table's sheet link, range, columns, and refresh interval. These changes MUST NOT change the author.
- **FR-029**: **Use my Google account** in the table menu MUST make the editor who chooses it the new author. It MUST require that editor to have a connected Google account.
- **FR-030**: If a Sheets table's author has disconnected Google, editors MUST see "Reconnect Google" on that table, and readers MUST keep seeing the last result.

**Shared pages, exports, and the document**

- **FR-031**: Public shares, including those on custom domains, MUST show each data table's latest stored result with an "Updated N minutes ago" label. Visitors MUST NOT be able to refresh a table.
- **FR-032**: If a shared table has no stored result, the visitor MUST see "Data not loaded yet". Visiting a share MUST NOT cause a source to be contacted.
- **FR-033**: For a connection that sends reader identity, a shared-page visitor MUST see "Not available on shared pages" in place of rows.
- **FR-034**: HTML, Markdown, and PDF exports MUST include each table's latest stored result as a static table, or "Data not loaded yet" if none is stored. Exports MUST NOT contact any source.
- **FR-035**: JSON export MUST keep each table's configuration, so that the table loads live results after import.
- **FR-036**: The document, and the shared-document content, MUST include each table's configuration like any other block. Results MUST be loaded separately from the document content.

**Inspector**

- **FR-037**: Anyone who can edit a document MUST be able to open **Inspect** on a table. It MUST show the last request as sent (method, full URL including query string, and every request header), the response status, timing, response headers, the first 64 KB of the raw body, and the parse result.
- **FR-038**: Inspect MUST mask every credential value (bearer token, header key, query key, and password), including in the full URL. **Copy as cURL** MUST produce a command that reproduces the request, with a clearly marked placeholder in place of each masked credential.
- **FR-039**: Inspect MUST be available in the insert dialog's preview, before the table is inserted.
- **FR-040**: Inspect MUST NOT be offered to viewers, shared-page visitors, or anyone who cannot edit the document.

**Permissions and network access**

- **FR-041**: Only users who can edit the document MUST be able to insert a table from a connection (limited to connections available in the document's collection), a link, or a Sheets range, and to change, refresh, or inspect a table.
- **FR-042**: Anyone who can read a document MUST see its data tables, including viewers and guests, without an account in the source system.
- **FR-043**: **Reach internal services** MUST be a workspace setting in Settings → Data, changeable only by admins. It MUST default to on for self-hosted installations and to off for cloud workspaces.
- **FR-044**: When **Reach internal services** is on, tables MAY load from private network addresses. In every case, loopback addresses and link-local addresses (including cloud metadata addresses) MUST be refused.
- **FR-045**: When **Reach internal services** is off, a table pointing to a private network address MUST fail with a message that says the address is not reachable from this workspace, and that an admin can change the setting.

**Offboarding and lifecycle**

- **FR-046**: When a member is suspended or removed, any Sheets table they authored MUST stop reading with their Google access immediately. Its last result MUST remain visible to readers. The table MUST be flagged "Needs a new owner" for editors and admins.
- **FR-047**: Admins MUST be able to reassign several "Needs a new owner" Sheets tables to another member in one action. The new author MUST have a connected Google account.
- **FR-048**: Connection-based and link-based tables MUST NOT depend on the departed member's account. Connection secrets MUST NOT be used on behalf of a departed member.

**Audit, logging, and rollout**

- **FR-049**: Creating, editing, or deleting a connection, and changing **Reach internal services**, MUST be recorded in the workspace activity log with the actor and the workspace.
- **FR-050**: Each fetch MUST be recorded in operational logs with the table identifier, source type, status, duration, size, row count, and whether it was served from storage. Logs MUST NOT contain credentials or row values.
- **FR-051**: An operator setting MUST be able to turn the whole feature off. When it is off, existing tables MUST show "Data tables are turned off" and their configuration MUST remain in the documents.
- **FR-052**: The feature MUST be available only to workspaces with the data table feature flag on during design-partner beta, and to all workspaces at general availability.

### Key Entities

- **Connection**: a saved source owned by a workspace. Attributes: name, base address, sign-in method, secret (never shown again), reader-identity setting, availability (all collections or a list), creator, and deletion state.
- **Data table**: a block inside a document. Attributes: stable identifier, source type (connection, link, or Google Sheets), connection or link or spreadsheet and range, author (Sheets only), columns with labels, and refresh interval. It belongs to exactly one document.
- **Result**: the rows most recently fetched for a request, with the time fetched, when it expires, whether it succeeded, and the request and response record used by Inspect. A result is shared by every table that makes the same request, except for reader-specific and author-specific results (see FR-024 and FR-025).
- **Google account connection**: an existing member link to their Google account with read-only spreadsheet access. A Sheets table depends on its author's connection.
- **Workspace setting**: the **Reach internal services** preference, which governs whether tables may load from private network addresses.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A trained editor can insert a table from an existing connection, from preview to inserted table, in under 3 minutes.
- **SC-002**: For documents whose tables have stored results, opening the document adds no more than 50 ms of median load time compared with an equivalent document that has ordinary tables.
- **SC-003**: For a single source request, the source receives at most one request per refresh interval, regardless of the number of documents and readers showing that request. This is verified by counting requests during a test window.
- **SC-004**: Readers see a stored result without waiting for the source in 100% of page views where a stored result exists.
- **SC-005**: Fewer than 2% of table loads end in an error that the editor cannot resolve without support, measured as support tickets tagged for tables per 1,000 tables.
- **SC-006**: In a usability test, at least 90% of editors can diagnose and correct a table with a wrong path or column mapping using Inspect, without asking an admin.
- **SC-007**: No reader ever sees rows fetched for a different reader or with a different Google author. This is verified by test cases across at least two readers and two authors.
- **SC-008**: No credential value appears in any inspector view, copied cURL command, log entry, or response returned to any user. This is verified by test cases.
- **SC-009**: After a member is suspended or removed, none of their Sheets tables reads from the source with that member's Google access in the next refresh cycle (no more than 5 minutes later).
- **SC-010**: Within 60 days of general availability, at least 25% of workspaces with more than 50 members create at least one data table.
- **SC-011**: Support tickets tagged for tables that mention stale data are reduced by 50% quarter over quarter after general availability.

## Assumptions

Decisions made without further input. Where the PRD left a choice open or two PRD statements conflict, the decision is recorded here.

- **Offboarding conflict (PRD §12 vs G6)**: PRD §12 keeps a removed member's Sheets tables refreshing with their Google connection for 30 days; G6 requires that nothing keeps reading with their accounts. This specification follows G6 (FR-046). Readers keep the last result, and admins reassign the table in bulk. If the product team wants a grace period, it must be a separate decision that reads only with a successor's account.
- **Reader identity and caching (PRD §8.4 vs FR-024)**: The PRD cache key does not include the reader. Results for connections with **Send reader identity** on are kept per reader so one reader's rows never reach another. As a result, G4's sharing applies to connections without reader identity and to link tables only. Shared-page visitors have no reader identity, so those tables show "Not available on shared pages" (FR-033).
- **Sheets result sharing (FR-025)**: Results are shared only between tables with the same author, so a teammate without access to a sheet cannot read a result fetched with another member's account.
- **Freshness (G1 vs "never wait")**: Readers always see a stored result right away, even when it is older than its interval, and a background refresh is started. The guarantee that data is "no older than its refresh interval" is met in practice by background refresh every 5 minutes (FR-022) and by the label showing the age. If a source is down, the last good result remains visible with its age (FR-023).
- **Limits**: The 5,000-row cap, the 20-page cap, the 5-hop redirect cap, the 15-second timeout, and the 10 MB size cap come from the PRD. They apply to all sources in version 1, including Google Sheets. Raising the Sheets row cap (PRD open question 1) is deferred until there is evidence that 5,000 rows is too few for wide sheets.
- **Shared-page freshness label (PRD open question 2)**: The "Updated N minutes ago" label is shown to shared-page visitors as well as signed-in readers, because it helps readers judge whether the public data is current and reveals no personal information.
- **CSV download and hidden columns (PRD open question 3)**: A download contains only the columns the editor configured, with the renamed headers. Source fields that were not chosen are never included, which keeps the download in line with what the table shows.
- **Trigger word (PRD open question 4)**: The slash command is `/data`. The label can change without affecting behaviour; the decision is left to design.
- **Credential masking (FR-038)**: The PRD asks for "all request headers" in Inspect and "secrets never shown again". Credential values are masked in every inspector view and cURL output. Editors still see the header names and the masked form, which is enough to see what was sent.
- **Private network and metadata addresses (FR-044)**: "Reach internal services" allows private network addresses only. Loopback and link-local addresses stay blocked, to prevent reaching host-local services and cloud metadata endpoints. The existing operator allowance for private addresses continues to apply to the rest of Outline (unfurls, webhooks, imports) and is unchanged.
- **Credentials and redirects (FR-011)**: Credentials are never sent to a different host, even on redirect or pagination.
- **Default availability**: A document that is not inside any collection can use only connections marked "all collections".
- **Cross-workspace tables (edge case)**: A table that refers to a connection from another workspace shows "Source unavailable" and reveals nothing about that connection.
- **Failed refresh**: Failed refreshes keep the last successful result and do not clear the table (FR-023).
- **Sorting is not saved (FR-018)**: Sorting and filtering are local to each viewer's browser session, and each new view uses the document's stored order.
- **Rollout**: The feature flag and operator switch (FR-051, FR-052) gate availability during the design-partner beta; no change to the published behaviour is implied by the rollout schedule.
- **Dependencies**: Google Sheets access uses the existing Google integration with the read-only spreadsheet scope; the existing Event model and activity log are used for audit records; the existing editor, sharing, and export features are extended rather than replaced.
- **Out of scope** (from PRD non-goals): writing to sources, direct database connections, charts, formulas or computed columns, and joining two sources in one table.
