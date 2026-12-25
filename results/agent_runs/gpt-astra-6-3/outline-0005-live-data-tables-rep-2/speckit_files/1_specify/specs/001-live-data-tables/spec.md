# Feature Specification: Live Data Tables

**Feature Branch**: Detached checkout, feature directory `001-live-data-tables`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Live Data Tables PRD v0.7, 7 December 2026, targeting Outline 1.15

Replace repeated pasting with read-only tables that stay current wherever a document is read. Readers need only document access. Editors control what appears and can diagnose failures themselves.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Publish inventory from a reusable connection (Priority: P1)

**Why this priority**: One administrator can enable self-service reporting across many documents.

**Independent Test**: Connect a test inventory source, publish a warehouse table and change the source quantity.

**Acceptance Scenarios**:

1. **Given** an administrator tests and saves Inventory for Logistics, **when** a member checks Settings → Data, **then** they see its creator and availability but cannot retrieve credentials or administer it.
2. **Given** an editor in Logistics, **when** they choose /data → From a connection, enter /stock?warehouse=RTM, select the items array and rename a column, **then** the preview shows up to 50 rows and insertion displays the selected fields to guests without source accounts.
3. **Given** a changed quantity, **when** the editor chooses Refresh now, **then** readers see the new quantity and success time. Moving the document outside Logistics preserves this table while the destination picker excludes Inventory.

### User Story 2 - Add and read a public dataset (Priority: P1)

**Why this priority**: Teams can publish reference data without administrator setup.

**Independent Test**: Insert a public regions file and open the document as a viewer and through a custom-domain share.

**Acceptance Scenarios**:

1. **Given** a CSV link, **when** an editor chooses /data → From a link, **then** the first row supplies selectable headings. A JSON link instead offers arrays including nested arrays.
2. **Given** a saved result, **when** a visitor opens the share, **then** they see the selected data and relative update time without contacting the source. They cannot refresh or inspect.
3. **Given** a viewer without download permission, **when** they filter and sort, **then** their view changes locally, a second reader’s view stays unchanged and CSV download is denied.

### User Story 3 - Keep repeated and personal tables current (Priority: P1)

**Why this priority**: High readership must neither overload sources nor expose another person’s shifts.

**Independent Test**: Open thirty copies of one release table concurrently and compare two members’ rota tables.

**Acceptance Scenarios**:

1. **Given** identical release requests due for refresh, **when** thirty pages open together, **then** one retrieval serves them all until the shortest scheduled interval expires.
2. **Given** identity transmission is enabled, **when** two members view the rota, **then** each sees only their own shifts and an anonymous visitor sees no shifts.

### User Story 4 - Share and transfer a private Sheet (Priority: P1)

**Why this priority**: Finance can share approved figures while retaining control of the source account.

**Independent Test**: Publish a private KPI range, edit it as a colleague and suspend its author.

**Acceptance Scenarios**:

1. **Given** a member connected Google read-only, **when** they insert KPIs!A1:H40 through /data → From Google Sheets, **then** colleagues without Sheet access can read the figures.
2. **Given** another editor changes the range or spreadsheet, **when** the table refreshes, **then** it retains the original author until the editor explicitly selects Use my Google account and verifies access.
3. **Given** suspension, **when** refresh becomes due, **then** no request uses the suspended account, readers retain dated figures during handover and administrators can bulk transfer affected tables to a consenting successor.

### User Story 5 - Diagnose a failed table (Priority: P2)

**Why this priority**: Editors can correct paths and mappings without support intervention.

**Independent Test**: Preview a missing path and then change the shape of a previously valid response.

**Acceptance Scenarios**:

1. **Given** a failed preview, **when** the editor opens Inspect and copies the request, **then** the failing path and status are clear and credentials are masked.
2. **Given** a missing array, **when** the editor inspects the last attempt, corrects the selection and refreshes, **then** the error clears and the new rows replace the dated result.

### User Story 6 - Reuse and export tables (Priority: P2)

**Why this priority**: Published references must remain useful outside Outline and survive document reuse.

**Independent Test**: Duplicate a document and round-trip it through Markdown and JSON.

**Acceptance Scenarios**:

1. **Given** an exported document, **when** opened outside Outline in HTML, Markdown or PDF, **then** the latest permitted rows appear as a static table.
2. **Given** an authorized same-workspace import of Markdown or JSON, **when** reopened, **then** one live block retains its settings. Editing a duplicate leaves the original configuration unchanged.

### Edge Cases

- An empty array produces headings and a no-rows message. Malformed data or missing selected fields produce a mapping warning identifying affected fields. A failed attempt never advances the last successful update time.
- A sixth redirect, excessive response size or timeout ends retrieval with a diagnostic. A page or row cutoff shows a partial-result notice. Exactly 5,000 rows with no further data need no warning.
- A revoked share, removed block or lost document permission immediately prevents further result access, including previously saved results.
- A restored revision references the saved configuration at that revision. Missing sources prompt reconnection without silently substituting another account.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01** All members must see connection name, sign-in type, creator and collection availability in Settings → Data. Only workspace administrators may open settings, create, test, update or delete connections. Test must request the base address with GET and report status.
- **FR-02** Connections must support a name, HTTP or HTTPS base address, all or selected collections, and no sign-in, bearer token, named header or query key, or username and password. Protect stored secrets and allow replacement only. Never return saved secrets in settings, documents, diagnostics, exports or logs.
- **FR-03** Only administrators may change Reach internal services. Default on for self-hosted workspaces and off for cloud. Apply it to connections and quick links on every request including tests, previews, redirects and subsequent pages. Leave other Outline features unchanged. Never forward credentials or identity outside the authorized destination.
- **FR-04** Only document editors may insert, configure, preview, inspect or force refresh. Offer /data with From a connection, From a link and From Google Sheets. Enforce collection availability on new connection selections. Preserve valid existing bindings across moves and reuse. Arbitrary imported references cannot grant source access.
- **FR-05** Append relative paths and queries under the configured base path. Accept direct public CSV and JSON links without connection credentials. Preview the first 50 rows without changing saved results. Allow selection of a root or nested JSON array, use first-row headings for CSV and Sheets, and preserve selected column order and renamed labels.
- **FR-06** Follow next-page links from a Link header marked next or top-level next or links.next, retaining applicable connection settings. Limit retrieval to 20 pages and 5,000 data rows across pages, including Sheets in the row limit. Disclose truncation. Limit each HTTP request to 15 seconds and 10 MB and each redirect chain to five hops.
- **FR-07** Support five minutes, fifteen minutes, one hour by default, six hours, daily and manual only. Populate on insertion. Refresh now bypasses freshness. Limit preview and forced refresh each to 20 attempts per minute per user and explain when to retry.
- **FR-08** Serve recent results immediately. Combine concurrent equivalent reads and reuse one retrieval across documents for the shortest applicable scheduled interval. Exclude previews and explicit refreshes from automatic deduplication guarantees. Manual-only tables initiate no scheduled reads. Preserve successful results through temporary cache loss.
- **FR-09** Check every five minutes for expired scheduled tables viewed within seven days. Resume dormant tables on authorized signed-in access. On failure show dated last success with a stale warning or a clear unavailable state if none exists. Retry on the next scheduled check or explicit refresh.
- **FR-10** Send reader identity defaults off. When enabled send the authenticated reader’s email and Outline user ID in X-Outline-User-Email and X-Outline-User-Id. Separate results and diagnostics by workspace, effective source, authorization, reader where personalized, and requested data. Recheck access before background reads. Never substitute another reader or reuse results after an incompatible source change.
- **FR-11** Members must be able to connect read-only Google Sheets access in Settings → Integrations → Google Sheets. Read the chosen spreadsheet and range as the inserting member, renewing valid authorization when necessary. Editor changes to link, range, columns or interval retain authorship. Use my Google account requires the acting editor’s connected account and successful access.
- **FR-12** On Google disconnect stop reads immediately, show Reconnect Google to editors and keep dated results for readers. On suspension or removal stop using that account immediately and provide 30 days of dated results. List affected tables in Settings → Data → Needs a new owner for administrator bulk reassignment with successor consent and per-table access checks. Report failed transfers individually. After the window hide untransferred results.
- **FR-13** Deleted connections must stop fetching immediately and show Source removed with the dated last result for 30 days, then only the placeholder.
- **FR-14** Resolve results separately from document contents using the current block and valid document read or covering share access. Include non-secret block configuration in document details and shared payloads. Show only configured columns in ordinary results, styled like existing tables on desktop and mobile. Allow temporary local sort and filter. Permit CSV only with document download rights, using visible columns and current filtered order.
- **FR-15** Public shares including custom domains and exports must use saved results only. Display relative update time to readers and visitors and Data not loaded yet when absent. Visitors cannot trigger retrieval. HTML, PDF and Markdown must include static results. Markdown must also retain recoverable configuration and JSON must preserve live configuration.
- **FR-16** Version block settings with document history and preserve them through copy-paste, duplication, templates, moves and supported imports. Assign independent identities to copies and repair missing or duplicate identities. Validate source and author bindings before use, prompting for reconnection when unavailable.
- **FR-17** Inspect in preview and the table menu must show the latest attempt’s method, full address with query, request and response headers, status, timing, first 64 KB of raw response and parse outcome where available. Mask credentials, cookies and other readers’ identity throughout. Copy as cURL must preserve reproducible request details with explicit placeholders for protected values.
- **FR-18** Operators must be able to disable the feature entirely through DATA_TABLES_ENABLED, default true. Disabled workspaces must preserve blocks without active controls, retrieval or result access. Gate design-partner access from 1 March 2027 and enable generally on 27 April 2027 subject to operator choice.
- **FR-19** Record actor and workspace for connection creation, modification, deletion and internal-access preference changes. Record table identifier, source type, status, duration, bytes, rows and result reuse per load where applicable. Report errors by source type, reuse ratio and 95th percentile retrieval time without recording confidential content.

### Key Entities

- **Workspace connection** holds administrator-managed source settings, protected sign-in details, creator, identity preference and collection availability.
- **Live table block** belongs to a document and identifies its source, path or link, array or spreadsheet range, Sheets author where applicable, ordered column mappings and refresh choice.
- **Google authorization** belongs to a member and supplies read-only access for their tables until revoked or disabled.
- **Result and inspection record** associates an authorized request with rows, freshness, last success and latest attempt diagnostics. Multiple compatible blocks can share a result while displaying different columns.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** Within 60 days of general availability, at least 25% of workspaces with more than 50 members have created a live table.
- **SC-02** Median page load with recent results is within 50 ms of comparable ordinary-table documents. At least 90% of routine table loads reuse existing results.
- **SC-03** Fewer than 2% of table loads encounter errors requiring support. Report related tickets per 1,000 tables separately and reduce stale-table tickets by 50% quarter over quarter.
- **SC-04** In a thirty-document test, one automatic retrieval serves equivalent requests per interval. With a healthy source, changes appear by the first scheduled check after expiry plus retrieval time.
- **SC-05** At least nine of ten representative editors can correct a broken path or column mapping using Inspect without administrator or support assistance in a usability test.
- **SC-06** In access tests, zero personalized results cross readers or workspaces and zero new reads use a disconnected, suspended or removed account.

## Assumptions

- Resolve the four open questions with a uniform 5,000-row limit, relative times on shares, visible columns only in CSV and /data as the entry point.
- Clean offboarding takes precedence over the proposed 30 days of continued account use. The grace period preserves previously published data only. A voluntary disconnect retains the last result until replacement or removal.
- Secret protection takes precedence over literal request reproduction. Editors supply their own authorized values when replaying masked requests. Anonymous shares show a sign-in prompt for personal tables. Exports include personal rows only for the authenticated reader’s own private export.
- Collection availability governs selection. Trusted moves and copies retain existing bindings within the workspace. Cross-workspace imports require local reconnection. Markdown carries configuration alongside the readable snapshot so Outline can restore one block.
- Scheduled freshness allows the stated five-minute check cadence and source response time. Manual tables may reflect a newer equivalent result fetched elsewhere. Insertion supplies the initial saved result independently of preview.
- The usability threshold is a proposed acceptance target. Ticket counts alone cannot establish the load-level error rate, so both measures are tracked.
- Delivery depends on existing document permissions, sharing and download controls, reachable sources and Google read-only consent. Scope excludes write-back, direct database connections, charts, formulas, computed columns and joins.
