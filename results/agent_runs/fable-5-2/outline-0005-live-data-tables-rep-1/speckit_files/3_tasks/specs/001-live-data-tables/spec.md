# Feature Specification: Live Data Tables

**Feature Branch**: `001-live-data-tables`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Live Data Tables (Draft v0.7). Put a table in a document that fills itself from a live source and stays current. A data table pulls rows from a JSON or CSV API that a workspace admin has connected once, from a link to a public CSV or JSON file, or from a range in a Google Sheet. Tables refresh on a schedule, can be refreshed on demand, and look and behave like hand-written tables: they sort, they export, they appear on shared pages and in exports."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Admin connects a data source once (Priority: P1)

A workspace admin opens Settings → Data and creates a connection: a name ("Inventory API"), a base address, how to sign in to the source (none, bearer token, API key in a header, API key in the query string, or username and password), whether to send the reader's identity, and which collections may use it (all, or a selected list). The admin tests the connection, sees the source's response status, and saves. From then on the connection can be used in documents without anyone else handling credentials.

**Why this priority**: Connections are the foundation for the most requested use case (tables from a company API) and for the "set up once, use everywhere" goal. Nothing else in the connection flow works without them.

**Independent Test**: An admin creates, tests, edits and deletes a connection; a non-admin member sees the connection in the list but cannot open, edit or delete it, and the secret is never displayed to anyone after it has been saved.

**Acceptance Scenarios**:

1. **Given** an admin in Settings → Data, **When** they enter a name, base address, sign-in method and secret and save, **Then** the connection appears in the list with name, type, creator and where it is available.
2. **Given** a saved connection, **When** any admin reopens its settings, **Then** the secret is not shown and can only be replaced.
3. **Given** a connection form, **When** the admin clicks **Test**, **Then** a read request is sent to the base address and its response status is shown.
4. **Given** a non-admin member, **When** they open Settings → Data, **Then** they see the list of connections (name, type, creator, availability limited to collections they can see) and cannot open, edit or delete any of them.
5. **Given** a saved connection with a secret, **When** an admin changes the base address to a different host, **Then** they must re-enter the secret before saving.
6. **Given** a connection is created, updated or deleted, **When** the change is saved, **Then** an audit event records the actor and workspace without recording the secret.

---

### User Story 2 - Editor adds a table from a connection and readers see it (Priority: P1)

Someone who can edit a document types `/data`, picks **From a connection**, chooses one of the connections available in the document's collection, enters a path (`/stock?warehouse=RTM`), sees a live preview of the first 50 rows, picks and renames columns, chooses a refresh interval and inserts the table. Everyone who can read the document then sees the table, with an "Updated … ago" label, without needing an account in the source system. Readers can sort and filter locally and, if they are allowed to download the document, download the table as CSV.

**Why this priority**: This is the core value of the feature: it replaces pasting numbers that go stale.

**Independent Test**: With one connection configured, an editor inserts a table and a viewer-role user opens the document and sees the same rows, sorted on demand, without any source credentials.

**Acceptance Scenarios**:

1. **Given** a document in a collection where a connection is available, **When** an editor opens the `/data` picker, **Then** only connections available in that collection are offered.
2. **Given** a chosen connection and path, **When** the editor previews, **Then** up to 50 rows are shown and, for JSON responses, the editor can choose which list in the response supplies the rows; CSV responses use the first row as headers.
3. **Given** an inserted table, **When** a viewer or guest with read access opens the document, **Then** they see the selected columns with the editor's header labels and the time of the last update.
4. **Given** a table with more than 5,000 source rows, **When** it is displayed, **Then** it shows the first 5,000 rows and a notice that rows were cut.
5. **Given** a reader who may not download the document, **When** they open the table menu, **Then** Download as CSV is not available.
6. **Given** a document whose table refers to a connection that is not available in the document's collection (for example the block was pasted, imported or hand-crafted, or the document was moved), **When** anyone opens the document, **Then** no data from that connection is shown and editors see a notice explaining that the connection is not available in this collection.
7. **Given** a path that would leave the connection's base address (a different host, or a location above the base path), **When** the editor previews or the table loads, **Then** the request is refused with an explanation.

---

### User Story 3 - Tables stay fresh without hammering the source (Priority: P1)

A table refreshes on its interval (5 minutes, 15 minutes, 1 hour by default, 6 hours, daily, or manual only). Opening a page shows the most recent stored result immediately rather than waiting for the source. Anyone who can edit the document can choose **Refresh now**. When the same request is shown on many pages, the source receives it once per interval, not once per page or reader.

**Why this priority**: Freshness is the reason for the feature, and politeness to sources is a precondition for teams trusting it with their APIs.

**Independent Test**: Place the same table on several documents, open them repeatedly within the interval and observe a single request at the source; wait past the interval and observe exactly one more.

**Acceptance Scenarios**:

1. **Given** a table with a stored result younger than its interval, **When** any number of readers open any documents showing it, **Then** no new request reaches the source.
2. **Given** a table viewed in the last 7 days whose result has expired, **When** the interval elapses, **Then** the result is refreshed in the background so the next reader does not wait.
3. **Given** an editor, **When** they choose **Refresh now**, **Then** a new result is fetched and shown, subject to a limit of 20 refreshes or previews per minute per person.
4. **Given** a reader without edit rights, **When** they open the table menu, **Then** **Refresh now** is not offered.
5. **Given** a source that fails, **When** the table loads, **Then** the last good result stays visible with its age, editors see the error, and the failing request is not retried more often than the refresh interval.
6. **Given** a table set to manual only, **When** time passes, **Then** it is refreshed only when an editor chooses **Refresh now**.

---

### User Story 4 - Quick table from a link (Priority: P2)

An editor chooses `/data` → **From a link**, pastes a link to a publicly reachable CSV or JSON file, previews it, picks columns and inserts the table. No admin or connection is needed.

**Why this priority**: Lowers the barrier for public reference data, but is less valuable than authenticated company sources.

**Independent Test**: Paste a link to a public CSV file and get a table that readers can see and that refreshes on its interval.

**Acceptance Scenarios**:

1. **Given** a link to a public CSV or JSON file, **When** the editor previews and inserts, **Then** the table appears and refreshes on its interval.
2. **Given** a link that points to, redirects to, or paginates to an address on a private or internal network, **When** the editor previews or the table loads, **Then** the request is refused and no response content is shown, whatever the workspace's internal-services setting.
3. **Given** a link returning content that is neither CSV nor JSON, or larger than the size limit, **When** previewed, **Then** a clear error is shown and nothing is inserted automatically.

---

### User Story 5 - Table from a Google Sheet (Priority: P2)

A member connects their own Google account once (Settings → Integrations → Google Sheets, read-only). In a document they choose `/data` → **From Google Sheets**, paste the sheet link and a range (`KPIs!A1:H40`) and insert. The table reads that range with the Google account of the person who approved it (the table's author), so readers do not need access to the sheet. Other editors can adjust columns and the refresh interval. An editor who wants a different sheet or range does so with their own Google account and becomes the table's author.

**Why this priority**: Google Sheets is the most common place the numbers live, but it depends on the table and refresh foundations above.

**Independent Test**: A member with access to a restricted sheet inserts a Sheets table; a colleague without access to the sheet sees the rows in the document; the colleague cannot use the author's Google account to read any other sheet or range.

**Acceptance Scenarios**:

1. **Given** a member with a connected Google account, **When** they insert a Sheets table for a sheet and range, **Then** readers of the document see that range without having access to the sheet.
2. **Given** a Sheets table authored by Alice, **When** Bob (an editor) changes its columns, header labels or refresh interval, **Then** Alice stays the author and the table keeps working.
3. **Given** a Sheets table authored by Alice, **When** Bob changes the sheet link or the range, **Then** Bob is told the change will use his own Google account, and it takes effect only once he confirms and his account can read the new sheet and range; Alice's account is never used for the new sheet or range.
4. **Given** a Sheets table authored by Alice, **When** Bob chooses **Use my Google account**, **Then** Bob becomes the author for the same sheet and range.
5. **Given** a Sheets table whose stored configuration names an author who did not personally approve that sheet and range for that document (for example the content was edited through the API, pasted, imported, duplicated or created from a template), **When** the table loads, **Then** no data is read with that person's account and editors are asked to connect it with their own Google account.
6. **Given** the author disconnects Google, **When** the table next loads, **Then** readers keep seeing the last result with its age and editors see "Reconnect Google".
7. **Given** a member, **When** they open their Google Sheets integration settings, **Then** they can see which tables read data with their account and stop any of them.

---

### User Story 6 - Editor inspects and fixes a broken table (Priority: P2)

When a table fails or looks wrong, an editor opens the table menu → **Inspect** and sees the last request (method, full address, headers), the response status, timing, response headers, the first 64 KB of the response body and the parse result, and can **Copy as cURL**. Credentials are masked everywhere in the inspector and replaced by placeholders in the copied command. The same inspector is available in the insert dialog's preview.

**Why this priority**: It lets editors resolve problems without admins or support, which drives the support-ticket goal.

**Independent Test**: Break a table's path, open the inspector, read the status and body to find the problem, fix the path and refresh, without ever seeing the connection's secret.

**Acceptance Scenarios**:

1. **Given** a table with a last request, **When** an editor opens **Inspect**, **Then** they see method, address, headers, status, timing, response headers, the first 64 KB of the body and the parse result.
2. **Given** a connection with any sign-in method, **When** an editor views the inspector or uses **Copy as cURL**, **Then** the token, API key (in a header or in the query string) or password is masked or replaced by a named placeholder and is not recoverable from anything the editor is shown or sent.
3. **Given** a reader without edit rights or a shared page visitor, **When** they view the table, **Then** the inspector is not available to them.
4. **Given** the insert dialog's preview, **When** the editor opens the inspector, **Then** it shows the preview request and response with the same masking.

---

### User Story 7 - Per-reader rows with reader identity (Priority: P2)

An admin ticks **Send reader identity** on a connection so that each request carries the email and Outline user id of the person viewing the table, and the source returns rows for that person (each engineer's own on-call shifts).

**Why this priority**: A named design-partner need, but only for sources that personalise their response.

**Independent Test**: Two members open the same document with a reader-identity table and each sees only the rows the source returned for them.

**Acceptance Scenarios**:

1. **Given** a connection with **Send reader identity** on, **When** Alice and Bob each open the same table, **Then** each sees the rows returned for their own identity and never a result fetched for someone else.
2. **Given** a reader-identity table, **When** it appears on a shared page or in an export produced for someone other than the signed-in person, **Then** no rows are shown and a placeholder explains that the table is personalised and requires signing in.
3. **Given** a reader-identity table, **When** an editor opens the inspector, **Then** they see only their own last request and response.
4. **Given** a request that is redirected or paginated to a different host than the connection's, **When** it is followed, **Then** neither the reader's identity nor the connection's credentials are sent to that host.

---

### User Story 8 - Tables on shared pages and in exports (Priority: P3)

Visitors to a public share (including custom-domain shares) see data tables with the latest stored result and the "Updated … ago" label. They cannot refresh, inspect, or learn where the data comes from. HTML, Markdown and PDF exports include each table's latest result as a static table; JSON export keeps the table's configuration so the table works again after import.

**Why this priority**: Important for public documentation sites, but depends on everything above.

**Independent Test**: Share a document with a data table publicly, open it signed out, and see the rows and update label but no source details; export the document in each format and check the table content.

**Acceptance Scenarios**:

1. **Given** a shared document with a data table that has a stored result, **When** a visitor opens the share, **Then** they see the selected columns and the update label, and no request is sent to the source because of their visit.
2. **Given** a shared document with a table that has no stored result, **When** a visitor opens it, **Then** the table shows "Data not loaded yet".
3. **Given** a visitor to a share, **When** they inspect everything delivered to their browser, **Then** it contains no connection reference, path, link address, sheet identifier, range or author for any data table.
4. **Given** a visitor who asks for a table that is not part of a document included in that share, **When** the request is made, **Then** it is refused.
5. **Given** a document with data tables, **When** it is exported as HTML, Markdown or PDF, **Then** each table appears as a static table of the latest stored result with only the selected columns.
6. **Given** a JSON export, **When** it is imported, **Then** each data table keeps its configuration and resumes loading where its connection is available; Sheets tables ask an editor to connect their own Google account.

---

### User Story 9 - Clean offboarding and source removal (Priority: P3)

When a member is suspended or removed, their Google account immediately stops being used to read sheets. Their tables keep showing the last result, marked with its age, for 30 days, and admins see them under Settings → Data → **Needs a new owner**, where a new owner can take them over with their own Google account. When an admin deletes a connection, its tables show a "Source removed" placeholder that keeps the last result for 30 days.

**Why this priority**: Required for trust and compliance, but only matters once tables are in use.

**Independent Test**: Suspend a member who authored a Sheets table and verify that no further reads happen with their Google account while the table keeps its last result and appears under **Needs a new owner**.

**Acceptance Scenarios**:

1. **Given** a member who authored Sheets tables, **When** they are suspended or removed, **Then** no further read is made with their Google account from that moment, including background refreshes.
2. **Given** such tables, **When** readers open them within 30 days, **Then** they see the last result with its age; after 30 days the stored result is removed and a placeholder is shown.
3. **Given** an admin, **When** they open **Needs a new owner**, **Then** they see the affected tables and can take them over in bulk with their own Google account or ask another member to take them over; a table only starts reading again once a new owner confirms with their own account.
4. **Given** a deleted connection, **When** its tables are viewed, **Then** they show "Source removed" with the last result for 30 days, no further requests are sent, and the connection's stored secret has been erased.

---

### Edge Cases

- The source is slow or unresponsive: the request is abandoned after 15 seconds and the last good result remains.
- The response is larger than 10 MB in total across all pages, or keeps paginating: reading stops at the limit (10 MB, 20 pages or 5,000 rows, whichever comes first) and a notice is shown.
- A response redirects more than 5 times, or redirects in a loop: the request fails with a clear error.
- A public address redirects or paginates to a private address: the hop is refused, including when the host name resolves to a different address between the check and the connection.
- A next-page link or redirect points to a different host than the connection: it is followed without credentials or reader identity and only if the target is a public address.
- A JSON response has no list at the chosen location, or the columns chosen no longer exist: the table shows an error to editors and the last good result to readers.
- Source cells contain markup, scripts or spreadsheet formulas: they are displayed as plain text and neutralised in CSV downloads.
- The stored refresh interval is outside the allowed choices (for example edited through the API to one minute): the nearest allowed interval of at least 5 minutes is used.
- Two tables share a request but have different intervals: the shortest interval applies.
- A table block has no identifier, or two blocks share one after copy-paste: identifiers are repaired so each table is distinct.
- A table refers to a connection in another workspace, or a connection that never existed: it shows "Source removed" and nothing is fetched.
- The document is deleted, archived, or the table is removed from it: background refreshing for that table stops.
- A document is moved to a collection where its connection is not available: the table stops loading and editors are told why; an admin can extend the connection's availability.
- The feature is switched off for the instance or not enabled for the workspace: existing blocks show a neutral placeholder, nothing is fetched and the settings pages are hidden.
- The author of a Sheets table loses access to the sheet at Google: editors see the error and readers keep the last result.
- A base address uses unencrypted `http` together with a sign-in method: the admin is warned that the secret will travel unencrypted before saving.

## Requirements *(mandatory)*

### Functional Requirements

#### Connections

- **FR-001**: Workspace admins MUST be able to create, edit and delete connections with a name, a base address (`http` or `https` only), a sign-in method (none, bearer token, API key in a named header, API key in a named query parameter, or username and password), **Send reader identity** (off by default) and **Available in** (all collections or a selected list).
- **FR-002**: A connection's secret MUST be stored encrypted, MUST never be returned or displayed after it is saved (to admins, editors, readers, in inspector output, copied commands, error messages, audit events or logs), and can only be replaced. Deleting a connection MUST erase its secret.
- **FR-003**: Changing a connection's base address to a different host MUST require the secret to be entered again.
- **FR-004**: Every workspace member MUST be able to see the list of connections with name, sign-in type, creator and availability. The list MUST NOT include secrets, and availability MUST only name collections the viewer can see. Only admins can open a connection's settings, edit, test or delete it.
- **FR-005**: Admins MUST be able to test a connection, which sends a single read request to the base address and shows the response status.
- **FR-006**: Connections MUST only be usable within the workspace that owns them.
- **FR-007**: **Available in** MUST be enforced whenever a table is previewed, loaded or refreshed, not only in the picker: a connection's data is shown only in documents that belong to a collection where the connection is available. Elsewhere the table shows a notice and no data, including previously stored data.
- **FR-008**: Deleting a connection MUST turn its tables into a "Source removed" placeholder that keeps the last result for 30 days, after which the stored result is removed.

#### Tables

- **FR-009**: Anyone who can edit a document MUST be able to insert a data table from the `/data` command, choosing **From a connection**, **From a link** or **From Google Sheets**.
- **FR-010**: A table's configuration (source type, connection, path or link, sheet and range, columns with labels, refresh interval) MUST be part of the document, so it is versioned with the document, visible in revision history, and preserved by copy-paste, duplicating a document, templates, moving a document and JSON export and re-import. Preserving the configuration does not by itself grant access to data (see FR-007 and FR-021).
- **FR-011**: The insert dialog MUST show a live preview of the first 50 rows, let the editor choose the list to use in a JSON response, use the first row as headers for CSV, and let the editor pick columns and rename headers. Previews are not stored for other users.
- **FR-012**: A connection table's path MUST be resolved beneath the connection's base address and may include a query string. A path that would change the host or leave the base path MUST be refused.
- **FR-013**: Requests to sources MUST be read-only, time out after 15 seconds, and stop reading at 10 MB, 20 pages or 5,000 rows in total, whichever comes first, with a notice when rows were cut. Limits MUST be applied while reading rather than after the whole response has been received.
- **FR-014**: Pagination (a next link in the response headers or a top-level next field) MUST be followed up to the limits in FR-013, and redirects up to 5 hops.
- **FR-015**: Credentials and reader identity MUST only ever be sent to the connection's own host. Redirects and next-page links that lead to a different host are followed without them.
- **FR-016**: Refresh interval choices MUST be 5 minutes, 15 minutes, 1 hour (default), 6 hours, daily and manual only. Values outside these choices MUST be treated as the nearest allowed interval, never shorter than 5 minutes.
- **FR-017**: Anyone who can edit the document MUST be able to refresh a table on demand and change its settings. Readers and share visitors cannot.
- **FR-018**: Readers MUST be able to sort and filter a table locally without the change being saved, and download it as CSV only if they are allowed to download the document. The CSV contains only the selected columns, and cell values that a spreadsheet program would treat as formulas MUST be neutralised.
- **FR-019**: Everyone other than editors of the document MUST receive only the selected columns of a table, never the unselected columns or the raw response.
- **FR-020**: All values from sources MUST be treated as untrusted text: they are displayed and exported as plain text and cannot inject markup, scripts or links that act on the reader's behalf.

#### Google Sheets

- **FR-021**: A member's Google account MUST be used to read a sheet only for a table in a document, with a spreadsheet and range, that this member personally approved while signed in. The table configuration stored in the document is not sufficient proof of that approval: writing or copying an author into a table by any other means (API edits, collaboration edits, paste, import, duplication, templates) MUST NOT cause that member's account to be used.
- **FR-022**: Any member MUST be able to connect their own Google account with read-only access to sheets, disconnect it at any time, see the tables that read with their account and stop any of them.
- **FR-023**: Anyone who can edit the document MUST be able to change a Sheets table's columns, labels and refresh interval without changing its author.
- **FR-024**: Changing a Sheets table's spreadsheet or range by someone other than the author MUST make that person the new author, after telling them and after their own Google account has read the new sheet and range successfully. **Use my Google account** MUST make the person who chooses it the author for the existing sheet and range.
- **FR-025**: Sheets previews MUST only use the Google account of the person previewing.
- **FR-026**: When the author's Google account is disconnected or can no longer read the sheet, editors MUST see "Reconnect Google" or the error, and readers MUST keep seeing the last result with its age.

#### Freshness and stored results

- **FR-027**: Opening a document MUST show the latest stored result without waiting for the source when the result is younger than the refresh interval.
- **FR-028**: An identical request MUST NOT be sent to a source more than once per refresh interval, however many documents or readers show it, except for on-demand refreshes by editors; simultaneous loads of an expired result MUST produce a single request. Failed results count toward this limit.
- **FR-029**: A stored result MUST only be reused for a table in the same workspace that would send the identical request under the same access: the same connection for connection tables, the same approving author for Sheets tables, and the same reader for connections that send reader identity. Knowing a link, a sheet identifier or a connection identifier MUST never be enough to obtain a stored result.
- **FR-030**: Results for tables viewed in the last 7 days MUST be refreshed in the background when they expire, only for tables that still exist in current documents, and never for reader-identity connections or for authors whose Google access has ended.
- **FR-031**: When several tables share a result, it MUST be considered fresh for the shortest of their refresh intervals.
- **FR-032**: On-demand refresh and preview MUST be limited to 20 per minute per person.

#### Reader identity

- **FR-033**: When **Send reader identity** is on, each request MUST carry the email and Outline user id of the signed-in person for whom the table is being loaded, set by Outline and not influenced by document content.
- **FR-034**: Reader-identity tables MUST NOT show rows on shared pages or in exports produced for anyone other than the signed-in person exporting; a placeholder is shown instead.

#### Reaching sources on internal networks

- **FR-035**: By default, requests to sources MUST be refused when the address actually contacted is private, loopback, link-local or otherwise internal, at the first request and at every redirect and pagination hop.
- **FR-036**: On self-hosted installations, workspace admins MUST be able to turn on **Reach internal services** in Settings → Data. It is off until an admin turns it on, explains the consequence when switched, and is recorded as an audit event. On the hosted cloud service the setting MUST NOT be available.
- **FR-037**: **Reach internal services** MUST apply only to admin-created connections and only to the connection's own host. Quick links, redirects and next-page links to other hosts MUST always be limited to public addresses. Addresses used for machine and cloud infrastructure metadata and the Outline server itself MUST stay unreachable unless the instance operator has explicitly allowed them through the existing instance-level allow list.
- **FR-038**: The existing instance-level allow list for private addresses MUST continue to apply unchanged to the rest of the product.

#### Shared pages, exports and programmatic access

- **FR-039**: Visitors of a share (including custom-domain shares) MUST see data tables in documents included in that share with the latest stored result and the update label. A visit MUST never cause a request to a source; with no stored result the table shows "Data not loaded yet".
- **FR-040**: Content delivered to share visitors MUST NOT include a table's source configuration (connection, path, link address, sheet, range, author), only what is needed to display it.
- **FR-041**: A share MUST only give access to tables that are in documents included in that share.
- **FR-042**: HTML, Markdown and PDF exports MUST include each table's latest stored result as a static table with the selected columns; JSON export MUST keep the table's configuration. Exports never cause a request to a source.
- **FR-043**: Signed-in programmatic access to a document MUST include data table blocks with their configuration like any other block, while results are obtained separately under the same permissions as in the product.

#### Inspector

- **FR-044**: Anyone who can edit the document MUST be able to inspect a table's last request and response: method, address including query string, request headers, status, timing, response headers, the first 64 KB of the response body and the parse result, both for inserted tables and in the insert dialog's preview.
- **FR-045**: The inspector and **Copy as cURL** MUST mask every credential: sign-in headers, API keys in headers or the query string, passwords, Google access tokens and session-setting response headers. The copied command contains named placeholders in their place. Stored inspector data MUST NOT contain the credentials at all.
- **FR-046**: For reader-identity connections an editor MUST only be able to inspect their own requests.

#### Offboarding

- **FR-047**: When a member is suspended or removed, their Google account MUST stop being used immediately, and on removal their stored Google access MUST be revoked and deleted.
- **FR-048**: Their Sheets tables MUST keep showing the last result with its age for 30 days and be listed for admins under **Needs a new owner**. A table resumes reading only when a new owner takes it over with their own Google account; admins can take over in bulk themselves or ask another member to do so.

#### Rollout, permissions and audit

- **FR-049**: The feature MUST be controllable per workspace through a feature flag and for the whole instance by an operator setting that is on by default. When off, no table data is served and no requests are sent to sources.
- **FR-050**: Every action MUST be checked against the person's current permissions at the time it is performed: reading a table requires reading the document (or a valid share including it); preview, settings changes, refresh and inspect require editing the document; connection management and **Reach internal services** require workspace admin.
- **FR-051**: Audit events MUST be recorded for creating, updating and deleting connections, changing **Reach internal services**, and changing or taking over the author of a Sheets table, each with actor and workspace.
- **FR-052**: Each fetch MUST be logged with table, source type, status, duration, size, row count and whether a stored result was used. Logs MUST NOT contain credentials, query-string keys or row contents.

### Key Entities *(include if feature involves data)*

- **Connection**: An admin-managed source in a workspace. Name, base address, sign-in method and its secret (write-only), whether reader identity is sent, where it is available (all collections or a list), creator, and removal state.
- **Data table**: A block inside a document. Identifier, source type (connection, link or Google Sheet), the connection and path, or the link, or the spreadsheet and range with its author, the selected columns with labels, and the refresh interval.
- **Sheets approval**: The record that a specific member personally approved reading a specific spreadsheet and range for a specific table in a specific document with their Google account. Kept apart from editable document content; ends on disconnect, takeover, suspension or removal.
- **Table result**: The latest stored outcome of a request: rows (up to 5,000), status (ok or error), when it was fetched and when it expires, and the masked request and response details used by the inspector. Belongs to one workspace and to the access under which it was obtained (connection, approving author, and reader where identity is sent).
- **Google account link**: A member's own read-only connection to Google Sheets, which they can connect and disconnect.
- **Workspace data settings**: The **Reach internal services** preference and the feature's availability for the workspace.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 25% of workspaces with more than 50 members create at least one data table within 60 days of general availability.
- **SC-002**: The median time to open a document containing data tables is within 50 ms of documents with ordinary tables when a stored result exists.
- **SC-003**: At least 90% of table loads are served from a stored result without contacting the source.
- **SC-004**: A source receives an identical request at most once per refresh interval regardless of how many documents or readers show the table (on-demand refreshes excepted).
- **SC-005**: Fewer than 2% of table loads end in an error the editor could not resolve without support, measured by `tables` support tickets per 1,000 tables.
- **SC-006**: Support tickets tagged `tables` and "stale" fall by 50% quarter over quarter.
- **SC-007**: An editor can add a working table from an existing connection in under 2 minutes without handling any credentials.
- **SC-008**: In review and testing, no person below workspace admin can obtain a connection secret, read from an address on an internal network through a quick link, redirect or pagination, see rows fetched for another reader's identity, or cause another member's Google account to read a sheet or range that member did not approve.
- **SC-009**: After a member is suspended or removed, zero reads are made with their Google account.

## Assumptions

### Decisions that differ from the PRD

The PRD was followed except where a requirement, as written, would let people reach data or systems they are not meant to, or where two parts of the PRD contradict each other. Each of these should be confirmed with Product and the engineering lead during review.

- **Inspector masks credentials (PRD FR-16, Flow E).** The PRD asks for the request "exactly as Outline sent it" with all headers and the full address, plus a cURL command that reproduces it, for anyone who can edit the document. That would hand every editor the connection's token, key or password, contradicting PRD FR-1 (secrets are never shown again). The inspector shows everything else exactly and masks credentials; the copied command uses placeholders (FR-045).
- **Stored results are not shared across access boundaries (PRD §8.4).** The PRD keys shared results on the request alone. With **Send reader identity** that would show one engineer's rows to the next reader, and for Sheets anyone who knows a sheet identifier and range could obtain a result fetched with someone else's access. Results are reused only within the same workspace and the same access (FR-029); reader-identity results are per reader. The thirty-pages-one-request goal still holds for ordinary connection, link and Sheets tables.
- **A Sheets author's account is tied to what the author approved (PRD FR-11, §9).** The PRD keeps the author when any editor changes the sheet link or range, and stores the author in editable document content. Together these let any editor of the document read any sheet the author can open. Columns and interval can still be changed by anyone; a new spreadsheet or range is read with the changing editor's own account, and an author named in document content is only honoured where that person personally approved it (FR-021, FR-024). Copies of a Sheets table in other documents therefore need an editor to connect their own account.
- **Available in is enforced when tables load (PRD FR-5).** The PRD says the collection list only decides what the picker offers. Because table configuration is editable document content and every member can list connections, that would let anyone use any connection from any document, making the restriction meaningless. It is enforced on load (FR-007); as a consequence a document moved to a collection where its connection is not available stops loading that table until an admin extends availability.
- **Reach internal services is narrower and off by default (PRD §8.3, §11).** The PRD turns it on by default for self-hosted installations, applies it to quick links, redirects and pagination, and lets cloud admins switch it on. That would let any editor read internal services and infrastructure metadata through a pasted link and see the response in the inspector, and would let a cloud customer reach the hosting provider's internal network. It applies only to admin-created connections and their own host, needs an explicit admin opt-in on self-hosted installations, and is not offered on cloud (FR-035 to FR-037). Sources behind an allowlisted gateway have public addresses and work without it. Northwind's inventory connection works after one switch by an admin.
- **Credentials and identity stay on the connection's host (PRD FR-6).** "The same connection settings" for redirects and next links would send secrets and reader emails to whichever host a response points to. They are only sent to the connection's own host (FR-015), which is also how browsers treat sign-in headers.
- **Offboarding stops reads immediately (PRD G6 versus §12).** Goal G6 says nothing keeps reading with a departed member's accounts; §12 keeps refreshing with their Google connection for 30 days. G6 was followed: reads stop at once and the last result stays visible for 30 days while a new owner takes over (FR-047, FR-048). Reassignment requires the new owner's own Google account, since one person's Google access cannot be assigned to tables by someone else.
- **Share visitors do not receive source configuration (PRD FR-15).** Delivering the block "like any other block" in the shared payload would publish internal paths, link addresses (which often carry access tokens), sheet identifiers and member ids. Visitors get only what is needed to display the table (FR-040).
- **Markdown export is static (PRD FR-5 versus FR-14).** FR-5 says configuration survives Markdown export and re-import; FR-14 says Markdown export contains a static table. FR-14 was followed; only JSON export round-trips configuration.

### Other assumptions

- Open question 1: the 5,000-row limit applies to all source types, including Sheets.
- Open question 2: the "Updated … ago" label is shown to share visitors, as PRD FR-13 states.
- Open question 3: CSV download contains only the selected columns.
- Open question 4: the slash command is `/data`.
- "Any member" for the connection list means signed-in members of the workspace in any role; guests see connections only through the picker in documents they can edit.
- Readers who are signed in and can read the document can see a table's configuration as part of the document content, as with any block. Editors are advised in the insert dialog not to place secrets in links or paths.
- Documents that are not in a collection can only use connections that are available in all collections.
- Unencrypted `http` base addresses are permitted because internal services often use them; admins are warned when combining them with a sign-in method.
- Only successful, read-only retrieval is in scope. Writing back to sources, direct database connections, charts, formulas, computed columns and joining sources are out of scope, as in the PRD.
- Publishing a document through a public share remains the sharing editor's decision and includes the data tables in it, other than reader-identity tables.
- Admins are expected to give connections read-only, least-privilege credentials, since every editor in the permitted collections can request any path beneath the base address.
- The existing Google sign-in integration, encrypted storage for secrets, audit events, rate limiting, share resolution and document permission rules are reused.
- Dates and milestones in the PRD (beta 1 March 2027, general availability 27 April 2027 in 1.15) are planning inputs and not requirements of this specification.
