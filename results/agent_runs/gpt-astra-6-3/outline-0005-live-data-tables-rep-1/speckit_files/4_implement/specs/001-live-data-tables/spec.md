# Feature Specification: Live Data Tables

**Feature Branch**: Detached checkout, feature directory `001-live-data-tables`  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Live Data Tables PRD v0.7, 7 December 2026, targeting Outline 1.15.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keep a runbook current (Priority: P1)

An admin connects Inventory once. A warehouse editor adds Rotterdam stock to a runbook. Readers see current quantities without asking for inventory accounts.

**Why this priority**: This replaces repeated manual edits across many documents.

**Independent Test**: Connect a sample inventory service, publish two tables for the same warehouse, change stock and compare both tables with the source request history.

**Acceptance Scenarios**:

1. **Given** an admin tests and saves Inventory for Operations, **when** a member browses Data settings, **then** they see its creator and availability, cannot open its settings and only see it in the Operations picker.
2. **Given** 80 records under a nested array, **when** an editor selects the array, previews 50 rows, renames Quantity and inserts, **then** a guest sees all 80 rows with the chosen headers.
3. **Given** both tables are due, **when** readers open them concurrently, **then** one retrieval updates both. An editor can force another update before expiry.
4. **Given** an existing table moves outside Operations, **when** the document opens, **then** the table still loads. Deleting Inventory instead displays “Source removed” and starts the retention period.

### User Story 2 - Publish a reference table from a link (Priority: P1)

A writer links a public regions file and publishes it on a custom domain.

**Why this priority**: This gives editors a self-service path and keeps public reference material current.

**Independent Test**: Insert a CSV without a connection, share the document and compare visitor, reader and exported views.

**Acceptance Scenarios**:

1. **Given** a file with three headers, **when** the writer selects two columns, **then** visitors see those two columns and the last update time without refresh controls.
2. **Given** two readers, **when** one filters and sorts, **then** the other view stays unchanged and only a reader with download rights can save the visible selection.
3. **Given** a saved result and an unavailable source, **when** the writer exports, **then** static formats contain the saved rows. Reimporting Markdown or JSON restores one live block with the original settings.

### User Story 3 - Share a private spreadsheet responsibly (Priority: P1)

Finance publishes an approved KPI range. Colleagues maintain the table and can take over when its owner leaves.

**Why this priority**: The spreadsheet may contain other confidential information and access depends on a person.

**Independent Test**: Use a private sheet, two editors with different Google access and a reader without Google access. Suspend the original author and transfer ownership.

**Acceptance Scenarios**:

1. **Given** an author connects Google and inserts KPIs!A1:H40, **when** a reader opens the page, **then** the published values appear without Google sign-in.
2. **Given** a teammate edits headers or schedule, **when** the next refresh runs, **then** the author stays unchanged. A different range outside the approved selection requires fresh authorization before preview or retrieval.
3. **Given** a suspended author, **when** refresh is due, **then** no request uses their account, the previous result remains dated and the admin can find and reassign affected tables. Successful takeover resumes updates.

### User Story 4 - Show each reader their shifts (Priority: P2)

An admin enables reader identity for a rota connection.

**Why this priority**: Personalized rows are useful only if they remain private.

**Independent Test**: Open one rota as two members and an anonymous visitor, then repeat after a scheduled update.

**Acceptance Scenarios**:

1. **Given** distinct rotas, **when** each member opens the document, **then** the source receives that reader’s email and ID and each sees only their shifts.
2. **Given** a member has loaded shifts, **when** a visitor opens a public share, **then** a sign-in notice replaces the table and no personal rows are disclosed.

### User Story 5 - Diagnose a broken table (Priority: P2)

An editor checks a failed preview or saved table, corrects its path and refreshes.

**Why this priority**: Self-service recovery reduces support requests.

**Independent Test**: Return malformed data, inspect the failure, copy the request and retry with a valid path.

**Acceptance Scenarios**:

1. **Given** a failed preview, **when** the editor inspects it, **then** request details, response sample and parse failure explain the problem without revealing credentials or changing published data.
2. **Given** a failed refresh, **when** a reader views the table, **then** the previous rows are marked stale without diagnostics. A successful retry clears the warning and advances the timestamp.

### Edge Cases

- An empty array shows zero rows. A missing array, malformed file or missing selected column reports a mapping problem without silently substituting another field.
- A sixth redirect, disallowed destination, timeout or oversized response stops retrieval. A page or row limit instead shows bounded results with a truncation notice when more data exists.
- A revoked share, deleted block or unrelated document identifier grants no access even if a result exists. Repeated pastes produce independently editable blocks.
- A manual table with no result prompts an editor to refresh. A public visitor sees “Data not loaded yet” and initiates no retrieval.
- If permission changes during retrieval, recheck eligibility before publishing. An older response cannot replace a newer result or a changed configuration.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01**: Settings → Data MUST let workspace admins alone create, inspect settings, test, edit and delete named connections. Test sends GET to the HTTP or HTTPS base address and reports status or failure. Members see only identifier, name, sign-in type, creator and availability in the directory.
- **FR-02**: Support no sign-in, bearer token, named header or query key, and username with password. Protect stored secrets and allow replacement only. Never return saved secrets in settings, content, diagnostics, downloads or logs.
- **FR-03**: Admins MUST choose all or selected workspace collections. Offer and authorize new connection selections and previews only where available. Preserve established tables through moves and subsequent picker restrictions. A copied reference alone cannot confer new source access.
- **FR-04**: Admins alone control “Reach internal services”, initially on for self-hosted and off for cloud. Apply it to connections and links, including tests, previews and every subsequent destination. Respect operator network boundaries, including approved cloud gateways. Leave unrelated Outline network preferences unchanged.
- **FR-05**: Only document editors may insert or configure blocks through /data → From a connection, From a link or From Google Sheets. Accept a relative path with optional query appended beneath the configured base, a direct HTTP or HTTPS CSV or JSON link without credentials, or a spreadsheet link and range.
- **FR-06**: Keep connection requests within the approved origin and base path. Check every redirect and next page before sending data, including resolved network destinations. Never forward credentials or identity outside their approved scope. Reject local machine and infrastructure metadata destinations even with internal access enabled.
- **FR-07**: Follow up to five redirects per page and pagination indicated by a next Link header or top-level next or links.next. Preserve authorized settings. Stop at 20 pages or 5,000 rows across pages. Limit each retrieval to 15 seconds and 10 MB while receiving data. Report the limit reached.
- **FR-08**: Show up to the first 50 rows in an unpublished preview. Allow root or nested JSON array selection, use first-row headers for CSV and Sheets, and let editors select, order and rename columns. Apply the 5,000-row limit and truncation notice to every source.
- **FR-09**: Give each block a stable document-local identity. Version its source reference, path or link, array selection, spreadsheet, range, author where applicable, ordered field keys and labels, and schedule. Preserve settings through history, restoration, copy/paste, duplication, templates, moves and round trips. Repair missing or duplicate identities without linking independent edits.
- **FR-10**: Document and share content MUST include block configuration separately from rows. Resolve results from the current block in the authorized document or active share. Revalidate workspace, document, source and audience rights on every operation. Imported settings cannot grant authority over a connection or personal account.
- **FR-11**: Render using ordinary document table conventions on desktop and mobile. Readers including guests and viewers may temporarily sort and filter without changing shared content or contacting the source. CSV download requires document download permission and follows current visible rows, order and labels.
- **FR-12**: Support five minutes, 15 minutes, one hour (default), six hours, daily and manual only. Populate on insertion. Editors may use “Refresh now” at any time subject to limits. Limit previews and forced refreshes each to 20 per user per minute and explain when to retry.
- **FR-13**: Serve fresh saved rows immediately. For scheduled tables viewed within seven days, check every five minutes and refresh when due. Resume on authenticated access after inactivity. Manual-only tables retain their last snapshot until explicit refresh. Keep successful results through temporary cache loss.
- **FR-14**: Combine concurrent equivalent loads across documents and use the shortest participating automatic interval. Send at most one scheduled retrieval per interval. Separate workspaces, source settings, access grants, personal identities and differing requests. Apply each table’s mapping independently. An explicit refresh or unpublished preview may bypass freshness.
- **FR-15**: “Send reader identity” defaults off. When enabled send the authenticated reader’s email and Outline ID as X-Outline-User-Email and X-Outline-User-Id. Isolate rows, diagnostics, scheduled work and downloads by eligible reader. Never substitute another reader or publish personal results anonymously.
- **FR-16**: Any member may connect read-only Google Sheets access in Settings → Integrations → Google Sheets. Record the inserting member as author and renew access only while authorized. Readers need no source account. Editors can change link, range, columns and interval while retaining the author, subject to FR-17.
- **FR-17**: Require author approval for reads beyond their authorized spreadsheet and range. “Use my Google account” transfers authorship to an editor after verifying access. Reject unapproved changes without exposing new values or losing the previous configuration.
- **FR-18**: On Google disconnect show “Reconnect Google” to editors and retain the last dated result for readers. On suspension or removal immediately cease personal account use, list affected tables under Settings → Data → Needs a new owner and allow admins to bulk reassign to consenting members with verified access. Report failures per table. Retain frozen results for 30 days after departure, then clear unreassigned results.
- **FR-19**: Deleted connections MUST stop fetching immediately. Display “Source removed” with the last permitted rows for 30 days, then show only the placeholder.
- **FR-20**: Display relative last-success time to signed-in readers and public visitors, including custom domains. Shares and exports use saved results only. Visitors cannot refresh or inspect. Show “Data not loaded yet” when no eligible result exists, except for more specific access or removal notices.
- **FR-21**: HTML, Markdown and PDF exports MUST include a static table of the latest permitted mapped values. Markdown also retains recoverable configuration. JSON preserves live configuration. Reimport must avoid duplicate static content and request reconnection where authority is missing.
- **FR-22**: Editors alone may inspect the last attempt and preview, including method, full address with query, request and response headers, status, duration, first 64 KB of raw response and parse outcome. “Copy as cURL” reproduces the request with safely quoted arguments and explicit placeholders for protected values. Conceal secrets, cookies and other readers’ identities throughout, including echoed values.
- **FR-23**: Distinguish empty results, loading, stale data and failure. Preserve the last compatible successful rows and time on failure, provide actionable editor guidance and keep raw errors out of reader views. Preview attempts never change saved results.
- **FR-24**: Record connection creation, changes, deletion and internal access changes with actor and workspace. Track table identifier, source category, status, duration, byte and row counts and result reuse per load. Report source error rates, reuse rate and 95th percentile retrieval duration without recording content or credentials.
- **FR-25**: Operators MUST be able to disable the feature entirely, overriding rollout and stopping new reads, background refreshes and configuration actions while preserving document blocks. Default instance availability is enabled. Restrict beta to design partners from 1 March 2027 and enable generally at the targeted 27 April 2027 release.

### Key Entities *(include if feature involves data)*

- **Workspace connection** — Admin-managed source, sign-in, creator, collection availability and optional reader identity policy.
- **Live table block** — Versioned document element describing one source selection, presentation and refresh schedule.
- **Google authorization** — A member’s read-only access and approved table scope, transferable through verified ownership changes.
- **Result** — Audience-bound rows with last success, freshness, truncation and retention state. Multiple authorized blocks may reuse equivalent data.
- **Inspection record** — Protected details of the latest attempt, independent of the last successful result.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01**: Within 60 days of general availability, at least 25% of workspaces with over 50 members have created a live table.
- **SC-02**: Median load time for pages with fresh results differs by at most 50 ms from comparable pages with ordinary tables under matched conditions.
- **SC-03**: Fewer than 2% of loads end in an issue requiring support. Track fewer than 20 related tickets per 1,000 active tables as a separate support indicator.
- **SC-04**: Tickets tagged tables concerning stale data fall at least 50% in the first full quarter after launch compared with the prior quarter.
- **SC-05**: At least 90% of ordinary table loads reuse available results. Thirty pages requesting identical authorized data within one interval cause at most one source retrieval.
- **SC-06**: In acceptance trials, at least 9 of 10 editors independently insert a table and correct a seeded mapping error using the inspector.
- **SC-07**: In scheduled trials with healthy sources, every active automatic table starts refreshing by the first five-minute check at or after expiry. No tested offboarding, public share or personalized view exposes another reader’s rows or uses a departed member’s account.

## Assumptions

- The four open choices resolve to /data for discovery, 5,000 rows including Sheets, visible columns only for CSV and relative timestamps for public visitors.
- Clean offboarding takes priority over the proposed 30 days of continued Google access. The grace period preserves previously published values only. Voluntary disconnect retains the last result until replacement or table deletion.
- Author approval covers the originally selected range and subsets. Expansion or switching spreadsheets requires renewed approval or takeover. This preserves teammate editing without delegating unrestricted Google access.
- Secret replacement and reader privacy take precedence over literal diagnostic reproduction. Public personalized blocks show a sign-in notice. Ordinary shares count as views for scheduling but never trigger a direct source request.
- Existing grants survive collection moves. New copies and imports preserve settings but require destination eligibility. Manual snapshots are independent of automatic updates elsewhere. The time and size budgets apply to the complete retrieval.
- Markdown carries both readable rows and restorable settings. Exporters use the requesting reader’s permitted view. Source authors are responsible for selecting data suitable for the document audience.
- Dependencies include existing document permissions, sharing, revision history, download controls, operator network policy and Google consent. Live tables are read-only. Direct database connections, charts, formulas, computed columns, joins and write-back are outside this release.
- The support proxy has a different denominator from the load error rate, so both are tracked separately. The editor trial threshold is an assumed measure of self-service success.
