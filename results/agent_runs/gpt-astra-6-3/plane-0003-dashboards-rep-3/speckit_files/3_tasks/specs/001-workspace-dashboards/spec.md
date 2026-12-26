# Feature Specification: Workspace Dashboards, Scheduled Digests & Sharing

**Feature Branch**: Detached checkout (feature directory `001-workspace-dashboards`)  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: INS-2140, approved Dashboards PRD revision 6, 2026-12-01

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build a reusable report (Priority: P1)

A regional lead wants to answer recurring questions about two projects without rebuilding charts every Monday.

**Why this priority**: A saved report provides immediate value and supplies the content for every sharing channel.

**Independent Test**: Create EMEA Ops with known project data, arrange widgets, close it and compare the reopened report with the underlying work.

**Acceptance Scenarios**:

1. **Given** two projects with mixed priorities, **When** Lena groups high and urgent work by state, **Then** each bar matches the qualifying items and selecting it lists exactly those items.
2. **Given** a saved bar chart, **When** she adds an overdue count and the ten oldest open items, resizes and moves them, **Then** reopening restores their settings, order and sizes.
3. **Given** 24 widgets, **When** she tries to add another, **Then** the limit is explained and all existing widgets remain intact.

### User Story 2 - Collaborate and view permitted work (Priority: P1)

A lead invites a colleague to maintain the report and shares it with the workspace, including client guests.

**Why this priority**: Teams need one reliable report across different project memberships.

**Independent Test**: Open a prepared board as owner, editor and single-project guest in succession and compare totals and downloads.

**Acceptance Scenarios**:

1. **Given** an editor who belongs to only one of the owner's two projects, **When** he adds a throughput line for both, **Then** both projects are selectable and each reader sees only their permitted work.
2. **Given** the owner has just viewed the board, **When** a guest changes priority and downloads the results, **Then** the file reflects only matching accessible work and reopening restores saved defaults.
3. **Given** a viewer, **When** they duplicate and change projects, **Then** the copy belongs to them and the original remains unchanged.
4. **Given** a full-screen display, **When** five minutes pass, **Then** it refreshes without navigation controls and respects any intervening access loss.

### User Story 3 - Deliver a consistent email report (Priority: P2)

An editor schedules a Monday report for regional VPs and an external stakeholder.

**Why this priority**: Scheduled delivery replaces weekly manual reporting for people who rarely open Plane.

**Independent Test**: Schedule a prepared board with a table for two controlled inboxes and compare the messages.

**Acceptance Scenarios**:

1. **Given** Monday 08:00 Europe/Warsaw delivery, **When** the scheduled time arrives, **Then** both recipients receive the same owner-visible numbers, images and table data with distinct unsubscribe links.
2. **Given** one recipient unsubscribes, **When** the editor chooses Send now, **Then** only the remaining subscribed recipient receives the report and the next scheduled time stays unchanged.

### User Story 4 - Publish and withdraw a summary (Priority: P2)

A lead embeds a quarterly report in a wiki and withdraws it at quarter end.

**Why this priority**: Stakeholders need access without signing in while the publisher retains control.

**Independent Test**: Open a published report directly and inside a wiki while signed out, then rotate and disable sharing.

**Acceptance Scenarios**:

1. **Given** a chart and a ten-row table, **When** a visitor opens either surface, **Then** the chart shows owner totals and the table shows only 10, with no route to underlying rows.
2. **Given** a published board, **When** the owner rotates its link, **Then** the previous address fails and the replacement works.
3. **Given** a previously loaded embed, **When** an admin disables public access, **Then** both the page and embed refuse subsequent loads.

### User Story 5 - Include an external metric (Priority: P2)

An operations team wants its private uptime number beside Plane progress.

**Why this priority**: Teams can compare operational and delivery measures without switching reports.

**Independent Test**: Use a controlled internal source on a self-managed workspace and compare results before approval, after approval and during an outage.

**Acceptance Scenarios**:

1. **Given** an unapproved private destination, **When** an editor tests it directly or through a redirect, **Then** the destination is blocked until an admin approves it.
2. **Given** an approved source, **When** an editor tests it and selects a numeric value, **Then** the preview helps locate the value and the widget displays it with the chosen unit.
3. **Given** a successful reading, **When** the next reading fails, **Then** the previous value remains visibly stale and the editor can inspect the failure.

### Edge Cases

- Without any permitted projects, show an empty result and no export rows. Distinguish this from a failed calculation.
- Reject invalid settings and over-limit saves without partial changes, including concurrent additions at the limit. Warn before overwriting another editor's newer changes.
- A missing or nonnumeric metric, timeout or oversized response counts as a failure. Show unavailable until the first success. Clear the warning on recovery.
- Skip nonexistent monthly dates. For daylight-saving changes send once at the first occurrence of a repeated time or the first valid time after a gap.
- If the owner leaves, suspend owner-based delivery and publication until an eligible owner takes over. Deletion stops future deliveries and all access, including pending sends.
- Reject expired or altered embeds and requests for unrelated widgets. A removed widget disappears from subsequent published views.

## Requirements *(mandatory)*

### Functional Requirements

#### Workspace and collaboration

- **FR-001** Expose Dashboards in the enabled workspace sidebar with an empty state and a list of accessible reports. Admins and members can create a named dashboard with optional description and emoji or icon. The creator owns it.
- **FR-002** Support Private (owner and editors), Specific people (also named workspace viewers including guests) and Workspace (everyone including guests). Owners and workspace admins can change sharing and assign or remove viewers and editors. Only admins and members qualify as invited editors.
- **FR-003** Owners and workspace admins can transfer ownership to a current member or admin and delete dashboards. Administrative authority alone grants no private report reading or editing rights. Reevaluate roles, workspace and project membership on every request, including downloads. Retain only rights independently granted.
- **FR-004** Owners and editors can change report details, saved filters and layout, and add, edit or remove widgets. Support dragging and resizing up to 24 widgets on a 12-column grid.
- **FR-005** All in-app readers can temporarily change date range, priority, label and assignee across Plane widgets. Combine personal selections with widget restrictions. Personal changes never alter saved defaults, other sessions, publications or digests.
- **FR-006** Any in-app reader, including a guest, can duplicate a dashboard within its workspace. Preserve layout, defaults and all widget settings including functioning external connections. Give the duplicator ownership and apply their own visibility immediately.
- **FR-007** Offer every in-app reader full-screen presentation without surrounding controls, refreshing every five minutes.

#### Report content

- **FR-008** Provide Number, Bar, Line, Pie/Donut and Table widgets. Tables support chosen columns, sorting and a limit of 1–50 work items.
- **FR-009** Offer pickers for one or more of the current owner's projects to all editors, work-item count, estimate points or cycle progress, widget filters and applicable groupings or axes by state, state group, priority, assignee, label, cycle, module, creation or completion date.
- **FR-010** Restrict each in-app result to selected projects the reader currently belongs to and work they can see under workspace Analytics rules. Enforce this across all views, exports and drill-ins regardless of previous readers or background refresh. Never combine workspaces.
- **FR-011** Give each in-app widget View as table, Download PNG and Download CSV. Plane CSVs list underlying matching work items with ID, title, state, assignee and due date. Selecting a bar or slice opens its matching work-item list in the app.
- **FR-012** Reuse equivalent Plane results for up to ten minutes only when visibility, configuration, filters, date range and workspace timezone agree. Edits and permission changes must take effect on the next request. Every ten minutes refresh saved owner results for dashboards opened through any viewing channel in the preceding seven days.

#### External metrics

- **FR-013** Owners and editors can configure one number, unit and optional history sparkline from a JSON source using a URL, optional request header name and value, numeric JSON path and 5-, 15- or 60-minute interval. Honor each interval independently of Plane refreshes.
- **FR-014** Test connection performs one immediate retrieval including permitted redirects and shows status and the first 4 KB of response content with credentials masked. Retain configured authentication across edits without revealing its value. Limit each retrieval to ten seconds and 1 MB.
- **FR-015** Accept only HTTP or HTTPS and reject localhost on save. Check each destination during testing and refresh, including every redirect. Disallow loopback and link-local destinations. Permit private networks only for self-managed workspace-admin-approved hosts or CIDR ranges under Settings → Dashboards → Internal sources. Never forward stored credentials to another origin.
- **FR-016** Keep the last successful value and history on failure with a warning badge. Its tooltip gives editors the latest status and sanitized response excerpt when available. Other readers see only the warning. Keep source details, credentials and diagnostics out of published content, reports and activity records.

#### Email delivery

- **FR-017** Owners and editors can create, inspect, change and remove up to five digests per dashboard. Require subject, local time, timezone, daily, weekly (one or more weekdays) or monthly (day of month) recurrence and at least one recipient. Offer workspace members by picker and up to 20 valid external addresses per digest.
- **FR-018** Use saved defaults and the current owner's visibility for one complete snapshot shared by all recipients regardless of membership. Explain this scope before scheduling or sending. Include a light-mode PNG for every widget, inline numbers and one CSV per Table with its displayed rows and chosen columns.
- **FR-019** Check due schedules every minute. Send now immediately requests the same report for the full subscribed list. Send individually once per distinct address per occurrence. Each recipient, including external recipients, can unsubscribe from that digest without signing in, leaving other subscriptions unchanged.

#### Public sharing

- **FR-020** Owners and workspace admins can enable or disable public access and rotate the public link. While enabled, owners and editors can copy the public address and fresh embed code for Confluence, Notion and Google Sites.
- **FR-021** Both signed-out surfaces display read-only charts and numbers using saved owner results and matching layout. Replace tables with displayed row counts. Exclude work-item details, titles, comments, contact details, private configuration and diagnostics from all delivered content. No edits, filtering, drill-in, underlying tables or row downloads are available.
- **FR-022** Rotation invalidates the previous public address immediately. Embeds expire 365 days after issuance. Disabling publication blocks subsequent page and embed access immediately even for previously prepared results. Re-enabling must not revive withdrawn links or codes.

#### Administration and measurement

- **FR-023** Gate the feature per workspace. Instance admins can independently disable public dashboards and external metrics. Workspace admins can disallow public dashboards and set the digest sender name. All three capability switches default on. Enforce restrictions on existing and new uses, including background activity.
- **FR-024** Record creation, deletion, sharing changes and publication toggles in workspace activity. Record digest identity, manual or scheduled trigger and recipient count for each send.
- **FR-025** Report creations per workspace, weekly viewers per dashboard, weekly digest sends and embed loads, proportion published, median and 95th-percentile widget calculation times, result reuse rate, refresh duration and external retrieval success rate and latency per workspace.
- **FR-026** Provide help articles for building, digest delivery and embedding. Start with no automatically created dashboards and preserve existing Analytics and email exports.

### Key Entities

- **Dashboard** belongs to one workspace and has one owner, descriptive details, sharing mode, saved filters, layout, publication state and last opening time.
- **Dashboard membership** associates a workspace participant with a dashboard as editor or viewer.
- **Widget** belongs to one dashboard and carries a title, type, position and source choices. External widgets also retain protected connection settings, readings and latest failure.
- **Digest** belongs to one dashboard and tracks schedule, subject, member and external recipients, individual subscriptions and last send.
- **Publication** associates a dashboard with its current public address, enabled state and time-limited embeds.
- **Dashboard settings** govern workspace availability, publication, internal sources and sender identity within instance limits.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** With 300 simultaneous viewers of a 12-widget dashboard, the 95th-percentile load time is below 800 ms. At Monday 09:00 peak at least 90% of widget reads reuse valid results.
- **SC-002** Refresh 20,000 active Cloud dashboards within five minutes per cycle. The 95th-percentile embed load time is below 300 ms.
- **SC-003** Scheduled messages are sent within two minutes of local due time. In a mixed-recipient trial, every subscribed address receives identical report content once and unsubscribed addresses receive none.
- **SC-004** Across owner, editor, member and guest trials with overlapping projects, all displayed and exported work matches reader permissions. No signed-out trial exposes restricted details or succeeds after withdrawal.
- **SC-005** In a guided evaluation with ten leads, at least eight independently build, share and schedule a report and correctly explain how guest, email and public audiences differ.

## Assumptions

- V1 keeps 24 widgets on every plan, uses light email images and defers playlists and a template gallery. Exclude custom queries, cross-workspace reports, chat delivery, threshold alerts and AI summaries.
- New dashboards and copies start private and unpublished. Copies omit collaborators, schedules and history. Guest ownership through duplication is the explicit exception to ordinary creation eligibility. Transfer retains configured projects subject to current visibility and updates future picker choices.
- The public summary promise takes precedence over shared menu behavior. Public downloads may reproduce only the visible aggregate image or series. Link rotation affects the page address only. Turning publication off revokes all embeds too.
- External downloads contain displayed readings only. Stored headers remain usable through masked references, including on copies. Changing origin requires fresh credentials. External readings are shared with the dashboard audience.
- Send now uses the configured list. For a private preview the sender must be the sole recipient. Removed workspace recipients are skipped. Scheduled times follow the chosen timezone.
- Delivery depends on existing workspace membership, Analytics visibility, outgoing email and public page hosting. Release targets are Cloud partner beta on 2027-02-15, all Cloud plans on 2027-03-29 and self-managed 1.13 in April 2027. The usability trial threshold is proposed for acceptance.
