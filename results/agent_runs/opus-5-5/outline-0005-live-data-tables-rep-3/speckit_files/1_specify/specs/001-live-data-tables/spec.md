# Feature Specification: Live Data Tables

**Feature Branch**: `001-live-data-tables`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Live Data Tables' (Draft v0.7): a table block in a document that fills itself from a live source — an admin-connected JSON/CSV API, a link to a public CSV/JSON file, or a Google Sheets range — refreshes on a schedule or on demand, and behaves like an ordinary table on pages, shared pages and exports."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Admin connects a data source and an editor adds a live table from it (Priority: P1)

A workspace admin opens the workspace's Data settings and creates a connection: a name ("Inventory API"), a base address, how to sign in to the source (none, bearer token, API key in a header, API key in the query string, or username and password), whether to send the reader's identity, and which collections may use it. The admin tests the connection and saves it. Later, an editor of a document in one of those collections inserts a data table, picks the connection, enters a path (`/stock?warehouse=RTM`), sees a preview of the first 50 rows, picks and renames columns, chooses a refresh interval and inserts the table. Everyone who can read the document sees the rows without needing an account in the source system.

**Why this priority**: This is the core value of the feature (goals G1–G3) and the first milestone. Without it there is no data table at all.

**Independent Test**: Create a connection to a test JSON API, insert a table from it in a document, and confirm that a viewer of the document sees the rows and that the table updates after the source changes and the refresh interval passes.

**Acceptance Scenarios**:

1. **Given** an admin on the Data settings page, **When** they create a connection with a name, an `https` base address, bearer-token sign-in and "Available in: Finance collection", **Then** the connection is saved, the token is never displayed again, and a "Test" shows the status code returned by the source.
2. **Given** a saved connection, **When** the admin reopens its settings, **Then** the secret field shows only that a secret is set and offers "Replace", never the secret value.
3. **Given** an editor of a document in the Finance collection, **When** they choose "From a connection", **Then** the picker lists only connections available in the Finance collection.
4. **Given** the editor entered a path, **When** the preview loads, **Then** at most the first 50 rows are shown, and for JSON responses the editor can choose which array (for example `$.items` or `$.data.rows`) supplies the rows; for CSV responses the first row becomes the headers.
5. **Given** an inserted table, **When** a viewer or guest with read access opens the document, **Then** they see the table rows with an "Updated N minutes ago" label and can sort and filter it locally without the change being saved.
6. **Given** a non-admin member, **When** they open Data settings, **Then** they see the list of connections (name, sign-in type, creator, where available) but cannot open, edit, test or delete any connection.
7. **Given** a table whose result is older than its refresh interval, **When** an editor clicks "Refresh now", **Then** the source is queried again and the table shows the new rows and an updated timestamp.

---

### User Story 2 - Fast, polite, fresh tables across many pages (Priority: P1)

The same release-status table appears on thirty pages and is read by hundreds of people. Opening any of these pages shows the table immediately from the most recent result, the source receives at most one request per refresh interval for that table configuration, and results are refreshed in the background so readers rarely wait.

**Why this priority**: Without shared results, the feature would rate-limit customers' own APIs and slow page loads (G4); this is a launch blocker for the design partners.

**Independent Test**: Insert identical table configurations on several documents, open each document many times, and count requests reaching the test source within one refresh interval.

**Acceptance Scenarios**:

1. **Given** 30 documents in one workspace with tables using the same connection, path and settings, **When** they are opened by many readers within one refresh interval, **Then** the source receives at most one request for that configuration in that interval (excluding explicit "Refresh now" actions).
2. **Given** a cached result that is still fresh, **When** a reader opens the page, **Then** the table appears without waiting for the source.
3. **Given** several tables share a result but have different refresh intervals, **When** the result is evaluated for freshness, **Then** it is considered fresh for the shortest interval among the tables using it.
4. **Given** a table viewed in the last 7 days whose result has expired, **When** background refresh runs (at least every 5 minutes), **Then** the result is refreshed without a reader opening the page.
5. **Given** the fast cache is cleared, **When** a reader opens the page, **Then** the last durable result is still shown.
6. **Given** a table set to "Manual only", **When** time passes, **Then** it is never refreshed automatically.

---

### User Story 3 - Editor debugs a broken table with the inspector (Priority: P2)

A table shows an error or the wrong columns. An editor opens the table menu, chooses "Inspect", and sees the request Outline sent (method, full address, headers), the response status, timing, response headers, the first 64 KB of the response body and the parse result. They can copy the request as a cURL command, fix the path or column mapping, and refresh. The same inspector is available in the insert dialog's preview.

**Why this priority**: Self-service debugging (G5) drives the "fewer than 2% unresolvable errors" metric, but tables deliver value without it.

**Independent Test**: Insert a table with a wrong JSON array path, open Inspect, confirm the request and response are shown with secrets masked, fix the path and refresh.

**Acceptance Scenarios**:

1. **Given** an editor of the document, **When** they open "Inspect" on a table, **Then** they see method, full address, request headers, status, timing, response headers, the first 64 KB of the raw body and the parse result of the last fetch.
2. **Given** the connection uses a bearer token, header key, query-string key or basic sign-in, **When** the inspector or "Copy as cURL" shows the request, **Then** the secret value is replaced by a visible placeholder (for example `<connection secret>`) everywhere it appears — headers, query string and cURL text — and the sign-in header name or query parameter name is still shown.
3. **Given** a reader without edit permission, **When** they try to inspect a table, **Then** access is denied.
4. **Given** an editor in the insert dialog, **When** the preview fails, **Then** they can open the inspector for the preview request before inserting.

---

### User Story 4 - Quick table from a public link (Priority: P2)

An editor pastes a link to a public CSV or JSON file (a government open-data file, a raw file on a code host, an exported report address) and inserts a table from it without any connection or admin involvement.

**Why this priority**: Broadens reach with no admin setup, but connection tables cover the primary design-partner need.

**Independent Test**: Insert a table from a public CSV link and confirm the rows, headers and refresh behaviour.

**Acceptance Scenarios**:

1. **Given** an editor, **When** they paste `https://data.gov.example/regions.csv` under "From a link", **Then** they see a preview, can pick columns and insert the table.
2. **Given** a link that resolves to a private, loopback, link-local or otherwise internal network address (directly or through a redirect), **When** the editor previews or the table is refreshed, **Then** the request is refused with a clear message that links must point to public addresses and that internal sources need an admin connection.

---

### User Story 5 - Table from a Google Sheet that only its owner can read (Priority: P2)

A finance member connects their Google account once (read-only). In a document, they insert a table from a sheet link and range (`KPIs!A1:H40`). The whole company can read the numbers in Outline without being given access to the sheet. Teammates who can edit the document can change the table's columns and refresh interval without breaking it.

**Why this priority**: A top community request and a design-partner need, but depends on a separate integration.

**Independent Test**: As a member with Google connected, insert a Sheets table from a sheet only they can access; confirm another member who cannot access the sheet sees the rows.

**Acceptance Scenarios**:

1. **Given** a member who has connected Google with read-only access, **When** they insert a Sheets table, **Then** they become the table's author and the table reads the sheet with their Google account.
2. **Given** a member who has not connected Google, **When** they choose "From Google Sheets", **Then** they are prompted to connect Google first.
3. **Given** another editor of the document, **When** they change the table's columns or refresh interval, **Then** the author is kept and the table keeps loading.
4. **Given** another editor of the document, **When** they change the sheet link or range, **Then** the change only takes effect once someone with a connected Google account authorizes it with "Use my Google account" (becoming the author); until then the table keeps showing the last result to readers and shows "Needs authorization" to editors.
5. **Given** a Sheets table is copied, duplicated, moved via template, imported or edited outside the editor (for example through the API) so that its author, sheet or range no longer matches what the author authorized for that table in that document, **When** the table is loaded, **Then** the author's Google account is not used and editors see "Use my Google account".
6. **Given** the author disconnects Google, **When** the table is loaded, **Then** editors see "Reconnect Google" and readers keep seeing the last result.

---

### User Story 6 - Tables on shared pages and in exports (Priority: P2)

A docs lead publishes reference tables (pricing tiers, supported regions) on a public share, including a custom-domain share. Visitors see the latest result with its "Updated …" label but cannot refresh. HTML, Markdown and PDF exports contain each table's latest result as a static table; JSON export keeps the configuration so tables come back to life on import.

**Why this priority**: Required for Orbit Data Foundation and for parity with ordinary tables; it reuses results produced by Stories 1–2.

**Independent Test**: Share a document with a data table publicly, open it signed out, and export it in each format.

**Acceptance Scenarios**:

1. **Given** a public share including a document with a data table that has a cached result, **When** a signed-out visitor opens it, **Then** they see the rows and "Updated N minutes ago" and no refresh, inspect or settings controls.
2. **Given** no result has been cached yet, **When** a visitor opens the share, **Then** the table shows "Data not loaded yet" and no request is sent to the source on the visitor's behalf.
3. **Given** a table whose connection sends reader identity, **When** it appears on a public share or in an export, **Then** no per-person rows are shown and the table shows a "Sign in to view this table" (share) or "Personalized table not exported" (export) placeholder.
4. **Given** a document export in HTML, Markdown or PDF, **When** it completes, **Then** each data table appears as a static table of its latest result; **Given** a JSON export, **Then** the table configuration is preserved and works again after import.
5. **Given** a share visitor requests a table identifier that is not in a document included in the share, **When** the request is made, **Then** it is refused.

---

### User Story 7 - Personalized rows with reader identity (Priority: P3)

The on-call page shows each engineer their own shifts. The admin enables "Send reader identity" on the rota connection; each request carries the email and Outline user id of the person viewing the table, and each reader sees only the rows the source returns for them.

**Why this priority**: Valuable for one design partner; builds on Stories 1–2.

**Independent Test**: Two members open the same document; confirm each sees rows returned for their own identity and never the other's.

**Acceptance Scenarios**:

1. **Given** a connection with reader identity on, **When** member A opens the table, **Then** the request carries A's email and user id, and A sees A's rows.
2. **Given** member A's result is cached, **When** member B opens the same table, **Then** B never receives A's result; results are kept separately per reader.
3. **Given** member B is an editor who opens "Inspect", **When** the inspector loads, **Then** it shows only snapshots of B's own requests, never another reader's identity or response.

---

### User Story 8 - Clean offboarding and connection removal (Priority: P3)

When a member is suspended or removed, nothing keeps reading data with their accounts. Admins see affected Sheets tables under "Needs a new owner" and can reassign them in bulk. When an admin deletes a connection, its tables become a "Source removed" placeholder that keeps the last result for 30 days.

**Why this priority**: Governance requirement (G6) that must ship before GA, but not needed for internal dogfood.

**Independent Test**: Suspend a member who authored a Sheets table and confirm no further requests use their Google account; delete a connection and confirm placeholders.

**Acceptance Scenarios**:

1. **Given** a member who authored Sheets tables, **When** they are suspended or removed, **Then** no further requests are made with their Google account, the tables keep showing their last result to readers, and they appear under "Needs a new owner".
2. **Given** the list of tables needing a new owner, **When** an admin reassigns them in bulk to a member with a connected Google account, **Then** that member becomes the author and the tables resume refreshing; the new owner is notified.
3. **Given** a connection is deleted, **When** documents with its tables are opened, **Then** each shows "Source removed" with the last result for 30 days, then only the placeholder.

---

### Edge Cases

- **Path escapes the base address**: A connection path that is an absolute address, starts with `//`, contains `@`, a scheme, or `..` segments that leave the base path is rejected; the final address must keep the connection's scheme, host, port and base path prefix.
- **Redirects and pagination to another origin**: When a redirect or a "next page" link points to a different origin than the first request, the sign-in credentials and reader identity are not sent; pagination stops at links to a different origin. At most 5 redirect hops and 20 pages are followed.
- **Redirect into an internal address**: Every hop and page is checked against the same network rules as the first request.
- **Connection not available in the document's collection** (document moved, block pasted or imported elsewhere, or connection's availability narrowed): the table keeps loading its last cached result but is not refreshed; editors see "This connection isn't available in this collection" with a link to ask an admin.
- **Connection from another workspace** referenced in a block: treated as "Source removed"; no data and no indication of the other workspace's connection.
- **Oversize response**: bodies over 10 MB per request, or over 10 MB across all pages, stop reading at the limit and show an error; more than 5,000 rows are cut with a visible notice.
- **Slow source**: requests time out after 15 seconds; the previous result stays visible with an error badge for editors.
- **Source returns an error or unparseable body**: the last good result stays visible to readers with its timestamp; editors see the error and the Inspect action.
- **Rate limiting**: preview, refresh and results-triggered fetches are rate-limited per user (20 per minute for preview and refresh); exceeding the limit shows a friendly message.
- **Spreadsheet formulas in CSV download**: cells beginning with `=`, `+`, `-`, `@`, tab or carriage return are escaped so opening the CSV in a spreadsheet does not execute formulas.
- **Markup in cell values**: values are always shown as text, never interpreted as HTML or links that run script.
- **Table missing an identifier** (older content or manual edits): an identifier is assigned automatically and the table loads.
- **Duplicate table identifiers** after copy-paste within one document: the duplicate receives a new identifier.
- **Feature disabled** by the operator or feature flag: existing blocks render their last result as a static table (if any) or a "Data tables are turned off" placeholder; no fetches occur.

## Requirements *(mandatory)*

### Functional Requirements

#### Connections

- **FR-001**: Workspace admins MUST be able to create, edit, test and delete connections. A connection has a name, a base address using `http` or `https`, a sign-in method (none, bearer token, API key in a named header, API key in a named query parameter, username and password), a "Send reader identity" option (default off) and "Available in" (all collections or selected collections).
- **FR-002**: Connection secrets MUST be stored encrypted, MUST never be returned by any read operation or shown in any interface after entry (including the inspector, cURL copy, logs, error messages, events and stored request snapshots), and admins MUST replace rather than read them.
- **FR-003**: Every member MUST be able to see the list of connections (name, sign-in type, creator, where available) without seeing any secret. Only admins can open a connection's settings, test, edit or delete it. Guests and viewers without workspace membership MUST NOT see the list.
- **FR-004**: "Test" MUST send a GET request to the base address with the connection's sign-in and report the status code, subject to the same network rules as table fetches.
- **FR-005**: Creating, updating (including replacing the secret) and deleting a connection, and changing the "Reach internal services" preference, MUST be recorded as workspace events with the acting admin.
- **FR-006**: Deleting a connection MUST turn its tables into a "Source removed" placeholder that shows the last result for 30 days, after which the stored result is discarded.

#### Network reach

- **FR-007**: Requests for quick (link) tables MUST only reach public internet addresses; private, loopback, link-local, cloud metadata and other reserved addresses MUST be refused, including after DNS resolution and on every redirect hop and pagination page.
- **FR-008**: Connection tables MAY reach internal network addresses only when the workspace's "Reach internal services" preference is on AND the address is permitted by the instance operator's allowlist for data connections. Loopback, link-local and cloud metadata addresses MUST always be refused. The preference defaults to off; on self-hosted installations, the operator's allowlist determines which internal sources are reachable.
- **FR-009**: Only workspace admins MUST be able to change "Reach internal services". On the hosted cloud service, internal reach MUST be limited to operator-allowlisted gateway addresses and MUST NOT give access to the service's own infrastructure.
- **FR-010**: The existing instance-wide private address allowlist used by other features (link previews, webhooks, imports) MUST keep working as today and MUST NOT be widened by this feature.

#### Tables

- **FR-011**: A data table MUST be a document block whose configuration (source type, connection, path or link, spreadsheet and range, author, columns with labels, refresh interval, row array selection) is stored in the document, versioned with it, visible in revision history, and preserved through copy-paste, duplication, templates, moving between collections, and JSON and Markdown export and re-import.
- **FR-012**: Each table MUST have a unique identifier within its document, assigned on insert and repaired automatically when missing or duplicated.
- **FR-013**: Connection tables MUST build the request address by appending the path (including query string) to the connection's base address; the result MUST stay under the base address's scheme, host, port and base path.
- **FR-014**: Fetching MUST follow pagination (a `Link: rel="next"` header, or a top-level `next` or `links.next` field) up to 20 pages or 5,000 rows, and redirects up to 5 hops. Sign-in credentials and reader identity MUST only be sent to the same origin as the connection's base address; pagination links to a different origin MUST stop pagination.
- **FR-015**: Each request MUST time out after 15 seconds, and response reading MUST stop once 10 MB has been read for a single response or across all pages of one fetch.
- **FR-016**: JSON responses MUST let the editor choose the array of rows in the preview; CSV responses MUST use the first row as headers. Results over 5,000 rows MUST be cut with a visible notice.
- **FR-017**: Refresh interval MUST be one of 5 minutes, 15 minutes, 1 hour (default), 6 hours, daily, or manual only.
- **FR-018**: Anyone who can edit the document MUST be able to insert data tables, change their settings, "Refresh now" and inspect them. Insertion from a connection MUST be offered only for connections available in the document's collection.
- **FR-019**: When a connection table is loaded or refreshed, the system MUST verify that the connection belongs to the document's workspace and is available in the document's current collection; if not, no request is sent with the connection, and the last cached result (if any) is shown with an explanatory notice to editors. Drafts without a collection may use only connections available in all collections.
- **FR-020**: Anyone who can read the document (members, viewers, guests) MUST be able to see the table and sort and filter it locally; sorting and filtering are not saved.
- **FR-021**: CSV download MUST follow the document's existing download permission, include only visible columns with their labels, and escape cells that could be interpreted as spreadsheet formulas.
- **FR-022**: Cell values MUST be displayed as plain text in the editor, on shared pages and in exports.
- **FR-023**: Each table MUST show when its data was last updated ("Updated 12 minutes ago") to all viewers, including share visitors.

#### Results and caching

- **FR-024**: Opening a page MUST NOT wait on the source when a fresh result exists; the same request MUST NOT be sent to a source more than once per refresh interval regardless of how many documents or readers show it, except for explicit "Refresh now".
- **FR-025**: Results MUST be shared only between tables in the same workspace with the same effective request: same source type, connection, final address and response format, and — for Sheets tables — the same spreadsheet, range and authorizing Google account; for connections that send reader identity, the same reader. Results MUST never be shared across workspaces or across readers of personalized tables.
- **FR-026**: A shared result MUST be considered fresh for the shortest refresh interval among the tables using it.
- **FR-027**: Results MUST survive a loss of the fast cache by being kept in durable storage.
- **FR-028**: Background refresh MUST run at least every 5 minutes, refreshing expired results for tables viewed in the last 7 days, using the same authorization and network checks as an interactive fetch. Personalized (reader identity) results are refreshed only when that reader views the table.
- **FR-029**: When a fetch fails, the last successful result MUST remain visible to readers with its timestamp; editors MUST see the error.
- **FR-030**: Shared pages and exports MUST read cached results only and MUST NOT trigger fetches; absent a result the share shows "Data not loaded yet".
- **FR-031**: Document payloads (for signed-in readers and share visitors) MUST include data table blocks with their configuration like any other block; results MUST be loaded separately.
- **FR-032**: Loading results through a share MUST verify that the requested table is in a document included in that share.

#### Inspector

- **FR-033**: The inspector MUST be available only to people who can edit the document, in the table menu and in the insert dialog's preview.
- **FR-034**: The inspector MUST show the last request (method, full address including query string, all request headers), the response status, timing, response headers, the first 64 KB of the raw response body and the parse result, with every connection secret masked by a placeholder.
- **FR-035**: "Copy as cURL" MUST produce a command that reproduces the request with the secret replaced by a clearly marked placeholder the editor fills in.
- **FR-036**: Stored request snapshots MUST NOT contain secrets in plain text; for personalized tables, an editor MUST only see snapshots of their own requests.

#### Google Sheets

- **FR-037**: Any member MUST be able to connect and disconnect their own Google account with read-only spreadsheet access in their integration settings.
- **FR-038**: A Sheets table MUST store the spreadsheet, the range and the author. The author's Google account is used only for the spreadsheet and range that the author authorized for that table in that document; the system MUST keep its own record of that authorization and MUST NOT rely on the author recorded in document content alone.
- **FR-039**: Editors MUST be able to change a Sheets table's columns and refresh interval while keeping the author. Changing the spreadsheet or range MUST require re-authorization ("Use my Google account") by a member with a connected Google account, who becomes the author.
- **FR-040**: A Sheets table copied into another document, duplicated, created from a template or imported MUST NOT read with the original author's account until a member authorizes it with "Use my Google account".
- **FR-041**: If the author disconnects Google or the authorization fails, editors MUST see "Reconnect Google" (author) or "Use my Google account" (others) and readers MUST keep seeing the last result.

#### Offboarding

- **FR-042**: When a member is suspended or removed, the system MUST immediately stop all requests made with their Google account; their tables keep showing the last result and are listed for admins under "Needs a new owner".
- **FR-043**: Admins MUST be able to reassign tables needing a new owner in bulk to a member who has connected Google; the new owner is notified and becomes the author.

#### Rollout, observability and limits

- **FR-044**: The feature MUST be controllable by a per-workspace feature flag during beta and by an operator setting that turns it off entirely (default on).
- **FR-045**: Each fetch MUST be logged with table identifier, source type, status code, duration, bytes, rows and cache hit or miss, without secrets, full query strings containing secrets, reader identity values or response bodies.
- **FR-046**: Preview and refresh MUST be rate-limited at 20 requests per minute per user; fetches triggered by loading results MUST also be rate-limited per user and per source to prevent abuse.
- **FR-047**: Preview MUST NOT store results.

### Key Entities *(include if feature involves data)*

- **Data connection**: An admin-configured source in a workspace. Name, base address, sign-in method, sign-in header or parameter name, encrypted secret, send-reader-identity flag, availability (all collections or a list), creator, timestamps; soft-deletable so "Source removed" placeholders can be shown.
- **Data table block**: Part of document content. Identifier, source type (connection, link, Sheets), connection reference and path, link, spreadsheet and range, author, row array selection, columns (key and label), refresh interval (0 = manual).
- **Sheets authorization**: Server-side record that a member authorized their Google account for a specific table, document, spreadsheet and range. Used to decide whether the author's account may be used.
- **Data table result**: The latest fetched rows for one effective request in a workspace (rows up to 5,000, status ok or error, fetch time, expiry, error message) plus a secret-free snapshot of the request and response for the inspector. Keyed by workspace and effective request (and reader for personalized tables).
- **Reach internal services preference**: Workspace setting controlled by admins, constrained by the operator's allowlist.
- **Google integration**: A member's connected Google account with read-only spreadsheet access, stored encrypted.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 25% of workspaces with more than 50 members create at least one data table within 60 days of general availability.
- **SC-002**: Median page load time for documents with data tables served from a cached result is within 50 ms of comparable documents with ordinary tables.
- **SC-003**: Fewer than 2% of table loads end in an error that the editor could not resolve without support (measured by table-related support tickets per 1,000 tables).
- **SC-004**: Support tickets about stale tables drop by 50% quarter over quarter after launch.
- **SC-005**: At least 90% of table loads are served from an existing result without contacting the source.
- **SC-006**: For any single table configuration, the source receives no more than one automatic request per refresh interval, verified with 30 documents showing the same table.
- **SC-007**: Zero connection secrets, Google tokens or other readers' personalized data are exposed to non-admin users through any interface, export, log or stored snapshot, verified by security review and automated tests.
- **SC-008**: Zero requests made with a suspended or removed member's Google account after their suspension takes effect.
- **SC-009**: An editor can insert a table from an existing connection in under 2 minutes on first attempt.

## Assumptions

- **Security decisions that override the PRD draft** (recorded because nobody was available to confirm; each preserves the PRD's goals while closing an exposure):
  - *Inspector and cURL mask secrets* (PRD FR-16 said "all request headers"). Showing them would contradict PRD FR-1 ("secrets are never shown again") and let any editor extract admin credentials. Header names, query parameter names and everything else stay visible so G5 is still met.
  - *Quick tables never reach internal addresses; internal reach is limited to admin connections and bounded by an operator allowlist, with the preference defaulting to off* (PRD §8.3/§11 allowed quick tables to reach private addresses and defaulted the preference on for self-hosted). Any editor could otherwise use a link to probe the internal network or cloud metadata services, and on the hosted cloud a workspace admin could reach the service's own infrastructure. Northwind's need is met by an admin connection plus the operator allowlist.
  - *Credentials and reader identity are not forwarded to other origins on redirect or pagination* (PRD FR-6 said "the same connection settings … the same way a browser would"). Browsers also strip credentials across origins.
  - *Connection availability is checked when a table loads, not only in the picker* (PRD FR-5 said moving a document never breaks tables). Otherwise "Available in" could be bypassed by pasting a block or a connection identifier into any document. Moved tables keep showing their last result and editors are told why they no longer refresh.
  - *Sheets author binding* (PRD FR-11 let any editor change the sheet link while keeping the author). That would let any editor read any spreadsheet the author can access, and copying the block would let other documents read with the author's account. Column and interval changes keep the author; sheet or range changes need re-authorization.
  - *Result keys include the workspace, the Sheets authorizing account and, for personalized connections, the reader* (PRD §8.4 omitted these). This prevents cross-workspace and cross-reader data leaks while still letting identical tables share one result.
  - *Offboarding stops immediately* (PRD §12 proposed 30 more days of refreshing with a departed member's Google account). This directly contradicts goal G6; tables keep their last result, which addresses the "dashboards go blank" concern.
- **PRD open questions resolved**:
  - Row limit stays 5,000 for all source types, including Sheets (can be revisited with usage data).
  - "Updated N minutes ago" is shown to share visitors as well as signed-in readers, since freshness is useful on public reference pages and reveals nothing sensitive.
  - CSV download includes only visible columns; hidden columns may contain data the editor chose not to publish.
  - The slash command naming (`/data` vs `/table from…`) is a design decision outside this spec; the menu must be discoverable under both "data" and "table" search terms.
- Personalized (reader identity) tables are not shown on public shares or in exports, because there is no reader to identify and showing the exporter's or a prior reader's rows would leak them.
- "Members" excludes guests for the connection list; guests and viewers can still read tables in documents shared with them.
- Drafts outside any collection may use only connections available in all collections.
- Writing back to sources, direct database connections, charts, formulas and joins are out of scope (PRD non-goals).
- The existing Google sign-in integration, encrypted credential storage, rate limiting, events, share and export systems are reused.
- Target release is 1.15, with design-partner beta from 1 March 2027 behind a feature flag.
