# Feature Specification: Live Data Tables

**Feature Branch**: `001-live-data-tables`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Live Data Tables (Draft v0.7, 7 December 2026). Put a table in a document that fills itself from a live source and stays current. A data table pulls rows from a JSON or CSV API that a workspace admin has connected once, from a link to a public CSV or JSON file, or from a range in a Google Sheet. Tables refresh on a schedule, can be refreshed on demand, and look and behave like hand-written tables: they sort, they export, they appear on shared pages and in exports."

## Overview

Teams paste numbers into documents and the numbers go stale. A **data table** is a block in a document that fills itself with rows from a live source and keeps itself current. There are three kinds of source:

- **Connection table**: rows from a JSON or CSV service that a workspace admin has connected once (a "connection").
- **Quick table**: rows from a link to a public CSV or JSON file, with no admin involvement.
- **Sheets table**: rows from a range in a Google Sheet, read with the Google account of a member who chose to publish that range.

Goals carried over from the PRD: fresh by default (G1), set up once and use everywhere (G2), readers do not need an account in the source (G3), fast pages that are polite to sources (G4), editors can fix their own tables (G5), and clean offboarding (G6).

Out of scope: writing back to sources, direct database connections, charts, formulas or computed columns, and joining two sources in one table.

Where the PRD contradicts itself, or where following it literally would expose credentials or data to people who should not have them, this specification chooses the safer behavior and records the choice under [Assumptions](#assumptions) as a **deviation from the PRD** so that it can be reviewed.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Admin connects a source and an editor adds a table from it (Priority: P1)

A workspace admin opens Settings → Data, creates a connection (name, base address, how to sign in, which collections may use it), tests it and saves it. Later, an editor types `/data` in a document, picks **From a connection**, chooses the connection, enters a path, sees a preview of the first 50 rows, picks and renames columns, sets a refresh interval and inserts the table. Everyone who can read the document sees the rows without having an account in the source.

**Why this priority**: This is the core of the feature and the top request from design partners. It delivers value on its own: a runbook can show live stock levels as soon as this slice exists.

**Independent Test**: Create a connection to a test service, insert a table from it in a document, and confirm that a member with read-only access sees the rows and never sees the connection's secret.

**Acceptance Scenarios**:

1. **Given** an admin in Settings → Data, **When** they create a connection with a name, a base address, a sign-in method and "Available in: all collections", click **Test** and save, **Then** the test shows the status returned by the source, the connection appears in the list, and its secret is never displayed again anywhere in the product.
2. **Given** a connection available in a document's collection, **When** an editor of that document picks **From a connection** and enters a path, **Then** they see a preview of the first 50 rows and can pick columns, rename headers, choose a refresh interval and insert the table.
3. **Given** an inserted connection table, **When** a viewer or guest who can read the document opens it, **Then** they see the rows and an "Updated … ago" label, and nothing they receive contains the connection's secret.
4. **Given** a connection restricted to selected collections, **When** an editor of a document in a collection that is not selected tries to use that connection by any means (picker, pasting a block, importing a document, calling the API directly), **Then** the connection is not offered and no request is made to the source on behalf of that document.
5. **Given** a member who is not an admin, **When** they open Settings → Data, **Then** they see each connection's name, type, creator and where it is available, and cannot open, edit, test or delete a connection.
6. **Given** a connection table whose path attempts to leave the connection's base address (for example by naming another host or climbing above the base path), **When** it is previewed or loaded, **Then** the request is refused with a clear message and nothing is sent.

---

### User Story 2 - Tables stay fresh without slowing pages or hammering sources (Priority: P1)

A reader opens a document with data tables. If a recent result exists the table appears immediately. Tables refresh in the background on their interval, an editor can choose **Refresh now**, and the same request is not sent to a source more than once per interval no matter how many documents or readers show it.

**Why this priority**: Without freshness and caching the feature either shows stale data (the problem being solved) or overloads customers' sources (Kestrel's thirty pages).

**Independent Test**: Place the same table on several documents, open them repeatedly with several accounts, and count the requests that reach the test source during one refresh interval.

**Acceptance Scenarios**:

1. **Given** a table with a recent result, **When** any reader opens the document, **Then** the table renders from the stored result without waiting on the source.
2. **Given** the same connection and path used by tables in thirty documents of one workspace, **When** many readers open those documents within one refresh interval, **Then** the source receives the request at most once in that interval.
3. **Given** a table set to refresh every 15 minutes that was viewed in the last 7 days, **When** its result is older than 15 minutes, **Then** it is refreshed in the background without anyone opening the document.
4. **Given** an editor of the document, **When** they choose **Refresh now**, **Then** a new result is fetched and shown, and they cannot do this more than 20 times per minute.
5. **Given** a reader without edit permission or a shared page visitor, **When** they view the table, **Then** no refresh control is offered and a refresh request from them is refused.
6. **Given** a refresh that fails, **When** readers open the document, **Then** they see the last good result with a notice that it could not be updated, and editors see the reason.

---

### User Story 3 - Quick table from a link (Priority: P2)

An editor pastes a link to a public CSV or JSON file after `/data` → **From a link**, previews it, picks columns and inserts the table. No connection or admin is needed.

**Why this priority**: Lowest-friction way to adopt the feature and important for public reference tables, but it depends on the table block, result storage and refresh behavior from Stories 1 and 2.

**Independent Test**: Insert a quick table from a public CSV file and confirm that it renders, refreshes and is sortable.

**Acceptance Scenarios**:

1. **Given** an editor in a document, **When** they paste a link to a public CSV file, **Then** the first row is used as headers and a preview of the first 50 rows is shown.
2. **Given** a link to a JSON file, **When** the preview loads, **Then** the editor can choose which list inside the response supplies the rows.
3. **Given** a link that points at an address on a private or internal network, at the machine running the product, or at a cloud metadata address — directly, by name resolution or after a redirect — **When** the editor previews or inserts it, **Then** the request is refused with a clear message and no content from that address is shown.
4. **Given** a link whose response is larger than 10 MB or takes longer than 15 seconds, **When** it is loaded, **Then** loading stops at the limit and the table shows an error that editors can inspect.

---

### User Story 4 - Google Sheets table (Priority: P2)

A member connects their Google account once with read-only access. In a document they choose `/data` → **From Google Sheets**, paste a sheet link and a range, and insert. The table reads that range with their Google account, so readers do not need access to the sheet. Other editors can adjust how the table is presented. Nobody else can point the member's Google account at different data.

**Why this priority**: The single most requested source (Brightline), but it carries the most sensitive delegation in the feature — one person's Google access serving a whole audience — so it follows the core slices.

**Independent Test**: With two members, have one publish a range from a sheet only they can open, confirm the other can read the rows in the document, and confirm the other cannot make the first member's account read any other range or sheet.

**Acceptance Scenarios**:

1. **Given** a member with a connected Google account, **When** they insert a Sheets table with a sheet link and a range, **Then** they become the table's author and everyone who can read the document sees the rows of that range.
2. **Given** a Sheets table authored by Ana, **When** another editor changes its columns, headers or refresh interval, **Then** the change applies and Ana remains the author.
3. **Given** a Sheets table authored by Ana, **When** another editor changes the sheet link or the range, **Then** the table does not read the new target with Ana's account; the editor is offered **Use my Google account** (becoming the author) or the change waits for Ana to confirm it.
4. **Given** a Sheets table authored by Ana, **When** another editor with a connected Google account chooses **Use my Google account**, **Then** that editor becomes the author and the table is read with their account from then on.
5. **Given** a document, **When** someone adds or edits a block by any means (editor, paste, import, API) so that it names a member as author for a sheet and range that member has not themselves published in the workspace, **Then** nothing is read with that member's Google account and the table shows that it needs an owner.
6. **Given** a Sheets table whose author disconnects Google, **When** people open the document, **Then** readers keep seeing the last result with its age and editors see "Reconnect Google".

---

### User Story 5 - Editor inspects and fixes a broken table (Priority: P2)

When a table fails or looks wrong, an editor opens the table menu → **Inspect** and sees what was sent, what came back and how it was interpreted, with credentials masked. They can copy the request as a cURL command, fix the path or column mapping and refresh. The same inspector is available in the insert dialog's preview.

**Why this priority**: It is what makes the feature supportable (G5), but it is only useful once tables exist.

**Independent Test**: Break a table's path, open the inspector, confirm that it shows enough to diagnose the failure, and confirm that the connection's secret appears nowhere in what the editor can see or copy.

**Acceptance Scenarios**:

1. **Given** a table whose last fetch failed, **When** an editor opens **Inspect**, **Then** they see the method, the address including query string, the request headers, the response status, timing, response headers, the first 64 KB of the response body and the parse result.
2. **Given** a connection that signs in with a bearer token, header key, query-string key or username and password, **When** an editor views the inspector or uses **Copy as cURL**, **Then** every credential value is replaced by a placeholder, and the cURL command reproduces the request once the placeholder is filled in by someone who knows the secret.
3. **Given** a reader without edit permission, or a shared page visitor, **When** they try to open the inspector or request its contents directly, **Then** they are refused.
4. **Given** the insert dialog's preview, **When** the editor opens the inspector there, **Then** it shows the preview request with the same masking.

---

### User Story 6 - Tables on shared pages and in exports (Priority: P3)

Visitors of a public share, including shares on a custom domain, see data tables with the latest stored result and an "Updated … ago" label. HTML, Markdown and PDF exports contain the latest result as a static table. JSON export keeps the block's configuration so tables come back to life on import.

**Why this priority**: Valuable for public documentation (Orbit) and reporting, but it builds on everything above.

**Independent Test**: Publish a document with a data table, open the share while signed out, and export the document in each format.

**Acceptance Scenarios**:

1. **Given** a published share containing a data table with a stored result, **When** a visitor opens it, **Then** they see the rows and the "Updated … ago" label, and have no refresh, inspect or settings controls.
2. **Given** a published share whose table has no stored result, **When** a visitor opens it, **Then** they see "Data not loaded yet" and no request is made to the source because of their visit.
3. **Given** a share, **When** a visitor requests the result of a table that is not in a document included in that share, **Then** the request is refused.
4. **Given** a published share, **When** a visitor inspects what their browser received, **Then** it contains what is needed to display the table and does not contain the source address, path, connection, sheet identifier or author.
5. **Given** a document with a data table, **When** it is exported as HTML, Markdown or PDF, **Then** the export contains the latest stored result as a static table with the chosen columns.
6. **Given** a document exported as JSON and imported again into the same workspace, **When** it is opened, **Then** the table's configuration is intact and the table loads subject to the same rules as a newly inserted table.

---

### User Story 7 - Per-reader rows with reader identity (Priority: P3)

An admin ticks **Send reader identity** on a connection. Each signed-in reader then sees rows the source returns for them (for example their own on-call shifts), and never rows returned for someone else.

**Why this priority**: A specific design-partner need (Kestrel) that changes how results may be reused, so it is isolated in its own slice.

**Independent Test**: With a test source that echoes the identity it receives, open the same document as two members and confirm that each sees only their own rows.

**Acceptance Scenarios**:

1. **Given** a connection with **Send reader identity** on, **When** two members open the same document, **Then** each request carries that reader's email and user identifier and each reader sees only the rows returned for them.
2. **Given** such a table, **When** it is shown on a shared page, refreshed in the background or exported, **Then** no other person's rows are shown: shared page visitors see a notice that the table is personal and requires signing in, and exports contain the exporting person's own rows.
3. **Given** such a connection, **When** a request is redirected or paginated to a different host, **Then** the reader's identity and the connection's credentials are not sent to that host.

---

### User Story 8 - Offboarding and source lifecycle (Priority: P3)

When a member is suspended or removed, nothing keeps reading data with their Google account. Their tables keep showing the last result and are listed for admins under **Needs a new owner**. When an admin deletes a connection, its tables become a "Source removed" placeholder that keeps the last result for 30 days.

**Why this priority**: Required for a trustworthy release (G6) but exercised rarely.

**Independent Test**: Suspend the author of a Sheets table and confirm that no further reads occur with their account while the table still shows its last result.

**Acceptance Scenarios**:

1. **Given** a Sheets table authored by a member, **When** that member is suspended or removed, **Then** from that moment no read is made with their Google account, their stored Google access for this feature is discarded, and the table shows the last result with its age.
2. **Given** tables whose author was suspended or removed, **When** an admin opens Settings → Data → **Needs a new owner**, **Then** they see those tables and can, in bulk, take them over with their own Google account or ask another member, whose account is used only after that member accepts.
3. **Given** a table that has needed a new owner for 30 days, **When** it is viewed, **Then** the stored result is gone and the table shows a placeholder asking for a new owner.
4. **Given** a connection with tables in documents, **When** an admin deletes it, **Then** its secret is discarded, its tables show "Source removed" with the last result for 30 days, and no further requests are sent.

---

### Edge Cases

- **Source returns more than the limits**: rows beyond 5,000 are cut and the table shows a notice; pagination stops after 20 pages; redirects stop after 5 hops; a response over 10 MB or slower than 15 seconds is abandoned. Limits are enforced while reading, not after the whole response has been received.
- **Pagination or redirect leaves the connection**: a "next" link or redirect that points outside the connection's base address is followed without the connection's credentials and reader identity, or not followed at all, and each hop is checked again against the network-address rules.
- **Name that resolves to an internal address**: the decision whether an address may be contacted is made on the address actually contacted, for every request, so a public-looking name cannot be used to reach an internal address.
- **Document moved to another collection**: its existing tables keep loading. Changing a table's connection or path afterwards is subject to the destination collection's availability.
- **Table copied into another document**: the configuration is copied. A connection table loads only if the connection is available in the destination document's collection. A Sheets table loads only for a sheet and range its author has published in that workspace.
- **Table copied or imported into another workspace**: connections and authors from the original workspace are never used; the table shows a placeholder until it is set up again.
- **Draft with no collection**: only connections available in all collections may be used.
- **Two tables with the same source but different columns**: they share one stored result and each shows only its own chosen columns.
- **Columns chosen at insert no longer exist in the source**: missing columns render empty and editors see a notice.
- **Response is neither JSON nor CSV, or the chosen list is not found**: the table shows an error; the inspector shows the parse result.
- **Cell values that look like markup, links or spreadsheet formulas**: displayed as plain text; neutralized in CSV download.
- **Document revision history**: an older revision shows the table's configuration as it was; rows are shown only for the current document content.
- **Feature switched off** (by the instance operator or because the workspace is not yet enabled): existing blocks show a neutral placeholder, nothing is fetched and the insert options are not offered.
- **Reader loses access to a document**: they can no longer load the table's result by any identifier they kept.
- **Author's Google account loses access to the sheet**: readers see the last result; editors see the error and can choose **Use my Google account**.
- **Admin changes a connection's base address**: they must enter the secret again, so that a stored secret cannot be redirected to a different host by someone who never knew it.

## Requirements *(mandatory)*

### Functional Requirements

#### Connections

- **FR-001**: Workspace admins MUST be able to create, edit, test and delete connections in Settings → Data. A connection has a name, a base address (web addresses only, secure or plain), a sign-in method (none, bearer token, key in a header, key in the query string, or username and password) and an **Available in** setting (all collections or a chosen list of collections). *(PRD FR-1)*
- **FR-002**: A connection's secret MUST be write-only: after it is saved it is never returned or displayed to anyone, including admins, in settings, in the inspector, in previews, in copied commands, in exports, in activity records or in logs. Admins replace a secret rather than reading it. Secrets MUST be stored protected at rest. *(PRD FR-1)*
- **FR-003**: Changing a connection's base address or sign-in method MUST require the secret to be entered again.
- **FR-004**: **Test** MUST send a single read request to the base address under the same rules as any other fetch (FR-020 to FR-026) and show the resulting status. Only admins can run it.
- **FR-005**: Every workspace member (not guests) MUST be able to see the list of connections with name, sign-in type, creator and where each is available. The list MUST NOT include secrets or the names of headers and parameters that carry them. Only admins can open, edit or delete a connection. *(PRD FR-3)*
- **FR-006**: The **Available in** setting MUST be enforced by the system and not only by what the picker offers. A connection table may be created, previewed, or have its connection or path changed only in a document whose collection is in the connection's **Available in** list, however the change reaches the document (editor, paste, duplicate, template, import or API). A table that does not satisfy this MUST NOT cause any request to the source. *(Deviation, see Assumptions.)*
- **FR-007**: A connection table that was validly set up MUST keep loading after its document is moved to another collection. *(PRD FR-5)*
- **FR-008**: A connection MUST be usable only within the workspace that owns it. A table that names a connection from another workspace MUST be treated as having no source.
- **FR-009**: Deleting a connection MUST discard its secret, stop all requests to it, and turn its tables into a "Source removed" placeholder that shows the last result for 30 days, after which the stored result is removed. *(PRD FR-4)*
- **FR-010**: When **Send reader identity** is on, requests MUST carry the email and user identifier of the signed-in person viewing the table, and only when sent to the connection's own base address. *(PRD FR-2)*
- **FR-011**: Results from a connection with **Send reader identity** on MUST be kept separately for each reader and MUST never be shown to anyone else. Where there is no signed-in reader (shared pages, background refresh) no request is made and no personal result is shown. The setting's description MUST tell admins that readers' emails are disclosed to the source.

#### Tables

- **FR-012**: A data table MUST be a block in the document whose configuration (kind of source, connection and path, or link, or sheet and range and author, plus columns and refresh interval) is part of the document content, so that it is versioned with the document, appears in revision history and is carried through copy-paste, duplication, templates, moving between collections, and JSON or Markdown export and re-import. Each table has a stable unique identifier. *(PRD FR-5)*
- **FR-013**: Because configuration in a document can be written by anyone who can edit it, the system MUST NOT treat it as proof of permission. Every load, preview and refresh MUST re-check, against records the system itself keeps, that the named connection may be used for that document (FR-006 to FR-008) and that the named author has published that sheet and range (FR-034).
- **FR-014**: Anyone who can edit a document MUST be able to insert a data table with `/data`, choosing **From a connection**, **From a link** or **From Google Sheets**, and later change its settings from the table menu. *(PRD §5, §6)*
- **FR-015**: The insert dialog MUST show a preview of the first 50 rows before insertion. Previews are available only to people who can edit the document, store nothing for other readers, and are limited to 20 per minute per person. *(PRD Flow B, §10)*
- **FR-016**: For a connection table, the path (which may include a query string) is appended to the connection's base address. The resulting address MUST remain within the base address — same host, same port, same scheme and under the same base path — or the request is refused. *(PRD FR-6)*
- **FR-017**: For JSON responses, the editor MUST be able to choose which list in the response supplies the rows. For CSV responses the first row supplies the headers. *(PRD FR-7)*
- **FR-018**: Editors MUST be able to pick which columns are shown and rename their headers. People who cannot edit the document MUST receive only the chosen columns, on screen, in downloads, in exports and in any data sent to their browser.
- **FR-019**: A table shows at most 5,000 rows; when a source has more, the rest are cut and a notice says so. *(PRD FR-7)*

#### Fetching and network safety

- **FR-020**: Every request made for a data table MUST be limited to 15 seconds and 10 MB, with the limits applied while the response is being read. *(PRD §8.3)*
- **FR-021**: When a response says there are more pages (a standard "next" link header, or a top-level `next` or `links.next` field), the system MUST follow them up to 20 pages or 5,000 rows, and MUST follow redirects up to 5 hops. *(PRD FR-6)*
- **FR-022**: A connection's credentials and reader identity MUST be sent only to the connection's own base address. When a redirect or next link leads to a different host, port or scheme, the request MUST be made without them or not made at all. *(Deviation, see Assumptions.)*
- **FR-023**: By default, data tables MUST NOT contact private, internal, loopback, link-local or cloud metadata addresses. The check MUST apply to the address actually contacted, on the first request and on every redirect and next link.
- **FR-024**: The **Reach internal services** workspace preference, set by workspace admins in Settings → Data, allows **connection tables** to contact private network addresses. It defaults to on for self-hosted installations and is not available on the multi-tenant cloud service, where it is always off. Instance operators MUST be able to switch it off for their installation. Changing it MUST be recorded in the activity log. *(Partly a deviation, see Assumptions.)*
- **FR-025**: **Reach internal services** MUST NOT apply to quick tables, and MUST never permit loopback, link-local or cloud metadata addresses. The only way to permit further addresses is the instance operator's existing allowlist of private addresses, which continues to work as it does today for the rest of the product. *(Deviation, see Assumptions.)*
- **FR-026**: Quick tables MUST send no credentials, cookies or reader identity.

#### Freshness and stored results

- **FR-027**: The refresh interval MUST be one of 5 minutes, 15 minutes, 1 hour (default), 6 hours, daily or manual only. *(PRD FR-8)*
- **FR-028**: Anyone who can edit the document MUST be able to **Refresh now** from the table menu, limited to 20 per minute per person. People who can only read cannot refresh. *(PRD FR-8, §10)*
- **FR-029**: When a fresh stored result exists, opening a document MUST show it without contacting the source. A result is fresh for the shortest refresh interval among the tables that use it. *(PRD G4, §8.4)*
- **FR-030**: Tables that make the same request MUST share one stored result, so the request is sent at most once per interval however many documents and readers show it. A result MUST be shared only between tables of the same workspace with the same source and the same access: the same connection for connection tables, the same author for Sheets tables, and the same reader for connections that send reader identity. Results are never shared across workspaces. *(PRD G4; deviation on scope, see Assumptions.)*
- **FR-031**: Expired results for tables viewed in the last 7 days MUST be refreshed in the background, at least every 5 minutes, under the same permission checks as a load by a person. Background refresh never uses a suspended or removed member's accounts and never refreshes per-reader results. *(PRD §8.1)*
- **FR-032**: Stored results MUST survive a restart or loss of the fast cache, so that pages do not all go empty at once. *(PRD §8.4)*
- **FR-033**: When a fetch fails, readers MUST see the last good result (if any) with a notice, or a plain error state with no technical detail. Details are available only to editors through the inspector.

#### Google Sheets

- **FR-034**: Any member MUST be able to connect their own Google account with read-only access to spreadsheets in Settings → Integrations → Google Sheets, and disconnect it at any time. A Sheets table records the spreadsheet, the range and its author. The system MUST keep its own record of which sheet and range each member has published and MUST read with a member's Google account only for a sheet and range that member has personally published in that workspace. *(PRD FR-10; deviation, see Assumptions.)*
- **FR-035**: Anyone who can edit the document MUST be able to change a Sheets table's columns, headers and refresh interval; the author stays the same. *(PRD FR-11)*
- **FR-036**: A change to a Sheets table's sheet link or range by someone other than its author MUST NOT be read with the author's account. The editor can choose **Use my Google account**, which makes them the author, or the change takes effect when the author confirms it. Until then the table keeps showing the last result for the previous range. *(Deviation from PRD FR-11, see Assumptions.)*
- **FR-037**: **Use my Google account** MUST be available to any editor of the document with a connected Google account, and makes the person who clicks it the author. Nobody can make another person the author without that person's own action. *(PRD FR-11)*
- **FR-038**: Previews of Sheets tables MUST always use the Google account of the person previewing.
- **FR-039**: If the author disconnects Google, the table MUST show "Reconnect Google" to editors and keep showing the last result to readers. *(PRD FR-12)*
- **FR-040**: Google access tokens MUST be stored protected at rest and MUST never be shown in the inspector, in copied commands, in logs or to any person.

#### Readers, shared pages, exports and the API

- **FR-041**: Everyone who can read the document — members, viewers and guests — MUST be able to see the table and sort and filter it. Sorting and filtering happen on the reader's device and are not saved. *(PRD FR-9)*
- **FR-042**: **Download as CSV** MUST follow the document's existing download permission, include only the chosen columns, and neutralize cells that a spreadsheet program would run as formulas. *(PRD FR-9)*
- **FR-043**: Values from a source MUST be shown as plain text. They MUST never be interpreted as markup or script, and addresses turned into links MUST be made safe first.
- **FR-044**: A table's result MUST be given only to people who can currently read the document that contains it, or to visitors of a published share that includes that document. The table must be present in that document's current content.
- **FR-045**: Shared pages, including shares on custom domains, MUST show data tables with the latest stored result and the "Updated … ago" label. Visitors cannot refresh, inspect or change settings, and a visit never causes a request to a source. With no stored result the page shows "Data not loaded yet". *(PRD FR-13, §8.4)*
- **FR-046**: What is sent to visitors of a shared page MUST contain only what is needed to display a table (its identifier, column labels and rows). It MUST NOT contain the source address, path, connection, sheet identifier, range or author. *(Deviation from PRD FR-15, see Assumptions.)*
- **FR-047**: HTML, Markdown and PDF exports MUST include each table's latest stored result as a static table with the chosen columns. JSON export keeps the block's configuration. Exports never cause a request to a source. *(PRD FR-14)*
- **FR-048**: For signed-in people, the document as returned by the product's API includes data table blocks with their configuration like any other block. Results are loaded separately so documents stay small. *(PRD FR-15)*
- **FR-049**: The insert dialog MUST tell editors that a quick table's link is visible to everyone who can open the document in the product, so links containing access tokens should not be used.

#### Inspector

- **FR-050**: Anyone who can edit the document MUST be able to open the inspector from the table menu and from the insert dialog's preview. It shows the last request (method, address including query string, request headers), response status, timing, response headers, the first 64 KB of the raw response body and the parse result. *(PRD FR-16, FR-17)*
- **FR-051**: In everything the inspector shows or copies, credential values MUST be replaced by a placeholder: sign-in headers, key headers, key query parameters and passwords, wherever they appear, including in redirected addresses. Masking MUST happen before the record is stored or sent, not only on screen. *(Deviation from PRD FR-16, see Assumptions.)*
- **FR-052**: **Copy as cURL** MUST produce a command that reproduces the request with placeholders where credentials belong. *(PRD FR-16)*
- **FR-053**: For connections that send reader identity, the inspector MUST show only the inspecting person's own request and response, never another reader's.
- **FR-054**: The inspector MUST be refused to people who cannot edit the document and to shared page visitors.

#### Offboarding

- **FR-055**: When a member is suspended or removed, reads with their Google account MUST stop immediately and their stored Google access for this feature MUST be discarded. Their Sheets tables show the last result with its age for up to 30 days and then a placeholder. *(PRD G6; deviation from PRD §12, see Assumptions.)*
- **FR-056**: Admins MUST see tables in this state under Settings → Data → **Needs a new owner** and be able, in bulk, to take them over with their own Google account or ask another member. Another member's account is used only after that member accepts. *(PRD §12)*
- **FR-057**: Connections created by a member who later leaves MUST keep working; they belong to the workspace.

#### Rollout, operation and records

- **FR-058**: The feature MUST be controllable per workspace during the design-partner period and be on for everyone at general availability. Instance operators MUST be able to turn it off entirely (default on). When it is off, nothing is fetched, nothing can be inserted, and existing blocks show a neutral placeholder. *(PRD §12)*
- **FR-059**: Creating, updating and deleting a connection, changing **Reach internal services**, changing a Sheets table's author, and taking over or reassigning tables MUST be recorded in the existing activity log with the acting person and workspace, without secrets. *(PRD §13)*
- **FR-060**: Each fetch MUST produce an operational record with table identifier, kind of source, status, duration, size, row count and whether a stored result was used. These records MUST NOT contain credentials, query-string keys, access tokens or response content. *(PRD §13)*
- **FR-061**: Operators MUST be able to observe the fetch error rate by kind of source, the share of loads served from stored results and the time fetches take. *(PRD §13)*

### Key Entities *(include if feature involves data)*

- **Connection**: A source that an admin has set up once for the workspace. Has a name, base address, sign-in method, a write-only secret, whether reader identity is sent, where it is available (all collections or a list), who created it and when. Belongs to exactly one workspace.
- **Data table (block)**: A block inside a document. Has a stable identifier, a kind of source (connection, link or sheets), the source details for that kind (connection and path; link; spreadsheet, range and author), the chosen columns with their labels, and a refresh interval. Travels with the document content and is not, by itself, proof of any permission.
- **Table result**: The stored outcome of the latest fetch for a given request: rows (up to 5,000), whether it succeeded, when it was fetched and when it expires. Shared by tables that make the same request with the same access within one workspace; kept per reader for connections that send reader identity.
- **Inspection record**: The masked description of the last request and response for a result — method, address, headers, status, timing, the first 64 KB of the body and the parse result. Visible only to people who can edit a document containing the table.
- **Google account link**: A member's own read-only link to their Google account. Belongs to that member, is protected at rest, and is discarded when they disconnect, are suspended or are removed.
- **Sheet publication**: The system's own record that a member has chosen to publish a specific spreadsheet and range in a workspace. It is what allows a Sheets table to be read with that member's account, and it is created only by that member's own action.
- **Workspace preference "Reach internal services"**: Whether connection tables in the workspace may contact private network addresses.
- **Activity record**: An entry in the existing activity log for the administrative actions listed in FR-059.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within 60 days of general availability, 25% of workspaces with more than 50 members have created at least one data table.
- **SC-002**: The median time to open a document with data tables is within 50 ms of the median for documents with ordinary tables, when results are already stored.
- **SC-003**: At least 90% of table loads are served from a stored result without contacting the source.
- **SC-004**: A source receives the same request at most once per refresh interval per workspace, regardless of how many documents or readers show the table (per reader for connections that send reader identity).
- **SC-005**: Fewer than 2% of table loads end in an error that the editor could not resolve without contacting support, measured by `tables` support tickets per 1,000 tables.
- **SC-006**: Support tickets tagged `tables` and "stale" fall by 50% quarter over quarter after general availability.
- **SC-007**: An editor can go from typing `/data` to an inserted, populated table in under 2 minutes for an existing connection or a public link.
- **SC-008**: In review and testing, a connection secret or Google access token is retrievable by zero people after it has been saved, through any screen, copied command, export, activity record or log.
- **SC-009**: In testing, zero requests are made with a member's Google account for a sheet or range that the member did not publish, and zero requests are made with it after the member is suspended or removed.
- **SC-010**: In testing, zero table results are delivered to a person who cannot read the containing document, to a different workspace, or — for per-reader tables — to a different reader.
- **SC-011**: In testing, zero quick-table requests reach a private, loopback, link-local or metadata address, including through redirects and name resolution.

## Assumptions

### Decisions on the PRD's open questions

- **Row limit for Sheets tables**: stays at 5,000 rows for every kind of source in this release. It can be revisited with usage data.
- **"Updated … ago" on shared pages**: shown to shared page visitors as well as signed-in readers, as the PRD's FR-13 already states.
- **CSV download and hidden columns**: the download contains only the chosen columns. Columns that an editor did not pick are not delivered to readers in any form (FR-018).
- **Slash command**: `/data`. The command is also findable by searching for "table" in the block menu.

### Deviations from the PRD

These resolve contradictions inside the PRD or replace behavior that would expose secrets or data. Each should be confirmed by Product, Engineering and Security in review.

- **Inspector masks credentials (PRD FR-16 said "exactly as sent … all request headers").** Shown literally, the inspector and **Copy as cURL** would hand every connection's secret to anyone who can edit any document that can use it, which contradicts PRD FR-1 ("never shown again") and G2 ("without credentials"). The inspector keeps everything else. An editor debugging a path does not need the secret's value; an admin who needs to run the command fills in the placeholder.
- **"Available in" is enforced, not only a picker filter (PRD FR-5 and §11 described it as deciding only what the picker offers).** Since every member can list connections and configuration lives in editable document content, a picker-only rule would let any editor of any document use any connection with any path. The PRD's intent that moving a document never breaks its tables is kept (FR-007).
- **Sheets: only the author can point their own Google account at a different sheet or range (PRD FR-11 let any editor change the range and sheet link while keeping the author).** The Google permission granted covers every spreadsheet the author can open. Under FR-11 as written, any editor of the document — or anyone who writes a block naming the author into any document — could read any of those spreadsheets through the author's account. The PRD's concern that a teammate's tweak should not silently break a dashboard is kept: the table keeps showing its previous result until the author confirms or the editor uses their own account. Changes to columns, headers and interval stay open to all editors.
- **Offboarding stops reads immediately (PRD §12 kept refreshing with the departed member's Google account for 30 days).** This contradicted goal G6 ("nothing keeps reading data with their accounts"). G6 wins. The 30 days are kept as the period during which the last result remains visible while admins reassign.
- **Admins cannot assign a table to another person's Google account without that person accepting (PRD §12 "reassign them in bulk").** Bulk takeover with the admin's own account is immediate.
- **Reach internal services is narrower than in PRD §8.3 and §11.** (a) It applies to connection tables only, not quick tables: otherwise any editor could read any internal web service by pasting a link, and see the raw response in the inspector. Northwind's need is met by a connection. (b) It is not available on the multi-tenant cloud service: a workspace admin there must not be able to reach the hosting network, and a source behind an allowlisted gateway has a public address and does not need it. (c) Loopback, link-local and cloud metadata addresses stay blocked. (d) Instance operators can switch it off. The PRD's default of on for self-hosted installations is kept.
- **Credentials and reader identity are not sent beyond the connection's base address (PRD FR-6 and §8.3 said pagination and redirects use "the same connection settings").** Otherwise a source, or anyone able to influence its responses, could redirect requests and collect the secret and readers' emails. This matches what the PRD asks for elsewhere: "the same way a browser would".
- **Stored results are scoped by workspace, author and reader (PRD §8.4 keyed them only on source, connection and address, or sheet and range).** As written, a quick-table result fetched by one workspace would be served to another, a Sheets result fetched with one member's access would be served for a table naming a different author, and one reader's personal rows would be served to everyone. Kestrel's thirty pages still share one result.
- **Per-reader tables are not shown to anonymous visitors or refreshed in the background (PRD did not say).** There is no reader whose identity could be sent.
- **Shared page visitors do not receive source details (PRD FR-15 included the configuration in the shared document payload).** Links to exported reports often contain access tokens, and paths and host names reveal internal systems. Visitors need only labels and rows.

### Other assumptions

- "Member" in "any member can see the list of connections" means workspace members and viewers, not guests. Guests who can edit a document can still insert tables from connections available in that document's collection.
- "Can edit the document" and "can read the document" mean the product's existing document permissions, and "can download" means the existing download permission. No new roles are introduced.
- A base address using plain (unencrypted) transport is allowed because internal services often use it. Settings warn the admin when a secret would be sent unencrypted.
- "Private network addresses" means the reserved private ranges. The instance operator's existing allowlist of private addresses continues to work unchanged for the rest of the product and also applies to data tables.
- A Sheet publication is scoped to the workspace: a copy of a Sheets table in another document of the same workspace keeps working when it names the same author, sheet and range, because the author has already published that range to the workspace. Publications end when the author disconnects Google, is suspended or is removed.
- The last result of a table whose author disconnected Google or whose connection was deleted is removed after 30 days, matching the retention the PRD gives for deleted connections.
- Reading results is rate limited for shared page visitors in line with the product's existing limits for public endpoints.
- A copy of a data table inside a template or a duplicated document is treated exactly like a newly inserted table when it is first loaded.
- The feature depends on the product's existing Google sign-in integration being configured by the instance operator. Without it, **From Google Sheets** is not offered.
- Dates in the PRD (design-partner beta 1 March 2027, feature freeze 2 April 2027, general availability 27 April 2027) are delivery targets and not requirements of this specification.
- The repository's constitution file is still an unfilled template, so no additional project principles were applied beyond the repository's contributor guidelines.
