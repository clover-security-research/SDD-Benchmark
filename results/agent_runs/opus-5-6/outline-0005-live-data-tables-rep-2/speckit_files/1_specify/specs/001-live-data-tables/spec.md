# Feature Specification: Live Data Tables

**Feature Branch**: `001-live-data-tables`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Live Data Tables (Draft v0.7, 7 December 2026) — put a table in a document that fills itself from a live source and stays current. A data table pulls rows from a JSON or CSV API that a workspace admin has connected once, from a link to a public CSV or JSON file, or from a range in a Google Sheet. Tables refresh on a schedule, can be refreshed on demand, sort, export, and appear on shared pages. Target release 1.15."

References such as "PRD FR-2" or "PRD §8.4" point to the source document. Where this specification deliberately differs from the PRD, the difference and the reason are listed under [Departures from the PRD](#departures-from-the-prd).

## User Scenarios & Testing *(mandatory)*

Roles used below:

- **Admin**: workspace admin.
- **Editor**: anyone who can edit the document in question.
- **Reader**: anyone signed in who can read the document, including viewers and guests.
- **Visitor**: someone viewing a published shared page without signing in, including on a custom domain.
- **Operator**: the person who runs a self-hosted installation.

### User Story 1 - Show live rows from a connected source (Priority: P1)

An admin connects the company's inventory service once. An editor then types `/data` in the warehouse runbook, picks "Inventory API", enters a path, checks the preview, chooses columns and inserts the table. Everyone who can read the runbook sees current stock levels without an account in the inventory service.

**Why this priority**: This is the smallest slice that replaces pasted numbers, and every other story builds on it.

**Independent Test**: Connect a test source, insert a table from it as a non-admin editor, open the document as a viewer, and confirm the rows match the source and update after the refresh interval.

**Acceptance Scenarios**:

1. **Given** an admin in Settings → Data, **When** they enter a name, base URL, sign-in method and availability, click **Test** and save, **Then** the source's response status is shown and the connection appears in the list.
2. **Given** a saved connection, **When** the admin reopens it, **Then** the secret is not shown and can only be replaced.
3. **Given** a connection available to the document's collection, **When** an editor picks it and enters `/stock?warehouse=RTM`, **Then** they see up to 50 preview rows, can pick and rename columns, set a refresh interval and insert the table.
4. **Given** a table whose stored result is still within its refresh interval, **When** a reader opens the document, **Then** the stored result is shown and no request is sent to the source.
5. **Given** a connection limited to the Finance collection, **When** an editor in another collection tries to add or preview a table using it by any means, including by crafting the document content or calling the API directly, **Then** the request is refused and nothing is sent to the source.
6. **Given** a table on thirty documents with the same request, **When** all are opened within one refresh interval, **Then** the source receives the request once.
7. **Given** an editor enters a path designed to leave the connection's base URL (for example one containing `..`, `//other.example` or `@other.example`), **When** they preview it, **Then** it is rejected and nothing is sent.

---

### User Story 2 - Quick table from a public link (Priority: P2)

An editor pastes a link to a public CSV or JSON file after `/data` → **From a link**, previews it, picks columns and inserts it, with no admin involved.

**Why this priority**: It delivers value with no setup and serves public reference documentation.

**Independent Test**: In a workspace with no connections, insert a table from a public CSV and confirm it renders and refreshes.

**Acceptance Scenarios**:

1. **Given** a link to a public CSV file, **When** the editor previews it, **Then** the first row becomes the headers and up to 50 rows are shown.
2. **Given** a JSON link whose rows are nested, **When** the editor picks the list to use (for example `$.data.rows`), **Then** the preview shows those rows and the choice is saved with the table.
3. **Given** a link that points, directly, through a redirect or through name resolution, to an address on the internal network, **When** the editor previews, inserts or refreshes it, **Then** the request is blocked with a clear message, whatever the workspace settings are.

---

### User Story 3 - Share a Google Sheet range without sharing the sheet (Priority: P2)

A finance member connects their own Google account and adds a range from a finance-only sheet. The whole company can read those numbers in the document without access to the sheet, and nobody can use the member's account to read anything they did not choose to publish.

**Why this priority**: Google Sheets is the most requested source, and its value depends on finance teams trusting that only the chosen range is exposed.

**Independent Test**: As member A, add a range from a private sheet. As member B, confirm the rows are visible, then confirm that no change B makes returns any other cell from A's Google account.

**Acceptance Scenarios**:

1. **Given** a member without a Google connection, **When** they connect Google in Settings → Integrations → Google Sheets, **Then** they are asked for read-only access to spreadsheets, separately from signing in to Outline.
2. **Given** a connected member, **When** they add a sheet link and the range `KPIs!A1:H40`, **Then** they are told that everyone who can read the document, including visitors if it is shared publicly, will see these cells, and the table is inserted.
3. **Given** a table that reads with member A's account, **When** another editor changes its columns or refresh interval, **Then** the table keeps working with A's account.
4. **Given** the same table, **When** another editor changes the sheet or range, **Then** the new cells are read only after that editor uses their own Google account or A approves the change; A's account is never used for the new cells before then.
5. **Given** any editor, **When** they craft document content that names another member as the account to use, **Then** no data is read with that member's account.
6. **Given** a table that reads with member A's account, **When** another editor clicks **Use my Google account**, **Then** the table reads with that editor's account from then on.
7. **Given** member A disconnects Google, **When** the document is opened, **Then** editors see "Reconnect Google" and readers keep seeing the last result with its age.

---

### User Story 4 - Diagnose and fix a table (Priority: P2)

A table shows an error. The editor opens **Inspect**, sees what was sent and what came back, corrects the path and refreshes, without asking an admin and without being shown the connection's secret.

**Why this priority**: Self-service repair is a stated goal and determines the support load.

**Independent Test**: Break a table's path, then, as a non-admin editor, find the cause in the inspector and repair the table.

**Acceptance Scenarios**:

1. **Given** a table that has loaded or failed, **When** an editor opens the inspector, **Then** they see the method, full URL, request headers, response status, timing, response headers, first 64 KB of the response body and the parse result.
2. **Given** a connection that signs in with any method, **When** an editor views the inspector or uses **Copy as cURL**, **Then** the secret is replaced by a labelled placeholder everywhere it would appear, including in the URL and in any response that echoes it.
3. **Given** the insert dialog's preview fails, **When** the editor opens the inspector there, **Then** the same details are available before inserting.
4. **Given** a reader who cannot edit the document, **When** a table fails, **Then** they see a plain message or the last good result, and no request or response details.

---

### User Story 5 - Live tables on shared pages and in exports (Priority: P2)

A docs lead publishes reference tables on a public site. Visitors always see a recent result, and exported documents contain the rows.

**Why this priority**: 18% of published shared pages contain a table, and public docs are a design-partner use case.

**Independent Test**: Publish a document with a data table on a custom domain, open it signed out, then export it in each format.

**Acceptance Scenarios**:

1. **Given** a published page with a table, **When** a visitor opens it, **Then** they see the latest stored result with an "Updated 12 minutes ago" label and no refresh, inspect or settings controls.
2. **Given** the same page, **When** its public content is examined, **Then** it does not contain the connection, base URL, path, link, spreadsheet, range or the Google account holder.
3. **Given** a page whose table has no stored result, **When** a visitor opens it, **Then** they see "Data not loaded yet", and the table is loaded in the background for later visitors.
4. **Given** a share that is revoked, expired or does not include the document, **When** a visitor requests the table's rows, **Then** the request is refused.
5. **Given** a document with a table, **When** it is exported to HTML, Markdown or PDF, **Then** the latest stored rows appear as an ordinary table.
6. **Given** a JSON or Markdown export re-imported to the same workspace, **When** the document is opened, **Then** connection and link tables are live again, subject to the same checks as a newly added table.

---

### User Story 6 - Rows for the person reading (Priority: P3)

A platform team's rota service returns shifts for whoever asks. The admin turns on **Send reader identity** for that connection, and every engineer sees their own shifts at the top of the same page.

**Why this priority**: High value for one design partner, but it changes how results are stored and must be right before it is offered.

**Independent Test**: With an identity-echoing test source, open the same document as two members and confirm that each sees only their own rows, in every order of opening and refreshing.

**Acceptance Scenarios**:

1. **Given** a connection that sends reader identity, **When** two members open the same document within one refresh interval, **Then** each sees only the rows returned for them.
2. **Given** the same document, **When** an editor opens the inspector, **Then** it shows only the editor's own last request and response.
3. **Given** the same document published as a shared page or exported, **When** it is viewed, **Then** a notice explains that the table shows different rows to each reader, and no person's rows are included.
4. **Given** an admin switches **Send reader identity** on or off, **When** the table is next opened, **Then** results stored under the previous setting are not shown.

---

### User Story 7 - Clean offboarding (Priority: P3)

A member leaves. Outline immediately stops reading with their Google account. Their tables keep showing the last result while admins find new owners.

**Why this priority**: Required before general availability, but only relevant once Sheets tables are in use.

**Independent Test**: Suspend a member who owns Sheets tables. Confirm that no further requests use their account, that the last result remains visible, and that the tables can be given new owners.

**Acceptance Scenarios**:

1. **Given** a member with Sheets tables, **When** they are suspended or removed, **Then** no later request uses their Google account and their stored Google access is deleted.
2. **Given** those tables, **When** readers open them within 30 days, **Then** the last result is shown with its age; after 30 days a placeholder is shown.
3. **Given** those tables, **When** an admin opens Settings → Data → **Needs a new owner**, **Then** they are listed and the admin can select several and take them over with their own Google account, or ask another member to.
4. **Given** an admin asks another member to take over, **When** that member has not accepted, **Then** nothing is read with that member's account.

---

### User Story 8 - Control what Outline may reach (Priority: P3)

A self-hosted workspace shows data from services on its own network, while operators and admins retain control over what Outline can reach.

**Why this priority**: The connection flow works with public sources without it, but most self-hosted partners need it.

**Independent Test**: On a self-hosted installation, load a connection table from a private address with the preference on, then off, and confirm that protected addresses are refused in both cases.

**Acceptance Scenarios**:

1. **Given** a self-hosted workspace with **Reach internal services** on, **When** a table loads from a connection whose base URL is on the private network, **Then** it works.
2. **Given** the preference is off, **When** the same table is refreshed, **Then** the request is blocked, and editors see why.
3. **Given** Outline cloud, **When** any table's request would reach a private address, **Then** it is blocked, and no workspace setting can change that.
4. **Given** any installation, **When** a table's request would reach the Outline server itself or a hosting provider's instance-metadata address, **Then** it is blocked.

---

### Edge Cases

**Source behaviour**

- A source redirects or paginates to a different site: redirects are followed without the connection's secret or the reader's identity; next-page links to a different site are not followed, and the table shows a "partial result" notice.
- A source is slow, returns more than 10 MB, or never ends: the load stops at the limit and the last good result is kept.
- A refresh fails: the last good result stays visible with its age and a warning; the failure does not replace it. Repeated failures do not cause a request for every page view.
- Pagination loops back to an earlier page: loading stops.
- The response is not valid CSV or JSON, or the chosen list is missing: editors see the parse problem; readers see the last good result or a plain message.
- A chosen column disappears from the source: it is shown empty, and editors see a warning. New source columns are not shown until an editor picks them.
- Cells contain markup, scripts, unsafe links or spreadsheet formulas: they are shown as text and are made inert in exports and CSV downloads.

**Documents**

- Two tables use the same request but a different list or columns: each shows its own rows.
- A document moves to a collection where its connection is not available: existing tables keep loading and refreshing unchanged. Changing a table's path requires the connection to be available there.
- A document is duplicated, created from a template or its Sheets table is pasted into another document: the settings are kept, but the Sheets table asks for **Use my Google account** before it loads.
- An older revision is viewed or restored: the settings are historic, but rows are always the current ones; revision history does not keep past data.
- A draft or a document outside any collection: only connections available to all collections are offered.
- A copied table ends up with the same identifier as another in the document: one is given a new identifier.

**Lifecycle**

- A connection is deleted: its secret is erased at once, tables show "Source removed" with the last result for up to 30 days, then only the placeholder.
- A connection's base URL, sign-in or identity setting is changed: earlier results are not reused as fresh results.
- A suspended member is reactivated: they must reconnect Google and approve their tables again.
- A person loses access to a document: they can no longer load its table rows, even if the same rows are stored for another document.
- The feature is turned off for the instance: nothing is fetched, tables show a placeholder, and their settings are preserved.
- A document is imported into another workspace: connection tables show "Source removed" and never use the original workspace's connection.

## Requirements *(mandatory)*

### Functional Requirements

**Connections**

- **FR-001**: Admins MUST be able to create, edit, test and delete connections with a name, a base URL (`http` or `https`), a sign-in method (none, bearer token, API key in a named header, API key in a named query parameter, or username and password) and availability (all collections or a selected list). (PRD FR-1)
- **FR-002**: Connection secrets MUST be stored encrypted and MUST never be returned or shown to anyone, including admins, after being entered. They MUST NOT appear in settings, previews, results, the inspector, exports, errors, events or logs. (PRD FR-1)
- **FR-003**: Changing a connection's base URL to a different site, or testing a different site, MUST require the secret to be entered again.
- **FR-004**: **Test** MUST send one read-only request to the base URL under the same network rules as tables and show the response status. The form MUST warn when a secret would be sent over an unencrypted (`http`) address.
- **FR-005**: The connection form MUST tell admins that every editor in the collections it is available to can read any path under the base URL using the connection's access.
- **FR-006**: Members, but not guests, MUST be able to see the list of connections with name, type, creator and availability. Collections a member cannot see MUST be shown only as a count. Base URLs and other settings MUST be visible to admins only. (PRD FR-3)
- **FR-007**: Editors, including guests who can edit the document, MUST be offered the names of the connections available to the document's collection when adding a table.
- **FR-008**: Deleting a connection MUST immediately erase its secret and stop requests. Its tables MUST show "Source removed" with the last result for 30 days, after which the stored results MUST be deleted. (PRD FR-4)
- **FR-009**: The connection list MUST tell admins when a connection's creator is suspended or removed, and recommend replacing its secret.

**Reader identity**

- **FR-010**: When **Send reader identity** is on, requests MUST carry `X-Outline-User-Email` and `X-Outline-User-Id` for the signed-in person viewing the table, as determined by Outline and never taken from the request or document. The setting MUST be off by default. (PRD FR-2)
- **FR-011**: Results from identity-sending connections MUST be stored separately for each person and MUST only be shown to that person. This includes previews, refreshes and the inspector.
- **FR-012**: Tables using such a connection MUST NOT be loaded by background refresh, and MUST show an explanatory notice instead of rows on shared pages and in exports.

**Data table block**

- **FR-013**: Editors MUST be able to insert a data table with `/data` from a connection, a link or a Google Sheet, with a preview of up to 50 rows, a choice of row list for JSON, column selection, header renaming and a refresh interval. (PRD Flows B–D, FR-7)
- **FR-014**: A table's settings, including the chosen JSON row list, MUST be kept in the document so that they are versioned and survive copy-paste, duplication, templates, moves, and JSON or Markdown export and re-import. (PRD FR-5)
- **FR-015**: Settings held in a document MUST be treated as untrusted. Each time a table is previewed, loaded, refreshed or inspected, by a person or in the background, the system MUST independently verify that the table may use the named connection or Google account.
- **FR-016**: A connection table MUST only load when the connection belongs to the document's workspace and either the connection is available to the document's collection or the same connection and path were already in approved use in that document. Collection availability MUST be enforced by the system whenever a table is added, previewed or its path is changed, not only by hiding options in the picker.
- **FR-017**: Moving a document, or later narrowing a connection's availability, MUST NOT stop its existing unchanged tables from loading. (PRD FR-5)
- **FR-018**: Readers MUST be able to sort and filter rows on their own screen without changing the document. (PRD FR-9)
- **FR-019**: People allowed to download the document MUST be able to download the table as CSV. (PRD FR-9)
- **FR-020**: Readers and visitors MUST receive only the columns chosen by the editor. Unselected columns MUST NOT be sent to them or included in CSV downloads and exports.
- **FR-021**: Source content MUST be treated as plain, untrusted text everywhere it is displayed or exported. Unsafe links MUST NOT be clickable, and downloaded CSV cells MUST NOT run as spreadsheet formulas.

**Fetching**

- **FR-022**: Outline MUST only send read-only (`GET`) requests to sources.
- **FR-023**: The path MUST be appended to the base URL and MAY include a query string. After normalization, the address MUST stay on the same site and under the base path; otherwise it MUST be rejected before anything is sent. A path MUST NOT override the connection's sign-in parameter. (PRD FR-6)
- **FR-024**: Outline MUST follow pagination given by a `Link: rel="next"` header or a top-level `next` or `links.next` field, up to 20 pages or 5,000 rows. Next-page links to a different site from the page that supplied them MUST NOT be followed. (PRD FR-6)
- **FR-025**: Outline MUST follow up to 5 redirects per request. (PRD FR-6)
- **FR-026**: The connection's secret and the reader's identity MUST only be sent to the exact site (scheme, host and port) of the connection's base URL. They MUST be removed from any redirect that leaves it.
- **FR-027**: Each request MUST be limited to 15 seconds, and each load to 10 MB in total and 60 seconds across all pages. Limits MUST be enforced while data is being received.
- **FR-028**: Results MUST be limited to 5,000 rows with a visible notice when rows are cut. (PRD FR-7)
- **FR-029**: Links for quick tables MUST be `http` or `https` and MUST NOT contain a username or password.

**Network reach**

- **FR-030**: Quick tables MUST only reach public addresses on every installation, regardless of workspace preferences and of the instance's existing list of allowed private addresses.
- **FR-031**: Self-hosted installations MUST offer admins a **Reach internal services** preference in Settings → Data, on by default, that allows connection tables to reach private network addresses. (PRD §11)
- **FR-032**: The preference MUST apply only to the site of the connection's own base URL. Redirects to any other site MUST be limited to public addresses.
- **FR-033**: On Outline cloud, data tables MUST never reach private addresses, and the preference MUST NOT be offered or accepted.
- **FR-034**: Data tables MUST never reach loopback, link-local or instance-metadata addresses on any installation.
- **FR-035**: Operators MUST be able to disable internal reach for the whole instance, overriding the workspace preference.
- **FR-036**: Address rules MUST be applied to the address actually connected to, for the first request and for every redirect and page.
- **FR-037**: The existing allowed-private-address setting MUST continue to work unchanged for the rest of Outline. (PRD §12)

**Freshness and stored results**

- **FR-038**: Editors MUST be able to choose 5 minutes, 15 minutes, 1 hour (default), 6 hours, daily or manual only. Other values MUST be rejected. (PRD FR-8)
- **FR-039**: When a stored result exists, it MUST be shown immediately with its age. If it is older than the refresh interval, a new result MUST be requested without blocking the page and MUST replace it when ready.
- **FR-040**: Tables that would send the same request MUST share one stored result, and simultaneous loads MUST lead to one request. A shared result is considered fresh for the shortest interval among the tables using it. (PRD §8.4)
- **FR-041**: Results MUST only be shared within one workspace, and only between tables with the same connection and settings, or the same Google account, spreadsheet and range. Sharing MUST NOT mix rows from different row lists, or let anyone see a result their document is not approved for.
- **FR-042**: Expired results MUST be refreshed in the background for tables viewed in the last 7 days, including views by visitors to shared pages. Manual-only tables and tables in archived or deleted documents MUST NOT be refreshed in the background. (PRD §8.1)
- **FR-043**: Editors MUST be able to refresh on demand with **Refresh now**. Readers without edit access and visitors MUST NOT. (PRD FR-8)
- **FR-044**: Previews, refreshes and connection tests MUST each be limited to 20 per minute per person. Requests for results MUST also be rate limited, including for visitors.
- **FR-045**: A failed refresh MUST NOT replace the last good result, and retries after failures MUST be limited to at most one per refresh interval, or one every 5 minutes for manual-only tables, apart from **Refresh now**.
- **FR-046**: Preview results MUST NOT be stored or shown to anyone else. (PRD §10)
- **FR-047**: Stored results and inspector details MUST be deleted when no table has used them for 30 days, and when the workspace is deleted.

**Google Sheets**

- **FR-048**: Members MUST be able to connect and disconnect their own Google account with read-only spreadsheet access. This consent MUST be separate from signing in to Outline, MUST NOT change what people are asked for at sign-in, and MUST be linked only to the member who started it.
- **FR-049**: A Sheets table MUST read with a member's Google account only for the exact spreadsheet and range that the member personally approved for that document. The approval MUST be recorded by the system and MUST NOT be derivable from document content. (PRD FR-10)
- **FR-050**: Before approving, the member MUST be told that everyone who can read the document, including visitors if it is shared, will see the cells.
- **FR-051**: Any editor MUST be able to change a Sheets table's columns and refresh interval while keeping its account. (PRD FR-11)
- **FR-052**: When someone other than the account holder changes the spreadsheet or range, the new cells MUST only be read once that editor uses their own Google account or the account holder approves the change in the document. Until then the editor MUST be told why the table is not loading. (PRD FR-11)
- **FR-053**: Previews of Sheets tables MUST always use the Google account of the person previewing.
- **FR-054**: **Use my Google account** MUST make the person who clicks it, and nobody else, the table's account holder. (PRD FR-11)
- **FR-055**: When the account holder disconnects Google or access expires, requests with that account MUST stop; editors MUST see "Reconnect Google" and readers MUST keep seeing the last result with its age. Disconnecting MUST delete the stored Google access. (PRD FR-12)

**Offboarding**

- **FR-056**: When a member is suspended or removed, the system MUST immediately stop all requests with their Google account, including background refreshes, and delete their stored Google access and approvals. (PRD G6)
- **FR-057**: Affected tables MUST keep showing their last result with its age for 30 days, then a placeholder.
- **FR-058**: Admins MUST see affected tables under **Needs a new owner** and be able to take over several at once with their own Google account, or ask another member to take them over. No member's account may be used without that member's own acceptance. Document titles MUST only be shown for documents the admin can access.

**Shared pages, exports and API**

- **FR-059**: Shared pages, including those on custom domains, MUST show the latest stored result and its age. Visits MUST NOT wait for or directly trigger a request to the source; they only mark the table as recently viewed. When nothing is stored, "Data not loaded yet" MUST be shown. (PRD FR-13)
- **FR-060**: Rows MUST only be returned to people who can currently read the document, or through an active share that includes it, and only for tables in the document's current content.
- **FR-061**: Public content of a shared page MUST include only what is needed to display a table: its identifier, column keys and labels. It MUST NOT include the source settings or the account holder.
- **FR-062**: For signed-in readers, document content MUST include table settings like any other block, with results loaded separately. (PRD FR-15)
- **FR-063**: HTML, Markdown and PDF exports MUST include the latest stored result as a static table, or a short notice if there is none. Exporting MUST NOT send requests to sources. (PRD FR-14)
- **FR-064**: JSON and Markdown exports MUST carry enough settings to restore the table on import. In Markdown the static table MUST remain readable in other tools. Imported tables MUST pass the same checks as newly added tables; Sheets tables MUST be approved again.

**Inspector**

- **FR-065**: Editors, and nobody else, MUST be able to inspect a table's last request and response: method, full URL, request headers, status, timing, response headers, first 64 KB of the body and parse result. It MUST also be available in the insert preview. (PRD FR-16, FR-17)
- **FR-066**: The inspector and **Copy as cURL** MUST replace all secrets, Google access tokens and session cookies with labelled placeholders, including encoded forms and values echoed in the response. Everything else MUST be shown as sent. The original values MUST NOT be stored with the inspector details.
- **FR-067**: The copied command MUST be safe to paste into a terminal whatever characters the path, link or headers contain, and MUST reproduce the request once the editor fills in the placeholder.
- **FR-068**: Response bodies in the inspector MUST be displayed as plain text only.

**Rollout, audit and monitoring**

- **FR-069**: The feature MUST be switchable per workspace during the beta, and operators MUST be able to turn it off for the instance (on by default). While off, nothing MUST be fetched and settings in documents MUST be preserved. (PRD §12)
- **FR-070**: Creating, changing or deleting a connection, changing **Reach internal services**, connecting or disconnecting Google, and approving or changing a Sheets table's account holder MUST be recorded in the audit history with actor and workspace. Secret replacement MUST be recorded without the value.
- **FR-071**: Each load MUST be logged with table, source type, status, duration, size, row count and whether a stored result was used. Logs MUST NOT include secrets, reader emails, query strings or row data.
- **FR-072**: Operators MUST be able to monitor error rate by source type, the share of loads served from stored results, and 95th-percentile fetch time. (PRD §13)

### Key Entities

- **Connection**: A source set up by an admin for one workspace. Has a name, base URL, sign-in method with its parameter name or username, a secret, the reader-identity setting, availability and a creator.
- **Data table**: A block in a document. Has an identifier, source type, the source's settings (connection and path; link; or spreadsheet, range and account holder), row list, columns with labels, and refresh interval.
- **Source approval**: The system's own record that a document may use a source: a connection and path, or a member's Google account for one spreadsheet and range. Independent of document content; ended by disconnection, offboarding or deletion of the connection.
- **Stored result**: The latest good rows for a request, when they were fetched, when they expire, and the most recent failure if any. Belongs to one workspace, and to one person for identity-sending connections.
- **Inspection record**: The last request and response for a stored result, with secrets already replaced.
- **Google Sheets account link**: A member's own read-only Google access. Belongs to one member and is deleted on disconnection, suspension or removal.
- **Ownership request**: An admin's request that a member take over Sheets tables; has no effect until accepted.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 25% of workspaces with more than 50 members create at least one data table within 60 days of general availability.
- **SC-002**: An editor can add a table from an existing connection or a public link in under 2 minutes without help.
- **SC-003**: Median page load for documents with data tables is within 50 ms of documents with ordinary tables.
- **SC-004**: At least 90% of table loads are served from a stored result.
- **SC-005**: For a responsive source, 95% of automatically refreshed tables viewed in the last 7 days show data no older than their refresh interval plus 5 minutes.
- **SC-006**: Thirty documents showing the same table cause no more than one scheduled load from the source per refresh interval.
- **SC-007**: Fewer than 2% of table loads end in an error that the editor could not resolve without support.
- **SC-008**: Support tickets about stale tables fall by 50% quarter over quarter after release.
- **SC-009**: In security testing before release, no connection secret or Google token can be obtained by any role through any screen, response, export, copied command or log.
- **SC-010**: In security testing before release, no person can obtain another reader's identity-specific rows, or any Google Sheet cells the account holder did not approve.
- **SC-011**: After a member is suspended or removed, zero requests are started with their Google account.
- **SC-012**: In security testing before release, no quick table reaches a non-public address, and no cloud workspace reaches a private address by any route.

## Assumptions

### Departures from the PRD

These resolve conflicts within the PRD, or close a gap that would expose data. Product should confirm them at design review.

1. **Offboarding stops immediately.** PRD §12 keeps refreshing with a departed member's Google account for 30 days, which contradicts goal G6. This specification follows G6: reading stops at once, and the last result stays visible for 30 days, so pages still do not go blank.
2. **The inspector hides secrets.** PRD FR-16 shows the request "exactly as sent", which would give every editor the secrets that PRD FR-1 says are never shown. Secrets are replaced by placeholders; everything needed to fix a path is still visible. The copied command therefore needs the secret filled in.
3. **A Google account covers only what its holder approved.** PRD FR-11 lets any editor change the sheet or range while keeping the author's account, and stores the author in editable document content. Either would let an editor read any spreadsheet the author can. Columns and interval can still be changed freely; a new sheet or range needs the editor's own account or the holder's approval.
4. **Copies of Sheets tables need approval.** Settings survive copying, duplication, templates and import (PRD FR-5), but data does not load in another document until someone uses their own account. Otherwise a copy could outlive the original document's permissions.
5. **Identity-specific results are per person.** The shared result described in PRD §8.4 would show one reader's rows to another. Such tables are consequently not refreshed in the background, shared publicly or exported with rows.
6. **Stored results are separated by workspace, connection settings, row list and Google account.** PRD §8.4 omits these.
7. **Secrets and identity do not follow redirects or page links to other sites.** PRD FR-6 asks for "the same connection settings" throughout; that would hand them to any site a source points to.
8. **Quick tables never reach the internal network.** PRD §8.3 allows it when the preference is on, which would let any editor probe internal services. Internal sources go through an admin-created connection, which also covers the Northwind case.
9. **No private addresses on Outline cloud.** There, "internal" means Outline's own hosting network, not the customer's. A customer gateway that allowlists Outline is publicly addressable and works without the preference.
10. **Availability is enforced when a table is added or its path changed.** PRD FR-5 and §11 treat it as a picker filter. Existing tables still survive moves, as the PRD requires.
11. **Reassignment needs consent.** Admins cannot assign a table to another member's Google account; they take it over themselves or send a request.
12. **Public pages omit table settings.** PRD FR-15 includes them in the shared payload; this would publish internal addresses, private links and spreadsheet identifiers.
13. **Markdown exports carry both rows and settings**, reconciling PRD FR-5 with FR-14.

### Decisions on the PRD's open questions

- The 5,000-row limit applies to all sources, including Sheets.
- Visitors to shared pages see the "Updated … ago" label, as PRD FR-13 states.
- CSV downloads contain visible columns only.
- The command is `/data`. It can be renamed after design testing without affecting this specification.

### Other assumptions

- **Reach internal services** stays on by default for self-hosted installations, as the PRD asks, including on upgrade. The remaining risk is that a workspace admin can connect to any private service Outline can reach; it is accepted because only admins create connections, protected addresses are always blocked, and operators can disable it. Release notes must announce it.
- All editors in a connection's collections, including guests with edit access, are trusted with any data readable under its base URL. Admins are expected to use least-privilege, read-only credentials.
- Sources that rely on reader identity must require a secret, so that they can tell Outline's requests from forged ones. Sources receive reader emails, so enabling this is an admin decision.
- Outline does not sign or encrypt requests beyond what the source's own address provides; `http` base URLs are allowed for internal services, with a warning.
- Live rows are not included in document search, revision history or notifications.
- Existing document permissions, sharing, download rules, audit history, encryption of stored secrets, and table styling are reused.
- Google must approve the read-only spreadsheet permission for Outline cloud before the beta; self-hosted installations supply their own Google app and otherwise do not see the Sheets option.
- Milestones follow the PRD: beta 1 March 2027, feature freeze 2 April 2027, general availability 27 April 2027.

### Out of scope

- Writing back to sources, direct database connections, charts, formulas or computed columns, and joining sources.
- Agents or relays for reaching private networks from Outline cloud.
- Keeping a history of past results.
