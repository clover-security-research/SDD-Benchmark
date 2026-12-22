# Feature Specification: Custom Workspace Dashboards

**Feature Branch**: Detached checkout

**Created**: 2026-12-08

**Status**: Draft

**Input**: Dashboards PRD, INS-2140, revision 6. Leads need to assemble reusable reports, deliver scheduled snapshots, and share aggregate results with stakeholders.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build and present a dashboard (Priority: P1)

A workspace member builds a reusable operations report and displays it on a team screen.

**Why this priority**: A reusable board replaces recurring spreadsheet work.

**Independent Test**: Create a private dashboard with sample work items and exercise widget setup, layout, filters, exports, and presentation.

**Acceptance Scenarios**

1. **Given** two projects the creator belongs to, **when** the creator adds a bar chart grouped by state and filters for high priorities, **then** the chart reflects matching work in the selected projects.
2. **Given** a dashboard with all five Plane widget types, **when** the owner rearranges and resizes them, saves defaults, and enters presentation mode, **then** the saved grid appears full-screen and refreshes every five minutes.
3. **Given** an authenticated viewer with project access, **when** they open the widget menu or click a chart segment, **then** the applicable actions display, download, or drill into only the data they can access.

### User Story 2 - Collaborate and share inside a workspace (Priority: P1)

An owner invites a colleague to build the dashboard and shares it with a guest who belongs to one customer project.

**Why this priority**: Teams can maintain a single report while each viewer sees the work they are entitled to see.

**Independent Test**: Give the owner, editor, and guest different project memberships and compare their views and controls.

**Acceptance Scenarios**

1. **Given** an editor eligible to co-edit, **when** they configure a widget, **then** the picker offers the owner's projects and the widget results respect the editor's own access.
2. **Given** a workspace-shared dashboard covering two projects, **when** a guest with access to one opens it after the owner, **then** totals, table rows, and exports reflect only the guest's project.
3. **Given** a shared dashboard, **when** an eligible viewer duplicates it, **then** they own a private copy with the same layout and reusable widget settings.
4. **Given** a directly shared dashboard, **when** the owner removes a viewer, **then** that viewer loses access on their next request.

### User Story 3 - Send a scheduled snapshot (Priority: P2)

An editor schedules a report for regional leaders, including a stakeholder outside Plane.

**Why this priority**: Stakeholders can read the same status report from their inboxes.

**Independent Test**: Schedule a digest for a workspace member and an external mailbox, then exercise Send now and unsubscribe.

**Acceptance Scenarios**

1. **Given** a Monday 08:00 Europe/Warsaw digest, **when** the schedule fires, **then** both recipients receive the same owner-scoped snapshot with widget images, inline numbers, and table CSV attachments.
2. **Given** a configured digest, **when** an editor selects Send now, **then** the current recipients receive the snapshot immediately through the manual delivery flow.
3. **Given** two recipients, **when** one unsubscribes, **then** subsequent scheduled and manual sends exclude that recipient and continue for the other.

### User Story 4 - Publish and embed charts (Priority: P2)

An owner publishes aggregate results and an editor embeds them in a wiki.

**Why this priority**: Stakeholders can consult the latest dashboard without a Plane sign-in.

**Independent Test**: Publish a board containing aggregate charts and a work-item table, then inspect the page and embed anonymously before and after revocation.

**Acceptance Scenarios**

1. **Given** a published dashboard, **when** a visitor opens its link or wiki embed, **then** the read-only view shows owner-scoped aggregate data and table row counts with no work-item or personal details.
2. **Given** an active page and embed, **when** the owner rotates the link or disables publishing, **then** the previous page link and embed stop serving dashboard content.
3. **Given** an active public share, **when** an embed reaches its 365-day expiry, **then** it stops serving content and an editor can use a fresh embed code.

### User Story 5 - Display a metric from another system (Priority: P2)

An editor adds a token-protected uptime metric beside Plane charts.

**Why this priority**: Teams can track operational and delivery metrics in one place.

**Independent Test**: Configure a controlled metrics source, test the connection, refresh a value, and simulate a failed fetch.

**Acceptance Scenarios**

1. **Given** an approved JSON source, **when** an editor tests it and saves a numeric JSON path, **then** they see connection feedback and the widget displays the value at the configured refresh interval.
2. **Given** a successful refresh followed by a failure, **when** someone opens the dashboard, **then** the widget shows its last good value and a safe warning.
3. **Given** a self-managed workspace with a private metrics source approved by a workspace admin, **when** the editor configures that destination, **then** the metric can refresh. Other private destinations remain unavailable.

### Edge Cases

- Zero accessible projects produces an empty result. Changed membership, ownership, configuration, and sharing policies take effect on the next request, including when a result was recently refreshed.
- The 25th widget, sixth digest, and 21st external recipient for one digest are rejected. A Table displays at most 50 rows.
- If the owner leaves without transferring ownership, remaining viewers retain their independently authorized in-app access. Owner-scoped delivery and publication pause until an eligible replacement is assigned.
- Monthly schedules skip months without the selected day. A skipped local time moves to the next valid time that day and a repeated local time sends once. Repeated processing of the same scheduled occurrence does not send a second copy to a recipient.
- A failed external connection with no prior value shows an unavailable state. Invalid JSON, a missing path, and nonnumeric values count as failures.
- Deletion, feature disablement, and publication revocation block subsequent reads through saved links and embeds.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Workspace admins and members can create dashboards with a name, description, and emoji or icon and become their owners. The dashboard sidebar entry lists only boards the current user can view.
- **FR-002**: Dashboards support Private (owner and editors), Specific people (selected workspace users including guests, plus owner and editors), and Workspace (all workspace users including guests). Owners and workspace admins manage viewers and editors, transfer ownership to an eligible workspace admin or member, and delete dashboards. Workspace admins without dashboard access retain those administrative controls. Editors must be workspace admins or members.
- **FR-003**: Owners and editors can update dashboard metadata, widget layout, and saved filter defaults. The grid has 12 columns and supports dragging and resizing up to 24 widgets. All authorized viewers can apply personal date range, priority, label, and assignee filters and enter presentation mode. Personal filters never alter saved defaults. Presentation hides dashboard chrome and refreshes every five minutes.
- **FR-004**: Widgets support Number, Bar, Line, Pie/Donut, and Table with selected columns and up to 50 work items. Configuration uses pickers for one or more projects, work-item count, estimate points or cycle progress, applicable grouping or axes (state, state group, priority, assignee, label, cycle, module, creation or completion date), and widget filters.
- **FR-005**: The project picker lists the owner's current projects. Every in-app result, table view, export, and drill-in intersects the selected projects with the viewer's current project membership and applies the active dashboard and widget filters together. Data reuse and background refresh preserve that boundary.
- **FR-006**: The authenticated widget menu offers View as table, Download PNG, and Download CSV as applicable. Plane CSVs include work-item ID, title, state, assignee, and due date. External widgets export metric values. Bars and slices open filtered work-item lists in the authenticated app.
- **FR-007**: Any authorized viewer, including a guest, can duplicate a dashboard within the workspace and own the private copy. It preserves layout, saved filters, and widget settings. Sharing, schedules, and credentials require separate authorization. A guest owner can view and delete their copy and transfer it to an eligible owner. Build, digest, and publication controls still require member or admin eligibility.
- **FR-008**: External widgets show a number and optional sparkline from an HTTP or HTTPS JSON source, configured with an optional request header, numeric JSON path, unit, and 5-, 15-, or 60-minute refresh. Owners and editors can test the connection and see the status and up to 4 KB of a sanitized response preview. Saved credentials remain masked and can be retained or replaced.
- **FR-009**: External source access is restricted to eligible destinations even after redirects. Loopback and platform management destinations are blocked. On self-managed instances only, workspace admins can approve private hosts or ranges under Internal sources. Connections time out within 10 seconds and responses are limited to 1 MB. Credentials must stay within their approved destination and must be excluded from dashboard reads, diagnostics, exports, emails, and public views.
- **FR-010**: External refresh failure preserves the last successful value and adds a warning with the available status and a sanitized diagnostic. Schema, destination, and validation errors are shown to editors without exposing sensitive response content.
- **FR-011**: Owners and editors can create, view, edit and delete up to five digests per dashboard. Each has a subject, a local time and timezone, daily, selected-weekday weekly, or selected-day monthly frequency, workspace member recipients and up to 20 external email addresses.
- **FR-012**: Scheduled and Send now delivery both render using the current owner's project permissions and saved dashboard filters. Every subscribed recipient gets the same snapshot with a PNG for each widget, numbers inline, and a CSV for each Table. Send now delivers to the full subscribed list. Each recipient receives an individual unsubscribe link. Before saving recipients or sending manually, owners and editors see that the snapshot includes the owner's data and table rows, including for external recipients.
- **FR-013**: Eligible owners and workspace admins can enable, disable, and rotate publication subject to instance and workspace policy. While active, eligible owners and editors can copy the page link and issue fresh iframe embed code valid for 365 days. Rotation invalidates the prior link and embeds. Disabling publication, deleting the dashboard, or turning off the applicable policy blocks anonymous access on subsequent requests.
- **FR-014**: Anonymous visitors see owner-scoped charts, aggregate totals, and table row counts with saved filters. Published content uses safe display labels, including aggregate treatment of person-based groupings, and excludes work-item identifiers and titles, comments, personal details, credentials, source diagnostics, and private configuration. Anonymous views expose only aggregate display and aggregate PNG downloads. Editing, filtering, drill-in, row views, and CSV downloads require authorized in-app access.
- **FR-015**: Instance admins can enable public dashboards and external metrics independently, both on by default. Workspace admins can set a digest sender name and allow public dashboards, on by default. Dashboard availability is workspace-controlled. Cloud beta targets design partners on 2027-02-15, Cloud GA targets all plans on 2027-03-29, and self-managed availability targets 1.13 in April 2027. Existing workspaces start without dashboards. Help-center guidance covers building, digests, and embedding.
- **FR-016**: Workspace activity records dashboard creation, deletion, sharing changes and publication changes. Delivery records identify the digest, scheduled or manual trigger, and recipient count. Operational reporting measures creation per workspace, weekly viewers per dashboard, weekly digest sends and embed loads, published share, widget computation times at p50 and p95, result reuse, refresh duration, and external fetch success and latency per workspace.
- **FR-017**: Dashboard results may be reused for up to ten minutes while relevant access and settings remain current. Refresh saved views every ten minutes for dashboards opened within the past seven days across app, presentation, public and embed surfaces. External metrics follow their configured interval. Refreshing an owner-scoped result must preserve each viewer's separate visibility.

### Key Entities

- **Dashboard** — Workspace-owned report with a designated owner, sharing policy, grid, saved filters, widgets, and digests.
- **Dashboard membership** — Explicit editor or viewer grant to a person in the workspace.
- **Widget** — A configured visualization with filters, a grid position and a Plane or external data source. External widgets retain a last successful value, history and safe failure status.
- **Digest and subscription** — A scheduled dashboard snapshot and its recipients, including each recipient's unsubscribe state.
- **Publication** — Revocable dashboard share with a public link and expiring embeds.
- **Dashboard settings** — Instance capabilities and workspace defaults, including approved internal sources and the digest sender display name.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At the 95th percentile, viewers see all 12 widgets in under 800 ms when 300 people open a dashboard concurrently. At least 90% of widget reads reuse eligible results during the Monday 09:00 peak.
- **SC-002**: A refresh cycle for 20,000 active dashboards completes within five minutes.
- **SC-003**: At the 95th percentile, embeds display in under 300 ms on the normal warmed path without a per-load lookup in the primary data store.
- **SC-004**: Scheduled digest emails are sent within two minutes of the scheduled time.
- **SC-005**: In acceptance tests covering mixed project memberships, warmed results, membership changes, and public revocation, all views and downloads obey the applicable scope and every revoked anonymous entry point denies subsequent reads.
- **SC-006**: In moderated beta acceptance, at least four of five workspace leads can build and share a dashboard and schedule their first digest without facilitator intervention.

## Assumptions

- V1 supports a single dashboard in presentation mode, light-mode digest images, creation from a blank dashboard, and the 24-widget cap across all plans. Playlists and a template gallery are deferred.
- V1 excludes custom queries, cross-workspace dashboards, Slack and Teams delivery, threshold alerts, and AI summaries.
- Existing Plane identity, project membership, workspace email delivery, and public hosting are dependencies. The scheduled delivery target measures send time. Inbox arrival depends on the receiving mail provider.
- The PRD grants guests duplication while restricting normal creation and editing. Guest copies therefore have limited ownership as specified in FR-007. Project selections retained in a copy remain subject to the new owner's access.
- Public privacy and revocation apply to both public routes and every widget action. Aggregate-only guarantees take precedence over unrestricted shared-frame actions. Rotation revokes existing embeds with the prior link.
- External source previews and errors are sanitized and saved secrets are masked. Duplicates require credentials to be supplied again for protected sources. Destination restrictions apply throughout the connection, including redirects.
- Digests use saved defaults and the owner's current access, including for external recipients. Unsubscribe applies to that digest for both delivery modes. An editor can preview by adding themselves, and Send now still sends to every subscribed recipient.
- Schedule edge-case behavior follows the monthly and local-time rules above. The beta task-completion threshold is a proposed acceptance measure.
