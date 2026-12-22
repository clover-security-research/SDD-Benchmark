# Feature Specification: Live Data Tables

**Feature Branch**: `001-live-data-tables`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document 'PRD: Live Data Tables' (Draft v0.7, 7 December 2026, target release 1.15): tables in a document that fill themselves from a live source — an admin-configured JSON/CSV API connection, a link to a public CSV or JSON file, or a Google Sheets range — refresh on a schedule or on demand, and appear on shared pages and in exports."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Admin connects a source and an editor adds a live table from it (Priority: P1)

A workspace admin opens Settings → Data, creates a connection ("Inventory API") with a name, base address, a sign-in method and the collections it is available in, tests it and saves it. An editor of a document in one of those collections types `/data`, picks **From a connection**, chooses the connection, enters a path (`/stock?warehouse=RTM`), sees a preview of the first 50 rows, picks and renames columns, sets the refresh interval and inserts the table. Everyone who can read the document sees the table, with an "Updated N minutes ago" label, without an account in the source system.

**Why this priority**: This is the core of the feature (goals G1–G3) and the first milestone. Without it there is no data table at all.

**Independent Test**: Create a connection to a test JSON endpoint, insert a table in a document in an allowed collection, then open the document as a viewer and confirm the rows appear and match the source.

**Acceptance Scenarios**:

1. **Given** an admin on Settings → Data, **When** they create a connection with a name, an `https` base address, bearer-token sign-in and "Available in: all collections" and click **Test**, **Then** the response status of a request to the base address is shown, and after saving, the connection appears in the list without its secret.
2. **Given** a saved connection, **When** the admin reopens it, **Then** the secret is never displayed; the admin can only replace it.
3. **Given** a connection available only in collection "Ops", **When** an editor opens the `/data` picker in a document in "Ops", **Then** the connection is listed; **When** they do so in a document in "Marketing", **Then** it is not listed.
4. **Given** an editor in the insert dialog, **When** they enter a path that returns JSON with rows under `data.rows`, **Then** they can choose that array, see up to 50 preview rows, pick and rename columns and insert the table.
5. **Given** an inserted table, **When** a viewer or guest opens the document, **Then** they see the table with the chosen columns and headers and an "Updated N minutes ago" label, can sort and filter it client-side, and the sort is not saved.
6. **Given** a non-admin member, **When** they open Settings → Data, **Then** they see the connection list (name, type, creator, where available) but cannot open, edit, test or delete a connection.

---

### User Story 2 - Tables stay fresh without hammering the source (Priority: P1)

Each table has a refresh interval (5 minutes, 15 minutes, 1 hour by default, 6 hours, daily, or manual only). Opening a page shows the most recent stored result immediately; stale results are refreshed in the background. The same request to a source is made at most once per refresh interval no matter how many documents or readers show it. Editors can **Refresh now**.

**Why this priority**: Freshness (G1) and politeness to sources (G4) are what make the table better than a pasted one, and the Kestrel "thirty pages" case is a launch blocker for design partners.

**Independent Test**: Place the same table configuration in 30 documents, open all of them repeatedly within an hour, and confirm the source received exactly one request; then wait past the interval and confirm one more.

**Acceptance Scenarios**:

1. **Given** a table with a stored result younger than its refresh interval, **When** anyone opens the document, **Then** the stored result is shown without contacting the source.
2. **Given** 30 documents whose tables produce an identical request in the same workspace, **When** they are opened by many readers within one interval, **Then** the source receives at most one request per interval.
3. **Given** two tables sharing a result with intervals of 15 minutes and 1 hour, **Then** the shared result is treated as fresh for 15 minutes.
4. **Given** an editor, **When** they choose **Refresh now**, **Then** the table is fetched from the source immediately and the "Updated" label resets; **Given** a reader without edit rights, **Then** no **Refresh now** action is available.
5. **Given** a table set to manual only, **Then** it is never refreshed in the background and only changes when an editor refreshes it.
6. **Given** a table whose result has expired and that has been viewed in the last 7 days, **Then** it is refreshed in the background so the next reader does not wait on the source.

---

### User Story 3 - Editor debugs a broken table with the inspector (Priority: P2)

When a table fails or looks wrong, an editor opens the table menu → **Inspect** and sees the request Outline sent (method, full address, headers), the response status, timing, response headers, the first 64 KB of the response body and the parse result, and can **Copy as cURL**. The same inspector is available in the insert dialog preview.

**Why this priority**: Goal G5 and the support-ticket metric depend on it, but tables are usable without it.

**Independent Test**: Insert a table with a wrong path, open Inspect, confirm the 404 status and body are shown, fix the path and refresh.

**Acceptance Scenarios**:

1. **Given** a table that returned a 404, **When** an editor opens Inspect, **Then** they see method, full address, request headers, status 404, timing, response headers, the first 64 KB of the body and the parse error.
2. **Given** a connection that signs in with a bearer token, header key, query-string key or username and password, **When** an editor opens Inspect or copies as cURL, **Then** every credential value is replaced with a redaction marker (for example `[redacted]`) in headers, address and the cURL command, and the names of the credential header or parameter remain visible.
3. **Given** a reader without edit rights or a shared-page visitor, **Then** the inspector is not available and the inspect request is refused.
4. **Given** the insert dialog preview, **When** the editor opens the inspector, **Then** the same information is shown for the preview request, with the same redaction.

---

### User Story 4 - Quick table from a public link (Priority: P2)

An editor pastes a link to a public CSV or JSON file after `/data` → **From a link**, previews it, picks columns and inserts it. No admin or connection is needed.

**Why this priority**: Widens adoption (Orbit's reference tables) with low setup cost, but is secondary to connections.

**Independent Test**: Insert a table from a public CSV address and confirm the first row becomes headers and the rows render.

**Acceptance Scenarios**:

1. **Given** a link to a public CSV file, **When** the editor previews it, **Then** the first row is used as headers and the rows are shown.
2. **Given** a link whose host resolves to a private, loopback, link-local or otherwise internal address, **When** the editor previews or inserts it, **Then** the request is refused with a clear message that links must point to public addresses, regardless of the workspace's **Reach internal services** preference.
3. **Given** a public link that redirects to an internal address, **Then** the redirect is not followed and the table shows an error.

---

### User Story 5 - Google Sheets table readable by the whole company (Priority: P2)

A member connects their Google account once (read-only) under Settings → Integrations → Google Sheets. In a document they choose **From Google Sheets**, paste a sheet link and a range (`KPIs!A1:H40`) and insert the table. The sheet is read with that member's (the table author's) Google account, so readers do not need access to the sheet.

**Why this priority**: Strong demand (Brightline) but depends on the core table block from Story 1.

**Independent Test**: As a member with sheet access, insert a Sheets table; as a viewer without sheet access, open the document and see the rows.

**Acceptance Scenarios**:

1. **Given** a member with a connected Google account, **When** they insert a Sheets table, **Then** they become the table's author and readers without sheet access see the rows.
2. **Given** a Sheets table authored by A, **When** editor B changes its columns or refresh interval, **Then** A remains the author.
3. **Given** a Sheets table authored by A, **When** editor B changes the spreadsheet or the range, **Then** the change takes effect only by reading with B's own Google account (B becomes the author); if B has not connected Google or cannot read the sheet, the change is refused with a clear message and A's table is unchanged.
4. **Given** any editor, **When** they choose **Use my Google account**, **Then** they become the author.
5. **Given** a Sheets table whose author disconnects Google, **Then** editors see "Reconnect Google" and readers keep seeing the last result.
6. **Given** a document whose content was edited (via the editor, the API, paste or import) to name a different author or spreadsheet than the one the server recorded for that table, **Then** no sheet is read with anyone's Google account until a member re-authorizes the table with their own account.

---

### User Story 6 - Per-reader rows with reader identity (Priority: P3)

An admin turns on **Send reader identity** for a connection. Requests for that connection carry the viewing person's email and Outline user id, so the source can return rows for that person (Kestrel's on-call rota).

**Why this priority**: One design partner's need; builds on Stories 1–2.

**Independent Test**: Two members open the same on-call page and each sees only their own shifts.

**Acceptance Scenarios**:

1. **Given** a connection with reader identity on, **When** member A views a table, **Then** the request carries `X-Outline-User-Email` and `X-Outline-User-Id` for A and A sees A's rows.
2. **Given** A has viewed the table, **When** member B views it within the refresh interval, **Then** B never sees A's rows; results are stored and shared per reader for such connections.
3. **Given** a public shared page or an export containing such a table, **Then** no identity is invented or borrowed: the shared page shows a "Sign in to see this table" placeholder instead of rows, and an export contains the rows of the person exporting.
4. **Given** an editor inspecting such a table, **Then** they see only a request made on their own behalf, never another reader's request or response.

---

### User Story 7 - Shared pages and exports show the data (Priority: P2)

Visitors to a public share (including a custom-domain share) see the latest stored result with the "Updated N minutes ago" label but cannot refresh. HTML, Markdown and PDF exports contain each table's latest stored result as a static table; JSON export keeps the table configuration so the table comes back to life on import.

**Why this priority**: 18% of shared pages contain tables; Orbit's public docs depend on it.

**Independent Test**: Share a document with a data table, open the share signed out, confirm rows and label, and that no refresh control is offered.

**Acceptance Scenarios**:

1. **Given** a shared document with a stored result, **When** a visitor opens the share, **Then** the rows and the "Updated" label appear and there is no refresh or inspect action.
2. **Given** a shared document with no stored result, **Then** the table shows "Data not loaded yet" and visiting the share never triggers a request to the source.
3. **Given** a request for results by share and table id, **When** the table is not in a document included in that share, **Then** the request is refused.
4. **Given** an HTML, Markdown or PDF export, **Then** each data table appears as a static table of its latest stored result; **Given** a JSON export re-imported into the same workspace, **Then** the table configuration is restored.
5. **Given** a shared page, **Then** the document payload it receives does not reveal the table's source details (connection, path, link, spreadsheet or range), only what is needed to display it.

---

### User Story 8 - Offboarding and connection removal (Priority: P3)

When a member is suspended or removed, nothing keeps reading data with their Google account. Their Sheets tables keep showing the last result and are listed for admins under Settings → Data → **Needs a new owner**, where admins can ask for them to be reassigned. When a connection is deleted, its tables show a "Source removed" placeholder that keeps the last result for 30 days.

**Why this priority**: Required for G6 and admin trust, but not needed for first use.

**Independent Test**: Suspend a member who authors a Sheets table; confirm no further Google request is made with their account, readers still see the last result and the table is listed under Needs a new owner.

**Acceptance Scenarios**:

1. **Given** a member who authors Sheets tables, **When** they are suspended or removed, **Then** no further request is made with their Google account from that moment, and the tables keep showing the last result for up to 30 days.
2. **Given** such tables, **Then** admins see them under **Needs a new owner** with the document and the former author, and can notify the documents' editors in bulk to take ownership with **Use my Google account**.
3. **Given** a deleted connection, **Then** each of its tables shows "Source removed" with the last result for 30 days and then shows only the placeholder.

---

### Edge Cases

- **Path escaping the base address**: A path such as `/../admin`, `//other.host/x`, `@other.host`, an absolute address, or encoded variants must not change the connection's scheme, host or port or move above the base path; such paths are rejected in preview and fetch.
- **Pagination or redirect to another origin**: Next-page links and redirects that point to a different scheme, host or port than the connection's base address are not followed with the connection's credentials or reader identity; the table stops at the pages already read and shows a notice. Redirects are limited to 5 hops and pages to 20 pages or 5,000 rows.
- **Internal addresses and DNS changes**: The internal-address check applies to the address actually connected to, on every request, page and redirect, so a host that changes its DNS answer cannot bypass it.
- **Table copied or moved into a collection where its connection is not available**: The table does not fetch and does not show stored rows; editors see "This connection isn't available in this collection" and readers see a neutral placeholder. Moving the document back, or an admin adding the collection, restores it.
- **Table block created through the API, import or paste referencing a connection or Sheets author from another workspace or not available**: Treated as unavailable; never fetched.
- **Source slow or huge**: Requests time out after 15 seconds and stop reading after 10 MB; the previous result stays visible with an error marker for editors.
- **More than 5,000 rows**: Rows are cut at 5,000 with a visible "Showing the first 5,000 rows" notice.
- **Malformed JSON/CSV or chosen array missing**: The table shows a parse error for editors (with the inspector) and the last good result for readers.
- **Source returns an error after a previous success**: Readers keep seeing the last good result with its "Updated" time; editors see the error.
- **Concurrent refreshes**: Simultaneous refreshes of the same result produce a single request to the source.
- **Table without an id** (e.g. created by older content or import): it receives one automatically, once, without causing every connected client to write a change.
- **Document in a workspace with the feature off** (instance setting or feature flag): tables render as a static placeholder showing their last stored result if any; no fetches happen.
- **Connection base address changed by an admin**: If the scheme, host or port changes, the stored secret is cleared and must be re-entered, so a secret cannot be sent to a new destination without someone who knows it.
- **Rate limits**: Preview and Refresh now are limited to 20 per minute per user; exceeding it shows a "Try again in a moment" message.
- **Revision restore**: Restoring an older revision restores the table's configuration, but not a Sheets author binding the server no longer recognises (see Story 5, scenario 6).

## Requirements *(mandatory)*

### Functional Requirements

**Connections**

- **FR-001**: Admins MUST be able to create, edit, test and delete connections with a name, a base address (`http` or `https` only), a sign-in method (none, bearer token, API key in a named header, API key in a named query-string parameter, username and password) and **Available in** (all collections or a list of collections in the workspace).
- **FR-002**: Connection secrets MUST be stored encrypted, MUST never be returned by any interface after entry (settings, list, info, inspector, cURL copy, logs, events, exports), and MUST be replaceable but not readable by admins.
- **FR-003**: Changing a connection's base address scheme, host or port MUST clear its stored secret and require it to be re-entered.
- **FR-004**: **Test** MUST send a single read request to the base address with the connection's sign-in and show the status, applying the same address rules as table fetches.
- **FR-005**: Every member MUST be able to see the list of connections (name, sign-in type, creator, availability) and nothing more; only admins MUST be able to open, edit, test or delete a connection.
- **FR-006**: An admin MUST be able to turn on **Send reader identity** for a connection; requests for its tables then carry `X-Outline-User-Email` and `X-Outline-User-Id` of the viewing person.
- **FR-007**: Deleting a connection MUST turn its tables into a "Source removed" placeholder that shows the last result for 30 days, after which the stored result is removed.
- **FR-008**: Creating, updating and deleting connections and changing **Reach internal services** MUST be recorded as workspace events with the actor; recorded data MUST exclude secrets.

**Tables**

- **FR-009**: Editors MUST be able to insert a data table from a connection, a link, or a Google Sheets range using a `/data` command, with a preview of up to 50 rows, column selection and renaming, and a refresh interval.
- **FR-010**: The connection picker MUST list only connections available in the document's collection.
- **FR-011**: The table's configuration (source type, connection, path or link, spreadsheet and range, columns, refresh interval) MUST live in the document, be versioned with it, appear in revision history, and survive copy-paste, duplication, templates, moving, and JSON export/re-import.
- **FR-012**: Each time a connection table is fetched or previewed, the system MUST verify that the connection belongs to the document's workspace and is available in the document's current collection; otherwise it MUST NOT fetch or display stored rows for it (see Edge Cases).
- **FR-013**: The path MUST be appended to the connection's base address and may include a query string; the resulting address MUST keep the base address's scheme, host and port and stay under its base path, or the request MUST be rejected.
- **FR-014**: Paginated responses (a `Link: rel="next"` header or a top-level `next` / `links.next` field) MUST be followed up to 20 pages or 5,000 rows, and redirects up to 5 hops; credentials and reader identity MUST be sent only to the connection's origin, and next links or redirects to another origin MUST NOT be followed.
- **FR-015**: JSON responses MUST let the editor choose which array to use; CSV responses MUST use the first row as headers; rows beyond 5,000 MUST be cut with a visible notice.
- **FR-016**: Each request MUST time out after 15 seconds and stop reading at 10 MB.
- **FR-017**: Refresh intervals MUST be 5 minutes, 15 minutes, 1 hour (default), 6 hours, daily, or manual only; editors MUST be able to **Refresh now**.
- **FR-018**: Sorting and filtering MUST be client-side and not saved; **Download as CSV** MUST follow the document's existing download permission and contain only the table's configured columns with their displayed headers.
- **FR-019**: Every table block MUST have a stable id assigned on insert, and a missing id MUST be repaired automatically.

**Network reach**

- **FR-020**: Link (quick) tables MUST only reach public addresses; private, loopback, link-local and other internal addresses MUST be refused for links, on the first request and on every redirect.
- **FR-021**: A workspace preference **Reach internal services**, changeable only by admins, MUST control whether connection tables may reach internal addresses. When on, internal addresses MUST be allowed only for the host of an admin-configured connection base address, never for links, Sheets, or other hosts reached by redirect or pagination. Link-local cloud metadata addresses MUST always be refused.
- **FR-022**: **Reach internal services** MUST default to on for self-hosted installations and off on Outline cloud; the existing instance allowlist for private addresses MUST continue to apply to the rest of Outline unchanged.

**Results and freshness**

- **FR-023**: Opening a document MUST show the latest stored result without waiting on the source when a result younger than its freshness period exists.
- **FR-024**: Requests that are identical (same workspace, same source, same connection, same final address and accepted format; or same workspace, spreadsheet, range and author for Sheets) MUST share one stored result, and that result MUST be fresh for the shortest refresh interval among tables using it.
- **FR-025**: For connections with **Send reader identity**, results MUST be stored and shared per reader and MUST never be shown to another person.
- **FR-026**: Stored results MUST be scoped to a workspace and MUST never be returned to another workspace.
- **FR-027**: Expired results for tables viewed in the last 7 days MUST be refreshed in the background at least every 5 minutes, using the same authorization and address rules as an on-demand fetch; manual-only tables MUST NOT be refreshed in the background.
- **FR-028**: Stored results MUST survive a loss of the fast cache layer.
- **FR-029**: When a fetch fails, readers MUST keep seeing the last good result and its "Updated" time; editors MUST see the error.

**Google Sheets**

- **FR-030**: Members MUST be able to connect their Google account with read-only spreadsheet access and disconnect it.
- **FR-031**: The system MUST record, server-side, which member authorized each Sheets table for which spreadsheet and range, and MUST read a sheet with a member's Google account only for a spreadsheet and range that member authorized; author information carried in document content MUST NOT by itself authorize reading.
- **FR-032**: Any editor MUST be able to change a Sheets table's columns and refresh interval while the author stays the same; changing the spreadsheet or range MUST make the editor making the change the author, using their own Google account.
- **FR-033**: **Use my Google account** MUST make the person who clicks it the author.
- **FR-034**: If the author disconnects Google, editors MUST see "Reconnect Google" and readers MUST keep seeing the last result.

**Shared pages, exports and API**

- **FR-035**: Shared pages, including custom-domain shares, MUST show the latest stored result with the "Updated N minutes ago" label, MUST never trigger a request to a source, and MUST show "Data not loaded yet" when nothing is stored.
- **FR-036**: Result requests by share MUST succeed only for tables in documents included in that share.
- **FR-037**: Shared-page document payloads MUST omit table source details (connection, path, link, spreadsheet, range, author); signed-in readers' document payloads include the configuration like any other block, and results are loaded separately.
- **FR-038**: Tables using reader identity MUST show a "Sign in to see this table" placeholder on public shares.
- **FR-039**: HTML, Markdown and PDF exports MUST include each table's latest stored result as a static table (for reader-identity tables, the exporting person's own result) and MUST never trigger a fetch; JSON export MUST keep the configuration.

**Inspector**

- **FR-040**: Editors MUST be able to inspect a table's last request and response (method, full address, request headers, status, timing, response headers, first 64 KB of the body, parse result) and copy it as cURL, both on inserted tables and in the insert preview.
- **FR-041**: The inspector and cURL copy MUST redact all connection credentials (bearer token, header key value, query-string key value, username and password) and MUST NOT show response `Set-Cookie` values; for reader-identity connections an editor MUST only see requests made on their own behalf.
- **FR-042**: Readers without edit rights and share visitors MUST NOT be able to inspect, preview or refresh.

**Offboarding, rollout and limits**

- **FR-043**: When a member is suspended or removed, the system MUST immediately stop reading data with their Google account; their tables MUST keep showing the last result for up to 30 days and be listed for admins under **Needs a new owner**, where admins can notify editors in bulk to take ownership.
- **FR-044**: The feature MUST be controllable by a per-workspace feature flag and an instance setting that turns it off entirely (on by default).
- **FR-045**: Preview and Refresh now MUST be limited to 20 requests per minute per user.
- **FR-046**: Each fetch MUST produce a log entry with table id, source type, status, duration, bytes, rows and whether the stored result was used; log entries MUST NOT contain credentials or credential-bearing query values.

### Key Entities *(include if feature involves data)*

- **Data connection**: A workspace-level, admin-managed source. Name, base address, sign-in method and credential-carrying header/parameter name, encrypted secret, send-reader-identity flag, availability (all collections or a list), creator, timestamps, soft deletion.
- **Data table**: A block in document content. Stable id, source type (connection, link, Sheets), connection reference and path, or link, or spreadsheet and range, chosen array, columns (key and label), refresh interval (0 = manual).
- **Sheets authorization**: Server-side record binding a table id to the member who authorized it and the spreadsheet and range they authorized; the only thing that permits reading a sheet with that member's Google account.
- **Data table result**: A stored, workspace-scoped result keyed by the identity of the request (and reader for identity connections). Rows (max 5,000), status (ok or error), redacted request/response snapshot for the inspector, fetched time, expiry.
- **Workspace preference "Reach internal services"**: Admin-controlled boolean with a deployment-dependent default.
- **Google account connection**: A member's read-only Google authorization, stored encrypted, revoked on disconnect, suspension or removal.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 25% of workspaces with more than 50 members create at least one data table within 60 days of general availability.
- **SC-002**: Median page load for documents with data tables served from stored results is within 50 ms of documents with ordinary tables.
- **SC-003**: A table never shows data older than its refresh interval plus 5 minutes while it is being viewed and its source is healthy.
- **SC-004**: A source receives at most one identical request per refresh interval regardless of how many documents or readers show it, and at least 90% of table loads are served from stored results.
- **SC-005**: Fewer than 2% of table loads end in an error the editor could not resolve without support (support tickets per 1,000 tables).
- **SC-006**: Support tickets tagged as stale tables fall by 50% quarter over quarter.
- **SC-007**: An editor can go from `/data` to an inserted table from an existing connection in under 2 minutes.
- **SC-008**: In security testing, zero cases where a connection secret, another reader's rows, another workspace's results, or a sheet the author did not authorize is visible to a user, and zero successful requests from link tables to internal addresses.
- **SC-009**: Within 1 minute of a member's suspension or removal, no request is made with their Google account.

## Assumptions

- **Scope**: Writing back to sources, direct database connections, charts, formulas and joins are out of scope (PRD non-goals). Sources are reached with read requests only.
- **Open question 1 (row limit for Sheets)**: Kept at 5,000 rows for all source types for v1; revisit with usage data.
- **Open question 2 ("Updated" label on shares)**: Shown to shared-page visitors as well, as FR-13 of the PRD states; it signals freshness without exposing anything sensitive.
- **Open question 3 (hidden columns in CSV)**: CSV download contains only the configured columns. Columns an editor did not pick are excluded because they may have been left out deliberately.
- **Open question 4 (slash command)**: The command is `/data`; the menu item is also findable by searching "table".
- **Offboarding (conflict between PRD §12 and G6)**: The PRD proposes 30 more days of refreshing with a departed member's Google account. This conflicts with G6 ("nothing keeps reading data with their accounts") and with access revocation expectations. Decision: reading stops immediately; only the last stored result is shown for 30 days. Admins cannot reassign authorship to another person's Google account on their behalf. They can notify editors, who take ownership with their own account.
- **Changing a Sheets table's spreadsheet or range (PRD FR-11)**: The PRD keeps the original author when any editor changes the sheet link or range. That would let any editor read any sheet the author can access, such as other finance-only sheets, and publish it to all readers. Decision: columns and interval changes keep the author; spreadsheet or range changes re-author the table to the editor making the change. Author bindings are recorded server-side (FR-031), so editing the document content cannot impersonate another member.
- **Moving documents between collections (PRD FR-5)**: The PRD says moved tables keep loading regardless of **Available in**. Because table configuration can also be pasted or imported into any document, that would make **Available in** ineffective. Decision: availability is checked at fetch and display time against the document's current collection (FR-012). Moving into a collection where the connection is available keeps working. Otherwise editors see a clear notice explaining why.
- **Reach internal services**: Kept with the PRD's defaults (on for self-hosted, off for cloud) but narrowed. It covers only hosts of admin-configured connection base addresses, never quick links, Sheets or cross-origin redirects/pages, and never link-local metadata addresses. Otherwise any editor could reach internal systems and read responses through the inspector.
- **Inspector "exactly as sent" (PRD FR-16)**: Credentials are redacted. Showing them would contradict FR-1 ("secrets are never shown again") and expose admin-held credentials to every editor. Header/parameter names and all non-secret values are still shown so editors can debug.
- **Pagination and redirects "with the same connection settings" (PRD FR-6)**: Credentials and identity headers are sent only to the connection's own origin, as browsers do for credentials across origins.
- **Result sharing**: The PRD's shared-result key omits the workspace and, for Sheets, the author. The key also omits the reader for identity connections. Decision: the workspace is always included, the author for Sheets, and the reader for identity connections. Otherwise one workspace or reader could see another's data.
- **Shared-page payloads**: Source details are omitted from public payloads because quick links and paths can embed tokens or internal hostnames. Signed-in readers still receive the full configuration (PRD FR-15).
- **Reader identity on shares and exports**: Public visitors have no identity, so identity tables show a placeholder. Exports use the exporter's own result.
- **Results requested by readers**: A signed-in reader opening a document with a stale or missing result may trigger a fetch (subject to all rules above). Share visitors and exports never do.
- **Retention**: Stored results for tables not viewed for 30 days, and for deleted connections after 30 days, are removed.
- **Dependencies**: The existing Google sign-in integration (extended with read-only spreadsheet scope), the existing encrypted-field support, the existing outbound request helper with internal-address filtering, the existing rate limiter, the event log, the share model including custom domains, and the document export pipeline.
- **Rollout**: Feature flag for design partners from 1 March 2027, on for everyone at GA (27 April 2027). The instance setting defaults to enabled.
