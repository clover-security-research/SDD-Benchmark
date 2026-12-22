# Feature Specification: Live Data Tables

**Feature Branch**: `001-live-data-tables`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Live Data Tables (Draft v0.7). Put a table in a document that fills itself from a live source and stays current. A data table pulls rows from a JSON or CSV API that a workspace admin has connected once, from a link to a public CSV or JSON file, or from a range in a Google Sheet. Tables refresh on a schedule, can be refreshed on demand, and look and behave like the tables people already write by hand: they sort, they export, they appear on shared pages and in exports."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Admin connects a source and an editor adds a live table from it (Priority: P1)

A workspace admin opens Settings → Data, creates a connection ("Inventory API") with a base address, a sign-in method and the collections it is available in, tests it and saves it. An editor of a document in one of those collections types the data-table command, picks **From a connection**, chooses "Inventory API", enters a path such as `/stock?warehouse=RTM`, sees a preview of the first 50 rows, picks and renames columns, sets a refresh interval and inserts the table. Everyone who can read the document sees the rows without needing an account in the source.

**Why this priority**: This is the core value of the feature (goals G1, G2, G3) and the first milestone (connections and connection tables). Every other story reuses the table block, the result store and the permission rules built here.

**Independent Test**: Create a connection to a test JSON endpoint, insert a table from it in a document, then open the document as a viewer and as a guest and confirm the rows appear and match the source.

**Acceptance Scenarios**:

1. **Given** an admin on Settings → Data, **When** they create a connection with a name, an `https` base address, bearer-token sign-in and "Available in: all collections", and click **Test**, **Then** the system sends a read request to the base address and shows the response status, and after saving the connection appears in the list without its secret being shown.
2. **Given** a saved connection, **When** the admin reopens it, **Then** the secret field shows only that a secret is set; the admin can replace it but never read it.
3. **Given** an editor of a document in a collection where the connection is available, **When** they choose the connection and enter a path, **Then** they see a preview of up to the first 50 rows and the detected columns.
4. **Given** a JSON response with the rows nested inside it, **When** the editor previews it, **Then** they can choose which array in the response supplies the rows (for example `items` or `data.rows`).
5. **Given** a CSV response, **When** the editor previews it, **Then** the first row is used as the column headers.
6. **Given** the editor has picked columns, renamed headers and chosen a refresh interval, **When** they insert the table, **Then** the document shows the table using the same look as ordinary tables, with an "Updated N minutes ago" label.
7. **Given** a document with a data table, **When** a viewer, a guest or a member without access to the source opens it, **Then** they see the rows and can sort and filter them in their own view without changing the document.
8. **Given** a member who is not an admin, **When** they open Settings → Data, **Then** they see the list of connections (name, sign-in type, creator, where it is available) but cannot open a connection's settings, edit or delete it.
9. **Given** an editor of a document in a collection where the connection is **not** available, **When** they open the connection picker, **Then** that connection is not offered.

---

### User Story 2 - Tables stay fresh without overloading sources (Priority: P1)

Tables refresh on their interval (5 minutes, 15 minutes, 1 hour by default, 6 hours, daily or manual only). Opening a page shows the most recent stored result immediately rather than waiting on the source. When the same request is shown on many pages (Kestrel's release table on about thirty pages), the source receives it at most once per refresh interval. Editors can force a refresh at any time.

**Why this priority**: Freshness and page speed (G1, G4) are the reason the feature exists; without shared results, design partners would rate-limit themselves.

**Independent Test**: Put the same connection table on 30 documents, open them all repeatedly as different readers within the interval, and confirm the source received one request; then wait past the interval and confirm one more.

**Acceptance Scenarios**:

1. **Given** a table whose stored result is younger than its refresh interval, **When** anyone opens the document, **Then** the stored result is shown and no request is sent to the source.
2. **Given** 30 documents showing a table with the identical source request, **When** they are opened by many readers within one refresh interval, **Then** the source receives at most one request for that interval.
3. **Given** two tables that share a request but have different intervals (15 minutes and 1 hour), **When** time passes, **Then** the shared result is refreshed on the shorter interval.
4. **Given** a table viewed in the last 7 days whose result has expired, **When** the background refresh runs, **Then** the result is refreshed without a reader having to wait.
5. **Given** an editor, **When** they choose **Refresh now** in the table menu, **Then** a new request is sent to the source and the table updates; a reader who cannot edit does not see **Refresh now**.
6. **Given** a table set to "manual only", **When** time passes, **Then** it is never refreshed automatically.
7. **Given** a source that is temporarily failing, **When** a refresh fails, **Then** the table keeps showing the last good result with its age and an indication to editors that the latest refresh failed.
8. **Given** a response with more than 5,000 rows, **When** it is stored, **Then** only the first 5,000 rows are kept and the table shows a notice that rows were cut.

---

### User Story 3 - Editor debugs a table with the inspector (Priority: P2)

When a table fails or looks wrong, an editor opens **Inspect** from the table menu (or from the preview in the insert dialog). The inspector shows the request as sent (method, full address, headers), the response status, timing, response headers, the first 64 KB of the response body and the parse result, and offers **Copy as cURL**. Connection secrets are never revealed: they are shown as redacted placeholders.

**Why this priority**: Directly serves G5 and the success metric of fewer than 2% unresolvable errors, but tables are usable without it.

**Independent Test**: Insert a table with a wrong path, open the inspector, confirm the 404 response and body are visible, fix the path, refresh and confirm rows appear; confirm no secret value appears anywhere in the inspector or the copied command.

**Acceptance Scenarios**:

1. **Given** an editor and a table whose last request failed, **When** they open **Inspect**, **Then** they see the method, full address, request headers, response status, timing, response headers, up to 64 KB of the response body and the parse result or parse error.
2. **Given** a connection using bearer, header-key, query-string-key or username-and-password sign-in, **When** the inspector shows the request or the editor copies it as cURL, **Then** the secret value is replaced with a clearly marked placeholder (for example `<redacted: connection secret>`) in headers, in the address and in the copied command, and the rest of the request is shown as sent.
3. **Given** the insert dialog's preview, **When** the editor opens the inspector there, **Then** the same information is available before the table is inserted.
4. **Given** a reader who cannot edit the document, **When** they view the table, **Then** they have no access to the inspector.

---

### User Story 4 - Quick table from a public link (Priority: P2)

An editor pastes a link to a public CSV or JSON file (an open-data file, a raw file in a code host, an exported report) after choosing **From a link**, previews it, picks columns and inserts it. No connection or admin is involved.

**Why this priority**: Covers the "public reference data" need (Orbit) with no admin setup, but is less central than admin connections.

**Independent Test**: Insert a quick table from a public CSV address and confirm it renders and refreshes; attempt a link to a private-network address and confirm it is refused.

**Acceptance Scenarios**:

1. **Given** an editor, **When** they paste a public `http`/`https` link to a CSV or JSON file, **Then** they see a preview and can insert the table.
2. **Given** an editor, **When** they paste a link that resolves to a private, loopback, link-local or otherwise internal network address (including after a redirect), **Then** the request is refused with an explanation that quick links can only reach public addresses and that an admin connection is needed for internal services, regardless of the workspace's **Reach internal services** setting.

---

### User Story 5 - Company-wide table from a restricted Google Sheet (Priority: P2)

A member connects their Google account once (Settings → Integrations → Google Sheets, read-only access). In a document they choose **From Google Sheets**, paste a sheet link and a range (`KPIs!A1:H40`) and insert. The table reads the sheet with that member's Google access, so the whole company can read the numbers without the sheet being shared with them (Brightline).

**Why this priority**: A top requested source and a key design partner ask, delivered in the second milestone.

**Independent Test**: As a member with access to a private sheet, insert a Sheets table; as a viewer without sheet access, confirm the rows appear; as another editor, change the columns and confirm the author is unchanged; change the range and confirm authorship moves to the editor who changed it.

**Acceptance Scenarios**:

1. **Given** a member who has connected Google, **When** they insert a Sheets table, **Then** they become the table's author and the sheet is read with their Google access.
2. **Given** a member who has not connected Google, **When** they choose **From Google Sheets**, **Then** they are prompted to connect Google first.
3. **Given** another editor of the document, **When** they change a Sheets table's columns or refresh interval, **Then** the table keeps its author.
4. **Given** another editor of the document, **When** they change a Sheets table's sheet link or range, **Then** the change is applied using that editor's own Google access and they become the table's author; if they have not connected Google they are prompted to connect it first and the change is not applied with the previous author's access.
5. **Given** an editor, **When** they choose **Use my Google account** in the table menu, **Then** they become the table's author.
6. **Given** the author disconnects Google, **When** an editor views the table, **Then** they see "Reconnect Google" (or the option to use their own account), and readers keep seeing the last stored result with its age.
7. **Given** a Sheets table whose author record in the document was not set by that member through the product (for example, pasted, imported or crafted content naming another member as author), **When** the table is loaded, **Then** the sheet is not read with that member's Google access and editors are asked to choose **Use my Google account**.

---

### User Story 6 - Per-reader rows with Send reader identity (Priority: P3)

An admin enables **Send reader identity** on a connection, so each request carries the email and Outline user id of the person viewing the table. Kestrel's on-call page then shows each engineer their own shifts.

**Why this priority**: Valuable for one design partner, and it changes caching and sharing rules, so it follows the core stories.

**Independent Test**: Create a reader-identity connection to an endpoint that echoes the identity, open the same table as two members and confirm each sees only their own rows, including when they open it within the same refresh interval.

**Acceptance Scenarios**:

1. **Given** a connection with **Send reader identity** on, **When** a signed-in reader views a table from it, **Then** the request carries that reader's email and user id and the reader sees rows for themselves.
2. **Given** two readers viewing the same reader-identity table within one refresh interval, **When** the second reader opens it, **Then** they never see the first reader's stored result, timing or inspector details.
3. **Given** a reader-identity table, **When** it appears on a public shared page or in an HTML, Markdown or PDF export, **Then** no per-reader result is shown; the table shows a message that this table is only available to signed-in readers.
4. **Given** a reader-identity table, **When** the background refresh runs, **Then** it does not request data on behalf of any reader.

---

### User Story 7 - Tables on shared pages and in exports (Priority: P3)

Public shared pages, including shares on a custom domain, show data tables with the latest stored result and the "Updated N minutes ago" label. Visitors cannot refresh. HTML, Markdown and PDF exports include each table's latest result as a static table; JSON export keeps the table configuration so tables come back to life on re-import.

**Why this priority**: Important to Orbit's public docs and to export completeness, but depends on stories 1 and 2.

**Independent Test**: Publish a document with a data table, open the share as an anonymous visitor and confirm the rows and age label show; export as HTML, Markdown, PDF and JSON and confirm content; re-import the JSON and confirm the table loads.

**Acceptance Scenarios**:

1. **Given** a published share of a document with a data table that has a stored result, **When** a visitor opens it, **Then** they see the rows and the age label and have no refresh control.
2. **Given** a share of a document whose table has never been loaded, **When** a visitor opens it, **Then** they see "Data not loaded yet" and the visit does not trigger a request to the source.
3. **Given** a shared page, **When** the visitor's browser receives the document, **Then** it does not include the table's source details (connection, path, link, sheet, range or author); only what is needed to display the table.
4. **Given** an HTML, Markdown or PDF export, **When** it is produced, **Then** each table appears as a static table of its latest stored result (or a "Data not loaded yet" note) and exporting does not trigger requests to sources.
5. **Given** a JSON export re-imported into the same workspace, **When** the document is opened, **Then** its tables load again subject to the same permission and availability rules as any other table.

---

### User Story 8 - Offboarding and removed connections (Priority: P3)

When a member is suspended or removed, nothing reads data with their accounts any more. Their Sheets tables keep showing the last stored result to readers and appear under Settings → Data → **Needs a new owner**, where admins can reassign them in bulk. When an admin deletes a connection, its tables become a "Source removed" placeholder that keeps the last result for 30 days.

**Why this priority**: Required for G6 and safe administration, but only matters once tables exist.

**Independent Test**: Suspend a Sheets table author and confirm no further reads are made with their Google access, the table shows the last result, and it appears under **Needs a new owner**; reassign it and confirm it refreshes with the new owner's access.

**Acceptance Scenarios**:

1. **Given** a member who authored Sheets tables, **When** they are suspended or removed, **Then** no further reads are made with their Google access from that moment, and their tables keep showing the last stored result with its age.
2. **Given** such tables, **When** an admin opens **Needs a new owner**, **Then** they see the tables with their documents and can reassign them in bulk to members who have connected Google; reassigned tables refresh with the new owner's access.
3. **Given** a deleted connection, **When** anyone views one of its tables within 30 days, **Then** they see "Source removed" with the last stored result; after 30 days only the placeholder remains.
4. **Given** a suspended member who is later reactivated, **When** they have not been replaced as author, **Then** their tables may resume reading with their Google access only after they open the product and their Google connection is still valid.

---

### Edge Cases

- **Restricted connection referenced from outside its collections**: A table referencing a connection that is not available in the document's current collection (via paste, template, duplicate, import, API edit or a document move) does not load with that connection's credentials. Editors see "This connection is not available in this collection" with the last stored result hidden, and admins can extend availability. This replaces the PRD statement that availability only affects the picker (see Assumptions).
- **Connection from another workspace**: A table referencing a connection id that does not belong to the document's workspace is treated as "Source removed" and never loads.
- **Path tries to leave the connection's host**: Paths are always resolved under the connection's base address. A path containing a full address, a scheme, `//host`, credentials (`user@host`), backslashes or `..` segments that would escape the base path is rejected in the preview with a clear message.
- **Redirects and pagination to another host**: Redirects (up to 5 hops) and pagination "next" links (up to 20 pages / 5,000 rows) are followed only when they stay on the same scheme, host and port as the connection's base address while sending connection sign-in or reader identity; links to any other origin are not followed for connection tables and the table shows a notice. For quick tables, every redirect and next link is re-checked against the public-address rule.
- **Internal addresses**: When **Reach internal services** is on, only admin-configured connections may reach private-network addresses. Cloud metadata and link-local addresses (for example `169.254.169.254`) are always refused for data tables.
- **Large or slow sources**: Requests time out after 15 seconds; a single response over 10 MB, or more than 10 MB across all pages of one refresh, stops reading and records an error with what was read so far shown in the inspector.
- **Unparseable response**: Invalid JSON, a chosen array path that no longer exists, or an HTML login page instead of data produces an error result visible to editors (with the parse error in the inspector) while readers keep the last good result.
- **Columns removed from the source**: Missing mapped columns show as empty cells and editors see a notice that the column was not in the latest response.
- **Concurrent refresh**: Simultaneous refreshes of the same shared result (many readers opening an expired table at once, or a background refresh plus **Refresh now**) produce a single request to the source.
- **Sheet range too large or invalid**: An invalid range or sheet without access shows a clear error to editors; ranges are subject to the same 5,000-row limit.
- **Revision history**: Viewing an older revision shows the table configuration as it was; results shown are always the latest stored result for that configuration, if any, and history does not trigger source requests.
- **Feature disabled**: When the operator turns the feature off, existing tables render as static placeholders showing "Live data tables are disabled", no requests are made, and the table configuration is preserved in documents.
- **Rate limits**: An editor exceeding 20 previews or refreshes per minute sees a "Try again in a moment" message.
- **Document deleted or archived**: Tables in deleted documents stop being refreshed; results not used by any live table are removed after 30 days.

## Requirements *(mandatory)*

### Functional Requirements

**Connections**

- **FR-001**: Workspace admins MUST be able to create, edit, test and delete connections. A connection has a name, a base address (`http` or `https` only), a sign-in method (none, bearer token, API key in a named header, API key in a named query-string parameter, or username and password), a **Send reader identity** option (off by default) and **Available in** (all collections, or a list of collections).
- **FR-002**: Connection secrets MUST be stored encrypted, MUST NOT be returned by any read of the connection (including to admins), MUST NOT appear in the inspector, in copied cURL commands, in stored request snapshots, in logs or in error messages, and can only be replaced.
- **FR-003**: **Test** MUST send a read request to the base address with the connection's sign-in and show the response status and timing to the admin.
- **FR-004**: Every member MUST be able to see the list of connections with name, sign-in type, creator and availability. Collection names in the availability column MUST be shown only for collections the viewing member can access; others are summarized as "N other collections".
- **FR-005**: Guests and non-admin members MUST NOT be able to open, edit, test or delete connections.
- **FR-006**: The connection picker MUST offer only connections from the document's workspace that are available in the document's collection.
- **FR-007**: The system MUST check, every time a connection table is previewed, loaded, refreshed or background-refreshed, that the connection belongs to the document's workspace and is available in the document's current collection; otherwise it MUST NOT send a request with that connection and MUST show editors a "not available in this collection" state. Documents not in any collection (for example personal drafts) can use only connections available in all collections.
- **FR-008**: Deleting a connection MUST turn its tables into a "Source removed" placeholder that keeps showing the last stored result for 30 days, after which the stored result is removed.
- **FR-009**: Creating, updating and deleting connections, and changing the **Reach internal services** preference, MUST be recorded as workspace events with the actor, without secret values.

**Table block**

- **FR-010**: A data table MUST be a document block whose configuration (source type, connection, path or link, sheet and range, chosen array, columns with labels, refresh interval, and for Sheets the author) is stored in the document, versioned with it, shown in revision history, and preserved by copy-paste, duplicate, templates, moving a document, and JSON or Markdown export and re-import within the same workspace.
- **FR-011**: Each table block MUST have a unique identifier, assigned on insert and repaired automatically if missing or duplicated (for example after copy-paste within one document).
- **FR-012**: Only people who can edit the document MUST be able to insert data tables, change their configuration, choose **Refresh now**, open the inspector or use the preview.
- **FR-013**: The editor insert flow MUST offer **From a connection**, **From a link** and **From Google Sheets**, show a preview of up to the first 50 rows, and let the editor choose the rows array for JSON, pick and rename columns, and choose the refresh interval.
- **FR-014**: Refresh intervals MUST be 5 minutes, 15 minutes, 1 hour (default), 6 hours, daily, or manual only.
- **FR-015**: Readers MUST be able to sort and filter a table in their own view; sorting and filtering MUST NOT be saved to the document.
- **FR-016**: Readers whose role allows downloading the document MUST be able to download a table's visible columns as CSV; others MUST NOT see the download option.
- **FR-017**: Tables MUST display an "Updated N minutes ago" label based on when the shown result was fetched, and editors MUST see when the most recent refresh failed.

**Fetching and parsing**

- **FR-018**: For connection tables the path MUST be resolved strictly under the connection's base address (same scheme, host, port and base path) and may include a query string; paths that change the scheme, host, port or credentials, or escape the base path, MUST be rejected.
- **FR-019**: The system MUST follow up to 5 redirects and, for paginated responses (a "next" link header or a top-level `next` / `links.next` field), up to 20 pages or 5,000 rows in total. When connection sign-in or reader identity is attached, redirects and next links MUST be followed only when they stay on the base address's origin; otherwise they are not followed and a notice is recorded.
- **FR-020**: Every request, including each redirect and page, MUST time out after 15 seconds and stop reading once 10 MB has been read for that refresh; limits MUST be enforced while reading, not after buffering.
- **FR-021**: JSON responses MUST use the array chosen by the editor; CSV responses MUST use the first row as headers. Results over 5,000 rows MUST be cut to 5,000 with a notice.
- **FR-022**: Quick tables (from a link) MUST only reach public internet addresses, checked for the initial address and every redirect and next link, regardless of the **Reach internal services** preference.
- **FR-023**: **Reach internal services** MUST be a workspace preference that only admins can change in Settings → Data. When on, admin-configured connections may reach private-network addresses; link-local and cloud-metadata addresses MUST always be refused. It MUST default to **off** on Outline cloud and **on** for self-hosted installations, where it applies only to admin-configured connections.
- **FR-024**: The existing instance-wide private-address allowlist MUST continue to work unchanged for the rest of the product and MUST also be honored for data tables.

**Result storage and freshness**

- **FR-025**: The system MUST store each result with the rows, status (ok or error), fetch time, expiry time and a request/response snapshot for the inspector, durably enough that a cache flush does not empty pages.
- **FR-026**: Results MUST be shared between tables only when the workspace, the source request (source type, connection, final address, accepted format) and, for Sheets, the spreadsheet, range and author's Google account are identical. Results MUST NEVER be shared across workspaces.
- **FR-027**: For connections with **Send reader identity**, results MUST be stored per reader and MUST only be shown to that reader.
- **FR-028**: A shared result MUST be considered fresh for the shortest refresh interval among the tables currently using it; opening a page with a fresh result MUST NOT wait on or contact the source.
- **FR-029**: When a signed-in reader opens a table whose result has expired, the stored result MUST be shown immediately and a refresh triggered in the background; the table updates when the new result arrives.
- **FR-030**: Expired results of tables viewed in the last 7 days MUST be refreshed in the background (at least every 5 minutes), excluding manual-only tables and reader-identity tables.
- **FR-031**: Concurrent refreshes of the same result MUST be combined into a single source request.
- **FR-032**: When a refresh fails, the previous good rows MUST remain visible to readers; the error and its snapshot MUST be available to editors.

**Inspector**

- **FR-033**: The inspector MUST show, for the last request of a table (or the current preview): method, full address including query string, request headers, response status, timing, response headers, the first 64 KB of the response body and the parse result or error.
- **FR-034**: Connection secrets, the Google access token, and any cookies set by the source MUST be replaced with a redacted placeholder in the inspector and in **Copy as cURL**; the copied command MUST otherwise reproduce the request and indicate where the secret must be supplied.
- **FR-035**: For reader-identity tables the inspector MUST show only the inspecting editor's own request and response.

**Google Sheets**

- **FR-036**: Any member MUST be able to connect and disconnect their own Google account with read-only spreadsheet access in Settings → Integrations → Google Sheets.
- **FR-037**: A Sheets table MUST store the spreadsheet, the range and its author. The system MUST read a sheet with a member's Google access only when that member set the table's current spreadsheet and range themselves (by inserting it, changing the sheet or range, or choosing **Use my Google account**) or an admin assigned the table to them; this grant MUST be recorded by the system and not inferred from document content alone.
- **FR-038**: Changing a Sheets table's columns or refresh interval MUST keep its author. Changing its sheet link or range MUST make the editor making the change the author, using their own Google access.
- **FR-039**: **Use my Google account** MUST make the person who chooses it the table's author.
- **FR-040**: If the author disconnects Google, is suspended or is removed, the system MUST immediately stop reading with their access; editors see "Reconnect Google" (author) or **Use my Google account** (others), and readers see the last stored result with its age.

**Shared pages, exports and API**

- **FR-041**: Public shared pages, including custom-domain shares, MUST show each table's latest stored result and age label, MUST NOT offer refresh, MUST NOT trigger source requests, and MUST show "Data not loaded yet" when no result exists.
- **FR-042**: Shared page visitors MUST only be able to load results for tables that are in a document included in that share.
- **FR-043**: The document payload delivered to public share visitors MUST NOT include a table's source details (connection, path, link, sheet, range, chosen array or author); signed-in readers of the document receive the full configuration as part of the document.
- **FR-044**: HTML, Markdown and PDF exports MUST include each table's latest stored result as a static table and MUST NOT trigger source requests; reader-identity tables are exported as a placeholder. JSON export MUST keep the table configuration.
- **FR-045**: Table results MUST be loaded separately from the document so documents stay small.
- **FR-046**: Preview and refresh MUST be rate-limited to 20 per minute per user.

**Offboarding, rollout and operations**

- **FR-047**: Admins MUST see Sheets tables whose author is suspended, removed or disconnected under Settings → Data → **Needs a new owner** and MUST be able to reassign them in bulk to members who have connected Google.
- **FR-048**: The feature MUST be gated by a workspace feature flag during beta and by an instance setting (on by default) that lets operators disable it entirely.
- **FR-049**: Each fetch MUST be logged with table id, source type, status code, duration, bytes, rows and cache hit or miss, and MUST NOT include secrets (including secret query-string values) or reader identity.

### Key Entities *(include if feature involves data)*

- **Data connection**: An admin-managed, workspace-scoped definition of an external source: name, base address, sign-in method, header or parameter name, encrypted secret, send-reader-identity flag, availability (all collections or a list), creator, and soft-deletion time.
- **Data table block**: Part of a document's content: unique id, source type (connection, link, Sheets), connection reference and path, or link, or spreadsheet and range, chosen rows array, columns with labels, refresh interval, and for Sheets the author.
- **Sheets authorship grant**: A system-held record that a specific member agreed to have a specific table's spreadsheet and range read with their Google access; created on insert, on sheet/range change, on **Use my Google account** or by admin reassignment; revoked on disconnect, suspension or removal.
- **Table result**: A stored outcome of a source request, scoped to a workspace (and to a reader for reader-identity connections): rows (max 5,000), status, fetch and expiry times, and a redacted request/response snapshot for the inspector.
- **Reach internal services preference**: A workspace-level admin setting governing whether admin connections may reach private-network addresses.
- **Google connection**: A member's read-only Google authorization used for Sheets tables they author.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 25% of workspaces with more than 50 members create at least one data table within 60 days of general availability.
- **SC-002**: Documents with data tables served from stored results load, at the median, within 50 ms of comparable documents with ordinary tables.
- **SC-003**: At least 90% of table loads are served from stored results without contacting the source.
- **SC-004**: A source shown on 30 pages and opened by any number of readers receives no more than one request per refresh interval.
- **SC-005**: Fewer than 2% of table loads end in an error that the editor could not resolve without support, measured as "tables" support tickets per 1,000 tables.
- **SC-006**: Support tickets about stale tables drop by 50% quarter over quarter after release.
- **SC-007**: An editor can add a table from an existing connection, from preview to inserted table, in under 2 minutes.
- **SC-008**: In security testing, zero cases where a connection secret, Google token or another reader's per-reader data is visible to a user, a share visitor, an export or a log; zero cases where a quick link reaches a non-public address; and zero reads made with a suspended, removed or non-consenting member's Google access.

## Assumptions

- **Branch/feature number**: First Spec Kit feature in this repository, so the directory is `specs/001-live-data-tables`.
- **Slash command (PRD open question 4)**: The command is `/data` with "table" as a search alias so `/table from…` style typing also finds it; final wording is a design decision that does not change behavior.
- **Row limit for Sheets (open question 1)**: The 5,000-row limit applies to all sources in this release; it can be revisited with usage data.
- **Age label on shares (open question 2)**: Shared page visitors see the "Updated N minutes ago" label, as stated in PRD FR-13; it exposes no sensitive information.
- **Hidden columns in CSV (open question 3)**: CSV download includes only the columns chosen for display, so readers cannot obtain data editors chose not to show.
- **Connection availability is enforced at load time (deviation from PRD FR-5)**: The PRD says availability only affects the picker. Because table configuration lives in editable document content, enforcing it only in the picker would let any editor in any collection read a connection restricted to, say, the finance collection by pasting or editing a block. Availability is therefore checked on every load; moving a document into a collection where its connection is unavailable shows a clear state to editors and admins can extend availability.
- **Sheet/range changes transfer authorship (deviation from PRD FR-11)**: Keeping the original author when another editor changes the sheet or range would let that editor read any spreadsheet the author can access. Column and interval changes keep the author as the PRD intends; sheet and range changes use the changing editor's Google access.
- **Offboarding stops reads immediately (resolves conflict between PRD G6 and §12)**: The PRD goal says nothing keeps reading with a departed member's accounts, while §12 proposed 30 more days of refreshes. This spec follows G6: reads stop on suspension or removal; tables keep showing the last result so published pages do not go blank while admins reassign them.
- **Quick links are public-only; Reach internal services applies to admin connections only (narrowing of PRD §8.3/§11)**: Letting every editor (including guests with edit rights) point a link and the inspector at internal services would expose the internal network. Self-hosted default remains **on** for admin connections, preserving Northwind's use case where an admin chooses the internal host.
- **Reader identity and caching**: The PRD cache key does not include the reader; to keep Kestrel's per-engineer rows private, reader-identity results are per reader, are not shown on shares or in exports, and are not background-refreshed.
- **Shared payload minimization (narrowing of PRD FR-15)**: Signed-in readers receive full block configuration as the PRD states; anonymous share visitors receive only what is needed to render, since paths, links and sheet ids can be sensitive.
- **Secrets in the inspector (clarifies PRD FR-16)**: "Exactly as sent" applies to everything except secrets, which are redacted to honor PRD FR-1.
- **Workspace boundary**: Connections, results and authorship never cross workspaces; JSON imports from another workspace keep configuration but their connection references resolve to "Source removed".
- **Signed-in readers trigger refreshes; visitors and exports do not**: Reading an expired table as a signed-in reader may start a background refresh; share visits and exports read stored results only.
- **Dependencies**: Reuses the existing Google sign-in integration (adding read-only spreadsheet access), the existing encrypted-field storage, the existing outbound request safeguards and instance private-address allowlist, the existing event log, rate limiter, document download permission, and existing table styles.
- **Out of scope**: Writing back to sources, direct database connections, charts, formulas or computed columns, and joining sources.
