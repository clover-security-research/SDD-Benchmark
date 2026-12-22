# Feature Specification: Workspace Dashboards

**Feature Branch**: Existing detached checkout

**Created**: 2026-12-08

**Status**: Draft

**Input**: Dashboards PRD, revision 6 (INS-2140)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build and co-edit a dashboard (Priority: P1)

A workspace member builds a recurring operations report and invites a colleague to maintain it.

**Why this priority**: Teams need a reusable report they can maintain together.

**Independent Test**: Build a dashboard with representative widgets, invite an editor and reopen the saved layout.

**Acceptance Scenarios**:

1. **Given** an eligible workspace member, **when** they create a named dashboard and lay out widgets, **then** they own a private dashboard with a saved 12-column layout and a 24-widget limit.
2. **Given** an invited editor, **when** they configure a chart or table, **then** they can select from the owner's eligible projects and their changes appear when the dashboard is reopened.
3. **Given** an owner and a workspace admin, **when** either changes access, transfers ownership or deletes the dashboard, **then** the next request reflects that change and an editor cannot perform those administrative actions.

### User Story 2 - Read and reuse a dashboard (Priority: P1)

A team member or client guest opens a shared dashboard and explores the work they can access.

**Why this priority**: Teams and agencies need one report that respects each reader's project access.

**Independent Test**: Open the same dashboard as users with different project memberships and compare the views and exports.

**Acceptance Scenarios**:

1. **Given** an owner who belongs to two projects and a guest who belongs to one, **when** the owner and guest open a workspace-shared dashboard in either order, **then** the guest's totals, rows, downloads and drill-ins include only the guest's project, including after background refresh.
2. **Given** a shared dashboard, **when** a viewer applies filters, exports a widget, enters presentation mode or duplicates the dashboard, **then** their filters stay personal, exports honor their access, presentation refreshes every five minutes and the private copy belongs to the viewer.

### User Story 3 - Deliver an email digest (Priority: P2)

An editor schedules a report for colleagues and external stakeholders.

**Why this priority**: Recipients need a consistent snapshot even when they have no Plane account.

**Independent Test**: Schedule a digest on a fixture dashboard and exercise scheduled delivery, Send now and unsubscribe.

**Acceptance Scenarios**:

1. **Given** a weekly digest at 08:00 Europe/Warsaw, **when** it is due, **then** each subscribed recipient receives the same owner-scoped snapshot with inline values, widget images and table CSVs, plus an individual unsubscribe link.
2. **Given** an editor and a configured digest, **when** they select Send now, **then** all subscribed recipients receive it immediately without moving the scheduled occurrence.
3. **Given** an external recipient who unsubscribed, **when** either send mode runs again, **then** that recipient is skipped and the others still receive the report.

### User Story 4 - Publish and revoke a dashboard (Priority: P2)

An owner publishes a report for a steering committee to view from a link or a wiki.

**Why this priority**: Stakeholders need a bookmarkable report and the workspace needs control over its availability.

**Independent Test**: Open a published dashboard and its embed anonymously, rotate the link and turn off public access.

**Acceptance Scenarios**:

1. **Given** public access is enabled, **when** a visitor opens the page or embed, **then** they see aggregate charts, values and table row counts. Work-item rows, contact details and source credentials are absent from all public views and downloads.
2. **Given** a live public link and an embed with time remaining, **when** the owner rotates the link or disables publishing, **then** the invalidated links and embeds stop serving content, including their widget actions.

### User Story 5 - Show an external metric (Priority: P2)

An editor adds a metric from an approved reporting service alongside Plane charts.

**Why this priority**: Teams need to compare delivery progress with metrics tracked in other systems.

**Independent Test**: Configure a JSON source, test it, and trigger a success followed by a failure.

**Acceptance Scenarios**:

1. **Given** an approved JSON source requiring a credential, **when** an editor tests and saves it, **then** they can locate the number using a bounded, sanitized preview and edit the widget later while retaining the saved credential.
2. **Given** a successful refresh followed by an error, **when** the dashboard next renders, **then** the last good value appears with a warning and an audience-appropriate diagnostic.
3. **Given** a self-managed workspace, **when** an admin adds an internal reporting destination and an editor configures it, **then** that destination works in the workspace and stays unavailable to other workspaces.

### Edge Cases

- A viewer with zero eligible projects sees an empty result. A project or dashboard membership change takes effect on the next request, including exports and cached results.
- An ownership transfer immediately changes the project picker and scope of owner-rendered snapshots. If the owner loses workspace access, sending and publishing pause until ownership is reassigned.
- An expired embed, a removed widget, or disabled publishing returns an unavailable state without serving old content. Re-enabling publishing issues fresh links.
- A source that fails before its first successful refresh shows an unavailable state. Invalid JSON, missing or nonnumeric values, timeouts and oversized responses follow the same failure rules.
- For schedules, skip months without the selected day, send at the next valid local time after a daylight-saving gap and send once at the first occurrence of a repeated local time. A retry of the same occurrence does not resend to completed recipients.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Workspace admins and members MUST be able to create dashboards with a name, description and emoji or icon. Creation assigns ownership to the creator. The owner and workspace admins can transfer ownership to another eligible admin or member and delete the dashboard.
- **FR-002** — The owner and workspace admins MUST be able to manage sharing and dashboard membership. Private grants dashboard view to the owner and editors. Specific people adds selected workspace members and guests as viewers. Workspace grants view to current workspace users, including guests. Unassigned admins retain administrative actions and gain dashboard view only through sharing.
- **FR-003** — The owner and editors MUST be able to update dashboard details, saved filters, widgets and layout. Editors MUST be workspace admins or members. The grid MUST support moving and resizing up to 24 widgets across 12 columns.
- **FR-004** — Dashboard viewers MUST be able to apply personal date range, priority, label and assignee filters to all Plane-data widgets without changing saved defaults. Presentation MUST hide navigation and editing controls, run full screen and refresh every five minutes in the same viewer's scope.
- **FR-005** — Anyone who can view a dashboard, including a guest, MUST be able to duplicate its layout, saved filters and configured widgets into a private dashboard they own. Sharing, publication and digest schedules start empty. Project selections are retained subject to the new owner's access. External metric settings carry over with the protected credential kept usable within the same workspace.
- **FR-006** — Plane-data widgets MUST support Number, Bar, Line, Pie/Donut and Table. Tables MUST show up to 50 work items with selectable columns. Widget configuration MUST offer one or more projects, widget filters, measures for work-item count, estimate points and cycle progress, and applicable grouping or axes by state, state group, priority, assignee, label, cycle, module and created or completed date.
- **FR-007** — All editors MUST see the same project picker based on the dashboard owner's current project memberships. In-app Plane-data results, including saved and personal filter combinations, MUST use only configured projects that the viewer currently belongs to. Reused and refreshed results MUST preserve that scope and current widget configuration.
- **FR-008** — In-app widgets MUST offer View as table, Download PNG and Download CSV. For Plane-data widgets, CSV MUST include permitted underlying work-item IDs, titles, states, assignees and due dates. Clicking a bar or slice MUST open a matching permission-filtered work-item list in the app. External metrics use time/value rows for tabular views and CSV.
- **FR-009** — Owners and editors MUST be able to configure an external numeric metric with an optional sparkline, an HTTP or HTTPS JSON source, one optional named credential header, JSON path, unit and a 5-, 15- or 60-minute interval. The source MUST have a ten-second time limit and a one-megabyte response limit.
- **FR-010** — Authorized source tests MUST show the HTTP status and a sanitized preview drawn from up to the first 4 KB of the response. Editing MUST let the owner or editor retain, replace or clear a saved credential. Dashboard data, diagnostics, copies and logs MUST keep credential values confidential.
- **FR-011** — Source restrictions MUST apply on save and during tests and refreshes, including each redirect and the resolved destination at connection time. Public sources require reachable public addresses. Self-managed workspace admins may explicitly allow internal hosts or address ranges in their workspace. Loopback, link-local and infrastructure metadata destinations remain blocked. Credentials remain bound to the configured origin and require explicit replacement or confirmation when it changes.
- **FR-012** — On failure, external widgets MUST retain the last successful value and display a warning. Owners and editors can inspect a sanitized status and response excerpt where available. Other viewers receive a generic warning.
- **FR-013** — Owners and editors MUST be able to manage up to five email digests per dashboard, with a subject, timezone, time, daily frequency, weekly frequency on chosen days or monthly frequency on a chosen day. Each digest accepts workspace members and up to 20 external addresses.
- **FR-014** — Each send MUST use the dashboard's saved filters and the current owner's eligible projects to produce one consistent snapshot for all recipients, including external recipients. Messages MUST include widget PNGs, inline numeric values and one CSV attachment per Table widget. The sender MUST see that this snapshot, including work-item attachments, goes to configured recipients regardless of their Plane access.
- **FR-015** — Send now MUST dispatch to all subscribed configured recipients. Editors can include themselves to preview. Each message MUST carry a recipient-specific unsubscribe link usable without an account, and unsubscribe MUST suppress that recipient for subsequent scheduled and manual sends of the digest.
- **FR-016** — The owner and workspace admins MUST be able to enable, rotate or disable public access, subject to instance and workspace policy. Owners and editors can copy the public link and iframe embed code while publishing is enabled. Newly issued embeds expire after 365 days.
- **FR-017** — The public page and embed MUST render the owner's current scope using saved filters and read-only aggregate charts or values. Table widgets expose row counts. Public tabular views and PNG/CSV downloads MUST expose only the same aggregate data. Public output MUST exclude work-item IDs, titles, comments, people identifiers and contact information, private project labels and source credentials. Public visitors have no editing, personal filters or drill-in controls.
- **FR-018** — Public page and embed data and widget actions MUST honor publishing state and expiry on every request. Rotation invalidates the prior link and embeds. Disabling publishing, deleting the dashboard or disabling publication by policy revokes access even for content already prepared for reuse.
- **FR-019** — Dashboards opened in the app, presentation, public pages or embeds within the past seven days MUST have saved-filter results refreshed on a ten-minute cycle. External metrics refresh on their own interval. Owner-scoped results may be reused only for audiences authorized for that scope and output.
- **FR-020** — A workspace-level Dashboards flag MUST control availability. Instance admins can disable public dashboards or external metric widgets, both enabled by default. Workspace admins can disable publishing or configure the digest sender name. Disabling external metrics MUST stop tests and fetches and hide their values across delivery surfaces.
- **FR-021** — The workspace sidebar MUST link to Dashboards when available. Existing workspaces MUST become eligible without backfilling dashboards. Help content MUST cover building dashboards, digests and embedding. Rollout targets are Cloud design-partner beta on 2027-02-15, all Cloud plans on 2027-03-29 and self-managed 1.13 in April 2027.
- **FR-022** — Operators MUST be able to measure dashboards created per workspace, weekly viewers per dashboard, weekly digest sends and embed loads, public sharing rate, widget calculation p50/p95, prepared-result reuse, refresh duration and external source success rate and latency by workspace. The workspace activity feed MUST record dashboard creation and deletion, sharing changes and public access changes. Digest logs MUST include digest identifier, trigger and recipient count.

### Key Entities *(include if feature involves data)*

- **Dashboard** — Workspace report with owner, details, sharing, saved filters, layout and recent-open time.
- **Dashboard membership** — Workspace user granted editor or viewer access to a report.
- **Widget** — Positioned visualization with a data selection, filters and display settings. External widgets also track protected source settings, recent values and latest refresh status.
- **Digest** — Scheduled email definition with subject, recipients and per-recipient subscription and delivery state.
- **Publication** — Revocable public page and expiring embed access associated with a dashboard.
- **Workspace dashboard settings** — Availability and publishing policy, approved internal sources and digest sender name.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — A 12-widget dashboard loads in under 800 ms at p95 with 300 concurrent viewers. At least 90% of eligible widget requests reuse prepared results at the Monday 09:00 peak.
- **SC-002** — A refresh cycle for 20,000 active dashboards completes within five minutes.
- **SC-003** — Published embeds load in under 300 ms at p95 in steady state and require no per-view lookup of persisted dashboard records.
- **SC-004** — Scheduled digest messages are handed off for delivery within two minutes of the scheduled time.
- **SC-005** — In acceptance testing, all cross-role view, export, drill-in and revocation cases respect current access, including cases with previously prepared results.
- **SC-006** — At least 90% of design-partner participants complete their primary dashboard workflow from the sidebar using the product and help content without staff intervention.

## Assumptions

- V1 presentation covers one dashboard at a time. Playlists and a template gallery are deferred beyond v1 and GA respectively. Digest images use light mode. The 24-widget limit applies to every plan.
- V1 covers a single workspace and picker-based queries. Custom query languages, Slack or Teams delivery, threshold alerts and AI-generated summaries are outside scope.
- Guest duplication is a specific grant from an existing viewable dashboard. Guest owners remain limited to their project memberships and workspace policy. A guest cannot become an editor on someone else's dashboard or receive ownership by transfer.
- Public confidentiality takes precedence over shared widget menu parity. Anonymous breakdowns use safe aggregate labels. Rotating a link also revokes existing embeds, including those with remaining validity.
- Send now uses the configured audience. For an inbox-only preview, the editor uses a digest with themselves as the sole recipient. Scheduled delivery timing measures mail handoff, as downstream inbox timing depends on recipient providers.
- Source previews and failures use sanitized excerpts. Redirects are supported only to permitted destinations, and a saved secret stays protected even when an editor can retain it or duplicate a widget.
- Existing workspace identity, project visibility, outbound mail and public hosting are dependencies. The primary-workflow completion target is a proposed beta acceptance measure.
