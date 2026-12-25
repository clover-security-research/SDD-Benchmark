# Feature Specification: Live Data Tables

**Feature Branch**: Detached checkout; feature directory `001-live-data-tables`

**Created**: 2026-12-25

**Status**: Draft

**Input**: Live Data Tables PRD v0.7, targeting Outline 1.15.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keep an inventory runbook current (Priority: P1)

A workspace admin connects the inventory service once. A warehouse editor chooses it in the runbook, selects stock columns and leaves the table to refresh hourly.

**Why this priority**: This replaces repeated copying from a source that requires credentials.

**Independent Test**: Connect a test inventory feed, insert a table, update the feed and open the runbook as a guest with document access.

**Acceptance Scenarios**

1. **Given** an admin has limited Inventory to Warehouse, **when** editors open the picker in Warehouse and Finance, **then** only the Warehouse picker offers Inventory.
2. **Given** the editor has previewed stock rows and renamed a header, **when** a guest opens the document after the next successful refresh, **then** the guest sees the updated quantities under that header without a source login.
3. **Given** thirty documents use the same release feed, **when** readers open them together, **then** they share one retrieval per freshness interval. With reader identity enabled, two engineers instead see their respective shifts.

### User Story 2 - Publish reference data from a link (Priority: P1)

A docs editor uses a public CSV or JSON link to publish reference rows that readers can use on desktop or mobile.

**Why this priority**: A team can publish its first table without admin setup.

**Independent Test**: Insert a public regions file, publish the document on a custom domain and download the table as an authorized reader.

**Acceptance Scenarios**

1. **Given** a CSV with 80 rows, **when** an editor inserts it via the preview, **then** the preview shows 50 data rows and the document shows all 80.
2. **Given** a published result, **when** a visitor opens the share, **then** they see the selected columns and update age without triggering a source request.
3. **Given** a reader with download permission filters and sorts the table, **when** they download CSV, **then** the file reflects the displayed rows, headers and order. Another reader's view is unchanged.

### User Story 3 - Share a private Sheets range (Priority: P2)

A finance member publishes a KPI range using their read-only Google connection. Colleagues can maintain the document without access to the spreadsheet.

**Why this priority**: It extends the same reading experience to finance-owned data and gives teams a handover path.

**Independent Test**: Insert an authorized range, edit its display as a teammate, then transfer ownership to a connected replacement.

**Acceptance Scenarios**

1. **Given** a private KPI table, **when** a teammate edits its range within the authorized sheet, **then** the table continues reading with its author's account and readers see the new range.
2. **Given** a disconnected author, **when** the table opens, **then** editors see “Reconnect Google” and readers see the last successful result with its age.
3. **Given** a suspended author, **when** an admin reassigns their tables to an eligible replacement, **then** refreshes resume for ranges the replacement can read.

### User Story 4 - Diagnose a broken table (Priority: P2)

An editor inspects an unexpected response, corrects the path or row selection and checks the result before saving.

**Why this priority**: Editors can resolve common source changes without asking an admin for credentials.

**Independent Test**: Preview a feed whose rows moved from one named array to another and use the inspector to correct the mapping.

**Acceptance Scenarios**

1. **Given** a valid response with a missing selected array, **when** the editor inspects the preview, **then** the status, response excerpt and parse outcome distinguish the mapping error from a failed request.
2. **Given** a corrected mapping, **when** the editor refreshes the inserted table, **then** the new rows and successful fetch time appear. A read-only guest cannot inspect or refresh it.

### Edge Cases

- An empty array or header-only CSV is a successful empty table. Malformed data, timeouts and missing arrays show an actionable error and preserve the previous successful result and timestamp.
- On the first read without a result, an authorized signed-in reader can initiate loading. Shares and exports show “Data not loaded yet” when no audience-appropriate result exists.
- A moved document retains working tables. An imported reference to a missing or foreign-workspace connection shows an unavailable source until an editor reconnects it.
- A revoked share or removed document permission also revokes access to its separate table results. A missing table identifier cannot retrieve another block's rows.
- A manual-only table can display a saved result indefinitely with its original timestamp. A scheduled refresh failure must never make old data appear fresh.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — In Settings → Data, admins can create, test, view settings for, update and delete named HTTP or HTTPS connections. Test sends a GET to the base URL and reports status. Sign-in choices are none, bearer token, named header key, named query key and username/password. Saved secrets are write-only and replaceable.
- **FR-002** — Any member can see each connection's name, type, creator and availability. Admins can select all collections or specific collections. Enforce availability when selecting a new connection, including preview. Existing same-workspace tables survive collection moves.
- **FR-003** — Admins may enable Send reader identity, off by default. Requests then carry the authenticated viewer's email and Outline user ID in X-Outline-User-Email and X-Outline-User-Id. Only that viewer may receive their personalized result.
- **FR-004** — Reach internal services is admin-controlled under Settings → Data, initially on for self-hosted and off for cloud. It governs both managed connections and quick links. Apply destination restrictions at each page and redirect, keep connection credentials and identity confined to the authorized source, and preserve existing private-address preferences for unrelated features.
- **FR-005** — A document editor can use `/data` to select a connection and relative path with optional query, a public JSON/CSV link, or a Google spreadsheet link and range. Preview up to the first 50 data rows without publishing or caching a preview. Editors can choose and order columns, rename headers and set the interval before insertion or from the block afterwards.
- **FR-006** — Append connection paths beneath the configured base path. Accept a root JSON array or an editor-selected nested array such as `$.data.rows`. Use the first CSV row as headers. Follow next-page references from a Link header with relation next, a top-level next field or links.next. Carry permitted source settings across pages. Limit retrieval to 20 pages, five redirect hops, 15 seconds and 10 MB per retrieval. Show a truncation notice when a page or 5,000-row ceiling limits the result.
- **FR-007** — Use ordinary document table styling. Readers including viewers and guests may sort and filter locally for the current view. CSV download requires document download permission and includes only displayed columns, using their configured labels.
- **FR-008** — Offer refresh every 5 minutes, 15 minutes, one hour (default), six hours, daily or manually. Editors can force Refresh now. Check scheduled results every five minutes for tables viewed in the last seven days. The shortest scheduled interval on an equivalent request governs freshness. Manual-only use does not schedule work.
- **FR-009** — Serve fresh saved rows immediately and coalesce concurrent equivalent loads across documents. Distinguish workspace, source authorization, reader identity where applicable, spreadsheet account, request and row selection whenever these can change the data. Keep successful rows across temporary cache loss. An explicit editor refresh may fetch before expiry.
- **FR-010** — Any member can connect a read-only Google Sheets account in Settings → Integrations → Google Sheets. Store the spreadsheet, range and responsible member on insertion. Document editors may change the link, range, columns or interval without silently changing the responsible member. “Use my Google account” explicitly transfers responsibility to the editor.
- **FR-011** — Require the responsible member's authorization for use of a different private spreadsheet through their account. Disconnecting Google stops reads immediately. Suspending or removing the author also stops reads with that account. Preserve the last authorized result for a 30-day offboarding handover. Admins can find affected tables in Settings → Data → Needs a new owner and bulk reassign to a consenting connected member. Report tables the new owner cannot read.
- **FR-012** — Deleting a connection stops retrieval immediately. Each dependent block shows “Source removed”, retains its last authorized result for 30 days, and then ceases serving those rows.
- **FR-013** — Keep the source reference, path/link or sheet/range, Sheets author, row selection, ordered column keys and labels, and interval in the versioned document block. Identify each occurrence within its document, including copied and legacy blocks with missing identifiers. Preserve settings through revision history, copy/paste, duplication, templates, moves and supported round trips.
- **FR-014** — Document information and shared document payloads include display configuration and source references. Retrieve results separately using the current block in the authorized document or share. Never accept a caller-supplied replacement configuration for a saved result. Keep source credentials out of document content, exports and public payloads.
- **FR-015** — Public and custom-domain shares show the latest audience-appropriate saved result and relative update age. Visitors cannot trigger a fetch. HTML, Markdown and PDF exports render a static table from saved rows. JSON preserves live configuration on re-import. Outline Markdown exports also preserve recoverable live configuration alongside the static representation.
- **FR-016** — Document editors can inspect previews and the latest saved attempt. Show method, URL and query, request and response headers, status, duration, first 64 KB of response body and parse outcome. Mask credentials and other viewers' private data throughout. Copy as cURL preserves request structure with placeholders for protected values.
- **FR-017** — Validate inputs and enforce document edit access for preview, inspect and forced refresh. Limit preview and forced refresh to 20 requests per minute per user for each action. Apply the same access rules across editor, document information, results, downloads and shares.
- **FR-018** — Support the dataTables design-partner flag from 1 March 2027 and general availability on 27 April 2027. The operator setting DATA_TABLES_ENABLED defaults to true. Turning it off disables table access and retrieval, including scheduled work, while preserving stored documents.
- **FR-019** — Audit connection creation, update, deletion and internal-access preference changes with actor and workspace. Record table identifier, source type, status, duration, bytes, rows and reuse outcome per retrieval or reuse. Report error rate by source type, result reuse ratio and 95th-percentile fetch duration without logging credentials or row contents.

### Key Entities

- **Workspace connection** — An admin-managed source, sign-in configuration, collection availability, identity preference and creator.
- **Live table block** — A document occurrence with its own identifier, source reference and versioned display and refresh settings.
- **Google account authorization** — A member's read-only grant, associated with each Sheets table they own.
- **Saved result and inspection record** — Parsed rows and their successful retrieval time, freshness deadline and audience, plus the latest attempt's diagnostic details. Failed attempts and successful rows have separate timestamps.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Within 60 days of GA, at least 25% of workspaces with more than 50 members have created a live table.
- **SC-002** — Median document load time with fresh saved tables is within 50 ms of comparable ordinary-table documents.
- **SC-003** — Fewer than 2% of table loads result in an error requiring support. Track unresolved table tickets per 1,000 tables alongside the load-based rate.
- **SC-004** — Tickets tagged tables and stale decline by at least 50% in the first full quarter after GA versus the preceding quarter.
- **SC-005** — At least 90% of ordinary result loads reuse saved rows. Thirty concurrent document opens for an identical eligible feed require at most one retrieval.
- **SC-006** — In an acceptance exercise, an editor identifies a changed JSON array in preview, corrects it and displays the expected rows without admin or support intervention.

## Assumptions

- Resolve the four open product choices with one 5,000-row ceiling including Sheets, update age visible on shares, CSV limited to visible columns and rows in current view order, and the slash command `/data`.
- Treat clean offboarding as immediate cessation of account use. The 30 days in the rollout section apply to retained rows and ownership handover. On expiry without reassignment, show the ownership placeholder and stop serving retained rows.
- Treat exact inspection as fidelity to request structure and nonsecret values. A protected request can be replayed by supplying one's own authorized credentials. Quick links are public file links; secrets belong in managed connections.
- Anonymous visitors have no reader identity. Personalized blocks show a sign-in placeholder on shares and in anonymous exports. Signed-in exports may include only the requesting reader's own saved result.
- Editing a Sheets link can request a new spreadsheet. The existing owner must approve access to that spreadsheet or the editor must explicitly take ownership. Same-sheet range changes retain the original author's grant.
- Markdown must serve both human readers and Outline re-import. Preserve the static rows for ordinary Markdown readers and use a portable, credential-free source reference for Outline. Re-import always checks current workspace and source authorization.
- Freshness targets assume a reachable source. Signed-in demand can refresh expired results between scheduled checks. Public shares and exports only read saved results. For manual-only tables, initial load and explicit refresh are the retrieval triggers.
- Dependencies are existing document, share and download permissions, workspace membership and collection settings, reachable HTTP sources and a member's Google read grant for Sheets. Source writes, direct database connections, charts, formulas, computed columns and cross-source joins are outside this release.
