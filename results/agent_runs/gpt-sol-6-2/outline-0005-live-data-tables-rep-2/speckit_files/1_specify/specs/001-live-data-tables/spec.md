# Feature Specification: Live Data Tables

**Feature Branch**: Detached checkout

**Created**: 2026-12-09

**Status**: Draft

**Input**: Live Data Tables PRD v0.7, targeting Outline 1.15.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Publish a table from a workspace connection (Priority: P1)

An admin connects an inventory service once so editors can publish current stock levels and readers can see them in their runbooks.

**Why this priority**: It replaces repeated manual updates and lets teams reuse one connection across documents.

**Independent Test**: Create an authenticated connection, insert the same inventory table in two documents, and open both as a reader without a source account.

**Acceptance Scenarios**:

1. **Given** an admin has tested and saved a connection for the Operations collection, **when** an editor chooses **From a connection** in that collection, **then** they can preview the first 50 rows, select and rename columns, and insert the table.
2. **Given** two documents use the same source request and access context, **when** readers open both while the result is fresh, **then** both show the rows without a new source request.
3. **Given** the document moves to another collection in the workspace, **when** a reader opens it, **then** its existing table still loads and the picker reflects the destination collection.

### User Story 2 - Publish data from a file link (Priority: P2)

An editor inserts a table from a public CSV or JSON link and publishes it on a custom-domain share.

**Why this priority**: Teams can publish reference data without asking an admin to create a connection.

**Independent Test**: Insert a table from a public CSV and open its custom-domain share in a signed-out browser.

**Acceptance Scenarios**:

1. **Given** a reachable CSV link, **when** an editor previews it and selects columns, **then** the first row supplies headers and the selected columns appear after insertion.
2. **Given** the inserted table has a saved result, **when** a visitor opens the share, **then** the visitor sees the projected rows and update time and can sort or filter locally. The visit triggers no source request.

### User Story 3 - Publish a private Google Sheets range (Priority: P2)

A finance editor shares KPI rows through Outline while keeping access to the spreadsheet itself within Finance.

**Why this priority**: Readers can use company metrics without requesting spreadsheet access.

**Independent Test**: Link a Google account, insert a restricted range, then open the document as a teammate without access to the spreadsheet.

**Acceptance Scenarios**:

1. **Given** an author with spreadsheet access, **when** another editor changes the range, **then** refresh still uses the author's account and readers see the new range once it is loaded.
2. **Given** the author is suspended or removed, **when** refresh is due, **then** their credentials are no longer used, readers can see the last permitted result for up to 30 days, and an admin can reassign the table to a consenting member with access.

### User Story 4 - Diagnose and repair a broken table (Priority: P3)

An editor inspects a failed preview or refresh, fixes the path or column selection, and refreshes the table.

**Why this priority**: Editors can resolve common source errors without waiting for support or a workspace admin.

**Independent Test**: Preview a path that returns an error, inspect it, correct the path, and verify the inserted table updates.

**Acceptance Scenarios**:

1. **Given** an authenticated request fails, **when** an editor opens **Inspect**, **then** they see the status, timing, sanitized request and response details, and the reason parsing failed when applicable.
2. **Given** a previous successful result, **when** a refresh fails, **then** readers see that result with its original update time and stale status. An editor can correct the settings and refresh.

### Edge Cases

- Connection removal shows “Source removed.” The last permitted result is available for 30 days and then expires. With no previous result, only the placeholder appears.
- An uncached share or export shows “Data not loaded yet.” An authorized signed-in opening can load a missing result, including on first use of a manual-only table.
- Timeout, oversized responses, malformed data, empty results, and truncation have distinct outcomes. A valid empty result displays an empty table. Failed requests preserve the last successful result for the same configuration and access context.
- A repeated continuation or an unsafe destination stops traversal. Results limited by the page or row cap show a truncation notice when more data is indicated.
- Missing source bindings after import show a reconnect or reconfigure state. An unresolved binding cannot borrow credentials from another workspace.
- A viewer-specific table on an anonymous share shows a sign-in-required placeholder. The share never shows rows fetched for someone else.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Admins MUST be able to create, test, edit and remove connections in **Settings → Data** with a name, HTTP(S) base URL, authentication method, and availability in all or selected collections. Authentication supports none, bearer token, header key, query key, and username/password. **Test** sends a read-only request to the base URL and shows its status. Stored secrets are replace-only and protected at rest.
- **FR-002** — Workspace members MUST be able to list connections and see names, types, creators and collection availability. Only admins can view or change connection settings or test a saved connection. Availability governs new connection selections. Existing references remain usable after moves or availability changes within the same workspace.
- **FR-003** — Document editors MUST be able to insert a table through **/data**, choosing a connection path with optional query parameters, a public CSV or JSON link, or a Google Sheet link and range. Insertion and configuration changes require edit access. Preview shows up to 50 rows. Editors can select a JSON array, use CSV's first row as headers, and select and rename output columns.
- **FR-004** — The table's source references, row and column selections, and refresh preferences MUST be versioned with the document and survive duplication, copy-paste, templates, moves, revision history and supported JSON or Markdown round trips. Credentials and result histories stay outside the document. Live blocks carry configuration, with rows delivered separately after access checks. Imported references require valid bindings in the receiving workspace.
- **FR-005** — HTTP reads MUST follow supported pagination via a next link in response metadata or the JSON fields next and links.next, bounded by 20 pages, 5 redirects per request, 5,000 output rows, 15 seconds and 10 MB per response. Sheets share the 5,000-row output cap. Show a notice when data is limited. Every destination must satisfy the workspace's destination policy. Credentials and reader identity may be sent only to the configured connection origin.
- **FR-006** — Editors MUST be able to choose 5 minutes, 15 minutes, 1 hour (default), 6 hours, daily, or manual only, and use **Refresh now**. Identical requests within the same workspace and access context reuse a fresh result for the shortest automatic interval among applicable tables. Concurrent requests for that result share one fetch. Explicit refresh bypasses freshness. Automatic refresh covers expired results viewed in the past seven days and stops when source access is revoked. Previews do not publish a saved result. Preview and manual refresh are limited to 20 requests per user per minute each.
- **FR-007** — Admins MUST be able to opt in to sending the signed-in reader's email and Outline user ID on eligible connection requests. Results and diagnostics are isolated by workspace and reader for these connections. Scheduled refresh may use only the authorized reader associated with the result. Publish and export paths without an eligible identity show a placeholder.
- **FR-008** — **Reach internal services** MUST let workspace admins use approved private services, with the preference on by default for self-hosted installations and off for cloud. Private service access requires operator-approved destinations. Editors' public links remain restricted to public destinations. Destination checks apply to the initial request, redirects, and continuation links. Other Outline features retain their existing private-address controls.
- **FR-009** — Members MUST be able to connect a read-only Google account under **Settings → Integrations → Google Sheets**. A table uses the designated member's grant, with independent access checks for different members and workspaces. Any document editor may change the sheet link, range, columns, or interval while retaining that designation. **Use my Google account** switches to the acting editor after validating their access.
- **FR-010** — Disconnection MUST stop use of the Google grant and show **Reconnect Google** to editors. Suspension or removal MUST stop source access immediately and list affected tables under **Settings → Data → Needs a new owner** for bulk reassignment by admins. Show the last permitted result for up to 30 days after a grant becomes unavailable. A replacement owner must explicitly consent and have access to each assigned range.
- **FR-011** — Authorized document readers, including viewers and guests, MUST be able to sort and filter visible rows locally without saving those changes. CSV download follows existing document download permissions and contains only configured visible columns, using their display names. Public shares, including custom domains, show the latest eligible saved result and its update label. Public visitors cannot request a refresh.
- **FR-012** — HTML, Markdown and PDF exports MUST include an eligible saved result as a static table. Markdown also preserves portable block configuration for supported Outline re-import. JSON export preserves live block configuration. Share views and export generation use saved results exclusively. Personalized rows can be exported only by the eligible reader with document download access.
- **FR-013** — Document editors MUST be able to inspect the last eligible attempt from the block and inspect preview attempts before insertion. Diagnostics include method, sanitized URL and request headers, response status and sanitized headers, timing, up to 64 KB of sanitized response excerpt, and parse outcome. **Copy as cURL** provides a sanitized command with placeholders for protected values. If an excerpt cannot be safely disclosed, the inspector omits it and explains why. Inspection cannot expose credentials or another reader's personalized result.
- **FR-014** — The rollout MUST support a design-partner flag and an instance-wide setting that can disable the feature and leaves it enabled by default. The target is a March 1, 2027 beta, April 2 freeze and April 27 general availability, following December 18 design review and January 29 and February 19 delivery checkpoints.
- **FR-015** — Audit records MUST identify the workspace and actor for connection creation, updates, removal, and changes to internal-service access. Fetch telemetry records table, source type, status, duration, bytes and rows, and tracks result reuse. Operators can see source error rates, result reuse and p95 fetch time without recording secrets or reader identity.

**Out of scope** — Source write-back, direct database connections, charts, formulas, computed columns, and joins across sources.

### Key Entities

- **Data connection** — Workspace-owned source with an origin, authentication settings, collection availability, creator, and optional reader identity forwarding.
- **Live data table** — Versioned document block with a stable identifier, source reference, row selection, display columns, refresh schedule and, for Sheets, a designated grant owner.
- **Saved result** — Rows, fetch time, freshness, and outcome associated with a source request and its permitted audience. The last successful result is distinct from the last attempt.
- **Inspection record** — Sanitized request and response details and parse outcome visible to eligible editors.
- **Google grant** — A member's read-only consent and access used to read designated ranges.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Within 60 days of general availability, at least 25% of workspaces with more than 50 members create a live data table.
- **SC-002** — Median page load with a saved live table result is within 50 ms of a comparable page with an ordinary table.
- **SC-003** — Fewer than 2% of table loads end in an error editors cannot resolve without support. Track tagged support tickets per 1,000 tables as a separate support-volume indicator.
- **SC-004** — Support tickets tagged for both tables and stale data decline by 50% quarter over quarter.
- **SC-005** — At least 90% of result requests reuse a saved result during normal usage.
- **SC-006** — With a healthy source, 30 documents with the same request and access context share one ordinary fetch per refresh interval, and authorized readers see the updated rows within the selected interval for recently viewed tables.

## Assumptions

- The slash command is **/data**. Shared pages show the update label. Sheets use the common 5,000-row cap. CSV excludes hidden columns and exports the saved projected rows independently of local sorting and filtering.
- Collection availability applies to source selection for new or reconfigured tables. To preserve same-workspace copying and templates, an existing authorized reference can travel with the block. Cross-workspace imports require explicit rebinding.
- A refresh failure keeps the last successful rows only for the same configuration and audience. Changes affecting authorization, source or credentials require revalidation before reuse. Manual-only tables participate in shared results but never create a scheduled refresh obligation.
- Reader identity forwarding requires an authenticated eligible reader. Sharing a document does not authorize sharing personalized results. For Sheets, inserting or taking ownership authorizes publication of the selected rows to the document's audience, including any enabled public share.
- Operator approval bounds private connectivity even when the workspace preference defaults to on. This supports approved self-hosted sources while keeping editor-supplied links public.
- The offboarding grace period covers previously saved rows. Credential use stops immediately. Disconnect follows the same retention window, and Google and HTTP sources must remain reachable for new data to load.
- Diagnostics favor editor self-service with sanitized details. A copied command requires the editor to supply any protected values independently.
- Outline Markdown round trips preserve a portable configuration alongside the static result. Ordinary Markdown consumers can display the static table.
