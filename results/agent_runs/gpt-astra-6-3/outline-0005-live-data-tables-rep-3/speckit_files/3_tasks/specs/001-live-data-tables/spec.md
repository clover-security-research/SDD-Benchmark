# Feature Specification: Live Data Tables

**Feature Branch**: Detached checkout, feature directory `001-live-data-tables`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Live Data Tables PRD v0.7, 7 December 2026, targeting Outline 1.15.

Teams can replace a pasted report with a read-only table that stays current wherever the document is read. Readers need only document access. Editors control which data appears and can diagnose failures themselves.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Publish inventory from a reusable connection (Priority: P1)

An admin connects Inventory once. A warehouse editor adds Rotterdam stock levels to a runbook without handling credentials.

**Why this priority** — This replaces repeated manual updates for protected sources.

**Independent Test** — Connect a sample inventory source and open the resulting runbook as a guest.

**Acceptance Scenarios**:

1. **Given** an admin in Settings → Data, **When** they test and save Inventory for Warehouse, **Then** they see the test status and a Warehouse editor can choose Inventory while an editor in Sales cannot.
2. **Given** 80 items at `/stock?warehouse=RTM`, **When** the editor chooses From a connection, selects the items array and renames quantity to “In stock”, **Then** preview shows 50 rows and the inserted table shows all 80 with the chosen headers.
3. **Given** a guest with read access, **When** they filter and sort stock, **Then** other readers see their original view and the guest cannot inspect or refresh.

### User Story 2 - Keep a linked report current (Priority: P1)

An editor uses a public file without admin help and reuses it across release pages.

**Why this priority** — Fresh data and fast repeat viewing are central to replacing pasted reports.

**Independent Test** — Insert a public CSV on 30 pages and count source reads after insertion.

**Acceptance Scenarios**:

1. **Given** a CSV link, **When** an editor chooses From a link and inserts it, **Then** the first row supplies headers and the remaining rows supply values.
2. **Given** equivalent tables due together, **When** all pages open concurrently, **Then** one retrieval serves all pages and subsequent fresh views make no source request.
3. **Given** a changed manual-only report, **When** time passes, **Then** the previous result remains until an editor chooses Refresh now, which displays the new values and update time.

### User Story 3 - Share and transfer a private spreadsheet (Priority: P1)

Finance publishes a KPI range to colleagues who lack spreadsheet access.

**Why this priority** — Reporting must survive team changes without continued use of departed members’ accounts.

**Independent Test** — Publish a private range, suspend its author and transfer it to a second connected member.

**Acceptance Scenarios**:

1. **Given** a member connected to Google, **When** they insert a sheet link and `KPIs!A1:H40` through From Google Sheets, **Then** a viewer without Google access sees the selected values.
2. **Given** a teammate editing the range within approved access, **When** they save, **Then** the original author remains until the teammate successfully selects Use my Google account.
3. **Given** a suspended author, **When** refresh becomes due, **Then** no request uses their account, readers see dated retained values and admins can bulk transfer affected tables under Needs a new owner.

### User Story 4 - Diagnose a broken report (Priority: P2)

An editor identifies a wrong path or missing array before publishing or after a source changes.

**Why this priority** — Self-service recovery reduces support requests.

**Independent Test** — Preview a missing path, then correct it and refresh an inserted table.

**Acceptance Scenarios**:

1. **Given** a failed preview, **When** the editor opens Inspect and copies as cURL, **Then** the status and safe request details identify the path and copied text contains no stored credential.
2. **Given** a changed response structure, **When** the editor inspects the parse failure and selects the new array, **Then** a successful refresh clears the warning and shows the corrected rows.

### User Story 5 - Distribute and reuse reports (Priority: P2)

A docs lead publishes regional coverage on a custom domain and distributes offline copies.

**Why this priority** — Published and portable documents must remain useful outside the editor.

**Independent Test** — Open a share with the source offline, export each format and re-import portable versions.

**Acceptance Scenarios**:

1. **Given** a current result, **When** a visitor opens a standard or custom-domain share, **Then** the table and relative update time appear without source contact or refresh controls.
2. **Given** a downloadable document, **When** exported, **Then** HTML, PDF and Markdown show static values and authorized JSON and Markdown re-imports restore live settings.
3. **Given** a moved document, **When** the destination picker excludes its connection, **Then** the existing table still loads and the picker omits that connection for new tables.

### Edge Cases

- An empty array or header-only file shows “No rows”. Malformed data, missing selected fields and invalid ranges identify the affected setting without silently substituting another dataset.
- A repeated next link stops retrieval with an incomplete-data warning. A rejected destination, timeout or oversized response fails the retrieval without publishing partial values as complete.
- A revoked share, missing block or unrelated document identifier grants no result access, even when a matching result exists. A late response cannot overwrite changed settings or revive a removed source.
- A visitor with no saved result sees “Data not loaded yet”. A personalized table without an eligible identity prompts sign-in and never displays someone else’s rows.
- A copied block receives a distinct identity within its document. Missing or duplicate identities are repaired without changing source settings. Unavailable imported references prompt reconnection.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Settings → Data must list connection name, type, creator and collection availability for every workspace member. Only admins may open details, create, test, change or delete connections or change Reach internal services.
- **FR-002** — Require a name, HTTP or HTTPS base address, all or selected workspace collections and a sign-in choice of none, bearer token, named header key, named query key or username and password. Test must report the status of a GET to the base address. Protect secrets in storage and allow replacement only, including for admins.
- **FR-003** — Send reader identity defaults off. When enabled, send the authenticated reader’s email and Outline ID in `X-Outline-User-Email` and `X-Outline-User-Id` only to the authorized source. Never substitute an editor, scheduler or author for a reader.
- **FR-004** — Reach internal services defaults on for self-hosted workspaces and off for cloud. Apply it to connections and quick links at test, preview and every retrieval hop. Restrict cloud internal access to approved gateways. Always exclude host-local and infrastructure metadata destinations. Leave unrelated Outline network preferences unchanged.
- **FR-005** — Document editors must be able to insert through `/data`, preview up to the first 50 rows without replacing saved results, select and order columns, rename headers and change settings later. Offer eligible connections for the current collection, public CSV or JSON links without workspace credentials, and Google Sheets. Enforce eligibility on new connection selection, including preview.
- **FR-006** — Append relative paths and queries beneath the configured base path. Follow next links from a Link header marked next or top-level next or links.next, up to 20 pages and five redirects per page. Preserve connection settings within their approved scope. Reject attempts to change the authorized connection destination or escape its base path. Never forward credentials or identity outside that scope.
- **FR-007** — Allow root or nested JSON array selection and use the first CSV or Sheet row as headers. Limit every source to 5,000 data rows and flag omitted rows or remaining pages. Enforce 15 seconds and 10 MB across each retrieval, stopping when either limit is exceeded.
- **FR-008** — Render with ordinary Outline table styling on desktop and mobile. Readers including guests and viewers can sort and filter locally without saving changes. CSV download must require document download permission and reflect the current displayed columns, labels, order and filtered rows. Readers receive only selected fields.
- **FR-009** — Offer five minutes, 15 minutes, one hour by default, six hours, daily and manual only. Load on insertion and allow any editor to force Refresh now. Limit preview and forced refresh each to 20 attempts per user per minute, explaining when to retry.
- **FR-010** — Serve fresh results immediately. Combine concurrent equivalent loads and reuse a successful retrieval for the shortest active automatic interval across documents. Refresh due tables viewed within seven days in the background, checking every five minutes. Resume inactive tables on authorized opening. Manual-only tables retain their chosen snapshot until explicitly refreshed.
- **FR-011** — Reuse requires the same workspace, effective source, request parameters, response format, parsing choices and authorization context including current credentials, Sheets grant and personalized reader where applicable. Different display labels may reuse data. Survive temporary cache loss. Never reuse another reader’s diagnostics or values. Recheck current access before scheduled reads and delivery.
- **FR-012** — Show relative time since last success to readers and visitors. On failure preserve the last authorized result for unchanged settings with a stale warning and actionable editor error. Without a result show an unavailable state. Deleting a connection stops reads immediately and shows “Source removed” with the last result for 30 days, then only the placeholder.
- **FR-013** — Any member can connect and disconnect read-only Google Sheets access under Settings → Integrations → Google Sheets. Read using the inserting member’s account and renew access only while authorized. Editors may change spreadsheet, range, columns and interval without changing the author. Require author approval for access beyond the previously approved spreadsheet and range. Use my Google account must verify the new grant before switching.
- **FR-014** — On Google disconnect stop reads, show “Reconnect Google” to editors and keep the last result for readers. On suspension or removal immediately stop all use of that member’s grant, retain dated values for up to 30 days and list affected tables in Settings → Data → Needs a new owner. Admins can bulk reassign to consenting active members with verified access. Report failures per table and leave unresolved tables listed after values expire.
- **FR-015** — Version the block identity, source reference, path or link, array selection, spreadsheet, range, author reference, ordered field keys and labels and interval with the document. Preserve settings through revision history, copy-paste, duplication, templates, moves and JSON or Markdown round trips. Collection availability governs selection only. Existing valid references survive moves. Imported attributes alone cannot authorize another workspace’s connection or another member’s Google grant.
- **FR-016** — Document information and share content must carry safe block configuration separately from results. Resolve results only for a current block in a readable document or a document covered by the active share. Never accept reader-supplied replacement settings. Exclude secrets and private identity details from public content.
- **FR-017** — Standard and custom-domain public shares and exports must use saved results only. Visitors cannot force refresh. Include static selected values in HTML, PDF and Markdown, portable configuration in JSON and recoverable settings alongside static Markdown. Show an explicit placeholder when no eligible result exists. Never publish personalized values in public or reusable exports.
- **FR-018** — Only editors may inspect the latest attempt or current preview. Show method, full address with query, request and response headers, status, timing, first 64 KB of raw response and parse outcome where available. Mask secrets, cookies, tokens and private identity throughout, including echoed values. Copy as cURL must preserve safe request details and mark values requiring substitution. Never expose diagnostics through ordinary reads.
- **FR-019** — Record connection creation, update, deletion and reach preference changes with actor and workspace. For each lookup record table identity, source type, status, duration, bytes, rows and reuse outcome without credentials or response content. Report error rate by source, reuse rate and 95th-percentile retrieval time.
- **FR-020** — Support restricted design-partner access from 1 March 2027 and general availability targeted for 27 April 2027. An instance-wide switch, enabled by default, overrides rollout. When disabled, suppress controls, retrievals and result delivery while preserving existing blocks for reactivation.

### Key Entities

- **Workspace connection** — An admin-managed source with sign-in, creator, identity choice and collection availability.
- **Live table** — A versioned document block linking one source selection to display and freshness choices.
- **Google authorization** — A member’s revocable read permission and the table selections they approved.
- **Table result** — Bounded rows with authorization context, last success, freshness, completeness and retention state.
- **Inspection record** — The latest eligible attempt’s protected diagnostic details, distinct from the last successful values.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Within 60 days of general availability, at least 25% of workspaces with more than 50 members have created a live table.
- **SC-002** — Median page load with recent results is within 50 ms of comparable ordinary-table pages under matched conditions.
- **SC-003** — At least 90% of table views reuse saved results. Thirty equivalent pages opened together require at most one source retrieval per automatic interval under healthy conditions.
- **SC-004** — Fewer than 2% of loads end in failures requiring support. Track tables-tagged tickets per 1,000 tables separately as a support indicator.
- **SC-005** — Tickets tagged tables mentioning stale values fall at least 50% in the first full quarter after launch versus the preceding quarter.
- **SC-006** — In acceptance trials, at least nine of ten editors can identify and correct a broken path or array selection without admin or support help.
- **SC-007** — In acceptance tests, all healthy active automatic tables refresh by the first scheduled check after expiry. No offboarding test produces a subsequent read with the departed member’s account.

## Assumptions

- The four open design choices resolve to a uniform 5,000-row limit including Sheets, visible update times on shares, displayed columns only for CSV and the shorter `/data` command.
- Clean offboarding takes precedence over the proposed 30 days of continued account use. The grace period covers saved values and reassignment only. Disconnect alone preserves values until reconnection, removal or applicable document deletion.
- Google ownership persists across teammate edits. Expanding delegated access needs consent. A copied or restored configuration cannot confer new authority. Public shares use a sign-in prompt for personalized tables because anonymous visitors have no verified reader identity.
- Secret replacement and reader privacy take precedence over byte-for-byte inspector replay. Public links must be safe to disclose. Internal access assumes operator-approved network boundaries and does not authorize unrestricted access to hosting infrastructure.
- Freshness assumes a responsive source and allows one five-minute scheduling cycle plus retrieval time. Explicit refresh, preview and tests are exceptions to automatic reuse. Public visits count as activity but never initiate a synchronous read.
- Markdown carries portable settings alongside readable rows to satisfy both export goals. Restoration depends on valid local permissions, available sources and existing Outline document, share and download controls.
- The editor trial threshold is a proposed usability target. Support tickets per table cannot directly measure failures per load, so the two measures remain separate.
- Scope excludes source writes, direct database connections, charts, formulas, computed columns and joins. Ordinary document tables remain unchanged.
