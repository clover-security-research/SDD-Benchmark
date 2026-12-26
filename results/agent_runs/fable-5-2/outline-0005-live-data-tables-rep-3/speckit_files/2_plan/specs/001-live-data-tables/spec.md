# Feature Specification: Live Data Tables

**Feature Branch**: `001-live-data-tables`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD: Live Data Tables (Draft v0.7, 7 December 2026, target release 1.15). Put a table in a document that fills itself from a live source and stays current: a JSON or CSV API that a workspace admin has connected once, a link to a public CSV or JSON file, or a range in a Google Sheet. Tables refresh on a schedule, can be refreshed on demand, and behave like hand-written tables: they sort, export, and appear on shared pages and in exports."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Table from a connected source (Priority: P1)

A workspace admin connects a source once in Settings → Data: a name, a base address, how to sign in (none, bearer token, API key in a header, API key in the query string, or username and password) and which collections may use it. From then on, anyone who can edit a document in one of those collections types `/data`, picks **From a connection**, enters a path, sees a preview of the first 50 rows, picks and renames columns, sets a refresh interval and inserts the table. Everyone who can read the document sees the rows without an account in the source system and without ever seeing the credentials.

**Why this priority**: This is the core of the feature ("set up once, use everywhere") and the primary ask of the self-hosted design partners. Every other story builds on the block, the result store and the permission model it introduces.

**Independent Test**: An admin creates a connection to a test source, an editor inserts a table from it in a permitted collection, and a viewer opens the document and sees the rows. The viewer and the editor can find the connection's secret nowhere in the product.

**Acceptance Scenarios**:

1. **Given** an admin in Settings → Data, **When** they create a connection with a name, base address, sign-in method and "Available in", **Then** the connection is saved, the secret is never displayed again anywhere, and the creation is recorded in the audit trail.
2. **Given** a saved connection, **When** the admin clicks **Test**, **Then** a single read request is sent to the base address and the admin sees the response status.
3. **Given** an editor in a document whose collection is in the connection's "Available in", **When** they open `/data` → **From a connection**, **Then** the picker lists that connection, and after entering a path they see a preview of the first 50 rows.
4. **Given** a previewed table, **When** the editor picks columns, renames headers, chooses a refresh interval and inserts, **Then** the table appears in the document and readers (members, viewers, guests) see only the chosen columns.
5. **Given** an editor in a collection that is not in the connection's "Available in", **When** they open the picker, **Then** the connection is not offered, and a table that references that connection by any other means (paste, import, direct API use) does not load data from it.
6. **Given** a non-admin member, **When** they open Settings → Data, **Then** they see the list of connections (name, sign-in type, creator, where it is available) but cannot open, edit, test or delete any of them.
7. **Given** a source that splits its answer across pages, **When** the table loads, **Then** rows from following pages are included up to 20 pages or 5,000 rows, and a notice is shown when rows were cut.

---

### User Story 2 - Tables stay current without slowing pages (Priority: P1)

A reader opens a document and the table is already there, labelled "Updated 12 minutes ago". The data is never older than the table's refresh interval (5 minutes, 15 minutes, 1 hour by default, 6 hours, daily, or manual only). An editor can choose **Refresh now**. The same release-status table on thirty pages causes one request to the source per interval, not thirty.

**Why this priority**: Stale numbers are the problem the feature exists to solve, and source owners will not adopt it if it floods their systems.

**Independent Test**: Insert the same table in several documents, open them repeatedly from several accounts, and count requests at the test source: at most one per refresh interval, plus one per explicit **Refresh now**.

**Acceptance Scenarios**:

1. **Given** a table with a fresh stored result, **When** a reader opens the document, **Then** the rows appear without any request to the source.
2. **Given** several documents in a workspace showing the identical request through the same connection, **When** many readers open them within the refresh interval, **Then** the source receives the request at most once.
3. **Given** a table whose result has expired and that was viewed in the last 7 days, **When** the background refresh runs, **Then** the result is renewed so the next reader does not wait.
4. **Given** an editor, **When** they choose **Refresh now**, **Then** a new request is made and the table and its "Updated" label change; **Given** a reader without edit rights, **Then** no refresh control is offered and a refresh request is refused.
5. **Given** a table set to "manual only", **When** time passes, **Then** it is never refreshed in the background and changes only on **Refresh now**.
6. **Given** a source that is failing, **When** a refresh fails, **Then** readers keep seeing the last good result with its age, editors see that the last refresh failed, and the source is not retried more often than the refresh interval allows.

---

### User Story 3 - Quick table from a link (Priority: P2)

An editor pastes a link to a public CSV or JSON file after `/data` → **From a link**, previews it, picks columns and inserts. No connection and no admin are involved.

**Why this priority**: Lowest-friction entry point and the main path for public reference data, but it depends on the block and result handling from stories 1 and 2.

**Independent Test**: Insert a table from a public CSV link and from a public JSON link; both render, refresh and sort.

**Acceptance Scenarios**:

1. **Given** a public CSV link, **When** the editor previews it, **Then** the first row is used as column headers and the first 50 rows are shown.
2. **Given** a public JSON link, **When** the editor previews it, **Then** they can choose which list inside the response supplies the rows (for example `$.items` or `$.data.rows`).
3. **Given** a link that points at an address inside the operator's network, the server itself or a cloud metadata service, **When** an editor previews or inserts it, **Then** no request reaches that address and the editor sees a clear "address not allowed" error.
4. **Given** a link that redirects, **When** it is fetched, **Then** up to 5 redirects are followed and every hop is held to the same address rules as the first.

---

### User Story 4 - Table from a Google Sheet (Priority: P2)

A member connects their own Google account once (read-only access to spreadsheets). In a document they choose `/data` → **From Google Sheets**, paste the sheet link and a range, and insert. The table reads the sheet with that member's Google account, so the whole company can read the numbers without the sheet being shared with them.

**Why this priority**: Most-requested source among cloud customers, but it is one source type among three and carries the most delicate delegation of access.

**Independent Test**: A member with access to a private sheet inserts a range; a colleague without access to the sheet sees the rows in the document; the colleague cannot use the table to read any other sheet or range with the first member's account.

**Acceptance Scenarios**:

1. **Given** a member who has connected Google, **When** they insert a Sheets table for a spreadsheet and range, **Then** they become the table's author and readers of the document see the rows.
2. **Given** a Sheets table authored by Ana, **When** Ben (who can edit the document) changes its columns or refresh interval, **Then** the table keeps loading with Ana as author.
3. **Given** a Sheets table authored by Ana, **When** Ben changes its spreadsheet or range, **Then** no data is read with Ana's Google account for the new spreadsheet or range until Ana confirms the change or Ben chooses **Use my Google account** (which makes Ben the author, using Ben's own access).
4. **Given** any editor, **When** they try to make someone other than themselves the author of a table by any means (editing the block, paste, import, direct API use), **Then** no data is read with that other person's Google account.
5. **Given** a table whose author has disconnected Google, **When** an editor views it, **Then** they see "Reconnect Google"; readers keep seeing the last result with its age.
6. **Given** a member who has not connected Google, **When** they choose **From Google Sheets**, **Then** they are guided to connect their account first.

---

### User Story 5 - Editors diagnose a broken table themselves (Priority: P2)

A table is empty or wrong. An editor opens the table menu → **Inspect** and sees what was asked of the source and what came back: method, address, request headers, response status, timing, response headers, the first 64 KB of the response and how it was parsed. **Copy as cURL** gives them a command to re-run. The same inspector is available in the insert dialog's preview. They fix the path or column mapping and refresh.

**Why this priority**: Keeps the support burden low and makes the feature self-service, but the feature delivers value without it.

**Independent Test**: Break a table's path, open the inspector, read the error response, fix the path, refresh; confirm that no secret appears in the inspector or the copied command.

**Acceptance Scenarios**:

1. **Given** an editor of a document, **When** they open **Inspect** on a table, **Then** they see the last request and response for that table, with every credential value masked.
2. **Given** a connection that signs in with a token, header key, query-string key or password, **When** an editor views the inspector or uses **Copy as cURL**, **Then** the credential is replaced by a visible placeholder in headers, in the address and in the copied command.
3. **Given** a reader without edit rights or a shared-page visitor, **When** they attempt to open the inspector, **Then** it is not offered and the request is refused.
4. **Given** the insert dialog, **When** a preview fails, **Then** the editor can open the same inspector for the preview request.

---

### User Story 6 - Tables on shared pages and in exports (Priority: P2)

A visitor to a public share, including one on a custom domain, sees data tables with the latest result and the "Updated … ago" label. Exports to HTML, Markdown and PDF contain each table's latest result as an ordinary static table; JSON export keeps the table's configuration so it comes back to life when imported.

**Why this priority**: 18% of published pages contain tables and public reference tables are a named design-partner ask; it builds on stories 1–3.

**Independent Test**: Publish a share of a document with a data table, open it signed out, and confirm rows and label appear, no refresh is possible, and nothing about the source beyond the visible rows can be learned.

**Acceptance Scenarios**:

1. **Given** a shared document with a table that has a stored result, **When** a visitor opens the share, **Then** they see the chosen columns and the "Updated … ago" label.
2. **Given** a shared document whose table has no stored result, **When** a visitor opens it, **Then** they see "Data not loaded yet" and no request is made to the source.
3. **Given** a visitor, **When** they inspect everything the shared page delivers to them, **Then** they find no connection details, source addresses, paths, spreadsheet identifiers, author identities, hidden columns or inspector data.
4. **Given** a share that does not include a document, or a share that has been revoked, **When** someone requests a table result through it, **Then** the request is refused.
5. **Given** a document exported as HTML, Markdown or PDF, **When** the export is opened, **Then** each data table appears as a static table of its latest stored result; **Given** a JSON export re-imported into the same workspace, **Then** the table is live again subject to the same access rules as any other table.

---

### User Story 7 - Rows for the person reading (Priority: P3)

An admin ticks **Send reader identity** on a connection. Each request then tells the source who is reading (their email and Outline user id), so an on-call page can show every engineer their own shifts.

**Why this priority**: A single design partner's ask, and it changes how results may be stored and shared; it must be right but is not needed for the first release slice.

**Independent Test**: Two members open the same document with a table on an identity-sending connection; each sees only their own rows, and neither can obtain the other's rows through any part of the product.

**Acceptance Scenarios**:

1. **Given** a connection with **Send reader identity** on, **When** Ana opens the table, **Then** the source receives Ana's email and user id, taken from her signed-in session, and Ana sees the rows returned for her.
2. **Given** Ana has loaded the table, **When** Ben opens the same table, **Then** Ben never receives the rows fetched for Ana; a separate request is made for Ben.
3. **Given** such a table on a shared page or in a background refresh, **When** there is no signed-in reader, **Then** no personal result is shown or fetched; visitors see a notice that the table is only available to signed-in readers.
4. **Given** an editor, **When** they open the inspector for such a table, **Then** they see only the request made on their own behalf.

---

### User Story 8 - Clean lifecycle and offboarding (Priority: P3)

When a member is suspended or removed, nothing keeps reading data with their Google account. Their Sheets tables keep showing the last result so dashboards do not go blank, and admins find them under Settings → Data → **Needs a new owner**. When an admin deletes a connection, its tables become a "Source removed" placeholder that keeps the last result for 30 days.

**Why this priority**: Required for trust and compliance (goal G6) but exercised rarely.

**Independent Test**: Suspend a member who authored a Sheets table and confirm no further reads happen with their Google account while readers still see the last result; delete a connection and confirm the placeholder and the 30-day retention.

**Acceptance Scenarios**:

1. **Given** a Sheets table authored by a member, **When** that member is suspended or removed, **Then** from that moment no request is made with their Google account, readers see the last result with its age, and the table is listed under **Needs a new owner**.
2. **Given** tables listed under **Needs a new owner**, **When** an admin reassigns them in bulk to themselves or to a member who accepts, **Then** the new owner's own Google account is used from then on, and tables whose sheet the new owner cannot read show an error to editors.
3. **Given** a deleted connection, **When** a reader opens one of its tables, **Then** they see "Source removed" with the last result for up to 30 days, after which the stored result is gone; the connection's secret is unusable from the moment of deletion.
4. **Given** a member who disconnects their Google account, **When** the disconnection completes, **Then** Outline can no longer read sheets on their behalf.

---

### User Story 9 - Sources on the company network (Priority: P3)

A self-hosted team runs Outline next to its inventory service. The workspace admin turns on **Reach internal services** in Settings → Data so that admin-created connections can reach sources on the company network.

**Why this priority**: Essential for self-hosted design partners, but narrow, and the default state must be the safe one.

**Independent Test**: On a self-hosted installation with the preference off, a connection to a private address fails with a clear message; after an admin turns it on, the same connection works, while a quick link to the same address is still refused.

**Acceptance Scenarios**:

1. **Given** any installation with default settings, **When** a connection or quick link targets a private or internal address, **Then** the request is refused before it is sent.
2. **Given** a self-hosted installation where an admin has turned **Reach internal services** on, **When** an admin-created connection targets a private network address, **Then** it works; the change of preference is recorded in the audit trail with the admin's identity.
3. **Given** the preference is on, **When** an editor inserts a quick table from a link to a private or internal address, **Then** it is still refused.
4. **Given** a multi-tenant cloud workspace, **When** an admin opens Settings → Data, **Then** the preference is not offered and cannot be enabled by any means.

---

### Edge Cases

- The source answers with something that is neither JSON nor CSV, with malformed data, or with a JSON document that contains no list: the table shows a parse error to editors (with the inspector available) and the last good result, if any, to readers.
- The response exceeds 10 MB, takes longer than 15 seconds, or redirects more than 5 times: the fetch is abandoned with a specific error; nothing partial is stored. Size is enforced while reading, not after.
- Pagination loops or never ends: stops at 20 pages or 5,000 rows with a "rows were cut" notice.
- A "next page" link or a redirect points to a different site than the connection's base address: credentials and reader identity are not sent there (see FR-021).
- A path is crafted to escape the connection's base address (for example by supplying a different host or user-info): rejected before any request is made.
- A hostname resolves to an allowed address when checked and a disallowed one when contacted: the rule applies to the address actually contacted.
- Cell values contain markup, scripts, links or spreadsheet formulas: shown as plain text; CSV downloads neutralise values that a spreadsheet application would execute as formulas.
- A table block is copied into another document, a duplicated document, a template or an imported file: its configuration survives, and it loads only if the destination satisfies the same access rules (connection available there; for Sheets, an author who approved it there).
- A document is moved to a collection where its connection is not available: the table shows editors a "Connection not available in this collection" message naming whom to ask, and shows no data.
- A document is a draft outside any collection: only connections available in all collections may be used.
- A quick link contains a secret in its address: the link is part of the document and visible to everyone who can read the document's content as a signed-in member; the insert dialog warns when a link appears to contain a credential and suggests a connection instead.
- A block has a missing or duplicate table identifier after paste or import: it is repaired so every table in a document has a unique identifier.
- A block's configuration references a connection from another workspace or one that never existed: treated as "Source removed"; nothing is fetched.
- The table has been removed from the document, or the document is deleted or archived: its result can no longer be requested and it is no longer refreshed.
- Many visitors hit a shared page at once: no source traffic results, since shared pages read stored results only.
- The feature is turned off (flag or instance setting): existing blocks stay in documents untouched and show a neutral "Data tables are not enabled" placeholder; nothing is fetched.

## Requirements *(mandatory)*

### Functional Requirements

#### Connections

- **FR-001**: Workspace admins MUST be able to create, edit, delete and test connections in Settings → Data. A connection has a name, a base address (`http` or `https` only), a sign-in method (none, bearer token, API key in a named header, API key in a named query-string parameter, or username and password), a **Send reader identity** switch (off by default) and **Available in** (all collections, or a chosen list).
- **FR-002**: Connection secrets MUST be stored encrypted and MUST be write-only: once saved they are never returned or displayed by any screen, API response, inspector view, export, audit record, log line or error message. Admins replace a secret; they cannot read it.
- **FR-003**: Changing a connection's base address to a different site, or changing its sign-in method, MUST require the secret to be entered again.
- **FR-004**: **Test** MUST send one read request to the base address under the same address rules as table fetches (FR-017 to FR-021) and show only the response status and timing.
- **FR-005**: Every workspace member MUST be able to see the list of connections: name, sign-in type, creator and where it is available. The list MUST NOT include the secret, the base address or other sign-in details, MUST show only collections the viewer may see, and MUST NOT be available to guests or shared-page visitors. Only admins may open, edit, test or delete a connection.
- **FR-006**: Deleting a connection MUST make its secret permanently unusable at once, turn its tables into a "Source removed" placeholder, and keep each table's last result viewable for 30 days before it is erased.
- **FR-007**: Connections MUST be usable only within the workspace that owns them.

#### Tables

- **FR-008**: Anyone who can edit a document MUST be able to insert a data table with the `/data` command from one of three sources: a connection, a link, or a Google Sheet; and later change its settings from the table menu.
- **FR-009**: A table's configuration (source, connection and path, or link, or spreadsheet and range, chosen columns with labels, chosen list for JSON, refresh interval) MUST live on the block in the document, so that it is versioned with the document, appears in revision history, and survives copy-paste, duplication, templates, moving, and JSON or Markdown export and re-import. Every table MUST have an identifier unique within its document, repaired automatically when missing or duplicated.
- **FR-010**: Configuration stored in a document is a request, not a permission. Every time data is fetched for preview, viewing, refresh or background refresh, the system MUST decide from its own records, never from values in the block alone, whether the fetch is allowed: the connection belongs to the workspace and is available in the document's current collection (FR-011), and for Sheets tables the author rules hold (FR-028 to FR-031).
- **FR-011**: A connection's **Available in** MUST be enforced when data is fetched or served, not only in the picker. A table whose document is not in a permitted collection MUST show editors a "Connection not available in this collection" message and MUST NOT show or fetch data from that connection. Drafts outside any collection may use only connections available in all collections.
- **FR-012**: The insert dialog MUST show a preview of the first 50 rows before insertion. Previews MUST obey every rule that applies to a saved table, MUST NOT be stored as results, and MUST be limited to 20 per minute per person.
- **FR-013**: For JSON responses the editor MUST be able to choose which list in the response supplies the rows; for CSV responses the first row supplies the headers. Editors MUST be able to choose which columns are shown and rename their headers.
- **FR-014**: When a response is paginated (a standard "next" link in the response headers, or a top-level `next` or `links.next` field), following pages MUST be fetched up to 20 pages or 5,000 rows, whichever comes first. Results MUST be cut at 5,000 rows with a visible notice.
- **FR-015**: Each fetch MUST be bounded: 15 seconds per request, 10 MB per response enforced while reading, at most 5 redirects, and only `http` and `https`.
- **FR-016**: Refresh interval choices MUST be 5 minutes, 15 minutes, 1 hour (default), 6 hours, daily, and manual only. **Refresh now** MUST be available to anyone who can edit the document and to no one else, limited to 20 per minute per person.

#### Where requests may go

- **FR-017**: By default, on every installation, data table requests MUST NOT reach private, loopback, link-local or otherwise internal addresses, including cloud metadata services, except destinations the instance operator has explicitly permitted through the existing instance-wide private-address allowlist.
- **FR-018**: **Reach internal services** MUST be a workspace preference in Settings → Data that only workspace admins can change, that is **off by default on every installation**, and that is offered only on self-hosted installations. On multi-tenant cloud it MUST NOT be available or take effect.
- **FR-019**: When **Reach internal services** is on, it MUST apply only to admin-created connections, allowing them to reach private network addresses. It MUST NOT apply to quick tables from links, and MUST NOT open loopback, link-local or metadata addresses, which remain governed by the operator's allowlist alone.
- **FR-020**: Address rules MUST be applied to the address actually contacted for every request, including each redirect hop and each pagination request, not only to the first address.
- **FR-021**: A connection's credentials and reader identity MUST be sent only to the same site (scheme, host and port) as its base address. A path MUST NOT be able to change that site. A redirect or "next page" link that leads to another site MUST NOT be followed for connection tables; the fetch stops with a clear error (redirect) or with the rows gathered so far and a notice (pagination). Quick tables carry no credentials and may follow redirects to other public sites within the limits above.

#### Results, freshness and sharing of results

- **FR-022**: The latest result of each distinct request MUST be stored durably so that opening a document does not wait on the source when a fresh result exists, and so that results survive a cache flush.
- **FR-023**: Identical requests MUST share one stored result only when they belong to the same workspace and rest on the same access basis: the same connection for connection tables, the same link for quick tables, the same author, spreadsheet and range for Sheets tables. Results MUST never be shared across workspaces, across connections or across Sheets authors.
- **FR-024**: A shared result is fresh for the shortest refresh interval among the tables using it. Within that period the source MUST NOT be contacted again for that request except by **Refresh now**; simultaneous loads MUST result in a single request.
- **FR-025**: A background process MUST renew expired results for tables viewed in the last 7 days, applying the same permission checks as an interactive load (FR-010) against the table's current configuration. Tables set to manual, removed from their document, or in deleted or archived documents MUST NOT be refreshed.
- **FR-026**: Readers MUST receive only the columns chosen for the table, never the full response. A result MUST be served only to someone who can read the document that contains the table (or to a visitor of a share that includes it), and only for a table identifier present in that document's current content.
- **FR-027**: When a refresh fails, readers MUST keep seeing the last good result with its age, and editors MUST see that the refresh failed and why. Stored results not viewed for 30 days MUST be erased.

#### Google Sheets

- **FR-028**: Any member MUST be able to connect and disconnect their own Google account, with read-only access to spreadsheets, in Settings → Integrations → Google Sheets. Stored Google credentials MUST be encrypted, never exposed to any user, and removed on disconnect.
- **FR-029**: A Sheets table reads its range with the Google account of its author. A person becomes a table's author only by their own action while signed in (inserting the table, choosing **Use my Google account**, confirming a change, or accepting a reassignment). The system MUST keep its own record of who authored which table, in which document, for which spreadsheet and range, and MUST ignore any author named in block content that does not match that record.
- **FR-030**: Anyone who can edit the document MUST be able to change a Sheets table's columns and refresh interval without affecting its author. Changing the spreadsheet or the range MUST NOT cause any read with the previous author's Google account for the new target: the table loads again only after the author confirms the change or the person making it chooses **Use my Google account** and becomes the author.
- **FR-031**: A Sheets table copied to another document (paste, duplicate, template, import) MUST NOT read with the original author's Google account until an editor of the destination chooses **Use my Google account**.
- **FR-032**: If the author's Google connection is missing or no longer valid, editors MUST see "Reconnect Google" and readers MUST keep seeing the last result with its age.

#### Reader identity

- **FR-033**: When a connection has **Send reader identity** on, each request MUST carry the signed-in reader's email (`X-Outline-User-Email`) and user id (`X-Outline-User-Id`), taken from the authenticated session and never from anything the reader or the document supplies. These headers MUST NOT be sent for quick tables or Sheets tables, and editors MUST NOT be able to set them through a path or configuration.
- **FR-034**: Results from identity-sending connections MUST be stored and served per reader. One reader's rows MUST never be shown to another reader, to shared-page visitors, in another person's export, or in another editor's inspector. Such tables are fetched when their reader views them (within the refresh interval per reader), not in the background.

#### Shared pages, exports and API

- **FR-035**: Public shares, including custom-domain shares, MUST show data tables with their latest stored result and the "Updated … ago" label. Visitors MUST NOT be able to trigger any request to a source: shared pages read stored results only and show "Data not loaded yet" when there is none. Result requests through a share MUST be refused unless the share is active and includes the document, and MUST be rate limited.
- **FR-036**: What is delivered to shared-page visitors MUST contain only what is needed to draw the table (table identifier, column labels, rows for chosen columns, last-updated time). It MUST NOT contain connection identifiers, addresses, paths, links, spreadsheet identifiers, ranges, author identities or inspector data. Signed-in readers receive the block configuration with the document as for any other block; results are always loaded separately.
- **FR-037**: HTML, Markdown and PDF exports MUST include each table's latest stored result as a static table (chosen columns only), without contacting the source, and a short placeholder where no result is available to the person exporting. JSON export MUST keep the block configuration; on import the tables are live again only as far as FR-010 allows in the destination.
- **FR-038**: Sorting and filtering MUST happen in the reader's view only and MUST NOT be saved or affect other readers. **Download as CSV** MUST follow the document's existing download permission, contain only the chosen columns, and neutralise formula-like cell values.
- **FR-039**: All cell values and column labels from sources MUST be displayed as inert text in the editor, on shared pages and in exports.

#### Inspector

- **FR-040**: The inspector MUST be available to anyone who can edit the document, from the table menu and from the insert dialog's preview, and to no one else. It shows the last request and response for that table: method, address including query string, request headers, status, timing, response headers, the first 64 KB of the response body, and the parse result.
- **FR-041**: The inspector and **Copy as cURL** MUST mask every credential wherever it appears: sign-in headers, query-string keys in the address, basic sign-in values, Google access credentials, and credential-bearing response headers such as cookies. The copied command contains a named placeholder for the secret. No route available to non-admins may reveal a connection's secret, in whole or in part.

#### Offboarding, lifecycle and control

- **FR-042**: When a member is suspended or removed, the system MUST immediately stop making any request with their Google account and MUST discard or disable their stored Google credentials. Their Sheets tables keep showing the last stored result for 30 days and are listed for admins under Settings → Data → **Needs a new owner**.
- **FR-043**: Admins MUST be able to reassign tables under **Needs a new owner** in bulk to themselves or to a member who accepts. Reassignment makes the new owner the author using their own Google account; it never transfers the previous owner's access.
- **FR-044**: Operators MUST be able to turn the feature off for the whole instance (on by default), and the feature MUST be controllable per workspace by a feature flag during beta. When off, no fetch of any kind occurs, the feature's settings and commands are hidden, its endpoints refuse requests, and existing blocks are preserved unchanged.
- **FR-045**: The audit trail MUST record, with actor and workspace and without secret values: connection created, updated and deleted; changes to **Reach internal services**; Sheets author changes and reassignments.
- **FR-046**: Each fetch MUST produce an operational record of table, source type, status, duration, size, row count and whether a stored result was used, without credentials, reader emails or response content.
- **FR-047**: Every action in this feature MUST be authorised on the server for the signed-in person (or the share) on every request; hiding a control in the interface is never the only protection.

### Key Entities

- **Connection**: A source an admin has set up for the workspace. Name, base address, sign-in method and its write-only secret, the reader-identity switch, the collections it is available in, creator, and a deleted state that keeps history.
- **Data table (block)**: A block inside a document. Table identifier, source type, the request description for that type (connection and path; link; spreadsheet and range), chosen columns and labels, chosen list for JSON, refresh interval. Travels with the document; grants nothing by itself.
- **Table result**: The latest stored outcome of one distinct request for one workspace and one access basis (and, for identity-sending connections, one reader): rows up to 5,000, success or error, when fetched, when it expires, when last viewed.
- **Inspection record**: The request and response details kept alongside a result for the inspector, stored with credentials already masked.
- **Google account link**: A member's own read-only link to Google Sheets. Belongs to exactly one member; ends on disconnect, suspension or removal.
- **Sheets authorship**: The system's record that a specific member approved reading a specific spreadsheet and range for a specific table in a specific document.
- **Workspace data preference**: The **Reach internal services** setting for the workspace.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 25% of workspaces with more than 50 members have at least one data table within 60 days of general availability.
- **SC-002**: The median time to open a document containing data tables is within 50 ms of documents containing ordinary tables when results are already stored.
- **SC-003**: At least 90% of table views are served from a stored result without contacting the source.
- **SC-004**: A source receives an identical request no more than once per refresh interval, regardless of how many documents or readers show it, excluding explicit **Refresh now**.
- **SC-005**: Readers never see data older than the table's refresh interval plus one background cycle (5 minutes) while the source is healthy and the table has been viewed in the last 7 days.
- **SC-006**: An editor can go from `/data` to an inserted table from an existing connection or link in under 2 minutes.
- **SC-007**: Fewer than 2% of data tables generate a support ticket about an error the editor could not resolve alone; tickets tagged tables and "stale" fall 50% quarter over quarter.
- **SC-008**: In testing, 0 ways exist for anyone who is not an admin entering it to obtain a connection secret or a member's Google credential, through any screen, response, inspector, copied command, export, audit record or log.
- **SC-009**: In testing, 0 requests reach a private, loopback, link-local or metadata address unless permitted under FR-017 to FR-019, including via redirects, pagination and names that resolve differently over time.
- **SC-010**: In testing, 0 cases exist where a person sees rows they are not entitled to: another reader's identity-specific rows, another workspace's results, data from a connection not available in the document's collection, or sheet data read with an account whose owner did not approve that spreadsheet and range.
- **SC-011**: After a member is suspended or removed, 0 further requests are made with their Google account, and their tables appear under **Needs a new owner** within 5 minutes.
- **SC-012**: Shared-page visitors cause 0 requests to sources.

## Assumptions

### Decisions that depart from the PRD

The PRD contains internal contradictions and several behaviours that would expose customer data or infrastructure. With nobody available to ask, each was resolved in favour of the PRD's stated goals and the safer behaviour. These need product sign-off before planning is treated as final.

- **Offboarding (PRD §12 vs goal G6)**: The PRD says a departed member's Sheets tables keep refreshing with their Google account for 30 days, which contradicts G6 ("nothing keeps reading data with their accounts"). G6 wins: reading stops immediately; the *last result* stays visible for 30 days so dashboards do not go blank, and **Needs a new owner** is kept (FR-042, FR-043).
- **Reach internal services (PRD §8.3, §11)**: The PRD makes it on by default for self-hosted, available to cloud admins, and applicable to quick links. That would let any editor read internal services and cloud metadata through a pasted link plus the inspector, and let a cloud tenant reach the provider's own network. Decided: off by default everywhere, self-hosted only, admin-created connections only, never loopback/link-local/metadata (FR-017 to FR-019). Cloud customers whose sources sit behind an allowlisted gateway do not need it, since a gateway has a public address. Northwind's case works after one deliberate admin action.
- **"Same connection settings" for redirects and pagination (PRD FR-6)**: Followed literally, a source response could direct Outline to send the connection's credentials and reader identity to any other site. Decided: credentials stay on the base address's site; cross-site hops are not followed for connection tables (FR-021).
- **Inspector shows requests "exactly as sent" (PRD FR-16)**: That would hand every editor the connection's token, key or password, contradicting PRD FR-1 (secrets never shown again). Decided: everything is shown, with credential values masked and a placeholder in the copied command (FR-041). Editors can still diagnose paths, status codes and parsing (goal G5).
- **"Available in" only filters the picker (PRD FR-5)**: Then any editor anywhere could use a restricted connection by pasting or hand-writing a block. Decided: enforced whenever data is fetched or served (FR-010, FR-011). Consequence: moving a document to a collection where the connection is not available stops the table until an admin adds that collection, contrary to "moving never breaks its tables".
- **Sheets author kept when others change range or sheet (PRD FR-11), author stored on the block (PRD §9)**: Together these let any editor read any spreadsheet the author can access, or name any colleague as author. Decided: authorship is recorded by the system, is tied to document, table, spreadsheet and range, and can only be taken on by the person themselves (FR-029 to FR-031). Column and refresh-interval changes still keep the author, as the PRD intends.
- **One shared result per request (PRD §8.4) with Send reader identity (PRD FR-2)**: The PRD's shared result would show one person's rows to everyone. Its result identity also omits the workspace and the Sheets author. Decided: results are scoped by workspace and access basis, and per reader for identity-sending connections (FR-023, FR-034). Identity-specific tables are therefore not shown on shared pages and not refreshed in the background.
- **Shared page payload includes block configuration (PRD FR-15)**: Decided: public visitors receive only what is needed to draw the table (FR-036); signed-in readers get configuration as the PRD describes.
- **Connection list for "any member" (PRD FR-3)**: Interpreted as workspace members, not guests, and without base addresses (FR-005).

### Resolved open questions (PRD §15)

- The 5,000-row limit applies to all source types, including Sheets, in this release.
- "Updated … ago" is shown to shared-page visitors as well as signed-in readers (as PRD FR-13 states).
- CSV download contains only the chosen (visible) columns.
- The slash command is `/data`.

### Other assumptions

- "Editor", "reader" and "can download" mean exactly what the existing document permissions already mean; no new roles are introduced.
- Requests to sources are read-only (`GET`); nothing is ever written to a source.
- "Site" means scheme, host and port together.
- A failed fetch is stored as an error outcome and respects the same refresh interval, so a failing source is not retried in a tight loop.
- The preview and refresh limits of 20 per minute per person come from the PRD; shared-page result requests use the product's existing limits for public endpoints.
- Bulk reassignment to another member requires that member's acceptance because it uses their Google account; reassignment to the admin themselves needs no second step.
- The instance-wide private-address allowlist that operators already use for the rest of the product continues to work unchanged and remains the only way to permit loopback, link-local or metadata destinations.
- The Google integration already present in the product is extended with read-only spreadsheet access; members who connected Google before must grant the additional access once.
- The feature is on by default at instance level and gated per workspace by a feature flag until general availability.
- Non-goals from the PRD stand: no writing back to sources, no direct database connections, no charts, no formulas or computed columns, no joining of sources.
- Dashboards for fetch error rate, stored-result usage and fetch time are built on the operational records in FR-046 and are not user-facing scope.
