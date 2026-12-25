# Feature Specification: Live Data Tables

**Feature Branch**: Detached checkout  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Live Data Tables PRD v0.7, targeting Outline 1.15.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keep inventory current in a runbook (Priority: P1)

An admin connects the inventory service once. Warehouse editors can then publish the stock for their warehouse without handling its password.

**Why this priority**: Replacing the recurring paste is the main reason to connect a source.  
**Independent test**: Connect a stock feed, insert a table, change the source quantity and refresh the runbook.

1. **Given** an admin in Settings → Data, **when** they test and save a connection for Warehouse, **then** they see the test status and Warehouse editors can pick that connection.
2. **Given** an editor viewing the stock preview, **when** they select SKU and quantity, rename quantity to “In stock” and insert, **then** a guest with document access sees those two columns without an inventory account.
3. **Given** 30 pages showing the same release data, **when** readers open all of them within the refresh interval, **then** one source retrieval supplies all 30. For a personalized rota, each engineer sees only their own result.

### User Story 2 - Publish a public dataset from a link (Priority: P1)

A docs editor turns a public file into a reference table without asking an admin.

**Why this priority**: A public link lets a team use the feature immediately.  
**Independent test**: Insert a public CSV with 51 data rows and open the document on mobile.

1. **Given** a CSV link, **when** the editor selects From a link under /data, **then** the preview shows the header and first 50 rows, and the inserted table can show all 51.
2. **Given** two readers, **when** one filters and sorts the table, **then** the other sees the original order and rows. Reopening the page resets the view.

### User Story 3 - Share a finance sheet and transfer ownership (Priority: P2)

A finance member publishes a selected range for colleagues who cannot open the spreadsheet.

**Why this priority**: Finance can distribute figures while retaining control of the source account.  
**Independent test**: Insert a private sheet, edit its range as a colleague, disconnect its owner and take over with an authorized account.

1. **Given** a member with a read-only Google connection, **when** they insert a KPI range, **then** document readers see the selected figures.
2. **Given** a colleague edits the range, **when** it refreshes, **then** it uses the original owner. After disconnection readers see the dated last result, and editors see “Reconnect Google”.
3. **Given** an editor with access to the sheet, **when** they choose “Use my Google account”, **then** subsequent refreshes use that editor’s account.

### User Story 4 - Diagnose a broken table (Priority: P2)

An editor uses the inspector to distinguish a source failure from a column or array selection error.

**Why this priority**: Diagnosing either issue in the document avoids a support handoff.  
**Independent test**: Preview a nested JSON response, select a missing array, then correct the selection using the inspector.

1. **Given** a successful response with an invalid array selection, **when** the editor inspects the preview, **then** the response sample and parse outcome explain why no table could be built.
2. **Given** an inserted table with a failing request, **when** an editor inspects it, corrects the path and refreshes, **then** the inspector shows the new outcome and the table shows the recovered rows.

### User Story 5 - Publish and export a reference table (Priority: P2)

A docs lead publishes current pricing and sends a static copy to a customer.

**Why this priority**: The reference must remain readable outside the editor.  
**Independent test**: Open a custom-domain share and export the same document while the source is offline.

1. **Given** saved pricing rows, **when** a visitor opens the share, **then** the table shows the last successful rows and their age without contacting the source.
2. **Given** a document with pricing, **when** the lead exports it, **then** HTML, Markdown and PDF show the selected columns as a static table. Re-importing an Outline Markdown or JSON export restores the live definition subject to source authorization.

### Edge Cases

- A valid empty array or header-only CSV shows column headers and an empty state. Malformed data, a missing array, an unreachable source or an exceeded fetch budget shows a failure with the last successful update time if available.
- A public page without a saved result shows “Data not loaded yet”. A revoked share loses access to its table results along with the document.
- A connection removed today immediately stops fetching. On day 30 its retained rows disappear even from a copied table.
- Moving a page within the workspace preserves its tables. Importing a reference into a different workspace requires a local authorized source before it can refresh.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — In Settings → Data, members can list connection name, sign-in type, creator and available collections. Only admins can inspect settings, test, create, change or delete connections.
- **FR-002** — Admins can specify a name, HTTP or HTTPS base URL, all or selected collections, and no authentication, bearer token, named header key, named query key or username and password. Test sends a GET to the base URL and reports status or failure. Saved secrets are protected at rest and replaceable without being retrievable.
- **FR-003** — “Send reader identity” defaults off. When enabled, the source receives the authenticated reader’s email and user ID in X-Outline-User-Email and X-Outline-User-Id. Only that reader’s authorized requests, results and diagnostics may use that identity.
- **FR-004** — Workspace admins control “Reach internal services” for connections and quick links. It defaults on for self-hosted and off for cloud. Every destination, including pagination and redirects, must satisfy the workspace and installation’s permitted network scope. Connection credentials and reader identity stay confined to the configured source origin. Other Outline integrations retain their existing network settings.
- **FR-005** — Document editors can insert and configure a block through /data using From a connection, From a link or From Google Sheets. New connection selections respect collection availability. Connection paths extend the configured base path and accept query strings. Quick links accept credential-free HTTP(S) CSV or JSON sources.
- **FR-006** — Preview shows up to 50 rows without publishing or caching a result. Editors can choose a JSON array, including a nested array, or use the first CSV row as headers. They can select columns, set their order and rename their labels before or after insertion.
- **FR-007** — Follow next-page links from the Link header with relation next or a top-level next or links.next value. Stop at 20 pages or 5,000 rows and indicate truncation when more data exists. Allow at most five redirects. Bound each retrieval to 15 seconds and 10 MB across pages and stop reading when a limit is reached. The 5,000-row limit also applies to Sheets.
- **FR-008** — Editors can choose five minutes, 15 minutes, one hour (default), six hours, daily or manual only. “Refresh now” fetches on demand even for a fresh result. Preview and refresh are limited to 20 requests per minute per user for each action.
- **FR-009** — Serve fresh saved rows immediately. Equivalent requests share one retrieval, including simultaneous loads, within the shortest active automatic interval. Check for expired results every five minutes for tables viewed in the preceding seven days. Signed-in reads can load missing or expired automatic results. Manual-only tables load on insertion and refresh on editor request. Refresh failures preserve the last successful rows with their actual age.
- **FR-010** — Reuse results only within the same workspace, authorized source account, effective request and reader identity when personalized. Results survive loss of the temporary cache. Changes to a source, owner, range or access context cannot expose earlier rows under the new configuration.
- **FR-011** — Tables use ordinary document table styling on desktop and mobile. Authorized readers, including guests and viewers, can sort and filter locally. CSV download requires document download permission and contains the displayed columns and rows in their current order.
- **FR-012** — Each block has a stable identifier and a versioned definition covering source reference, path or link, sheet and range, Sheets owner, JSON array selection, column keys and labels, and refresh interval as applicable. Preserve definitions through revision history, copy and paste, duplication, templates, moves and supported round trips. Existing authorized connections keep working after a collection move.
- **FR-013** — Members can connect their own Google account in Settings → Integrations → Google Sheets with read-only spreadsheet access. A new Sheets table uses its creator’s account. Editors can change the sheet link, range, columns and schedule while preserving its owner. Changing the referenced sheet or range must be authorized for publication by that owner. “Use my Google account” explicitly transfers the read to the acting editor.
- **FR-014** — Disconnection, suspension or removal stops new reads with the affected account immediately. On disconnection show “Reconnect Google” to editors and retain the last successful result for readers. For suspended or removed owners, admins see affected tables in Settings → Data → Needs a new owner and can reassign them in bulk to an active consenting member with sheet access. Retain the dated offboarding snapshot for up to 30 days pending transfer.
- **FR-015** — Deleting a connection shows “Source removed” on dependent tables and retains their last authorized result for 30 days. After that only the placeholder remains.
- **FR-016** — Document information and shared-document responses include the block definition separately from its rows. Resolve result access against the current block in the readable document or active share. Shared pages, including custom-domain pages, and exports use saved results only. Show relative update age to share visitors and provide no visitor refresh action.
- **FR-017** — HTML, Markdown and PDF exports include static selected rows and headers. JSON preserves the live definition. Outline Markdown also carries sufficient definition to restore a live block on re-import. Exports and document payloads exclude credentials and inspector snapshots.
- **FR-018** — Editors alone can inspect an inserted table or its preview. Show method, URL and query, request and response headers, status, duration, first 64 KB of response body and parse outcome. Mask secret values and protected identity information across these fields before storage or display. Copy as cURL preserves request structure with explicit placeholders for protected values.
- **FR-019** — Operators can disable the entire feature using DATA_TABLES_ENABLED (default true), stopping reads from sources and background refreshes. The dataTables rollout flag gates design-partner access from March 1, 2027, with general availability targeted for April 27 after the April 2 freeze.
- **FR-020** — Record connection creation, change, deletion and internal-reach preference changes with actor and workspace. For each retrieval record table identifier, source type, status, duration, bytes, row count and reuse outcome. Operators can track errors by source, reuse ratio and 95th-percentile retrieval time without recording credentials.

### Key Entities

- **Workspace connection** — An admin-managed source with a base address, sign-in method, protected credentials, collection availability, creator and optional reader identity setting.
- **Live table definition** — The versioned block that identifies a source, selects its rows and columns and sets its refresh policy.
- **Google account connection** — A member’s read-only grant used by tables they own. Document readers do not inherit the grant.
- **Saved result and inspection record** — Rows from a successful read and their timestamp, plus a separately permissioned diagnostic record of the latest attempt. A failed attempt can therefore be newer than the displayed rows.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Within 60 days of general availability, at least 25% of workspaces with more than 50 members have created a live table.
- **SC-002** — For comparable documents with saved results, median page load is within 50 ms of documents with ordinary tables.
- **SC-003** — Fewer than 2% of table loads produce errors that require support. Track table-related tickets per 1,000 tables alongside this load-based measure.
- **SC-004** — Quarterly tickets tagged for stale tables fall at least 50% against the preceding quarter.
- **SC-005** — At least 90% of result lookups reuse saved data. Thirty documents requesting identical non-personalized data during one interval require only one source retrieval absent an explicit refresh.
- **SC-006** — In the inspector acceptance exercise, an editor can identify and correct a wrong array selection and display the intended rows without admin or support intervention.

## Assumptions

- Use /data, retain the 5,000-row limit for every source, show update age on public shares, and omit hidden columns from CSV. These resolve the PRD’s four open questions.
- Clean offboarding takes precedence over the proposed 30 days of continued account use. The grace period preserves displayed rows and gives admins time to transfer ownership.
- Anonymous shares and shared exports have no reader identity. For personalized tables they show a sign-in-required placeholder and never reuse a member’s rows. A private export for an authenticated reader may include only that reader’s saved rows.
- Write-only credentials take precedence over literal reproduction in diagnostics. A copied command requires the operator’s own credentials. Internal access on cloud means access to approved gateways, without granting tenants access to hosting infrastructure.
- An owner authorizes publication of the chosen Sheets range. A different editor can propose another range or sheet while keeping the owner, but accessing newly selected private data requires that owner’s approval or an explicit switch to the editor’s own account.
- The freshness target assumes a reachable source. The five-minute scheduling cadence permits up to one check interval of background delay. Manual refresh bypasses ordinary reuse, and concurrent equivalent refreshes share one retrieval.
- The existing document, sharing and download permissions, a reachable HTTP source or a valid Google grant, and the workspace rollout setting determine availability. Source write-back, direct database connections, charts, formulas, computed columns and joins are outside this release.
