# Feature Specification — Live Data Tables

**Feature Branch** — Detached checkout  
**Created** — 2026-12-09  
**Status** — Draft  
**Input** — Live Data Tables PRD, draft v0.7, 7 December 2026

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Connect inventory data once and reuse it (P1)

An admin connects the inventory service. Editors put live stock levels in warehouse runbooks, and readers see them without source accounts.

**Why this priority** — This replaces repeated manual updates and credential handoffs.

**Independent Test** — Configure a test source, add its data to two documents, and open both with a reader account.

1. **Given** a collection-scoped connection, **when** an editor uses `/data` in an eligible collection, **then** they can preview rows, select and rename columns, choose a refresh interval, and insert the table.
2. **Given** two documents using the same request and access context, **when** readers open them during the freshness window, **then** both show the stored result and the source receives one fetch cycle.
3. **Given** a document with an existing table, **when** an editor moves it out of the eligible collection, **then** the existing table remains usable while the connection is absent from the destination's picker.

### User Story 2 — Publish current reference data from a link (P1)

An editor adds a public CSV or JSON link and shares the document. Visitors see the latest stored rows even on a custom domain.

**Why this priority** — Editors can publish reference data without waiting for an admin to set up a connection.

**Independent Test** — Insert a table from a public fixture and open a custom-domain share anonymously.

1. **Given** a public CSV or JSON link, **when** the editor previews and inserts it, **then** they can choose columns and readers see the resulting table.
2. **Given** a public share with a stored result, **when** a visitor opens it, **then** the table and update age appear, sorting and filtering work locally, and refresh requires editor access.
3. **Given** a document with a live table, **when** it is exported, **then** HTML, Markdown, and PDF contain its stored rows and JSON preserves its portable configuration.

### User Story 3 — Share a private Google Sheets range (P1)

A finance member connects Google and embeds a private range. Colleagues can see the numbers through Outline and maintain the table together.

**Why this priority** — A team can publish selected figures without granting access to the spreadsheet.

**Independent Test** — Insert a private range and use a second editor account without Sheet access to change the range.

1. **Given** a private range connected through its author, **when** another editor changes the range or mapping, **then** refresh still uses the author's account.
2. **Given** a disconnected, suspended, or removed author, **when** the table opens, **then** readers see the last successful result where available and editors see an ownership or reconnection prompt. A connected, authorized replacement can restore refresh.

### User Story 4 — Debug and repair a table (P2)

An editor uses the preview or inspector to understand a source failure and correct the table without asking for source credentials.

**Why this priority** — The person who knows the intended rows can resolve mapping and request errors.

**Independent Test** — Use a fixture that returns an error for one path and valid rows for another.

1. **Given** an invalid path, **when** the editor inspects the preview, **then** they see the status, duration, and sanitized request and response details.
2. **Given** a working path and a changed response shape, **when** the editor updates the mapping and refreshes, **then** the table shows the corrected rows.
3. **Given** a source with credentials or reader identity, **when** an editor inspects or copies a request, **then** protected values are absent and the replay template identifies values the editor must supply locally.

### User Story 5 — Read a personalized rota (P2)

An admin enables reader identity for an approved rota source. Signed-in colleagues open one page and each sees their own shifts.

**Why this priority** — Teams can maintain one document for data that varies by reader.

**Independent Test** — Open one table as two users against a fixture that returns distinct rows per identity.

1. **Given** a personalized table, **when** two authorized signed-in readers open it and one refreshes it, **then** each receives only their own result.
2. **Given** the same table, **when** an anonymous visitor opens a share or a static document export is generated, **then** it shows a signed-in-only placeholder and reveals no personalized rows.

### Edge Cases

- Empty results show an empty table state. Invalid formats, unavailable sources, and timeouts show a failure state. A failed refresh keeps the last successful result for the same access context and leaves its update timestamp intact.
- A share with no stored result shows “Data not loaded yet.” Deleted connections show “Source removed” and retain eligible last results for 30 days, after which only the placeholder remains.
- Pagination stops at 20 pages or 5,000 rows, whichever comes first. Display a notice when results are incomplete because a limit was reached.
- A copied block gets a distinct table identity when inserted alongside its original. An import with a missing, inaccessible, or foreign-workspace source shows a setup-required placeholder until an editor binds an eligible source.
- An unsafe redirect or pagination destination stops retrieval and produces an editor-visible diagnostic. Existing results never transfer to a different reader or author during source or ownership changes.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Workspace admins MUST create, test, update, and delete named HTTP(S) connections in Settings → Data. Test sends a GET to the base URL and reports status. Connections support no authentication, bearer token, header API key, query API key, or username and password. Secret values are protected in storage and replaceable without being readable in Settings.
- **FR-002** — Members MUST be able to list connection names, types, creators, and collection availability. Only admins may open settings or manage connections. All-collection or selected-collection availability applies to new selections, including in preview and insertion. Same-workspace moves and copies preserve authorized existing bindings.
- **FR-003** — Editors MUST be able to use `/data` to select a connection and relative path with optional query, enter a public CSV or JSON link, or supply a Google Sheets link and range. Preview shows up to 50 rows. Editors can select a JSON array, use the first CSV or Sheets row as headers, select columns, rename headers, and edit the table configuration.
- **FR-004** — Retrieval MUST support next-page links in the response header or top-level JSON pagination fields, with at most 20 pages, 5,000 rows, and five redirect hops per request. Each outbound response has a 15-second timeout and the fetch cycle has a 10 MB aggregate body limit enforced while reading.
- **FR-005** — Each table MUST store its source reference, path/link/range, JSON array selection where applicable, column mapping, refresh setting, and Sheets owner where applicable. Configuration survives revision history, copy and paste, duplication, templates, moves, and supported export/re-import. Document payloads expose share-safe block configuration and load results separately. Credentials, sensitive URL components, private resource identifiers, and ownership details stay out of public payloads.
- **FR-006** — Editors MUST be able to select 5 minutes, 15 minutes, 1 hour (default), 6 hours, daily, or manual only, and select **Refresh now**. Scheduled refresh checks every five minutes for eligible results viewed in the last seven days. Manual-only tables can load initially and refresh on demand. Preview and refresh each allow up to 20 attempts per minute per editor.
- **FR-007** — Recent results MUST load without waiting on the source. Equivalent authorized requests share results across tables, use the shortest active automatic interval, and coalesce concurrent retrievals. Editor-triggered refresh can bypass freshness and shares any matching in-flight retrieval. Stored results survive clearing temporary storage.
- **FR-008** — Document readers, including eligible guests and viewers, MUST see authorized rows without source credentials. Sorting and filtering are local and temporary. CSV download follows document download permissions and includes configured visible columns for the displayed rows in their current order.
- **FR-009** — Members MUST be able to connect Google Sheets with read-only access. The original inserter's account reads the range. Changes to the link, range, columns, or interval preserve ownership. An editor with a connected account can choose **Use my Google account** and establish a new authorized result.
- **FR-010** — Disconnect, suspension, or removal MUST immediately stop retrieval using the affected member's Google grant. Editors see “Reconnect Google” for a disconnected owner or an ownership prompt for an offboarded owner. Admins can reassign affected tables in bulk through **Needs a new owner**, with the connected replacement's consent and access to the destination sheets. The existing authorized result remains available for up to 30 days after suspension or removal.
- **FR-011** — Public shares, including custom-domain shares, MUST show the latest share-eligible stored result and its update age without fetching from the source. HTML, Markdown, and PDF document exports include the eligible stored result as a static table. Markdown also preserves portable configuration for Outline re-import. JSON preserves portable configuration. Anonymous shares and static document exports of personalized tables show a placeholder.
- **FR-012** — Editors MUST be able to inspect a saved table's last attempt or a draft preview. Show method, sanitized URL and headers, response status and headers, duration, up to 64 KB of sanitized response diagnostics, and parse outcome. **Copy as cURL** produces a replay template with placeholders for protected values. Redact or omit sensitive content when it cannot be reliably sanitized. Preview diagnostics are scoped to the requesting editor and preview does not publish a result.
- **FR-013** — Admins MUST be able to enable reader identity on a connection. Requests for signed-in readers send that authorized reader's email and Outline user ID through the documented identity headers. Identity-bearing requests require an approved HTTPS destination. Results and diagnostics are isolated by workspace and authorization context, including reader identity for personalized tables and the active Google grant for Sheets.
- **FR-014** — Admins MUST be able to manage **Reach internal services** within operator-approved destination restrictions. Self-hosted instances may enable access to explicitly approved internal source destinations. Cloud instances default to public sources and support operator-approved gateways. Connection testing, preview, refresh, redirects, and pagination enforce the same destination policy. Credentials and reader identity travel only to their authorized origin, and sensitive requests require HTTPS.
- **FR-015** — Deleting a connection MUST stop requests immediately and trigger the retention behavior in Edge Cases. Changing connection credentials or permissions invalidates reuse of results under the previous authorization context.
- **FR-016** — Operators MUST be able to disable the feature instance-wide. The feature defaults to enabled at the instance level and uses phased workspace availability for design partners and general release. Settings changes for connections and internal reach are auditable by actor and workspace. Operational records capture source type, table, outcome, duration, bytes, row count, and whether stored data was reused, without credentials, reader identifiers, or source payloads.

### Key Entities

- **Data connection** — Workspace-owned source with a base address, sign-in method, collection availability, creator, and optional reader identity.
- **Live data table** — Versioned document block with a source binding, selection and column settings, refresh policy, and any required owner reference.
- **Stored result** — Latest successful rows, update time, access context, and retention state.
- **Fetch diagnostic** — Sanitized record of an attempt and its parse outcome, with editor-only access.
- **Google Sheets grant** — A member's read-only connection with a lifecycle independent of the table's document.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Within 60 days of general availability, at least 25% of workspaces with more than 50 members create a live data table.
- **SC-002** — Median load time for comparable documents with stored live results is within 50 ms of documents with ordinary tables.
- **SC-003** — Fewer than 2% of live table loads end in an error requiring support. Track live-table support tickets per 1,000 tables as a companion measure.
- **SC-004** — Quarterly support tickets tagged both “tables” and “stale” fall by 50% from the pre-release quarterly baseline.
- **SC-005** — At least 90% of table result reads are served from stored results. Measure fetch error rate by source type and monitor p95 fetch duration.
- **SC-006** — In acceptance tests, an editor completes each of the three insertion flows, corrects the fixture's invalid path from inspector feedback, and sees repaired rows without an admin or support intervention.

## Assumptions

- Keep the 5,000-row cap for Sheets. Show the update label to shared-page visitors. CSV includes only visible columns. Use `/data` for launch.
- Keep Markdown human-readable with static rows and portable metadata. Re-import restores a live table where the source can be authorized. Cross-workspace imports require rebinding. Credentials never travel in exports.
- The clean-offboarding goal takes precedence over the proposed 30-day continuation of Google access. The grace period applies to previously stored rows. A regular disconnect retains eligible stored rows until replacement or table removal.
- Source inspection prioritizes actionable sanitized diagnostics over exact credential-bearing replay. The public payload presents only enough configuration to render and identify the table.
- Reader identity is opt-in and tied to a signed-in reader. Background refresh never uses a substitute identity. Refresh for a personalized result requires its own still-authorized reader context. The 90% reuse target is measured across all reads, including personalized tables.
- Internal network access depends on explicit operator approval of destinations on both deployment types. This supports self-hosted inventory services and cloud gateways within deployment-specific network boundaries.
- Refresh intervals describe expected freshness when a source succeeds. A failure may leave older data visible with its real update age.
- V1 covers read-only HTTP(S) CSV/JSON and Google Sheets. Write-back, direct database connections, charts, computed columns, and cross-source joins are out of scope.
- The PRD targets design-partner beta on 1 March 2027 and general availability in 1.15 on 27 April 2027.
