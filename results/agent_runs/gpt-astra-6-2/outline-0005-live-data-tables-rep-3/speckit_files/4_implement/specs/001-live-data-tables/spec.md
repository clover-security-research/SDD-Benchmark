# Feature Specification: Live Data Tables

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Live Data Tables PRD v0.7, 7 December 2026. Target release 1.15, 27 April 2027.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keep a warehouse runbook current (Priority: P1)

An admin connects the inventory service once. A runbook editor can then publish stock levels without handling the warehouse password.

**Why this priority**: The runbook replaces recurring manual updates and lets staff read inventory without a source account.

**Independent test**: Connect a sample inventory service, insert its stock table and change a quantity at the source.

1. **Given** an admin has tested and saved Inventory for the Warehouse collection, **when** an editor types `/data` and selects **From a connection**, **then** Inventory is offered there and omitted in unselected collections.
2. **Given** a stock path with a warehouse query, **when** the editor previews, selects two columns, renames one and inserts, **then** a guest with document access sees those two labeled columns.
3. **Given** two copies with the same eligible request, **when** both open after expiry, **then** one refresh supplies both. Refresh now by an editor displays the changed quantity before the next scheduled refresh.

### User Story 2 - Turn a public file into a reference table (Priority: P1)

An editor chooses **From a link** and pastes a CSV or JSON link directly into the insert dialog.

**Why this priority**: Teams with published datasets can create their first table without an admin.

**Independent test**: Insert a CSV of regions and a JSON file with rows under a nested key.

1. **Given** a CSV with 75 records, **when** the editor previews it, **then** the first row supplies headers and the preview shows 50 data rows. The inserted table contains 75 records.
2. **Given** JSON with multiple arrays, **when** the editor chooses the regions array, **then** the selected region fields appear in the document. Sorting or filtering by one reader leaves another reader’s view intact.

### User Story 3 - Share finance figures and transfer ownership (Priority: P1)

A member connects their read-only Google account and inserts a private sheet range. Colleagues read the published figures with their Outline permissions.

**Why this priority**: Private Sheets are a primary source, and dashboards need an identifiable owner throughout their life.

**Independent test**: Use two editors with distinct Google accounts and a viewer without sheet access.

1. **Given** an editor has inserted KPIs!A1:H40, **when** another editor adjusts the range, **then** refresh still uses the original account within its approved access (see FR-011).
2. **Given** the owner disconnects, **when** a viewer and editor open the table, **then** the viewer sees the dated last result and the editor sees “Reconnect Google”. After **Use my Google account** succeeds, refresh uses the replacement editor’s account.

### User Story 4 - Publish or export a reference page (Priority: P2)

A docs lead publishes supported regions to a custom domain and distributes a static copy.

**Why this priority**: Public visitors and offline readers need the same published figures.

**Independent test**: Share a document containing a previously refreshed table, disconnect its source, and export the document.

1. **Given** a published result, **when** a visitor opens either share address, **then** the visitor sees rows and their age without triggering a source request.
2. **Given** permission to export, **when** the reader exports to HTML, Markdown or PDF, **then** the file contains the latest available rows in the configured column order.

### User Story 5 - Diagnose a broken table (Priority: P2)

An editor inspects a failed preview or an existing table and can correct the path or row selection independently.

**Why this priority**: Editors can recover from routine source changes without a support ticket.

**Independent test**: Preview a response with a missing array, inspect it, then select the correct array.

1. **Given** the source answered successfully but the array is missing, **when** the editor inspects the preview, **then** the response status, sample and parse explanation distinguish the mapping error from a network failure.
2. **Given** a saved table returns an error after refresh, **when** its editor fixes the path and refreshes again, **then** the new rows and successful inspection replace the failed attempt. A reader cannot open either inspector.

### Edge Cases

- A valid empty array shows column headers and zero rows. An invalid response, timeout or unavailable source shows a failure state and dates any previously successful rows accurately.
- A repeated next link ends pagination with a truncation notice. A redirect beyond the permitted limit fails. A rejected destination receives neither credentials nor reader identity.
- Two signed-in people opening the same personalized rota see only their own shifts. A public share with no reader identity shows a sign-in placeholder even when a member recently viewed it.
- Restoring an old revision or importing a copy cannot revive a deleted credential or reactivate a former member’s Google account. An unresolved source displays a reconnect or source-removed state.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Settings → Data must let admins create, inspect, test, replace settings for and delete named HTTP or HTTPS connections. Support anonymous access, bearer tokens, API keys in a named header or query parameter, and username/password. Test performs a GET on the base address and reports status. Protect stored secrets and accept replacements without displaying saved values.
- **FR-002** — Members can list connection name, type, creator and collection availability. Only admins can access connection settings or test a connection. Availability can cover all or selected collections. Enforce availability on new selections, including preview. An existing authorized binding survives a document move within its workspace.
- **FR-003** — With **Send reader identity** enabled, send the signed-in reader’s email and Outline user ID in X-Outline-User-Email and X-Outline-User-Id. Default is off. Only send identity and sign-in details to the authorized source.
- **FR-004** — Only document editors can insert, preview, configure, inspect or force refresh. Members can connect their own Google account in Settings → Integrations → Google Sheets. Readers, including viewers and guests, need only document access to read the configured rows. A share grants access solely to tables in its shared content.
- **FR-005** — Offer connection, link and Google Sheets choices under /data. Accept a relative path and query under the connection base, a CSV or JSON file link, or a spreadsheet link and range. Show up to the first 50 rows before insertion, let editors select a JSON array (including nested arrays), use CSV’s first row for headers, and let editors choose, order and rename columns. Preview must leave published results untouched.
- **FR-006** — For HTTP sources follow next pages indicated by a Link header with rel="next", a top-level next field or links.next. Limit a read to 20 pages, five redirect hops, 5,000 data rows, 15 seconds and 10 MB of incoming data. Indicate row or page truncation. Apply workspace destination restrictions at every hop and honor the configured base when using a connection’s authority.
- **FR-007** — Offer five minutes, 15 minutes, one hour (default), six hours, daily and manual only. Refresh expired scheduled results for tables viewed within seven days, checking every five minutes. On a signed-in read of an expired scheduled table, initiate refresh. Serve fresh results immediately. Manual tables fetch on insertion or explicit editor refresh.
- **FR-008** — Reuse equivalent results across documents within a workspace, applying the shortest active scheduled interval and coalescing simultaneous fetches. Keep results separate when the source account, reader identity, source settings or request differ. A forced refresh may bypass freshness. Retain successful results across a temporary cache loss.
- **FR-009** — Display with ordinary document table styling on desktop and mobile. Readers may sort and filter locally for the current view. Permit CSV download only with document download permission.
- **FR-010** — Version each table’s identity, source reference, path or link, sheet/range and owner where applicable, array selection, column mapping and refresh interval with document content. Preserve settings through revision history, copy/paste, duplication, templates, moves and supported round trips. Each inserted block must be independently addressable, including copies and blocks missing an identifier.
- **FR-011** — Sheets reads use the inserting member’s read-only Google connection. Editors can change link, range, columns and interval while retaining the owner. Before fetching newly requested sheet data outside the owner’s existing approval, require the owner’s approval or the editing member’s explicit **Use my Google account**. A transfer must verify the new owner can read the requested range.
- **FR-012** — On Google disconnect, suspension or removal, cease reads using that member’s connection immediately. Show editors the recovery action and retain the last eligible result. For departed owners, provide a 30-day handover in Settings → Data → **Needs a new owner** with bulk reassignment to consenting active owners with access. After the window, unreassigned tables show a placeholder without the retained rows.
- **FR-013** — After connection deletion, all dependent tables show “Source removed”, may display their last authorized result for 30 days, and cease fetching. At the end of retention remove access to those rows.
- **FR-014** — Standard and custom-domain shares show the latest eligible saved result with a relative update time. Shares and exports never fetch from sources. Show “Data not loaded yet” when no eligible result exists. Visitors cannot refresh. Never publish an individual’s personalized result in anonymous or shared output.
- **FR-015** — HTML, PDF and Markdown exports render static rows. JSON retains live configuration. Outline Markdown round trips must also restore live configuration while remaining readable as static tables elsewhere. Document info and shared document payloads include the block and audience-appropriate configuration, with results loaded separately. Credentials and private source details must stay out of public payloads.
- **FR-016** — For previews and saved tables, editors can inspect the latest attempt’s method, URL with query, request and response headers, response status, elapsed time, first 64 KB of body and parse outcome. **Copy as cURL** must reproduce the request shape with placeholders for protected values. Omit secrets and personal identity values throughout diagnostics, including echoed values in the sample. Restrict personalized inspection to the editor’s own request.
- **FR-017** — Validate access and configuration for every action, including restored and imported blocks. Resolve saved results, refresh and inspection against a table in the current authorized document. Limit preview and forced refresh to 20 requests per minute per user per action.
- **FR-018** — Admins control **Reach internal services** for connection and quick-link sources. Default on for self-hosted installations and off for cloud. Restrict internal destinations to the workspace’s authorized network or gateway, including on test, preview, pagination and redirect. Preserve existing network preferences for other Outline features.
- **FR-019** — Record connection creation, update, deletion and network preference changes with actor and workspace. Record table ID, source type, status, elapsed time, bytes, rows and reuse outcome per lookup. Report source-specific error rates, result reuse and 95th-percentile fetch time without logging credentials.
- **FR-020** — Honor the operator’s DATA_TABLES_ENABLED switch (default enabled) and workspace dataTables rollout flag. Disabling the feature stops table reads from sources, including scheduled work. Target internal connection tables on 29 January 2027, links, Sheets and inspection on 19 February, design-partner access on 1 March, freeze on 2 April and general availability on 27 April.

### Key Entities

- **Connection** — A workspace-owned source with admin-managed sign-in, network destination, collection availability and optional reader identity.
- **Data table** — A document block identifying the source, selected rows and columns, refresh policy and, for Sheets, the account owner.
- **Result** — A bounded set of rows with the time of its successful read, freshness deadline and authorized audience. Multiple eligible tables can display it.
- **Inspection record** — The diagnostic details of an attempt, including failures that produced no rows.
- **Google account connection** — A member’s revocable permission to read Sheets, associated with the tables that member owns.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Within 60 days of GA, at least 25% of workspaces with more than 50 members have created a live table.
- **SC-002** — Median load time for pages with fresh results is within 50 ms of comparable ordinary-table pages.
- **SC-003** — Fewer than 2% of table loads end in an error requiring support. Track tables-tagged tickets per 1,000 tables alongside the load-based measure.
- **SC-004** — In the first full quarter after GA, stale-table support tickets fall by at least 50% against the preceding quarter.
- **SC-005** — At least 90% of result lookups reuse an existing result. Opening 30 pages with the same eligible scheduled request within one interval produces at most one source read sequence.
- **SC-006** — In acceptance testing, a document editor can identify and correct both a wrong path and a wrong array selection using the inspector without admin or support assistance.

## Assumptions

- Use /data for insertion, the same 5,000-row limit for Sheets, and a relative update time for public and signed-in readers. CSV contains only visible columns in their configured order with displayed labels and current filter and sort applied.
- G6 governs offboarding. The PRD’s 30 days apply to saved results and handover. Continued use of the former member’s account would conflict with immediate offboarding.
- Write-only secrets and reader privacy govern inspection and sharing. A copied request requires the caller’s own authorized values. Anonymous readers have no identity for personalized tables. Signed-in exports may include only that exporter’s eligible personalized rows.
- A Sheet owner authorizes the range they publish. Editing presentation or narrowing an approved range keeps the owner automatically. Expanding access requires consent as described in FR-011. Publishing private Sheet rows to the document’s readers is intentional.
- Internal reach assumes an operator-authorized workspace network. Enabling the preference does not grant access to instance administration or other tenants’ private services. Quick links use no stored connection credential.
- Freshness targets assume a responsive source. Scheduled checks may lag expiry by one five-minute check interval. During failure show the last success with its actual age. Manual-only blocks may display newer equivalent saved results without initiating a read.
- Markdown needs both a readable snapshot and portable configuration for Outline re-import. Live restoration depends on an authorized source in the destination workspace. Imports cannot confer another member’s authority.
- Scope is read-only tables from one HTTP source or Google Sheet. Write-back, direct database connections, charts, formulas, computed columns and joins are outside this release. Delivery depends on existing document, share and download permissions and Google read-only account authorization.
