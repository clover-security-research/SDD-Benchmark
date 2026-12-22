# Feature Specification: Live Data Tables

**Feature Branch**: Detached checkout  
**Created**: 2026-12-09  
**Status**: Draft  
**Input**: Live Data Tables PRD v0.7, targeting Outline 1.15.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Publish a table from a reusable connection (Priority: P1)

A workspace admin connects an inventory source once. An editor adds stock levels to a runbook and readers see current rows with their existing document access.

**Why this priority** — Reuse eliminates repeated credential setup and manual updates.

**Independent Test** — Configure one connection, insert the same table in two runbooks, and load both as readers.

**Acceptance Scenarios**

1. **Given** a connection scoped to selected collections, **When** an editor enters a relative path in an eligible document, **Then** the editor can preview up to 50 rows, select and rename columns, and insert the table without receiving credentials.
2. **Given** equivalent tables with a fresh result and the same authorization context, **When** readers open both runbooks, **Then** both show the result without contacting the source again.
3. **Given** a saved connection, **When** an admin deletes it, **Then** affected tables show “Source removed” and eligible readers can see the last successful result for up to 30 days.
4. **Given** a connection configured for personalized rows, **When** two eligible readers open the same document, **Then** each sees their own rows and neither person's result appears in a public share.

### User Story 2 - Publish and export a table from a public link (Priority: P1)

An editor adds a public CSV or JSON file to a reference page so published documentation tracks the source.

**Why this priority** — Editors can maintain public reference tables without admin setup.

**Independent Test** — Insert a public CSV, publish the page on a custom domain, and export the document after a successful refresh.

**Acceptance Scenarios**

1. **Given** a public link and an editable document, **When** the editor inserts the table using `/data`, **Then** the table displays the chosen columns and refreshes on its configured schedule.
2. **Given** a successful result, **When** a visitor opens the share, **Then** the table and its update time appear without a source request or refresh control.
3. **Given** a reader with download permission, **When** they download CSV, **Then** it contains only the configured visible columns. Sorting or filtering the displayed table leaves saved content unchanged.
4. **Given** a document with a live table, **When** it is exported as HTML, Markdown, PDF, or JSON, **Then** the first three formats show the latest eligible rows as a static table, while JSON preserves the configuration. Markdown also preserves safe configuration metadata for Outline re-import.

### User Story 3 - Publish a Google Sheets range and transfer ownership (Priority: P2)

A member publishes a finance spreadsheet range to colleagues who have document access. A teammate can maintain the mapping and take ownership when needed.

**Why this priority** — Teams can publish selected ranges without granting all readers spreadsheet access.

**Independent Test** — Insert a range from a restricted sheet, view it as a reader with no Google access, and transfer ownership to an eligible teammate.

**Acceptance Scenarios**

1. **Given** a connected member with access to the chosen range, **When** they insert it, **Then** authorized document readers see the resulting rows without signing in to Google.
2. **Given** an editor who didn't insert the table, **When** they change its columns or schedule, **Then** ownership stays with the original member. Changing the sheet or range requires confirmation by the credential owner or transfer to the editor's account.
3. **Given** disconnection, suspension, or removal, **When** a fetch is attempted, **Then** use of that account is blocked immediately. Editors see the recovery action and eligible readers can see the last successful result.
4. **Given** affected tables in “Needs a new owner”, **When** an admin reassigns them with an active owner's authorization, **Then** refresh resumes for ranges that account can access.

### User Story 4 - Diagnose and fix a table (Priority: P2)

An editor uses preview and inspection to identify a bad path, a source failure, or a mismatched data mapping.

**Why this priority** — Editors can resolve common failures without requesting access to connection secrets.

**Independent Test** — Preview a failing mapping, inspect the diagnostics, correct the mapping, then refresh the saved table.

**Acceptance Scenarios**

1. **Given** an editor previewing or inspecting a table, **When** a source response arrives, **Then** diagnostics show status, duration, sanitized request and response details, and parsing results. Any copied command contains placeholders for credentials and reader identifiers.
2. **Given** a failed refresh after a successful one, **When** readers reopen the page, **Then** they see the last eligible rows and their original update time, while editors can see the failure reason.
3. **Given** a reader without editing permission, **When** they request preview, refresh, or inspector access, **Then** access is denied.

### Edge Cases

- A first load with no eligible result shows “Data not loaded yet.” Shared pages and exports never trigger source requests.
- Empty data renders an empty table. Unsupported or malformed data produces a parse error and preserves the last successful eligible result.
- Repeated pagination links, unsafe destinations, excessive responses, and timeouts terminate retrieval within the defined limits. Editors see the reason and any applicable truncation notice.
- Deleted-connection results expire 30 days after deletion. Google ownership loss retains previously published eligible rows for up to 30 days unless an admin removes them sooner.
- A copied or imported table with an unavailable source or unauthorized owner shows a setup prompt. The recipient can reconnect it using an eligible source.
- Changes to a source, mapping, publication authorization, or reader context cannot cause unrelated prior rows to appear under the new configuration.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Workspace admins can create, test with a read-only request, update, and delete named HTTP or HTTPS connections in **Settings → Data**. Connections support no authentication, bearer tokens, header or query API keys, and basic authentication. Stored secrets are protected, replaceable, and never returned through settings. Authenticated connections require HTTPS.
- **FR-002** — Workspace members can list connection names, types, creators, and collection availability. Only admins can open connection settings. Editors can select connections available to their collection when adding or changing a source. A within-workspace move preserves an existing authorized binding.
- **FR-003** — Editors can use `/data` to insert a connected source, public CSV or JSON link, or Google Sheets range. Preview shows up to 50 rows without publishing them or replacing the saved result. Editors can pick a JSON row array, select columns, and rename headers. CSV uses the first row as headers.
- **FR-004** — Persist table configuration in document revisions and preserve it across copy-paste, duplication, templates, moves, and JSON or Markdown round trips. Each inserted or copied block has a distinct identity within its document. Revalidate source and publication authorization for a new document and workspace.
- **FR-005** — Connection paths remain relative to the configured source and can include a query. HTTP retrieval follows up to five authorized redirects and recognizes next links in response metadata or top-level `next` or `links.next` fields. Stop at 20 pages or 5,000 rows per table, whichever comes first, and show a notice if data was omitted. Limit an HTTP fetch operation to 15 seconds and 10 MB of response data across pages. Quick links are public HTTPS only. Validate each destination, including pagination and redirects, and keep credentials and identity within the approved source origin.
- **FR-006** — Default to an hourly refresh. Editors can select 5 minutes, 15 minutes, 1 hour, 6 hours, daily, or manual only. Refresh eligible scheduled tables viewed within the last seven days, checking for due work at least every five minutes. An authenticated read can request an eligible missing or expired result. Return available rows without waiting on the source and indicate their age. Manual-only tables fetch through preview or explicit refresh only. Editors can refresh saved tables on demand. Limit preview and manual refresh to 20 requests per minute per user per action.
- **FR-007** — Reuse fresh results and combine concurrent fetches within the same workspace, source request, and authorization context. Use the shortest active automatic interval among eligible tables sharing a request. Routine reads and scheduled refreshes avoid duplicate requests within that interval. Explicit refresh can bypass freshness while sharing in-flight work. Preserve eligible results through transient cache loss.
- **FR-008** — For a workspace admin's opt-in identity-enabled connection, send the signed-in viewer's own Outline email and user ID to the approved source only after verifying document and workspace access. Isolate each viewer's results and diagnostics. Scheduled jobs may refresh shared results. Personalized rows are fetched in the current eligible reader's context and are unavailable to anonymous visitors.
- **FR-009** — Members can connect Google with read-only Sheets permission and publish authorized sheet ranges. Record the credential owner and preserve ownership during routine settings edits. An owner must authorize each new sheet or range before their account is used. **Use my Google account** transfers ownership to the editor after verifying access. Stop using credentials immediately when the owner disconnects, is suspended, or is removed. Show “Reconnect Google” for recoverable disconnections and provide admins bulk reassignment for ownership loss.
- **FR-010** — Apply existing document and share permissions to results and existing download permissions to CSV and exports. Readers can sort and filter locally without saving changes. Include only selected columns in CSV. Public and custom-domain shares show the latest authorized shared result and its update time. Publishing results sourced through private connections or Google Sheets on a public share requires explicit authorization covering that audience.
- **FR-011** — Document responses include block configuration appropriate to the caller and load rows separately after verifying that the block belongs to the requested document or share. Keep source credentials and private source details out of public document responses. HTML, Markdown, and PDF exports include authorized rows as static tables. JSON and Outline Markdown round trips preserve authorized configuration without credentials. Public shares and exports use previously fetched eligible results only. Signed-in exports may include the exporter's own personalized result and never another reader's.
- **FR-012** — Offer editor-only inspection in preview and on saved tables. Show the last attempt's method, sanitized URL and headers, response status and headers, duration, parsing outcome, and up to 64 KB of sanitized response content when safe to display. Omit content that cannot be safely sanitized. Provide **Copy as cURL** with placeholders for sensitive values. Authorize diagnostics for the document, source, and reader context before returning them.
- **FR-013** — Provide an admin-controlled **Reach internal services** preference restricted to operator-approved internal destinations on managed connections. Default it on for self-hosted installations and off for cloud, with internal access requiring a destination allowlist in either environment. Apply the same destination policy to tests, previews, refreshes, and follow-up requests. Preserve existing internal access settings for other Outline features.
- **FR-014** — Support design-partner access from March 1, 2027 and general availability in 1.15 on April 27, 2027. Provide an instance-wide switch, enabled by default, that disables access and background retrieval when turned off.
- **FR-015** — Audit connection creation, updates, deletion, and changes to internal reachability with actor and workspace. Record table identifier, source type, status, duration, bytes, row count, and result reuse for operational monitoring without secrets or source payloads. Report fetch error rates by source type, result reuse, and 95th-percentile fetch duration.

### Key Entities *(include if feature involves data)*

- **Data connection** — Workspace-owned source definition with a base address, authentication, collection availability, creator, and optional reader identity.
- **Live data table** — Document block with a source binding, row selection, visible column mapping, and refresh policy. Sheets tables also identify their credential owner.
- **Table result** — Last eligible successful rows and update time, scoped to a source request and authorization context.
- **Inspection record** — Sanitized diagnostic details for the most recent retrieval attempt.
- **Google authorization** — Member-controlled authorization to read Sheets ranges.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Within 60 days of general availability, 25% of workspaces with more than 50 members create at least one live data table.
- **SC-002** — Median load time for pages with reusable live results is within 50 ms of comparable pages with ordinary tables.
- **SC-003** — Fewer than 20 support-requiring table load incidents are reported per 1,000 active tables per month, deduplicated by incident.
- **SC-004** — Support tickets about stale tables decline by 50% quarter over quarter after general availability.
- **SC-005** — At least 90% of production result requests reuse previously fetched eligible data.
- **SC-006** — At least 90% of editors in a release acceptance exercise can insert a table and correct a supplied mapping error without admin or support help.

## Assumptions

- Apply the 5,000-row cap to Sheets as well as HTTP sources. Show update age to shared-page visitors. Export visible columns in configured order, using the complete eligible result independently of local sorting and filtering. Use `/data` as the insertion command.
- Import restores live behavior when the receiving workspace and document can authorize the source. Cross-workspace transfers require rebinding. Markdown carries static rows plus eligible configuration metadata for Outline re-import.
- Keep the 30-day offboarding window for previously published rows and reassignment. End former members' credential use immediately. Editing somebody else's range requires their approval or an account transfer.
- Public shares display approved common results. Require an explicit publication decision for private sources and isolate personalized rows. Avoid exposing private source details, secrets, or reader identity in public payloads or diagnostic copies.
- Internal fetching depends on an operator-approved destination policy. Public quick links cannot use internal access. Credentials stay with the approved source and diagnostics are sanitized.
- Source errors and background refresh timing can leave a result older than its interval. Show its last successful update time so readers can assess freshness. Use a monthly support incident rate as the measurable proxy for unresolved loads.
- Initial scope covers read-only HTTP data and Google Sheets. Source write-back, direct database connections, charts, formulas, computed columns, and joins are out of scope.
