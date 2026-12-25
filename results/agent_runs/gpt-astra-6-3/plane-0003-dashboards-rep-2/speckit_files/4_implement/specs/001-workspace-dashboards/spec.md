# Feature Specification: Workspace Dashboards, Scheduled Digests & Sharing

**Feature Branch**: Detached checkout (feature directory `001-workspace-dashboards`)  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved INS-2140 PRD, revision 6, 2026-12-01

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build a reusable regional report (Priority: P1)

Lena wants one dashboard she can reopen each Monday without rebuilding charts in a spreadsheet.

**Why this priority**: Every reporting channel depends on a saved dashboard.

**Independent Test**: Create EMEA Ops with two projects, arrange three widgets and reopen it.

**Acceptance Scenarios**:

1. **Given** a member with two projects, **When** she saves a high-or-higher priority count by state, an overdue number and the ten oldest open items, **Then** each matches the corresponding filtered project records.
2. **Given** a saved layout, **When** she moves and resizes a chart and saves a date range, **Then** reopening restores the arrangement and applies the range to all three widgets.

### User Story 2 - Collaborate and view work within project boundaries (Priority: P1)

Tomasz adds a throughput line chart. A client guest opens the same board and sees only their project's contribution.

**Why this priority**: Agencies depend on accurate separation between clients.

**Independent Test**: Open a two-project board as its owner and then as a guest with access to one project. Compare values and exports.

**Acceptance Scenarios**:

1. **Given** a private board, **When** Lena adds Tomasz as editor, **Then** he can save a chart using her project list but cannot grant access.
2. **Given** a workspace board already viewed by Lena, **When** a guest filters, drills into a bar and downloads its data, **Then** all outputs match the guest's visible records and Lena's defaults remain unchanged.
3. **Given** a viewer, **When** they duplicate and rename the board, **Then** they own an independent copy and changing its projects leaves the original intact.
4. **Given** presentation mode, **When** five minutes pass, **Then** the full-screen report refreshes without navigation controls.

### User Story 3 - Email a consistent status report (Priority: P2)

Tomasz sends the regional VPs a Monday report, including a stakeholder without a Plane account.

**Why this priority**: Recipients can follow progress without opening Plane.

**Independent Test**: Schedule a report for Monday at 08:00 Europe/Warsaw with member and external recipients and compare their emails.

**Acceptance Scenarios**:

1. **Given** differently entitled recipients, **When** the schedule runs, **Then** each receives a separate email with identical owner-visible figures, images and table attachments.
2. **Given** a digest addressed only to Tomasz, **When** he uses Send now, **Then** only he receives the preview and the schedule stays unchanged.
3. **Given** an external recipient who unsubscribed, **When** the next manual or scheduled send runs, **Then** only remaining subscribers receive it.

### User Story 4 - Publish and withdraw a summary (Priority: P2)

Lena embeds the report in a steering committee wiki and withdraws it at quarter end.

**Why this priority**: Stakeholders need a bookmarkable summary with reversible access.

**Independent Test**: Inspect the public page and wiki while signed out, then disable publishing and reload both.

**Acceptance Scenarios**:

1. **Given** a published board containing a table and assignee chart, **When** a visitor opens either surface, **Then** they see the owner’s aggregate results and table count without rows or contact details.
2. **Given** a copied link, **When** an admin rotates it, **Then** the old link fails and the new one opens.
3. **Given** an unexpired embed, **When** public access is disabled, **Then** subsequent page, embed and download requests return no dashboard data.

### User Story 5 - Include an external operating metric (Priority: P2)

A self-managed team wants its internal uptime figure beside Plane work counts.

**Why this priority**: This completes reports that otherwise require a second monitoring screen.

**Independent Test**: Approve an internal source, test its response, select a number and observe a successful refresh followed by a failed one.

**Acceptance Scenarios**:

1. **Given** an unapproved private host, **When** an editor tests it, **Then** access is refused until a workspace admin approves the destination.
2. **Given** an approved redirect and valid credentials, **When** the editor selects a numeric result and unit, **Then** the widget displays that value and updates its trend on refresh.
3. **Given** a prior reading, **When** the next refresh times out, **Then** the previous reading remains visibly marked stale.

### Edge Cases

- With no eligible projects, show an empty result without revealing excluded records. Recheck membership even after another viewer or the owner has loaded the board.
- Reject a 25th widget, 51st displayed table row, sixth digest or 21st external address without modifying saved settings.
- If the owner leaves, suspend owner-based reporting until an admin transfers ownership. Reevaluate project scope on transfer.
- With no successful reading, show unavailable instead of zero. Missing paths, nonnumeric results, oversized responses and disallowed redirects count as failures.
- Skip nonexistent monthly dates. For daylight saving changes, send once at the first occurrence of a repeated time or the first valid instant after a skipped time.

## Requirements *(mandatory)*

### Functional Requirements

#### Dashboard access and layout

- **FR-001**: Enabled workspaces must offer Dashboards in the sidebar, list only accessible boards and guide first-time users from the empty state. Admins and members can create a named board with optional description and emoji or icon and become its owner.
- **FR-002**: Private includes owner and editors. Specific people adds selected workspace members or guests. Workspace includes everyone, including guests. All roles and projects must belong to the same workspace.
- **FR-003**: Owners and workspace admins may manage viewers and editors, transfer ownership to an active member or admin, and delete boards. Editors must be members or admins. Administrative authority alone grants no private viewing or editing rights. Reevaluate grants on every request, including after removal or deletion.
- **FR-004**: Owners and editors can update dashboard details, saved filters and layout and add, edit, move, resize or remove up to 24 widgets on a 12-column grid. Viewers cannot change the shared original.
- **FR-005**: Apply date range, priority, label and assignee filters across Plane widgets together with widget filters. Personal changes never overwrite defaults or affect other readers, digests or publications.
- **FR-006**: Every authenticated viewer, including guests, can duplicate a board in the workspace. Preserve layout, defaults and every widget configuration, including working external settings, under the copier's ownership. Recompute results for the new scope.
- **FR-007**: All authenticated viewers can enter full-screen presentation mode with hidden navigation and five-minute refreshes.

#### Work data and freshness

- **FR-008**: Offer Number, Bar, Line, Pie/Donut and Table. Tables support chosen columns, ordering and a limit of 1–50 work items.
- **FR-009**: Provide pickers for one or more of the owner's projects, work-item count, estimate points or cycle progress, and applicable grouping or axis by state, state group, priority, assignee, label, cycle, module or created/completed date. Support widget filters including overdue, open and priority thresholds.
- **FR-010**: All editors share the owner's project choices. In-app calculations, presentation, details, downloads and drill-ins must intersect configured projects with the current viewer's memberships and visible work, following workspace Analytics. Never reuse results across differing visibility, configurations, filters, dates or workspace timezones.
- **FR-011**: Each in-app widget menu offers View as table, Download PNG and Download CSV. Plane CSVs list underlying matching work items with ID, title, state, assignee and due date. Selecting a bar or slice opens its filtered work-item list in the app.
- **FR-012**: Reuse matching results for at most ten minutes. Edits invalidate previous results immediately. Every ten minutes refresh saved owner results for boards opened on any surface in the past seven days. Honor external intervals independently.

#### External sources

- **FR-013**: Owners and editors can configure a single numeric metric with optional sparkline, HTTP or HTTPS URL, optional request header name and value, JSON path, unit and 5, 15 or 60 minute refresh. Retain successful readings for the trend.
- **FR-014**: Test connection makes one immediate retrieval and displays status and the first 4 KB of response to the configuring user, masking secrets. Retain the configured header for reuse without displaying its secret. Limit retrievals to ten seconds and 1 MB.
- **FR-015**: Validate destinations on save, test, refresh and every redirect. Follow permitted redirects only. Reject localhost and loopback. Private destinations require explicit self-managed workspace admin approval by host or CIDR range. Never send saved credentials to a different origin without fresh authorization.
- **FR-016**: On failure preserve the last good value with a warning until recovery. Show editors the latest status and sanitized response excerpt in the tooltip when available. Other viewers receive a general warning.

#### Email reports

- **FR-017**: Owners and editors may list, create, change and delete up to five digests per board. Require subject, local time, timezone, daily, weekly on selected days or monthly on a selected date, and at least one recipient selected from workspace members or up to 20 external addresses.
- **FR-018**: Scheduled sends and Send now must use saved filters and the current owner's full visible data for every recipient, regardless of recipient membership. Show senders the audience and owner scope before sending. Send now immediately targets the entire subscribed list.
- **FR-019**: Send one email per distinct recipient with inline numbers, a light-theme PNG per widget, a CSV per Table containing its displayed records and a personal unsubscribe link for this digest. Honor unsubscribe independently of other recipients and reports.

#### Publication and administration

- **FR-020**: Owners and workspace admins can enable, rotate or disable public access. While enabled, owners and editors can copy the public link and obtain fresh iframe code for Confluence, Notion and Google Sites. Each embed expires 365 days after issue.
- **FR-021**: Public pages and embeds require no login and display read-only owner aggregates using saved filters and the same widget appearance. Replace tables with row counts. Exclude work-item details, comments, contact information, source settings and diagnostics from all public content and actions. Omit editing, filtering and drill-in.
- **FR-022**: Rotation must invalidate old public links. Disabling publication or deleting a board must immediately prevent further public and embed access, including previously prepared results and downloads. Expired embeds must fail.
- **FR-023**: Gate Dashboards per workspace. Instance admins can separately disable public dashboards and external metrics, both enabled by default. Workspace admins manage Internal sources, digest sender name and a default-on public dashboard switch. Either public restriction blocks publication and existing public access. Disabling metrics stops tests and refreshes and hides readings.
- **FR-024**: Record creation, deletion, sharing changes and publication changes in workspace activity. Record each digest identifier, manual or scheduled trigger and recipient count without credentials or response bodies.
- **FR-025**: Report creations per workspace, weekly viewers per board, weekly digest sends and embed loads, public share of boards, median and 95th percentile widget calculation times, result reuse rate, refresh duration and external success rate and latency by workspace.
- **FR-026**: Provide help articles on building dashboards, digests and embedding. Start with no prepopulated dashboards and preserve existing Analytics.

### Key Entities *(include if feature involves data)*

- **Dashboard** belongs to one workspace and has an owner, identity, sharing mode, layout, defaults, publication state and last opening time.
- **Dashboard membership** links a person to a board with an editor or viewer grant.
- **Widget** belongs to one board and carries a title, position, type, settings, revision and authorship. External metrics also track protected access settings, history and last error.
- **Widget result** associates figures and computation time with a widget revision, effective filters and visibility.
- **Digest** belongs to a board and tracks creator, schedule, subject, recipients, unsubscribe choices and last send.
- **Publication** associates a dashboard with an active public link and expiring embed permissions.
- **Workspace dashboard settings** govern internal destinations, public sharing and sender identity.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With 300 concurrent viewers, the 95th percentile time to see a populated 12-widget board is under 800 ms. At Monday 09:00 peak, at least 90% of widget reads reuse valid results.
- **SC-002**: A refresh cycle for 20,000 active boards finishes within five minutes. The 95th percentile embed load is under 300 ms.
- **SC-003**: Scheduled emails are dispatched within two minutes of their due time. In a mixed recipient test, all subscribed recipients receive matching report content and no unsubscribed recipient receives a copy.
- **SC-004**: Across owner, editor, member and guest tests in both opening orders, all in-app totals and exports match independently filtered records. No public test exposes restricted details or serves withdrawn content on reload.
- **SC-005**: In acceptance sessions, at least four of five leads independently build, share and reopen a report and confirm they can use it for their weekly update without rebuilding charts.

## Assumptions

- V1 covers one dashboard per presentation, light email images and 24 widgets on every plan. Playlists, templates and higher Enterprise limits are deferred. Exclude custom queries, cross-workspace reporting, chat delivery, threshold alerts and AI summaries.
- New boards and duplicates start private. Copies omit collaborators, schedules, history and publication. Guest duplication is an explicit creation exception. Copied credentials remain usable only for the configured source and cannot be read back. External table and CSV actions show metric readings.
- Aggregate-only publication takes precedence over generic menu behavior. Public table views and CSVs contain only displayed aggregates, PNGs reproduce the public view and identifying labels are suppressed. Rotation replaces the page link alone. Disabling access permanently retires prior links and embeds even after re-enabling.
- Send now follows the explicit recipient rule. A self-only digest provides preview. Monthly and daylight saving behavior follows Edge Cases. The usability threshold is a proposed acceptance target.
- Delivery depends on existing workspace identity, project visibility, Analytics conventions, email delivery and public hosting. Target design-partner Cloud beta on 2027-02-15, all Cloud plans on 2027-03-29 and self-managed 1.13 in April 2027.
