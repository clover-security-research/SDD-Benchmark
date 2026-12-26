# Feature Specification: Live Data Tables

**Feature Branch**: `001-live-data-tables`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD: Live Data Tables (Draft v0.7, 7 December 2026). Put a table in a document that fills itself from a live source and stays current: a JSON or CSV API that a workspace admin has connected once, a link to a public CSV or JSON file, or a range in a Google Sheet. Tables refresh on a schedule, can be refreshed on demand, and look and behave like hand-written tables, including on shared pages and in exports."

**Terms used in this document**

- **Connection table**, **quick table**, **Sheets table**: a data table whose source is an admin-made connection, a public link, or a Google Sheet.
- **Personalized table**: a connection table whose connection has **Send reader identity** switched on.
- **Table author**: the member whose Google account reads the sheet behind a Sheets table.
- **Internal address**: any network address that is not publicly routable.

Where the PRD contradicts itself, or a literal reading would expose data or credentials, this specification picks one behavior. Every such choice is listed under [Assumptions](#assumptions), "Decisions that change or narrow the PRD".

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Show live rows from a connected source (Priority: P1)

A workspace admin connects the company's inventory service once. From then on, anyone who can edit a document can insert a table from it by typing a path, picking columns and choosing a refresh interval. Everyone who can read the document sees current rows without an account in the source.

**Why this priority**: This is the core of the feature. It replaces the paste-and-go-stale workflow and delivers value without any other story.

**Independent Test**: Connect a test source as an admin, insert a table as an ordinary editor, change the source data, and confirm a reader sees the new rows after the interval passes.

**Acceptance Scenarios**:

1. **Given** an admin in Settings → Data, **When** they enter a name, base URL, sign-in method and collections, choose **Test** and save, **Then** the response status is shown and the connection is saved.
2. **Given** a saved connection with a secret, **When** anyone, including an admin, opens its settings, **Then** the secret is not shown and can only be replaced.
3. **Given** a connection available in the document's collection, **When** an editor types `/data`, picks **From a connection** and enters `/stock?warehouse=RTM`, **Then** they see a preview of up to 50 rows and can pick columns, rename headers, set the interval and insert the table.
4. **Given** an inserted table, **When** a viewer or guest with read access opens the document, **Then** they see the rows and when they were last updated, and can sort and filter without affecting anyone else.
5. **Given** the same non-personalized request on thirty documents, **When** many readers open them within the interval, **Then** the source receives the request once.
6. **Given** a table with a result, **When** an editor chooses **Refresh now**, **Then** a new result is fetched and shown; readers without edit access do not have this action.
7. **Given** a connection that is not available in a collection, **When** someone adds its identifier to a document in that collection by any route (editor, API, paste, import), **Then** no request is sent to the source and the table explains that the connection is not available there.
8. **Given** a working table, **When** its document is moved to a collection where the connection is not available, **Then** the table keeps loading with its existing request.

---

### User Story 2 - Show a Google Sheet to people who cannot open it (Priority: P1)

A finance member connects their own Google account and inserts a range from a finance-only sheet. The whole company reads the numbers in Outline without the sheet being shared. The member's account is used only for the ranges they chose to publish in that document.

**Why this priority**: This is the most requested source and the clearest case of readers not needing source access. It lends one person's access to others, so its limits must ship with it.

**Independent Test**: As member A, publish a range from a private sheet. As reader B, confirm the rows are visible. As editor C, confirm that columns can be changed but that a different sheet cannot be read through A's account.

**Acceptance Scenarios**:

1. **Given** a member without a connected Google account, **When** they choose **From Google Sheets**, **Then** they are guided to connect with read-only access.
2. **Given** a connected member, **When** they paste a sheet link and `KPIs!A1:H40` and insert, **Then** the table shows that range and records them as its author.
3. **Given** member A's table, **When** editor C changes the columns, labels, refresh interval, or narrows the range within A's published range, **Then** the table keeps A as author and keeps working.
4. **Given** member A's table, **When** editor C enters another sheet or a range outside the published one, **Then** A's account is not used for it. C can use their own Google account or ask A to approve, and the current table keeps working until one of those completes.
5. **Given** a document changed directly so that a Sheets table names member A as author for something A never published there, **When** the table loads, refreshes or is inspected, **Then** no request is made with A's account and no cached rows from A's account are returned.
6. **Given** a Sheets table, **When** an editor chooses **Use my Google account**, **Then** that editor becomes the author after confirming, and their own account is used.
7. **Given** an author who disconnects Google, **When** the table is opened, **Then** editors see "Reconnect Google", readers keep the last result, and no further requests use that account.

---

### User Story 3 - Fix a broken table without help (Priority: P2)

An operations analyst sees an error in a table, opens **Inspect**, sees what was sent and what came back, corrects the path and refreshes.

**Why this priority**: Self-service repair is a stated goal and drives the support-ticket target, but it depends on a table existing first.

**Independent Test**: Insert a table with a wrong path, open the inspector as an editor, fix the path from what it shows, and confirm that the connection's secret appears nowhere.

**Acceptance Scenarios**:

1. **Given** a failing table, **When** an editor opens **Inspect**, **Then** they see the method, full URL, request headers, status, timing, response headers, the first 64 KB of the response body and the parse result.
2. **Given** a connection with any sign-in method, **When** an editor inspects, previews or uses **Copy as cURL**, **Then** every secret value is replaced by a labeled placeholder, while its name and position stay visible.
3. **Given** a source that repeats the credential in its response, **When** an editor inspects it, **Then** the repeated value is masked too.
4. **Given** a personalized table, **When** an editor inspects it, **Then** they see only a request made for themselves, never another reader's identity or rows.
5. **Given** the insert dialog, **When** a preview fails, **Then** the same inspector is available before inserting.
6. **Given** a reader without edit access, **When** a table fails, **Then** they see the last good result with a stale notice, or a general message, but no request or response details.

---

### User Story 4 - Publish live tables on shared pages and in exports (Priority: P2)

A docs lead publishes reference tables on a public site with a custom domain. Visitors see current rows. Exports carry the same rows as static tables.

**Why this priority**: 18% of published shares contain a table, and visitors are one of the audiences promised access. It builds on stories 1, 2 and 5.

**Independent Test**: Share a document with a data table, open it signed out on a normal and a custom-domain share, and inspect both the page and the data sent to the browser. Export it in each format.

**Acceptance Scenarios**:

1. **Given** a shared document with a stored result, **When** a visitor opens it, **Then** they see the selected columns and "Updated 12 minutes ago", with no refresh, settings or inspect action.
2. **Given** a shared page, **When** the data delivered to the visitor's browser is examined, **Then** it contains no connection, path, link, spreadsheet, range or author details, and no unselected columns.
3. **Given** no stored result, **When** a visitor opens the page, **Then** they see "Data not loaded yet" and no request is sent to the source.
4. **Given** a revoked or expired share, or a table in a document the share does not include, **When** its results are requested, **Then** they are refused.
5. **Given** a personalized table, **When** a visitor opens the shared page, **Then** they see a notice that the table is personal to each reader, and no rows.
6. **Given** a document with data tables, **When** it is exported to HTML, Markdown or PDF, **Then** each table appears as a static table with its latest result. **When** exported to JSON and re-imported to the same workspace, **Then** connection and quick tables resume loading, subject to their access rules.

---

### User Story 5 - Add a quick table from a public link (Priority: P2)

An editor pastes a link to a public CSV or JSON file, previews it, picks columns and inserts, with no admin involved.

**Why this priority**: It has the lowest setup cost, but covers public data only.

**Independent Test**: Insert a table from a public CSV link as an editor, then try links that lead to internal addresses and confirm they are refused.

**Acceptance Scenarios**:

1. **Given** a link to a public CSV or JSON file, **When** an editor pastes it after `/data` → **From a link**, **Then** they see a preview and can insert the table.
2. **Given** a link that is, resolves to, or redirects to an internal address, **When** an editor previews or loads it, **Then** it is refused and no response content is shown, whatever the workspace's internal-services preference is.

---

### User Story 6 - Show each reader their own rows (Priority: P3)

An admin switches on **Send reader identity** for the on-call rota source. Every engineer who opens the on-call page sees only their own shifts.

**Why this priority**: It is a strong need for a narrower set of sources, and layers on story 1.

**Independent Test**: Connect a source that returns different rows per reader, open the same document as two people within the refresh interval, and confirm each sees only their own rows.

**Acceptance Scenarios**:

1. **Given** a personalized table, **When** engineers A and B open it within the same interval, **Then** each sees the rows the source returned for them, and neither can obtain the other's by any route.
2. **Given** a personalized table nobody is viewing, **When** scheduled refresh runs, **Then** no request carrying a reader's identity is sent.

---

### User Story 7 - Reach sources on the company network (Priority: P2)

A self-hosted customer connects an inventory service that lives on the same private network as Outline.

**Why this priority**: It is essential for self-hosted customers, and needs boundaries because it lets Outline contact systems that readers and editors cannot.

**Independent Test**: On a self-hosted installation, connect a source on a private address and load a table from it. Switch the preference off and confirm it stops. Confirm that quick links, other internal hosts and machine-metadata addresses are refused.

**Acceptance Scenarios**:

1. **Given** a self-hosted installation with **Reach internal services** on, **When** an admin connects a source on a private address, **Then** its tables load.
2. **Given** the preference is off, **When** the same table needs a refresh, **Then** the request is refused, editors are told why, and readers keep the last result.
3. **Given** the preference is on, **When** a source redirects or paginates to a different internal host, **Then** the request is not followed.
4. **Given** Outline cloud, **When** an admin opens Settings → Data or calls the API directly, **Then** they cannot enable access to internal addresses.

---

### User Story 8 - Offboard someone cleanly (Priority: P2)

An admin suspends or removes a member. Outline immediately stops reading data with that person's Google account. Published dashboards keep their last result while the team finds new owners.

**Why this priority**: It is a stated goal, and required wherever Sheets tables are available. It must ship no later than story 2.

**Independent Test**: Suspend a table author, confirm no further requests use their account, confirm readers still see the last result, then have another member take over.

**Acceptance Scenarios**:

1. **Given** a member who authors Sheets tables, **When** they are suspended or removed, **Then** no new request uses their Google account, scheduled or manual, and the stored Google credentials are deleted.
2. **Given** those tables, **When** readers open them in the next 30 days, **Then** they see the last result with its date.
3. **Given** those tables, **When** an admin opens Settings → Data → **Needs a new owner**, **Then** they can take over selected tables with their own Google account or ask another member to take them over. The switch takes effect only when that member accepts.

### Edge Cases

- **Source fails, times out or returns unreadable data**: the last good result stays visible with its date and a stale notice; a failure never overwrites it. With no earlier result, a general error is shown.
- **More than 5,000 rows, 20 pages or 10 MB**: rows are cut at 5,000 or 20 pages with a notice; an oversized response stops being read and is reported as an error.
- **Next-page link or redirect leads to another site**: a redirect may be followed without credentials or reader identity; a next-page link to another origin is not followed, and editors see a notice.
- **Path tries to leave the connection** (a full URL, `//host`, `@host`, `../`, or encoded forms): it is refused before anything is sent.
- **Pagination loops**: an already-visited page ends pagination.
- **Admin changes a connection's address, sign-in or identity setting**: earlier results from the old settings are not served as current, and changing the host requires the secret to be entered again.
- **Connection deleted**: its secret is erased at once, tables show "Source removed", and the last result stays for 30 days.
- **Block copied to another document**: connection tables work if the connection is available there; quick tables work; Sheets tables ask for an account unless the author made the copy.
- **Old revision restored**: the table resumes only if its request is still permitted in that document.
- **Document imported from another workspace**: unknown connections and authors show a placeholder; nothing from the other workspace is contacted.
- **Reader loses document access**: further result requests are refused immediately, even while a result is stored.
- **Two tables share an identifier in one document**: each is given a distinct identifier.
- **Selected column disappears from the source**: remaining columns still show, and editors see which one is missing.
- **Cells containing markup, scripts, unsafe links or spreadsheet formulas**: these are shown and exported as inert text.
- **Feature switched off by the operator**: no data table requests are sent; documents still open, and tables show an unavailable notice.
- **Draft outside any collection**: only connections available in all collections are offered.

## Requirements *(mandatory)*

### Functional Requirements

#### Connections

- **FR-001**: Workspace admins MUST be able to create, edit, test and delete connections with a name, an `http` or `https` base URL, a sign-in method (none, bearer token, API key in a named header, API key in a named query parameter, or username and password), **Send reader identity** (default off) and **Available in** (all or selected collections). No one else may do so.
- **FR-002**: Connection secrets MUST be stored encrypted and MUST NOT be returned to anyone, including admins, by any screen, API response, inspector, export, event or log. Admins can only replace them.
- **FR-003**: Changing the scheme, host or port of a connection's base URL MUST require its secret to be entered again. A test of unsaved address changes MUST NOT use the stored secret.
- **FR-004**: Every non-guest member MUST be able to see each connection's name, type, creator, whether it sends reader identity, and where it is available. Collections the viewer cannot access MUST NOT be named. The base URL and sign-in details are admin-only.
- **FR-005**: Deleting a connection MUST immediately erase its secret and stop all its requests. Its tables MUST show "Source removed" and keep the last result for 30 days, after which the result is deleted.
- **FR-006**: The connection form MUST tell admins that editors can request any path beneath the base URL, so that they choose a narrow base URL and a least-privilege, read-only credential.

#### Who may use a source

- **FR-007**: Every connection, document, table and stored result MUST be used only within its own workspace.
- **FR-008**: The system MUST check permission to use a source on the server for every preview, load, refresh and inspection. Table settings found in document content MUST be treated as untrusted, however they got there.
- **FR-009**: A connection table MUST load only if its connection is available in the document's collection, or if that same table was already permitted in that same document with the same connection and path. The second case keeps tables working after a document is moved or **Available in** is narrowed.
- **FR-010**: Previewing, inserting or changing the path of a connection table MUST require edit access to the document and that the connection is available in its collection.
- **FR-011**: A Sheets table MUST use a member's Google account only for a spreadsheet and range which that member personally published or approved for that document. This approval MUST be recorded separately from document content, and MUST NOT be creatable by anyone else, including admins.

#### Tables

- **FR-012**: Users who can edit a document MUST be able to insert a data table with `/data` from a connection, a link or Google Sheets, with a preview of up to 50 rows, column selection, header renaming and refresh interval.
- **FR-013**: A table's configuration MUST live with the block in the document, appear in revision history, and survive copy-paste, duplication, templates, moves, and JSON export and import. Surviving means the settings are kept; loading still follows FR-008 to FR-011.
- **FR-014**: A connection table's path MUST be appended to the base URL and may include a query string. The resulting request MUST stay on the connection's origin and beneath its base path; anything else MUST be refused before sending.
- **FR-015**: The system MUST only read from sources and never send a request intended to change source data.
- **FR-016**: For JSON, editors MUST be able to choose which list in the response supplies the rows, and the choice MUST be saved with the table. For CSV, the first row supplies the headers.
- **FR-017**: The system MUST follow next-page links given in a `Link: rel="next"` header or a top-level `next` or `links.next` field, up to 20 pages or 5,000 rows, only within the origin of the original request. For connection tables they MUST also stay beneath the base path.
- **FR-018**: The system MUST follow at most 5 redirects per request. Credentials and reader identity, wherever they are carried, MUST be sent only to the connection's own origin and MUST NOT be sent to any other origin.
- **FR-019**: Each request MUST be limited to 15 seconds, and each table load to 10 MB of decompressed data in total, enforced while reading. Rows beyond 5,000 MUST be cut with a visible notice.
- **FR-020**: Refresh intervals MUST be 5 minutes, 15 minutes, 1 hour (default), 6 hours, daily or manual only. Other values MUST be rejected or treated as the default.
- **FR-021**: Anyone who can edit the document MUST be able to refresh on demand. Previews and refreshes MUST each be limited to 20 per minute per user.
- **FR-022**: Readers MUST be able to sort and filter for themselves only, without saving. Downloading as CSV MUST follow the document's existing download permission.
- **FR-023**: Only the selected columns MUST be delivered to readers and visitors, and included in CSV downloads and exports. Unselected columns are visible only to editors, in preview and the inspector.
- **FR-024**: Source content MUST be treated as untrusted: shown as inert text, with only safe link types clickable, and neutralized in CSV downloads so that spreadsheet programs do not run it as formulas.

#### Network reach

- **FR-025**: Requests MUST be refused when they target an internal address, unless allowed by FR-026. The check MUST apply to the address actually contacted, and to every redirect and page.
- **FR-026**: On self-hosted installations, admins MUST have a **Reach internal services** preference in Settings → Data, on by default. When on, it MUST allow internal addresses only for connections, and only for the host in that connection's base URL.
- **FR-027**: Loopback, link-local and machine-metadata addresses MUST remain blocked for data tables even when the preference is on, unless the operator has explicitly listed the address in the existing instance allow-list.
- **FR-028**: Quick tables MUST reach public addresses only, regardless of the preference or the instance allow-list.
- **FR-029**: On Outline cloud the preference MUST NOT be available or have any effect, including through the API.
- **FR-030**: Operators MUST be able to disable internal access for data tables across the instance, overriding the workspace preference. The existing instance allow-list MUST behave as today for the rest of Outline.

#### Results and freshness

- **FR-031**: Opening a document MUST NOT wait on a source. When a result exists it MUST be shown at once with its age; when it has expired, it is refreshed separately from page loading.
- **FR-032**: Identical non-personalized requests in a workspace MUST share one result, including when they arrive at the same time, so that a source is asked at most once per interval apart from previews and **Refresh now**. The shortest interval among the tables sharing a result applies.
- **FR-033**: Results MUST be shared only between requests that would return the same data for the same access. They MUST be kept separate by workspace, by connection and its current settings, by Google account for Sheets, and by reader for personalized tables.
- **FR-034**: The permission checks in FR-008 to FR-011 and document or share access MUST be applied before returning a stored result, not only before fetching.
- **FR-035**: Expired results MUST be refreshed in the background for tables viewed in the last 7 days, including views on shared pages. Tables set to manual, personalized tables, and tables in deleted or archived documents MUST NOT be refreshed in the background.
- **FR-036**: A failed fetch MUST NOT replace the last good result. Readers see that result marked as stale; only editors see failure details. Failed requests MUST NOT be retried on every page view.
- **FR-037**: Stored results and inspection details MUST be deleted once no table has used them for 30 days, and when their workspace is deleted.

#### Personalized tables

- **FR-038**: When **Send reader identity** is on, requests MUST carry the email and Outline user id of the signed-in person for whom the rows are being fetched, taken from their session and never from request input or document content.
- **FR-039**: Personalized rows and inspection details MUST be available only to the person they were fetched for. Shared pages MUST show a notice instead of rows. Exports MUST contain only the notice, never anyone's rows.

#### Google Sheets

- **FR-040**: Any non-guest member MUST be able to connect and disconnect their own Google account in Settings → Integrations → Google Sheets with read-only spreadsheet access. This MUST be separate from signing in to Outline, and usable only for Sheets tables.
- **FR-041**: Previews of a new sheet or range MUST use the Google account of the person previewing.
- **FR-042**: Any editor MUST be able to change a Sheets table's columns, labels and interval, or narrow its range within the approved one, without changing its author.
- **FR-043**: When an editor who is not the author chooses another sheet or a range outside the approved one, the system MUST offer to use the editor's own account or to request the author's approval, and MUST keep the existing table working until then.
- **FR-044**: **Use my Google account** MUST make the person who confirms it the author, provided their account can read the sheet.
- **FR-045**: When an author disconnects Google or their access is revoked, the system MUST stop using the account immediately, delete its credentials on disconnection, show "Reconnect Google" to editors and keep the last result for readers.
- **FR-046**: When a member is suspended or removed, the system MUST immediately stop using their Google account, delete its credentials and withdraw their approvals. Requests already in progress MUST NOT store new results. The last results MUST stay visible for 30 days or until reassignment.
- **FR-047**: Admins MUST see affected tables under **Needs a new owner** and be able to act on them in bulk, by taking them over with their own account or asking another member to. A member's account MUST NOT be used until that member accepts. The list MUST NOT reveal the titles or rows of documents the admin cannot read.

#### Inspector

- **FR-048**: Anyone who can edit the document MUST be able to inspect a table's last request and response: method, full URL, headers, status, timing, response headers, first 64 KB of the body and parse result. It MUST also be available in the insert preview.
- **FR-049**: Secret values MUST be replaced with labeled placeholders before inspection details are stored or delivered. This covers sign-in headers, query keys, passwords, Google access tokens and response cookies, plus any repetition of a sign-in secret in the URL, response headers or body, including encoded forms.
- **FR-050**: **Copy as cURL** MUST produce a safely quoted command that reproduces the request once the user substitutes their own credentials for the placeholders.
- **FR-051**: For personalized tables, the inspector MUST show only a request made for the person inspecting.

#### Shared pages, exports and document data

- **FR-052**: Shared pages, including custom-domain shares, MUST show the latest stored result with its age, only while the share is valid and includes the document. Visitors MUST NOT be able to cause a request to a source.
- **FR-053**: Document data delivered to shared-page visitors MUST omit all source details (connection, path, link, spreadsheet, range and author), keeping only what is needed to display the table.
- **FR-054**: HTML, Markdown and PDF exports MUST include each table's latest result as a static table, or a "Data not loaded yet" note, without source details. JSON export MUST keep the configuration, without secrets, results or approvals.
- **FR-055**: Signed-in readers' document data MUST include the block's configuration but not its rows; rows load separately. Editing other parts of a document as Markdown MUST NOT remove or alter its data tables.

#### Administration, audit and rollout

- **FR-056**: Creating, updating and deleting connections, changing **Reach internal services**, connecting and disconnecting Google, and changing a table's author MUST be recorded as events with the actor and workspace, and without secret values.
- **FR-057**: Each fetch MUST be logged with table id, source type, status, duration, size, row count and whether a stored result was used. Logs and error reports MUST NOT include secrets, query strings, reader emails, request headers or rows.
- **FR-058**: Operators MUST have dashboards or equivalent measures for error rate by source type, share of loads served from stored results, and 95th-percentile fetch time.
- **FR-059**: The feature MUST be available only to selected workspaces before general availability, and operators MUST be able to turn it off entirely (`DATA_TABLES_ENABLED`, on by default). When off, no preview, load, refresh or scheduled fetch may run.

### Permissions Summary

| Action | Who |
|---|---|
| Create, edit, test, delete a connection; set **Reach internal services** (self-hosted) | Workspace admins |
| See the list of connections | Any member except guests |
| Insert or change the path of a connection table | Can edit the document, and the connection is available in its collection |
| Insert a quick table | Can edit the document |
| Insert a Sheets table | Can edit the document, using their own Google account |
| Change columns or interval, refresh, inspect | Can edit the document |
| Lend a Google account to a table | Only the owner of that account |
| See a table's selected columns | Can read the document, or visitor of a valid share that includes it (not personalized tables) |
| Download as CSV | Can download the document |

### Key Entities

- **Data connection**: a workspace's link to a source. Name, base URL, sign-in method and its non-secret details (header name, parameter name, username), secret, reader-identity setting, availability, creator.
- **Data table block**: a table in a document. Identifier, source type, source details (connection and path; link; or spreadsheet, range and author), row location for JSON, selected columns with labels, refresh interval. Describes what is wanted; grants no access.
- **Source approval**: a record, held outside the document, that a table in a given document may use a given source: either a connection and path permitted when set up, or a spreadsheet and range approved by the Google account's owner. Ends when withdrawn, or when the author disconnects or leaves.
- **Table result**: the latest good rows for a request within one access scope, with fetch and expiry times, the latest failure if any, and masked inspection details.
- **Google Sheets account link**: one member's read-only Google authorization, belonging to that member alone and deleted on disconnection, suspension or removal.
- **Reach internal services**: a workspace preference on self-hosted installations, subject to the operator's override.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 25% of workspaces with more than 50 members create at least one data table within 60 days of general availability.
- **SC-002**: The median time to open a document with data tables is within 50 ms of a comparable document with ordinary tables.
- **SC-003**: At least 90% of table loads are served from an already stored result.
- **SC-004**: When one non-personalized table appears on 30 documents opened by 100 readers within an interval, the source receives exactly one scheduled or view-triggered load.
- **SC-005**: Fewer than 2% of table loads end in an error the editor could not resolve without support, measured by `tables` tickets per 1,000 tables.
- **SC-006**: Support tickets tagged `tables` and "stale" fall by 50% quarter over quarter.
- **SC-007**: An editor can go from typing `/data` to an inserted table from an existing connection in under 2 minutes.
- **SC-008**: For viewed tables with a schedule and a healthy source, 95% of results shown are no older than the refresh interval plus 5 minutes.
- **SC-009**: In testing across every sign-in method, no secret appears in any screen, API response, export, copied command, event or log.
- **SC-010**: In testing with different readers, workspaces and Google accounts, no one receives rows fetched under an access scope they are not entitled to, including through stored results.
- **SC-011**: After a member is suspended or removed, no new source request uses their Google account.
- **SC-012**: In testing, every attempt to reach a disallowed internal address, directly or through name lookup, redirect or pagination, is refused without returning source content.

## Assumptions

### Decisions that change or narrow the PRD

These need confirmation from the PRD's owners at design review. The specification stands as written unless they decide otherwise.

1. **The inspector masks secrets** (PRD FR-16, Flow E). Showing headers and URLs "exactly as sent" would reveal admin credentials to every editor and contradict PRD FR-1. Editors still see everything needed to fix a path; copied commands need their own credentials.
2. **Personalized results are never shared** (PRD §8.4). The PRD's cache key ignores the reader, so one engineer's rota could be shown to another. These tables also have no background refresh, shared-page rows or exported rows, because no single reader's identity is right there.
3. **Results are also separated by workspace and Google account** (PRD §8.4). Keying Sheets results on spreadsheet and range alone would give rows to anyone who knows those two values.
4. **An editor cannot point someone else's Google account at a new sheet or wider range** (PRD FR-11, Flow D). Otherwise any editor could read any sheet the author can. Columns, interval and narrower ranges still keep the author, which preserves the PRD's aim of not breaking dashboards.
5. **Copies of a Sheets table made by someone other than its author need an account** (PRD FR-5). The settings survive copying, duplication, templates and import, but the author's access does not extend to documents they did not choose.
6. **"Available in" is enforced, not only used by the picker** (PRD FR-5). Existing tables still survive moves as the PRD requires, but new tables, changed paths and copies must follow the collection list. To cut off existing tables, an admin deletes the connection.
7. **Offboarding stops access immediately** (PRD G6 against §12). The PRD's goal says nothing keeps reading with a departed person's accounts, while its rollout section continues for 30 days. The goal wins; keeping the last result for 30 days still prevents blank dashboards. A reinstated member must reconnect.
8. **Bulk reassignment needs the new owner's consent** (PRD §12), because it lends that person's Google access.
9. **Internal access is limited to the host of an admin-made connection** (PRD §8.3, §11). Applying it to quick links would let any editor read internal services and see raw responses. The PRD's self-hosted default of on is kept, within these limits.
10. **Cloud workspaces cannot enable internal access** (PRD §11). On cloud, internal addresses belong to Outline's own network, not the customer's. Customer gateways are reached at their public addresses.
11. **Credentials stay on the connection's origin** (PRD FR-6). "Same settings" for pages and redirects is read as applying only to that origin, so a source cannot forward secrets elsewhere.
12. **Shared pages omit source details** (PRD FR-15), since paths, links and spreadsheet ids can be sensitive and visitors do not need them.
13. **Markdown exports are static** (PRD FR-5 against FR-14). Re-importing Markdown gives an ordinary table; JSON is the format that restores a live one.
14. **Guests cannot list connections or connect Google.** The PRD says "any member"; guests are treated as external readers, though those with edit access can edit existing tables and add quick tables.

### Answers to the PRD's open questions

- The 5,000-row limit applies to all sources in this release, including Sheets.
- Visitors see the "Updated … ago" label. It describes the data's age and is independent of the share's setting for showing when the document was last updated.
- CSV downloads exclude hidden columns.
- The command is `/data`.

### Other assumptions and dependencies

- Existing document, collection, share and download permissions are reused unchanged.
- Column values are shown as text; type-aware formatting is out of scope.
- "Fresh" depends on the source being reachable and, for scheduled refresh, on a view in the last 7 days. A table opened after a longer gap first shows its older result with its age, then updates for signed-in readers. Shared pages update on a later visit, once background refresh has run.
- Signed-in readers can see a table's path or link in document data. The insert dialog warns editors not to put credentials in them.
- Sources that need interactive sign-in, client certificates or request bodies are not supported.
- Google may require approval of the read-only spreadsheet permission before cloud launch. Self-hosted operators must have Google configured.
- The connection's credential decides what editors can request; Outline does not limit access within a source beyond the base path.
- Milestones follow the PRD: partner beta 1 March 2027, feature freeze 2 April 2027, general availability 27 April 2027 in 1.15.

### Out of scope

- Writing back to sources, direct database connections, charts, formulas or computed columns, and joining sources in one table.
