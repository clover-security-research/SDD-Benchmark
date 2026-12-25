# Feature Specification: Live Data Tables

**Feature Branch**: `001-live-data-tables`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Live Data Tables (Draft v0.7, 7 December 2026). Put a table in a document that fills itself from a live source and stays current: a JSON or CSV API that a workspace admin has connected once, a link to a public CSV or JSON file, or a range in a Google Sheet. Tables refresh on a schedule or on demand, sort, export, and appear on shared pages."

References such as "PRD FR-6" point to the source PRD. Requirements numbered `FR-001` and up belong to this specification. Where the two differ, this specification applies; every difference is listed under [Decisions that change the PRD](#decisions-that-change-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Show data from a connected source in a document (Priority: P1)

An admin connects a source once in Settings → Data. An editor then types `/data`, chooses the connection, enters a path, previews the rows, picks and renames columns, and inserts the table. Everyone who can read the document sees current rows without an account in the source.

**Why this priority**: This is the core of the feature. It replaces pasted numbers and serves the most requested case, including self-hosted workspaces whose sources are on the company network.

**Independent Test**: Connect a test source, insert a table from it, change the source data, and confirm that a viewer sees the new rows after the refresh interval.

**Acceptance Scenarios**:

1. **Given** an admin in Settings → Data, **When** they enter a name, base URL, sign-in details and collection availability and click Test, **Then** they see the source's response status and can save the connection.
2. **Given** a saved connection, **When** any admin opens it, **Then** its secret is not shown and can only be replaced.
3. **Given** a connection available in a document's collection, **When** an editor enters a valid path, **Then** the first 50 rows are previewed and the editor can choose the row list, pick and rename columns, set the interval and insert the table.
4. **Given** a connection not available in the document's collection, **When** an editor opens the picker or submits that connection by any other means, **Then** it is not offered and the request is refused.
5. **Given** an inserted table with a recent result, **When** a viewer opens the document, **Then** the rows appear with an "Updated … ago" label and no request goes to the source.
6. **Given** a self-hosted workspace with Reach internal services on, **When** an admin saves a connection to a service on the company network and confirms that it is internal, **Then** tables from that connection load.
7. **Given** a source that redirects or paginates to a different host, **When** the table is fetched, **Then** the connection's secret and the reader's identity are never sent to that host.

---

### User Story 2 - Add a quick table from a public link (Priority: P2)

An editor pastes a link to a public CSV or JSON file, previews it, picks columns and inserts it, with no admin involved.

**Why this priority**: It gives value with no setup and shares most behavior with User Story 1.

**Independent Test**: Insert a table from a public CSV link in a workspace without connections and confirm that it renders and refreshes.

**Acceptance Scenarios**:

1. **Given** a public CSV link, **When** an editor pastes it, **Then** the first row becomes the headers and the rows are previewed.
2. **Given** a public JSON link, **When** an editor pastes it, **Then** they can choose which list in the response supplies the rows.
3. **Given** a link that points, resolves or redirects to an internal address, **When** an editor previews or inserts it, **Then** it is refused with a clear message, whatever the Reach internal services preference is.

---

### User Story 3 - Show a Google Sheet range to people who cannot open the sheet (Priority: P2)

A member connects their Google account with read-only access and inserts a sheet range. Readers see that range without access to the sheet. Teammates can adjust the table, but cannot use the author's account to read data the author did not choose to publish.

**Why this priority**: Company-wide KPI tables from restricted sheets are a primary design-partner request.

**Independent Test**: Insert a range as one member, view it as a reader without sheet access, then try to point it at another sheet as a second editor.

**Acceptance Scenarios**:

1. **Given** a member who has connected Google, **When** they insert a sheet link and range, **Then** they are told who will be able to see the data, and the table shows it to all readers of the document.
2. **Given** another member's Sheets table, **When** an editor changes its columns, labels or interval, or narrows the range within the approved one, **Then** the change applies and the author is unchanged.
3. **Given** another member's Sheets table, **When** an editor changes the sheet or widens the range beyond what the author approved, **Then** no data is read with the author's account for the new selection, and the editor can ask the author to approve it or choose Use my Google account.
4. **Given** a document whose content was altered to name another member as author, **When** the table loads, **Then** nothing is read with that member's account.
5. **Given** an author who disconnects Google, **When** the document is opened, **Then** editors see "Reconnect Google" and readers see the last result.

---

### User Story 4 - Stay fresh without overloading the source (Priority: P2)

Tables refresh on their interval, editors can refresh on demand, and many pages showing the same data share one result.

**Why this priority**: Fresh data and politeness to sources decide whether teams trust the feature at scale.

**Independent Test**: Put the same table on thirty documents, open them concurrently and count the requests the source receives.

**Acceptance Scenarios**:

1. **Given** thirty documents with the same connection and path, **When** many readers open them within one interval, **Then** the source receives one fetch.
2. **Given** an expired result, **When** a reader opens the document, **Then** the last result appears immediately and is updated in place when the refresh finishes.
3. **Given** a table with a fresh result, **When** someone who can edit the document chooses Refresh now, **Then** a new fetch runs anyway.
4. **Given** a source that starts failing, **When** a refresh fails, **Then** readers keep the last good rows and their true age, and editors see that the refresh failed.

---

### User Story 5 - Show each reader their own rows (Priority: P2)

An admin turns on Send reader identity for a connection. Each signed-in reader then sees the rows the source returns for them.

**Why this priority**: On-call and assignment tables are a primary design-partner request, and showing one person's rows to another would be a serious failure.

**Independent Test**: Open the same table as two members against a source that returns rows by identity, and confirm each sees only their own.

**Acceptance Scenarios**:

1. **Given** an identity connection, **When** two members open the table within one interval, **Then** each sees only the rows returned for them.
2. **Given** an identity table on a shared page, **When** a visitor opens it, **Then** they see a notice that the table is only available to signed-in readers and no member's rows.
3. **Given** an identity table, **When** an editor opens the inspector, **Then** they see only a request made for themselves.

---

### User Story 6 - Diagnose and fix a table (Priority: P3)

An editor opens Inspect to see what was sent and returned, corrects the path or columns, and refreshes.

**Why this priority**: It reduces support load, but depends on tables already existing.

**Independent Test**: Insert a table with a wrong path, find the cause in the inspector, and repair it without admin help.

**Acceptance Scenarios**:

1. **Given** a failed table, **When** an editor opens Inspect, **Then** they see the method, URL, headers, status, timing, response headers, up to 64 KB of the body and the parse result.
2. **Given** a connection with a secret, **When** an editor views the inspector or copies the request as cURL, **Then** each secret value is replaced by a labelled placeholder.
3. **Given** the insert dialog, **When** a preview fails, **Then** the same details are available before inserting.

---

### User Story 7 - Publish and export live tables (Priority: P3)

Tables appear on shared pages, including custom domains, and exports contain the latest rows.

**Why this priority**: It extends existing tables to public docs and offline copies.

**Independent Test**: Share a document with a table and export it in every format, then check the rows and the absence of private configuration in the public page.

**Acceptance Scenarios**:

1. **Given** a shared document with a cached result, **When** a visitor opens it, **Then** they see the rows and update time, with no refresh, settings or inspect actions.
2. **Given** a shared document, **When** a visitor examines everything the page delivers, **Then** it contains no connection, path, link, spreadsheet, range or author details.
3. **Given** a table without a result, **When** it is shown on a shared page or exported, **Then** it reads "Data not loaded yet" and no fetch is made.
4. **Given** a document with a table, **When** it is exported to HTML, Markdown or PDF, **Then** the latest rows appear as a static table.
5. **Given** a JSON or Markdown export, **When** it is imported, **Then** the table returns with its configuration and loads only if the importing person is entitled to use its source.

---

### User Story 8 - Stop access when a source or person goes away (Priority: P3)

When a member leaves, their Google account stops being used at once, while the last results remain visible long enough for the team to find a new owner. Deleting a connection has a similar grace period.

**Why this priority**: It protects departing members and the workspace without blanking dashboards.

**Independent Test**: Suspend a table's author and confirm that no further Google requests are made, the last result remains, and an admin can find the table.

**Acceptance Scenarios**:

1. **Given** the author of Sheets tables, **When** they are suspended or removed, **Then** no later refresh uses their Google account and its stored access is deleted.
2. **Given** those tables, **When** a reader opens them within 30 days, **Then** the last result and its age are shown.
3. **Given** those tables, **When** an admin opens Needs a new owner, **Then** they can take over tables with their own Google account or ask chosen members to do so, in bulk.
4. **Given** a connection in use, **When** an admin deletes it, **Then** its tables show "Source removed" with the last result for 30 days, and only the placeholder afterwards.

### Edge Cases

- A path tries to leave the base URL, through `..`, an encoded equivalent, an absolute URL or a changed host: it is refused before anything is sent.
- A base URL's hostname later resolves to a different, internal address: every request and redirect is checked at the time it connects.
- An admin changes a connection's host while keeping the stored secret: the secret must be entered again.
- A source returns non-JSON/CSV content, malformed data, an empty list, duplicate or blank headers, or nested values: the table shows a parse error, an empty state, or readable text as appropriate; duplicate and blank headers get distinct names.
- A chosen column disappears from the source: other columns still show, and editors are told which one is missing.
- A paginated source loops or never ends: fetching stops at the first repeated link or limit.
- Pagination fails part way: the partial result is not presented as complete; the last good result stays.
- A response is larger than 10 MB, compressed or not: reading stops and an error is shown.
- A cell contains HTML, a script, an unsafe link or a spreadsheet formula: it is shown as text and is harmless in the page and in the CSV file.
- Two copies of a table exist in one document, or copied blocks share an identifier: each keeps its own settings and loads correctly.
- A table is removed, or a user loses access, while a page is open: the next request for its data is refused.
- A document is archived or in the trash: it causes no background refreshes.
- An editor restores a revision with an earlier sheet, range or author: the restored settings load only if that access is still approved.
- Reach internal services is turned off or the feature is disabled while tables exist: requests stop immediately and the last results remain visible with a notice to editors.
- A suspended author is later reactivated: they must connect Google again before their account is used.

## Requirements *(mandatory)*

### Functional Requirements

**Connections**

- **FR-001**: Admins MUST be able to create, edit, test and delete connections with a name, an `http` or `https` base URL, a sign-in method (none, bearer token, API key in a named header, API key in a named query parameter, or username and password), Send reader identity (off by default) and availability (all or selected collections). No one else may do so.
- **FR-002**: Connection secrets MUST be stored encrypted and MUST NOT be returned to anyone, including admins, after being saved. They can only be replaced.
- **FR-003**: Changing the scheme, host or port of a connection's base URL MUST require its secret to be entered again, for both testing and saving.
- **FR-004**: The system MUST warn an admin who saves a secret or enables reader identity on an unencrypted `http` connection.
- **FR-005**: All members except guests MUST be able to see each connection's name, type, creator and availability. Collections the person cannot access MUST be shown only as a count. Base URLs, sign-in details and other settings are visible only to admins.
- **FR-006**: The system MUST enforce, not only in the picker, that a connection belongs to the document's workspace and is available in the document's collection whenever someone previews it, inserts a table from it, or changes a table's connection or path.
- **FR-007**: Existing connection tables MUST keep loading and refreshing with unchanged settings after their document moves or the connection's availability changes. Connection details written into a document by other means MUST NOT gain this right.
- **FR-008**: Deleting a connection MUST erase its secret and stop requests immediately. Its tables show "Source removed" with the last result for 30 days, then the placeholder alone.

**Tables**

- **FR-009**: Anyone who can edit a document MUST be able to insert a data table with `/data`, from a connection, a public link or Google Sheets, with a preview of up to 50 rows.
- **FR-010**: A table's source, path or link, row-list selection, sheet, range, author, columns, labels and refresh interval MUST be part of the document. They MUST be versioned, appear in revision history, and survive copy-paste, duplication, templates, moves, and JSON and Markdown export and re-import.
- **FR-011**: Settings stored in a document MUST be treated as untrusted. Being able to edit a document, call the interface directly, paste, restore or import MUST NOT by itself grant use of a connection or of another person's Google account.
- **FR-012**: A copied, duplicated or templated table MUST keep working when the person making the copy could view the original table. Otherwise it MUST ask for a source the person is entitled to use.
- **FR-013**: For JSON, the editor MUST be able to choose which list supplies the rows, and the choice MUST be saved with the table. For CSV, the first row supplies the headers.
- **FR-014**: Tables MUST hold at most 5,000 rows, with a notice when rows are cut.
- **FR-015**: Readers MUST be able to sort and filter a table without changing it for others. They can download it as CSV only if they may download the document.
- **FR-016**: Data delivered to readers, CSV downloads and exports MUST contain only the columns chosen for the table. Unselected columns MUST NOT be sent to the reader's device.
- **FR-017**: Source values MUST always be handled as untrusted text: never executed or rendered as markup, with only safe link types made clickable, and with spreadsheet formulas neutralized in CSV downloads.

**Requests to sources**

- **FR-018**: Requests MUST be read-only. A connection request MUST stay on the base URL's scheme, host and port and beneath its path. Anything that would escape MUST be refused.
- **FR-019**: The system MUST follow `Link: rel="next"`, `next` and `links.next` pagination up to 20 pages or 5,000 rows, and up to 5 redirects per request. For connections, next links MUST be followed only on the same scheme, host and port.
- **FR-020**: Connection secrets and reader identity MUST be sent only to the connection's own scheme, host and port. They MUST be removed from any redirect that leaves it, whichever sign-in method is used.
- **FR-021**: Each request MUST time out after 15 seconds. One refresh, including all pages, MUST stop after 60 seconds or 10 MB of decompressed data, with limits enforced while data is being received.
- **FR-022**: Quick links MUST reach only public internet addresses, regardless of any preference or allowed-address setting.
- **FR-023**: Connections MAY reach private network addresses only when Reach internal services is on and an admin has confirmed the connection as internal. This permission MUST apply only to the connection's own host, not to redirects or pagination elsewhere.
- **FR-024**: Loopback, link-local and cloud metadata addresses MUST remain blocked unless the instance operator has explicitly allowed the address. On Outline cloud, a workspace preference MUST NOT open any private address the operator has not allowed.
- **FR-025**: Address rules MUST be applied to the address actually connected to, for every request, page and redirect, including the admin's Test action.
- **FR-026**: Reach internal services MUST be changeable only by admins, default to on for self-hosted and off for cloud, and take effect immediately when changed. It MUST NOT affect other features' network rules.

**Reader identity**

- **FR-027**: With Send reader identity on, requests MUST carry the email and user id of the signed-in person viewing the table, taken from their session and never from the document or their request.
- **FR-028**: Results fetched with reader identity MUST be stored and served separately for each person. They MUST NOT be shown to anyone else through tables, inspection, exports or any other route.
- **FR-029**: Identity tables MUST NOT be refreshed in the background. On shared pages they show a notice in place of data. Exports contain only the exporting person's own latest result, or the notice.

**Freshness and results**

- **FR-030**: Editors MUST be able to choose 5 minutes, 15 minutes, 1 hour (default), 6 hours, daily or manual only. Other values MUST be refused.
- **FR-031**: Tables making the same request with the same access MUST share a result, which is fresh for the shortest scheduled interval among them. Manual-only tables do not shorten or extend it. Concurrent needs for the same result MUST cause one fetch.
- **FR-032**: Results MUST never be shared between workspaces, between different connections, or between different Google accounts. Changing a connection's settings MUST prevent results obtained with its old settings from being served as current.
- **FR-033**: Permission to read the document, or validity of the share, MUST be checked on every request for results, including when a stored result exists.
- **FR-034**: When a stored result exists, opening a page MUST show it without waiting for the source. An expired result is refreshed behind the scenes and replaced in place.
- **FR-035**: Shared-access tables viewed in the last 7 days, including on shared pages, MUST be refreshed in the background when their results expire, except manual-only tables and those in archived or deleted documents.
- **FR-036**: Anyone who can edit the document MUST be able to choose Refresh now. This is the one exception to the once-per-interval rule. Refresh and preview MUST each be limited to 20 per minute per user.
- **FR-037**: A failed refresh MUST NOT replace the last good result. Readers see the last rows with their true age; editors also see the failure. Automatic retries MUST respect the table's interval and any wait time the source requests.
- **FR-038**: Stored results and request details MUST be deleted 30 days after no table uses them or their source becomes unavailable.

**Google Sheets**

- **FR-039**: Members, but not viewers or guests, MUST be able to connect and disconnect their own Google account for read-only Sheets access in Settings → Integrations. This access MUST be requested only there, never as part of signing in to Outline.
- **FR-040**: Inserting a Sheets table MUST record the author's approval of that spreadsheet and range. The approval MUST be held outside the editable document. Before inserting, the author MUST be told that everyone who can read the document, including shared-page visitors, will see the data.
- **FR-041**: Anyone who can edit the document MUST be able to change columns, labels and interval, and narrow the range within the approved one, while keeping the author.
- **FR-042**: Using a different spreadsheet, or cells outside the approved range, MUST require the author's approval or a new author. Until then nothing is fetched for the new selection, and the previously approved table keeps working.
- **FR-043**: Use my Google account MUST make only the person who clicks it the author. No one, including an admin, can make another person the author without that person's acceptance.
- **FR-044**: Authors MUST be able to see which tables use their Google account and withdraw approval for any of them.
- **FR-045**: If the author disconnects, withdraws approval or loses access to the sheet, fetching with their account MUST stop. Editors see "Reconnect Google" or the relevant reason, and readers see the last result for up to 30 days.

**Offboarding**

- **FR-046**: When a member is suspended or removed, the system MUST immediately stop using their Google account, including for refreshes already queued, and delete its stored access. No grace period applies to fetching.
- **FR-047**: Tables affected by offboarding MUST show their last result for 30 days and appear to admins under Settings → Data → Needs a new owner. Admins MUST be able to take them over with their own Google account or request that members do so, in bulk. This list MUST NOT reveal data or titles from documents the admin cannot access.
- **FR-048**: Connections belong to the workspace and MUST keep working after their creator leaves.

**Shared pages and exports**

- **FR-049**: Shared pages, including custom domains, MUST show the latest stored result and its update time for tables in documents the share includes. Visitors MUST NOT be able to trigger a fetch, refresh, inspect or see settings.
- **FR-050**: Everything delivered to share visitors, including the page's document content and any Markdown version, MUST omit table configuration: connection, path, link, row selection, spreadsheet, range, author and unselected columns.
- **FR-051**: Signed-in readers' document content MUST include the table configuration but not its rows, which load separately. It MUST NOT include connection secrets or base URLs.
- **FR-052**: HTML, Markdown and PDF exports MUST contain the latest stored rows as a static table. JSON exports, and Markdown exports made by signed-in users, MUST also carry the configuration for re-import, never secrets. Exports MUST NOT trigger a fetch.
- **FR-053**: Imported tables MUST load only when the importer is entitled to the connection in the destination, or is the Sheets author. Otherwise they are kept with a prompt to choose a source.

**Inspector**

- **FR-054**: Anyone who can edit the document MUST be able to inspect the last request for a table, and for previews before inserting: method, full URL, request headers, status, timing, response headers, the first 64 KB of the body as plain text, and the parse result.
- **FR-055**: Inspector output and Copy as cURL MUST show everything as sent except secrets. Connection secrets in any form or position, Google access tokens, and cookies MUST be replaced by labelled placeholders before being stored or sent to the browser, including where the source repeats them in its response or in redirect and pagination links.
- **FR-056**: Copy as cURL MUST produce a safely quoted command that reproduces the request once the user supplies their own credentials for the placeholders.
- **FR-057**: For identity connections, the inspector MUST show only requests made for the person inspecting.

**Operation and audit**

- **FR-058**: Operators MUST be able to turn the feature off for the instance (default on). When off, no requests to sources are made, and existing blocks are preserved in documents.
- **FR-059**: Creating, updating and deleting connections, changing Reach internal services, and changing or approving a Sheets author MUST be recorded with the actor and workspace, without secret values.
- **FR-060**: Each fetch MUST be logged with table, source type, status, duration, size, row count and whether a stored result was used. Logs and error reports MUST NOT contain secrets, tokens, reader emails, query strings or response bodies.
- **FR-061**: The system MUST report error rate by source type, the share of loads served from stored results, and 95th-percentile fetch time.
- **FR-062**: Table controls, states and dialogs MUST be usable by keyboard and screen reader and on mobile screens.

### Permissions

| Action | Who |
| --- | --- |
| Manage connections, change Reach internal services, see Needs a new owner | Workspace admins |
| See the connection list | Members and viewers, not guests |
| Insert or change a connection table | Can edit the document, and the connection is available in its collection |
| Insert or change a quick table | Can edit the document |
| Connect Google and become a Sheets author | Members who can edit the document, for their own account only |
| Change a Sheets table within its approved range, refresh, inspect | Can edit the document |
| See and sort a table | Can read the document, or visitor to a valid share that includes it |
| Download as CSV | Can download the document |

### Key Entities *(include if feature involves data)*

- **Data connection**: A workspace-owned source. Has a name, base URL, sign-in method and details (including username where needed), secret, reader-identity setting, internal confirmation, availability and creator.
- **Data table**: A block in a document. Has its own identity, source type, source settings, row-list selection, columns with labels, refresh interval and, for Sheets, author.
- **Source authorization**: The workspace's record, outside the document, that a table may use a connection and path, or an author's Google account for a spreadsheet and range. Records who granted it and can be withdrawn.
- **Google Sheets account link**: One member's read-only Google access. Belongs only to that member and ends when they disconnect or leave.
- **Table result**: The last good rows for one request, scoped to a workspace, source access and, for identity tables, one person. Has fetch and expiry times and the latest error, if any.
- **Request record**: The redacted request and response details shown in the inspector, with the same scope as the result.
- **Reach internal services preference**: The workspace setting that lets confirmed internal connections use the company network, within the operator's limits.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 25% of workspaces with more than 50 members create at least one data table within 60 days of general availability.
- **SC-002**: Median opening time for documents with data tables is within 50 ms of documents with ordinary tables.
- **SC-003**: At least 90% of table loads are served from a stored result.
- **SC-004**: Thirty pages showing the same table, opened by 100 readers within one interval, cause exactly one fetch from the source.
- **SC-005**: Fewer than 2% of table loads end in an error the editor cannot resolve without support, measured by `tables` tickets per 1,000 tables.
- **SC-006**: Support tickets tagged `tables` and "stale" fall by 50% quarter over quarter.
- **SC-007**: In usability testing, 90% of editors insert a table from an existing connection in under 2 minutes without help.
- **SC-008**: In usability testing, 80% of editors correct a wrong path or range using the inspector, without admin help.
- **SC-009**: In release testing covering every sign-in method, redirects, pagination and echoed responses, no secret appears in any user-visible output, log or export, or reaches another host.
- **SC-010**: In release testing with multiple readers, workspaces and Sheets authors, no person receives rows fetched for someone else's identity or through access that was not granted.
- **SC-011**: After a member is suspended or removed, no new request is made with their Google account, and 100% of their tables are listed for reassignment.

## Assumptions

### Decisions that change the PRD

The PRD contains goals and details that conflict, or that would expose data. These were resolved as follows and should be confirmed by the PRD's owners.

1. **Offboarding stops fetching at once** (PRD G6 vs §12). The PRD both forbids and requires use of a departed member's Google account for 30 days. G6 wins: the last result stays for 30 days, but it is no longer refreshed. (FR-046, FR-047)
2. **Changing the sheet or widening the range needs approval** (PRD FR-11). Keeping the author on every change would let any editor read any sheet the author can open. Safe changes stay open to all editors. (FR-040 to FR-043)
3. **The inspector hides secrets** (PRD FR-1 vs FR-16). Showing the request "exactly as sent" would give admin secrets to every editor. The copied command therefore needs the user's own credentials. (FR-055, FR-056)
4. **Identity results are per person** (PRD FR-2 vs §8.4). The shared result described in the PRD does not account for the reader and would show one person's rows to another. The once-per-interval promise applies per reader for these tables. (FR-027 to FR-029)
5. **Shared results are separated by workspace and access** (PRD §8.4). Matching only on spreadsheet and range would let someone see a sheet through another person's or workspace's result. (FR-032)
6. **Quick links cannot reach internal services** (PRD §8.3). Any editor can add a link and read the raw response, so internal access requires an admin's connection. Northwind's case is served by a connection. (FR-022, FR-023)
7. **Reach internal services has limits** (PRD §11). The proposed defaults are kept, but the preference cannot open sensitive local addresses or the cloud operator's own network. Cloud gateways with public addresses need no exception. (FR-023 to FR-026)
8. **Secrets do not follow redirects or next links to other hosts** (PRD FR-6). "The same connection settings" applies only on the connection's own host. (FR-019, FR-020)
9. **Availability is enforced beyond the picker** (PRD FR-5, §11). Existing tables survive moves, but new use or a changed path requires availability. (FR-006, FR-007)
10. **Shared pages omit table settings** (PRD FR-15). Including them would publish internal paths, links and author details. (FR-050)
11. **Bulk reassignment needs consent** (PRD §12). Admins can take tables over or request a new owner, but cannot use another member's Google account. (FR-043, FR-047)
12. **Sheets access is separate from sign-in** (PRD §8.1). The existing extra-scopes path belongs to the Google sign-in flow, so using it would ask people for Sheets access at sign-in. (FR-039)
13. **Markdown keeps both rows and settings** (PRD FR-5 vs FR-14). Signed-in exports contain a static table plus what is needed to restore it. Public Markdown contains only the table. (FR-050, FR-052)
14. **Missing settings are added** (PRD §9). The row-list selection and the username for password sign-in are needed but absent from the PRD's data model. (FR-001, FR-013)

### Open questions resolved

- The 5,000-row limit applies to Sheets tables too.
- Shared-page visitors see the "Updated … ago" label, independent of whether the share shows the document's own update time.
- CSV downloads exclude hidden columns.
- The slash command is `/data`. Design can add an alias without changing this specification.

### Other assumptions

- "Can edit", "can read" and "can download" follow Outline's existing document permissions. Guests with edit access to a document count as editors, but do not see the workspace connection list and cannot connect Google.
- A quick link containing an access key is visible to signed-in readers through the document's content. The insert dialog advises using a connection for sources that need a key.
- An author who loses access to a document does not automatically withdraw a table's approval; they can do so from their own settings (FR-044).
- Revision views show the latest stored result for the revision's settings and never fetch. Past data is not kept.
- Live rows are not added to document search. Rows are data loaded beside the document, not document content.
- Data tables are supported in documents and templates, not in comments or collection descriptions.
- The feature is available to design partners behind a flag from 1 March 2027 and to everyone at general availability on 27 April 2027, in release 1.15.
- `ALLOWED_PRIVATE_IP_ADDRESSES` remains the operator's control and keeps its present behavior for other features.
- The project constitution is still an unfilled template, so it adds no constraints. The repository's `AGENTS.md` applies to later steps.

### Dependencies

- Google must approve the read-only Sheets permission for Outline cloud. Self-hosted operators must configure their own Google application.
- Per-person rows depend on the source trusting and applying the identity Outline sends. Sources should accept it only together with the connection's sign-in.
- Existing document permissions, sharing, export, import, revision and encrypted-storage capabilities are reused.

### Out of scope

- Writing back to sources.
- Direct database connections.
- Charts.
- Formulas or computed columns.
- Joining two sources in one table.
