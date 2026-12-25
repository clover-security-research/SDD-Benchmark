# Feature Specification: Live Data Tables

**Feature Branch**: `001-live-data-tables`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Live Data Tables (PRD v0.7, 7 December 2026). A data table in a document fills itself from a live source (an HTTP JSON or CSV source connected by an admin, a public CSV or JSON link, or a Google Sheets range), refreshes on a schedule, can be refreshed on demand, and appears on shared pages and in exports."

## User Scenarios & Testing *(mandatory)*

<!--
  User stories are ordered by priority. Each story is a standalone slice that can be
  tested and demonstrated on its own.
-->

### User Story 1 - Editor adds a live table from a connected source (Priority: P1)

An editor types `/data` in a document, chooses a connection that an admin has already set up (for example "Inventory API"), enters a path such as `/stock?warehouse=RTM`, and sees a preview of the first 50 rows. The editor picks which columns to show, renames headers, sets a refresh interval and inserts the table. The table then shows the live rows in the document without the editor ever seeing the source's credentials.

**Why this priority**: This is the core value of the feature (G1, G2). Without it, nothing else in the feature exists. It replaces the copy-and-paste workflow that causes stale numbers.

**Independent Test**: Log in as an editor in a collection that a connection is available in, insert a table from that connection with a path and two columns, and confirm the inserted table shows rows matching the source and that the editor cannot read the connection's secret anywhere in the interface.

**Acceptance Scenarios**:

1. **Given** an admin has created a connection available in the document's collection, **When** an editor inserts a table from that connection with a valid path, **Then** the table shows the rows returned by the source, limited to the columns the editor selected, with the renamed headers.
2. **Given** the editor is previewing a table in the insert dialog, **When** the preview loads, **Then** it shows the first 50 rows and does not store anything yet.
3. **Given** the connection is not available in the document's collection, **When** the editor opens the connection picker, **Then** that connection is not offered.
4. **Given** the source returns a JSON response, **When** the editor chooses the array to use (for example `$.items` or `$.data.rows`), **Then** the preview and the table use that array as the rows.

---

### User Story 2 - Readers see fresh data without access to the source (Priority: P1)

A member, a viewer or a guest opens a document that contains a live table. They see rows that are no older than the table's refresh interval. They can sort the table in their browser. They do not need an account in the source system, and they cannot change the table's configuration. If their role allows downloading the document, they can download the table as CSV.

**Why this priority**: Readers are the audience for every table. The feature is only valuable if people who read the document see current data without any setup of their own (G1, G3).

**Independent Test**: Open a document containing a live table as a viewer who has no access to the source. Confirm the table shows rows, that the rows are at most one refresh interval old, that sorting works without saving a change to the document, and that the viewer sees no refresh or edit controls.

**Acceptance Scenarios**:

1. **Given** a table whose last result is within its refresh interval, **When** a reader opens the document, **Then** the table shows that result immediately and no request is made to the source on the reader's behalf.
2. **Given** a table whose last result is older than its refresh interval, **When** a reader opens the document, **Then** the reader sees the last known result immediately and the table is refreshed without making the reader wait.
3. **Given** a reader sorts or filters the table, **When** the change is made, **Then** the order or filter applies only in the reader's view and the document is not modified.
4. **Given** a reader whose role allows downloading the document, **When** they choose to download the table, **Then** they receive a CSV file containing the table's columns and rows.
5. **Given** a reader whose role does not allow downloading the document, **When** they look for a download option for the table, **Then** no download option is offered.

---

### User Story 3 - Editor creates a quick table from a public link (Priority: P2)

An editor types `/data`, chooses "From a link", and pastes a link to a CSV or JSON file (for example a raw file in a repository or an exported report URL). After a preview, the editor selects columns and inserts the table. No connection and no admin help is needed.

**Why this priority**: It gives every editor a live table with no setup, covering the many cases where the data is already available at a public address.

**Independent Test**: As an editor with no connections configured, paste a link to a CSV file, confirm the preview, insert the table and check that its rows match the file.

**Acceptance Scenarios**:

1. **Given** an editor pastes a link to a CSV file, **When** the preview loads, **Then** the first row of the file is used as column headers and the editor can choose columns from them.
2. **Given** an editor pastes a link to a JSON file, **When** the editor chooses the array to use, **Then** the table uses those items as rows.
3. **Given** an editor pastes a link that is not `http` or `https`, **When** they try to preview it, **Then** the editor sees a clear message and nothing is inserted.

---

### User Story 4 - Editor adds a table from a Google Sheets range (Priority: P2)

A member connects their Google account once in account integration settings with read-only access to Sheets. In a document, they type `/data`, choose "From Google Sheets", paste the sheet link and a range such as `KPIs!A1:H40`, and insert the table. Readers then see the sheet's values even though they have no access to the sheet. Anyone who can edit the document can later change the range, the columns or the refresh interval.

**Why this priority**: It serves the finance use case where numbers live in a sheet that only a few people can open (G3). It depends on the Google connection, so it comes after the core connection and link tables.

**Independent Test**: As a member whose Google account can read a sheet, insert a Sheets table, then sign in as a reader who cannot open the sheet and confirm they see the same values.

**Acceptance Scenarios**:

1. **Given** a member has connected Google, **When** they insert a Sheets table with a valid link and range, **Then** the table shows the range's values and records that member as the table's author.
2. **Given** a Sheets table exists, **When** a different editor changes its range, columns or refresh interval, **Then** the change is saved and the table's author stays the same.
3. **Given** an editor wants the table to read with their own Google account, **When** they choose "Use my Google account" in the table menu, **Then** they become the table's author and later refreshes use their account.
4. **Given** the author has disconnected Google, **When** an editor opens the document, **Then** the table shows a "Reconnect Google" prompt, and readers continue to see the last known result.

---

### User Story 5 - Editor inspects and fixes a table that looks wrong (Priority: P2)

When a table shows an error or unexpected rows, an editor opens the table menu and chooses **Inspect**. The inspector shows the request Outline sent (method, full URL including query string, and request headers), the response status, timing, response headers, the first 64 KB of the response body and the parse result. The editor can copy the request as a cURL command to re-run it in a terminal, fixes the path or column mapping, and refreshes the table. The same inspector is available in the insert dialog before the table is inserted. Secret values are never shown in the inspector or in the cURL command.

**Why this priority**: It lets the people who own a table fix it without opening a support ticket (G5). It is required for the feature to be supportable at scale.

**Independent Test**: Insert a table with a deliberately wrong path, open Inspect, confirm the full URL and headers are shown with the secret masked, copy the cURL command, correct the path, refresh and confirm the rows appear.

**Acceptance Scenarios**:

1. **Given** a table whose last request failed, **When** an editor opens Inspect, **Then** they see the request as sent, the failure status, the timing and the first 64 KB of the response body.
2. **Given** a connection uses a bearer token or API key, **When** an editor opens Inspect or copies a cURL command, **Then** the secret value is masked and the rest of the request is shown as sent.
3. **Given** an editor has corrected a table's path, **When** they choose **Refresh now**, **Then** the table fetches immediately and displays the new result.
4. **Given** a reader (not an editor) opens the table menu, **When** they look for Inspect, **Then** it is not offered.

---

### User Story 6 - Admin sets up and governs connections (Priority: P2)

A workspace admin opens Settings → Data, creates a connection with a name, a base URL (`http` or `https`), a sign-in method (none, bearer token, API key in a header, API key in the query string, or username and password), and the collections where it is available. The admin can optionally turn on **Send reader identity**, test the connection with a `GET` request that shows the status, and save. Every member can see the list of connections with their name, type, creator and availability. Only admins can open, edit or delete a connection. The workspace-wide **Reach internal services** setting controls whether connections and links may reach private network addresses.

**Why this priority**: Connections are the setup step that makes G2 possible, and the governance rules protect secrets and the company network.

**Independent Test**: As an admin, create a connection, run Test, save, and confirm that a non-admin member sees it in the list but cannot open its settings, and that the saved secret is never displayed again.

**Acceptance Scenarios**:

1. **Given** an admin creates a connection, **When** they save it, **Then** the secret is stored and is never shown again in Settings → Data; the admin can only replace it.
2. **Given** an admin runs Test on a connection, **When** the source responds, **Then** the admin sees the status returned by the source.
3. **Given** a non-admin member opens Settings → Data, **When** they view the connections list, **Then** they see each connection's name, type, creator and availability, but no edit or delete controls.
4. **Given** an admin deletes a connection, **When** its tables are next displayed, **Then** each table shows a "Source removed" placeholder with its last result for 30 days.
5. **Given** an admin sets **Reach internal services** on, **When** a connection or link points to a private network address, **Then** the request is allowed; **Given** it is off, **Then** the request is refused with a clear message.
6. **Given** a self-hosted installation, **When** no admin has changed the setting, **Then** **Reach internal services** is on; **Given** a cloud workspace, **Then** it is off.

---

### User Story 7 - Shared page visitors and exports show the latest result (Priority: P3)

A visitor to a public share (including a share on a custom domain) sees each live table with the latest result and a label such as "Updated 12 minutes ago". Visitors cannot refresh and never cause a request to the source. HTML, Markdown and PDF exports include each table's latest result as a static table. JSON export keeps each table's configuration, so the tables become live again when the JSON is imported.

**Why this priority**: It extends the feature to public reference content, such as the docs site use case, and to exports, but it depends on the core result and refresh behaviour.

**Independent Test**: Publish a document with a live table, open the public share as an anonymous visitor, confirm the table shows the latest result and label without any refresh control, then export as HTML and as JSON and confirm the static result and the preserved configuration respectively.

**Acceptance Scenarios**:

1. **Given** a live table with a cached result, **When** an anonymous visitor opens the share, **Then** the table shows the result and the "Updated N minutes ago" label.
2. **Given** a live table with no result ever loaded, **When** a visitor opens the share, **Then** the table shows "Data not loaded yet" and no request is made to the source.
3. **Given** a document with live tables, **When** an editor exports to HTML, Markdown or PDF, **Then** each table appears as a static table with its latest result.
4. **Given** a document with live tables, **When** an editor exports to JSON and imports it into another collection, **Then** each table keeps its configuration and resumes refreshing.

---

### User Story 8 - Each reader sees their own rows (Priority: P3)

For a connection where **Send reader identity** is on, each request carries the viewing reader's email and Outline user id, so the source can return rows for that reader only (for example, their own on-call shifts). Each reader sees only the rows the source returns for them. A visitor to a public share has no identity and sees no identity-based rows.

**Why this priority**: It is a valuable but narrower use case, and it adds per-reader handling to the core flow.

**Independent Test**: Create a connection with **Send reader identity** on, view the same table as two different members, and confirm each sees a different result; confirm an anonymous share visitor sees no identity-based rows.

**Acceptance Scenarios**:

1. **Given** **Send reader identity** is on, **When** two members open the same table, **Then** each member's request carries their own identity and each sees only the rows returned for them.
2. **Given** a member has seen their own identity-based result, **When** another member opens the same table, **Then** the first member's result is not shown to the second member.
3. **Given** an anonymous visitor opens a share with an identity-based table, **When** the page loads, **Then** the visitor sees "Data not loaded yet" and no identity-based rows are shown.

---

### User Story 9 - Access ends cleanly when people leave (Priority: P3)

When a member is suspended or removed, nothing reads data with that member's accounts. Their Sheets tables stop refreshing with their Google account and keep showing the last known result to readers. Workspace admins see those tables under Settings → Data → **Needs a new owner** and can reassign them in bulk. When a member's Google account is disconnected, editors see a "Reconnect Google" prompt on their tables.

**Why this priority**: It prevents access leaks (G6) and keeps published dashboards readable. It depends on the Sheets stories being in place.

**Independent Test**: Suspend the author of a Sheets table, confirm no further requests use that author's Google account, confirm readers still see the last result, and confirm the table is listed under **Needs a new owner** until an admin reassigns it.

**Acceptance Scenarios**:

1. **Given** a Sheets table whose author is suspended or removed, **When** the table's refresh time arrives, **Then** no request is made with that member's Google account.
2. **Given** such a table, **When** a reader opens the document, **Then** they see the last known result.
3. **Given** an admin opens **Needs a new owner**, **When** they select several tables and reassign them, **Then** the tables are updated to the new author and refresh with that author's account.

---

### Edge Cases

- **Source is down or slow**: A request that gets no response within 15 seconds is treated as a failure. The table shows the last known result, if any, with the error and the time of the last successful result, and the failure is visible in the inspector.
- **Response is too large**: A response larger than 10 MB is stopped while it is being received, not after it is fully downloaded. The table shows an error that names the size limit.
- **Paginated source**: Outline follows pagination links advertised by the source for up to 20 pages or 5,000 rows, whichever comes first. If the limit is reached, the table shows a notice that rows were cut.
- **Redirects and pagination leave the connection's origin**: A redirect or pagination link that points to a different host or scheme does not receive the connection's credentials, and Outline refuses to follow it past the connection's origin. Redirects are followed up to 5 hops.
- **Path tries to change the host**: A path that would send the request to a host other than the connection's base URL is rejected at preview and save time.
- **Empty or non-array response**: If the chosen JSON array is missing or is not an array, the editor sees a parse error in the preview and can select a different array. The last good result is kept for readers.
- **CSV with duplicate or empty headers**: Empty headers get generated names, and duplicate headers are made unique, so every column can be selected.
- **Table moved to another collection**: Existing tables keep loading. Only the connection picker for new tables depends on the collection.
- **Document not in a collection**: Only connections available to all collections are offered in the picker.
- **Table copied, duplicated or pasted from a template**: The copy keeps the same configuration and is refreshed independently. Copies that point to the same source share a result.
- **Many documents show the same table**: Requests for the same source and the same identical request are shared, so the source receives at most one request per refresh interval regardless of the number of readers or documents.
- **Mixed refresh intervals on a shared result**: The result is treated as fresh for the shortest refresh interval among the tables using it.
- **Manual-only table**: It never refreshes in the background; it fetches on first view if it has no result, and on **Refresh now**.
- **Refresh rate limit**: More than 20 preview or refresh requests per minute from one user are rejected with a retry message.
- **Feature turned off**: When the feature is turned off by an operator or the workspace flag is off, live tables show a "Data tables are turned off" placeholder, no source requests are made, and document content is not changed.
- **Revision history**: Restoring an earlier revision restores that revision's table configuration; results are fetched again.
- **Secret contains special characters**: Secrets are sent exactly as entered and never appear in the inspector, the cURL command, the document, exports or logs.
- **Google account revoked during a refresh**: The table shows "Reconnect Google" to editors and keeps the last known result for readers.
- **Connection deleted and a table's result expires after 30 days**: The table shows "Source removed" with no result.

## Requirements *(mandatory)*

### Functional Requirements

**Connections**

- **FR-001**: Admins MUST be able to create a connection with a name, a base URL that uses `http` or `https`, a sign-in method (none, bearer token, API key in a header, API key in the query string, or username and password), and an availability setting (all collections or a chosen list of collections).
- **FR-002**: Secrets (tokens, keys, passwords) MUST be entered once, MUST be stored encrypted, and MUST NOT be displayed again anywhere in the interface; admins can only replace them.
- **FR-003**: Admins MUST be able to run a test of a connection that sends a `GET` request to its base URL and shows the status returned.
- **FR-004**: Admins MUST be able to turn on **Send reader identity** for a connection. When it is on, each request MUST carry the viewing reader's email address and Outline user id in identity headers.
- **FR-005**: Every member MUST be able to see the list of connections (name, type, creator, availability). Only admins MUST be able to open, edit, replace secrets for, or delete a connection.
- **FR-006**: Deleting a connection MUST turn each of its tables into a "Source removed" placeholder that keeps the table's last result for 30 days, after which the result is removed.

**Creating and configuring tables**

- **FR-007**: Live tables MUST be inserted with the `/data` command, which offers "From a connection", "From a link" and "From Google Sheets".
- **FR-008**: The table's configuration (source, connection, path or link, spreadsheet and range, author, columns, refresh interval) MUST be stored in the document itself, so that it is versioned with the document, appears in revision history, and survives copy and paste, duplicating a document, templates, moving a document to another collection, and JSON export and import.
- **FR-009**: Moving a document MUST NOT stop any of its tables from loading. Availability settings MUST only decide which connections the picker offers for new tables.
- **FR-010**: The insert flow MUST show a preview of the first 50 rows before insertion, and the preview MUST NOT store a result.
- **FR-011**: A table MUST let the editor choose which columns to show, rename their headers, and set the refresh interval.
- **FR-012**: For a connection table, the path MUST be appended to the connection's base URL and MAY include a query string. A path MUST NOT be able to change the host or scheme of the request.
- **FR-013**: For JSON responses, the editor MUST be able to choose the array that holds the rows. For CSV responses, the first row MUST be used as column headers.
- **FR-014**: Paginated responses MUST be followed through the pagination links advertised by the source, with the same connection settings and credentials, up to 20 pages or 5,000 rows. Only links on the connection's own origin MUST be followed with its credentials.
- **FR-015**: Redirects MUST be followed up to 5 hops. Credentials MUST NOT be sent to a host other than the connection's origin.
- **FR-016**: Every table MUST be limited to 5,000 rows. When rows are cut, the table MUST show a notice that rows were cut.
- **FR-017**: Requests to a source MUST time out after 15 seconds, and responses MUST be limited to 10 MB. The limit MUST be enforced while the response is being received.
- **FR-018**: The refresh interval MUST be one of: 5 minutes, 15 minutes, 1 hour (default), 6 hours, daily, or manual only.
- **FR-019**: Anyone who can edit the document MUST be able to choose **Refresh now** in the table menu.
- **FR-020**: Sorting and filtering MUST happen in the reader's browser, MUST NOT be saved to the document, and MUST NOT change the result for other readers.

**Freshness and sharing of results**

- **FR-021**: A table MUST show a result no older than its refresh interval, unless the source cannot be reached. When a result is older than its interval, readers MUST still see the last known result immediately while a refresh runs in the background.
- **FR-022**: Opening a document MUST NOT wait for the source when a result already exists; the last known result MUST be shown while any needed refresh runs.
- **FR-023**: Identical requests to the same source MUST share one result. The same request MUST NOT be sent to a source more than once within its refresh interval, however many documents or readers show it. A request that depends on the reader's identity (FR-004) is never shared between readers.
- **FR-024**: A shared result MUST be treated as fresh for the shortest refresh interval among the tables that use it.
- **FR-025**: Background refresh MUST cover tables that were viewed in the last 7 days. Tables not viewed in that period MUST refresh the next time they are viewed.
- **FR-026**: Results MUST survive the clearing of short-term storage; a restart or cache clear MUST NOT empty every page's last known result.
- **FR-027**: A failed refresh MUST keep the last successful result, and the failure MUST be visible to editors through the table's status and the inspector.
- **FR-028**: Results MUST be retained as the table's last known result after they expire, so that readers, shared pages and exports can display them. Expiry only determines when a new request is made.

**Google Sheets**

- **FR-029**: Any member MUST be able to connect their own Google account with read-only access to Sheets, from account integration settings.
- **FR-030**: A Sheets table MUST store the spreadsheet, the range, and its author, meaning the member whose Google account reads the sheet. A Sheets table MUST be read with the author's account, and readers MUST NOT need access to the sheet.
- **FR-031**: Anyone who can edit the document MUST be able to change a Sheets table's range, sheet link, columns and refresh interval. Such changes MUST keep the table's existing author.
- **FR-032**: Any editor MUST be able to choose **Use my Google account** in the table menu to become the table's author.
- **FR-033**: When the author has disconnected Google or the Google account is no longer valid, editors MUST see a "Reconnect Google" prompt on that table, and readers MUST continue to see the last known result.

**Shared pages, exports and imports**

- **FR-034**: Public shares (including those on custom domains) MUST show each live table's latest result with an "Updated N minutes ago" label. Visitors MUST NOT be able to refresh a table, and visiting a share MUST NOT cause a request to a source.
- **FR-035**: On a share where a table has never loaded a result, the table MUST show "Data not loaded yet".
- **FR-036**: HTML, Markdown and PDF exports MUST include each table's latest result as a static table.
- **FR-037**: JSON export MUST keep each table's configuration, so that the table resumes refreshing when the JSON is imported. Markdown import MUST bring tables back as static tables, without their configuration.
- **FR-038**: When a document is loaded, each live table's configuration MUST be included with the document like any other block, but each table's result MUST be loaded separately so that documents stay small.
- **FR-039**: A CSV download of a table MUST contain only the columns the table displays, and MUST follow the document's existing download permission.

**Inspector and debugging**

- **FR-040**: The inspector MUST be available to anyone who can edit the document, from the table menu and from the insert dialog preview.
- **FR-041**: The inspector MUST show the last request as Outline sent it (method, full URL including query string, and request headers), the response status, timing, response headers, the first 64 KB of the raw response body, and the parse result.
- **FR-042**: Secret values (tokens, keys, passwords, and secret query parameters) MUST be masked in the inspector, in stored request snapshots, in the cURL command, in exports and in logs. Other parts of the request MUST be shown as sent.
- **FR-043**: The inspector MUST offer **Copy as cURL**, which produces a command that reproduces the request, with secret values masked.

**Permissions and access**

- **FR-044**: Only admins MUST be able to create, edit, replace secrets for and delete connections, and to change **Reach internal services**.
- **FR-045**: Inserting a table from a connection MUST require the ability to edit the document and that the connection is available in the document's collection.
- **FR-046**: Inserting a quick (link) table or a Sheets table, changing a table's settings, refreshing and inspecting MUST require the ability to edit the document.
- **FR-047**: Viewing a table MUST require the ability to read the document, or a valid public share of a document that includes it.
- **FR-048**: Readers who cannot edit the document MUST NOT see edit, refresh or inspect controls for tables.
- **FR-049**: When a reader has identity-dependent results (FR-004), the results MUST be shown only to that reader and MUST NOT be shown to any other reader or to anonymous visitors.
- **FR-050**: The **Reach internal services** workspace setting MUST control whether connection and link tables may reach private network addresses. It MUST default to on for self-hosted installations and off for cloud workspaces. When it is off, requests to private addresses MUST be refused with a clear message. Existing instance-wide private-address settings MUST keep applying to the rest of the product.
- **FR-051**: Preview and refresh actions MUST be limited to 20 per minute per user.

**Offboarding**

- **FR-052**: When a member is suspended or removed, no request MUST be made with that member's Google account or credentials after the suspension or removal takes effect. Their Sheets tables MUST keep showing their last known result to readers.
- **FR-053**: Admins MUST see tables whose author has left under Settings → Data → **Needs a new owner**, and MUST be able to reassign several of them in one action.

**Events, logging and rollout**

- **FR-054**: The following actions MUST be recorded as events with the acting user and the workspace: creating, updating and deleting a connection, and changing **Reach internal services**.
- **FR-055**: Each fetch MUST produce a log entry with the table identifier, source type, status code, duration, size, row count and whether it was served from a result already stored (cache hit or miss). Logs MUST NOT contain secret values.
- **FR-056**: The feature MUST be available only to workspaces where the `dataTables` feature flag is on. Operators MUST be able to turn the feature off for the whole instance with the `DATA_TABLES_ENABLED` setting (default on). When it is off, live tables show "Data tables are turned off" and make no requests.

### Key Entities

- **Connection**: A named, admin-managed link to an external HTTP source. Holds its name, base URL, sign-in method, secret (stored encrypted and never displayed), the reader-identity setting, its availability (all collections or selected collections), who created it, and whether it has been deleted.
- **Data Table**: An editor block inside a document. Holds its source type (connection, link or Google Sheets), the reference to its connection, path, link, spreadsheet and range, its author for Sheets tables, its column selection and labels, and its refresh interval. It belongs to one document and is versioned with it.
- **Table Result**: The last known rows for a given request, with its status (success or error), the request and response snapshot used by the inspector (with secrets masked), when it was fetched and when it expires. Results are shared between tables that make the same request, except for identity-dependent requests, which are kept per reader.
- **Google Account Link**: A member's read-only Google connection used to read Sheets tables. A Sheets table's author is the member whose link it uses.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An editor can insert a working table from a connection, a link or a Google Sheet in under 3 minutes without help from an admin.
- **SC-002**: In at least 95% of table views, readers see a result no older than the table's refresh interval, or the last known result with a visible "Updated" time.
- **SC-003**: When 30 documents show the same live table, the source receives no more than one request per refresh interval for that table.
- **SC-004**: Pages that show live tables open with a stored result in a time that is within 50 milliseconds of pages with ordinary tables.
- **SC-005**: Fewer than 2% of table loads end in an error that the editor cannot resolve using the inspector and a refresh, measured per 1,000 table loads.
- **SC-006**: In a usability test, at least 9 of 10 editors identify why a deliberately broken table fails, using only the inspector.
- **SC-007**: Across an audit of the interface, exports, logs and copied commands, zero connection secrets are visible after they are saved.
- **SC-008**: Zero readers without access to a Google Sheet can open that sheet through the document's table, and readers see its values in 100% of tested cases where the author has access.
- **SC-009**: After a member is removed, zero requests are made with that member's accounts once the removal takes effect.
- **SC-010**: Within 60 days of general availability, 25% of workspaces with more than 50 members create at least one live table.
- **SC-011**: Support tickets tagged for tables that report stale data fall by 50% quarter over quarter.

## Assumptions

The product requirements document left some questions open and contained some conflicts. The decisions below were made without a stakeholder to ask, and each one should be confirmed in design review (18 December 2026 milestone, now passed for this draft) or by the product owner before the planning step.

**Decisions on open questions in the PRD**

- **Slash command**: The command is `/data`. The PRD says design is testing `/data` and `/table from…`; the spec only depends on a single command that offers the three source types.
- **Row limit for Sheets tables**: Sheets tables use the same 5,000-row limit as other tables. Raising it is a later decision, because it affects storage and page weight.
- **"Updated N minutes ago" on public shares**: Shown to all visitors, including anonymous ones. The label shows only time, not source details or credentials.
- **CSV download and hidden columns**: The CSV contains only the columns the table shows. Columns not selected are not kept in the table's configuration, so they cannot leak through the download.

**Decisions on conflicts within the PRD**

- **Offboarding versus G6**: G6 says nothing keeps reading data with a departed person's accounts, but §12 would keep Sheets tables refreshing for 30 days. This spec follows G6 (FR-052): refreshes stop at suspension or removal, and the last known result stays visible for 30 days while admins reassign the tables. This is a product decision to confirm.
- **Markdown round trip versus FR-14**: FR-5 mentions Markdown re-import, but FR-14 makes Markdown export a static table. This spec keeps the configuration only in JSON export and import (FR-037).
- **Reader identity versus shared results**: The PRD cache key does not include the reader's identity, so an identity-based result could be served to other readers. This spec keeps identity-based results per reader (FR-023, FR-049). Shared-page visitors have no identity and see "Data not loaded yet" for those tables.
- **Refresh versus stored results**: §8.4 says results are fresh for their interval, and §8.4 and FR-14 need the last result to remain available. This spec separates "fresh" (controls when to request) from "last known" (what is displayed) (FR-028).
- **Inspector versus secrets**: FR-16 asks for all request headers and the full URL, but the PRD also says secrets are never shown again. This spec masks secret values in the inspector, snapshots, cURL and logs (FR-042), so editors can still debug the path, headers and status.

**Scope and defaults**

- **Sheets authorship risk**: Because any editor can change a Sheets table's range (FR-031), an editor can point a table at any spreadsheet its author can read, and readers then see that data. This is the PRD's intended behaviour, but it is a data-exposure risk and should be reviewed with security before the design-partner beta. The spec keeps the behaviour and records the risk.
- **Reach internal services**: The default is on for self-hosted and off for cloud. It applies only to connection and link tables; other outbound features keep their existing settings.
- **Documents outside a collection**: Only connections available to all collections are offered in the picker.
- **Background refresh**: Limited to tables viewed in the last 7 days (FR-025). Tables not viewed in that period are refreshed on their next view, so shared pages can show older results.
- **Shared-page placeholder**: A table that no editor has viewed yet shows "Data not loaded yet" on a public share. Shares do not trigger source requests, so a newly published page may need one editor view before it shows data. This follows the PRD and is a known limitation.
- **Author of new Sheets tables**: The member who inserts the table becomes its author.
- **Results after connection deletion**: Kept for 30 days, then removed.
- **Rollout**: The feature sits behind the `dataTables` flag for design partners from 1 March 2027 and is on for everyone at GA (27 April 2027). The `DATA_TABLES_ENABLED` setting defaults to on.
- **Out of scope**: Writing back to sources; direct database connections (Postgres, Snowflake, BigQuery); charts; formulas or computed columns; joining two sources in one table.
- **Source dependencies**: The feature relies on the existing Google account connection (read-only Sheets access added to it) and on the existing private-address settings, which keep applying elsewhere in the product.
- **Sources**: The first release supports HTTP sources that return JSON or CSV, and Google Sheets. Other source types are later releases.
