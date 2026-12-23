# Feature Specification: Custom Dashboards

**Feature Branch**: `[001-custom-dashboards]`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: “Dashboards — Custom Workspace Dashboards, Scheduled Digests & Sharing” (revision 6, 2026-12-01)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build and co-edit a dashboard (Priority: P1)

A workspace member or admin creates a named dashboard, adds and arranges widgets for the projects they cover, then invites colleagues to help maintain it. The dashboard owner can set the default filters and transfer ownership. A dashboard can contain up to 24 widgets.

**Why this priority**: Creating a reusable view of work is the core value of Dashboards. It replaces recurring manual reports and gives the other journeys something to share, view, or send.

**Independent Test**: Create a dashboard with a number, chart, and work-item table; arrange the widgets; invite a member as an editor; and verify that the editor can change the dashboard while a viewer cannot.

**Acceptance Scenarios**:

1. **Given** a workspace member, **When** they create a dashboard with a name, description, and icon, **Then** they become its owner and can add, arrange, resize, and configure widgets.
2. **Given** a dashboard with 24 widgets, **When** an editor tries to add another widget, **Then** the dashboard remains unchanged and the editor is told the limit has been reached.
3. **Given** an owner who adds a workspace member as an editor, **When** that person opens the dashboard, **Then** they can edit widgets and dashboard layout, while a viewer can only view and personalize their own filters.
4. **Given** an owner or workspace admin, **When** they transfer ownership, **Then** the selected workspace member becomes the owner and dashboard ownership controls reflect the change.

### User Story 2 - View relevant work and explore results (Priority: P1)

A member or guest opens a dashboard they can access and sees Plane work data only from projects they can access. They can adjust filters for their own view, inspect a chart as a table, download chart images or work-item data, and drill into work items in Plane. A team can also use presentation mode on a shared screen.

**Why this priority**: Dashboards must provide useful, trustworthy answers to each viewer while respecting existing project visibility. Personal filters and exploration make the view useful beyond its saved defaults.

**Independent Test**: Share a dashboard with two viewers who have different project access; compare their results, change one viewer's filters, and verify export, drill-in, and presentation behavior.

**Acceptance Scenarios**:

1. **Given** a dashboard configured for projects A and B and a viewer who can access only project A, **When** they open the dashboard, **Then** Plane-data widgets include project A and exclude project B.
2. **Given** a dashboard with saved filters, **When** a viewer changes the date, priority, label, or assignee filter, **Then** the change affects that viewer's Plane-data widgets and does not alter the saved dashboard or another viewer's view.
3. **Given** a chart widget, **When** a viewer selects “View as table,” downloads PNG or CSV, or selects a chart segment, **Then** the table or export is available and a segment opens the corresponding filtered work-item list in Plane.
4. **Given** a work-item table widget, **When** a viewer opens or exports it, **Then** it contains no more than 50 work items and CSV rows include the item ID, title, state, assignee, and due date.
5. **Given** a dashboard in presentation mode, **When** it remains open, **Then** it fills the screen, hides dashboard chrome, and refreshes every five minutes.

### User Story 3 - Add a metric from another service (Priority: P2)

An owner or editor adds a single-value metric from a JSON web address, optionally supplies an authorization header, selects the value in the response, and chooses a unit and refresh interval. They can test the connection while configuring it. Workspace administrators can allow approved private-network sources for self-managed environments.

**Why this priority**: External metrics let teams see operational or business measurements alongside their Plane work without leaving the dashboard.

**Independent Test**: Configure an external metric against a JSON endpoint, test the response, save a valid value path, and verify successful refresh and a visible last-known value when a later fetch fails.

**Acceptance Scenarios**:

1. **Given** an owner or editor configuring an external metric, **When** they enter an HTTP or HTTPS URL, optional request header, JSON path, unit, and a 5-, 15-, or 60-minute interval, **Then** the widget displays the selected numeric value and may show its history as a sparkline.
2. **Given** a configured endpoint that redirects to a valid response, **When** the editor tests the connection, **Then** the redirect is followed and the editor sees the response status and up to the first 4 KB of its body to identify the JSON path.
3. **Given** an endpoint that cannot be reached or returns an unusable response, **When** a refresh is attempted, **Then** the widget retains its last successful value if available and displays a warning whose details identify the most recent error.
4. **Given** a self-managed workspace with an internal metrics host, **When** a workspace admin adds that host or its network range to Internal sources, **Then** dashboard metrics can be fetched from that approved destination.

### User Story 4 - Send scheduled dashboard digests (Priority: P2)

An owner or editor schedules up to five email digests for a dashboard, chooses a frequency, delivery time and timezone, writes a subject, and selects workspace members and external email recipients. They can send a digest immediately. Recipients can unsubscribe individually.

**Why this priority**: Digests bring recurring status reports to stakeholders who do not regularly open Plane, including external partners.

**Independent Test**: Schedule a digest for an upcoming delivery, verify its recipients and contents, send it immediately, and unsubscribe one recipient without affecting the others.

**Acceptance Scenarios**:

1. **Given** an owner or editor, **When** they create a digest with a daily, weekly, or monthly schedule, time, timezone, subject, and recipients, **Then** the schedule is saved and no more than five digests can be active for the dashboard.
2. **Given** a digest, **When** it is sent on schedule or with “Send now,” **Then** each recipient gets the same dashboard snapshot computed using the owner's project access, widget images and inline numbers, plus a CSV attachment for each table widget.
3. **Given** a digest recipient who is a workspace member or one of up to 20 external email addresses, **When** they use their unsubscribe link, **Then** they stop receiving that digest without changing delivery to other recipients.
4. **Given** a scheduled digest, **When** its delivery time arrives, **Then** it is sent within two minutes of the scheduled time.

### User Story 5 - Share a read-only dashboard publicly or by embed (Priority: P2)

The owner or a workspace admin enables public access, then the owner or an editor copies a public link or embed code for a wiki page. Visitors see read-only aggregate results computed as the dashboard owner. The owner can rotate the public link or turn access off.

**Why this priority**: Public pages and embeds let customers present the same report in existing workspaces and documents, while making access reversible and limiting what is exposed.

**Independent Test**: Enable public access, view the dashboard without signing in and through its embed, verify no work-item details are exposed, rotate the link, then disable public access and verify old links stop working.

**Acceptance Scenarios**:

1. **Given** public dashboards are enabled for the workspace and instance, **When** the owner or a workspace admin turns on public access, **Then** a public page and renewable embed code become available to dashboard owners and editors.
2. **Given** a valid public link or embed code, **When** a visitor opens it, **Then** they see read-only widgets using the owner's project access and cannot edit, change filters, or drill into Plane work.
3. **Given** a public dashboard containing a table widget, **When** a visitor views it, **Then** they see the row count instead of work-item rows or details.
4. **Given** an owner or workspace admin, **When** they rotate the public link, **Then** the former link no longer works; when they turn public access off, **Then** the public page and related embeds no longer display the dashboard.
5. **Given** an embed token that has not expired, **When** it is used within 365 days of issue, **Then** the embed remains available; editors can obtain a fresh token when needed.

### User Story 6 - Reuse a dashboard as a starting point (Priority: P3)

A viewer duplicates a dashboard they can access, receives an independent copy they own, and changes its projects or configuration. This lets another team adapt an existing report without changing the original.

**Why this priority**: Reuse reduces setup effort for teams with similar reporting needs while preserving the original dashboard.

**Independent Test**: Duplicate a dashboard as a viewer, verify the duplicate is owned by that viewer and retains all widget configurations, then change a widget and confirm the original is unchanged.

**Acceptance Scenarios**:

1. **Given** a viewer with access to a dashboard, **When** they duplicate it, **Then** the copy is owned by them and contains the original widgets and settings, including external metric settings.
2. **Given** a duplicated dashboard, **When** its owner edits the copy, **Then** those edits do not change the original dashboard.

### Edge Cases

- If a viewer loses project access or is removed from a dashboard or workspace, their next request must no longer include that project's data or allow access to the dashboard.
- If the dashboard owner cannot access a project that remains selected in a widget, the owner-based public and digest views must omit that project's work; in-app viewers also see only projects they can access.
- If an external source times out, returns an error, exceeds the supported response size, or contains an invalid JSON path, the editor gets a useful test result and the widget preserves its last good value when available.
- If a public link is rotated, disabled by a workspace or instance setting, or disabled by the owner or a workspace admin, previously issued public access must stop working.
- If a recipient unsubscribes, their later scheduled deliveries stop while other recipients continue receiving the digest.
- If a digest includes the maximum 20 external email recipients or five schedules, the system prevents adding another and explains the applicable limit.
- If an owner turns public access off while an embed is open, the next request through that embed must not reveal dashboard data.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Workspace admins and members MUST be able to create a dashboard with a name, description, and icon. The creator MUST become the owner.
- **FR-002**: The owner or a workspace admin MUST be able to transfer dashboard ownership to a workspace member. The owner MUST be able to delete the dashboard; a workspace admin MUST also be able to delete it.
- **FR-003**: The owner MUST be able to choose Private, Specific people, or Workspace access. Specific people MUST support workspace members and guests; Workspace access MUST include workspace members and guests.
- **FR-004**: The owner or a workspace admin MUST be able to manage editors and viewers. The owner MUST be able to add workspace admins or members as editors. Owners and editors MUST be able to configure widgets and digests. Viewers MUST NOT be able to edit widgets or layout.
- **FR-005**: A dashboard MUST support a draggable and resizable 12-column layout and no more than 24 widgets.
- **FR-006**: Users MUST be able to create Number, Bar, Line, Pie/Donut, Table, and External metric widgets. Plane-data widgets MUST support work-item count, estimate points, and cycle progress measures; one or more projects; grouping by state, state group, priority, assignee, label, cycle, module, or created/completed date; and widget-level filters. Table widgets MUST support chosen columns and show at most 50 work items.
- **FR-007**: The dashboard owner MUST select from projects they belong to when configuring Plane-data widgets, and editors MUST work from that same project list. When computing an in-app view, each viewer MUST see data only from selected projects they can access. Guest access MUST follow the same project visibility rule.
- **FR-008**: Dashboard-level date range, priority, label, and assignee filters MUST apply to Plane-data widgets. A viewer's filter changes MUST be personal and MUST NOT change saved dashboard defaults.
- **FR-009**: Viewers MUST be able to view a widget as a table, download its chart as PNG, download the work items behind Plane-data charts as CSV, and open a filtered in-app work-item list from a chart segment. CSV work-item data MUST include ID, title, state, assignee, and due date.
- **FR-010**: Presentation mode MUST display the dashboard full-screen without dashboard chrome and refresh its displayed data every five minutes.
- **FR-011**: An owner or editor MUST be able to configure an External metric widget with an HTTP or HTTPS URL, optional request header, JSON path, unit, and refresh interval of 5, 15, or 60 minutes. The widget MUST display one numeric value and may include a sparkline.
- **FR-012**: External metric connection testing MUST follow redirects and return the response status and at most the first 4 KB of the response body. The saved request header MUST remain available to authorized editors when they edit or test the widget. URL validation MUST reject unsupported schemes and localhost destinations. Other private-network destinations MUST be blocked unless approved by a workspace admin. Redirect destinations MUST follow the same restrictions. Workspace admins MUST be able to approve internal hosts or network ranges for external metrics.
- **FR-013**: When an external metric fetch fails, the widget MUST retain and display its last successful value when available, show a warning, and make the most recent error status and response excerpt available in the warning details.
- **FR-014**: Viewers MUST be able to duplicate dashboards they can access. A duplicate MUST be owned by the person who duplicated it, preserve its widget configuration, and remain independent from the original.
- **FR-015**: Owners and editors MUST be able to create and manage up to five digests per dashboard. Digests MUST support daily, selected weekdays, or monthly scheduling; a delivery time and timezone; a subject; workspace member recipients; and up to 20 external email recipients.
- **FR-016**: Scheduled and manually sent digests MUST render dashboard data using the owner's project access and deliver the same snapshot to all recipients. “Send now” MUST start delivery immediately. Each digest MUST include widget images and inline numbers and attach a CSV for each Table widget. Each recipient MUST have an individual unsubscribe option.
- **FR-017**: The owner or a workspace admin MUST be able to enable or disable public access. Owners and editors MUST be able to copy a public link and embed code when public access is enabled. Owners and workspace admins MUST be able to rotate the public link.
- **FR-018**: Public pages and embeds MUST be available without signing in, be read-only, and render widgets using the owner's project access. They MUST NOT expose work-item titles, comments, or people's contact details. Table widgets MUST show a row count rather than rows. Public visitors MUST NOT be able to change filters or drill into Plane work.
- **FR-019**: Public links MUST stop working when rotated or disabled. Embed access MUST remain valid for 365 days after issuance unless public access is disabled, and editors MUST be able to obtain a fresh embed code.
- **FR-020**: Instance and workspace administrators MUST be able to control whether public dashboards and external metric widgets are enabled. Workspace admins MUST be able to configure approved internal metric sources and the digest sender name. Public dashboard and external metric controls MUST default to enabled.
- **FR-021**: Dashboard creation, deletion, sharing changes, and public access changes MUST be recorded in workspace activity. Digest sends MUST be recorded with the digest, whether the send was scheduled or manual, and the recipient count.

### Key Entities *(include if feature involves data)*

- **Dashboard**: A named workspace report with an owner, access setting, saved layout, default filters, and optional public sharing.
- **Dashboard widget**: A configured number, chart, table, or external metric displayed on a dashboard, including its position and source settings.
- **Dashboard editor or viewer**: A workspace member or guest granted editing or viewing access to a dashboard.
- **Dashboard digest**: A recurring or manually triggered email snapshot with a schedule, subject, recipients, and individual unsubscribe state.
- **Public dashboard share**: The public page link and time-limited embed access associated with a dashboard while public access is enabled.
- **Workspace dashboard settings**: Administrative choices for public sharing, external metric access, approved internal sources, and digest sender identity.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A dashboard containing 12 widgets loads in under 800 milliseconds at the 95th percentile with 300 people viewing concurrently.
- **SC-002**: A public embed loads in under 300 milliseconds at the 95th percentile.
- **SC-003**: 100% of scheduled digest deliveries are sent within two minutes of their scheduled time.
- **SC-004**: In access checks, 100% of Plane-data results shown to a viewer exclude projects that viewer cannot access.
- **SC-005**: In public-page and embed checks, 100% of rendered content excludes work-item rows and details, comments, and people's contact details.
- **SC-006**: At least 90% of first-time dashboard creators in usability validation can create a dashboard with a number, chart, and table widget, arrange them, invite an editor, and choose a sharing setting without assistance.

## Assumptions

- Version 1 includes all dashboard, widget, sharing, embedding, and digest capabilities described in the PRD; cross-workspace dashboards, custom query languages, chat-platform digests, threshold alerts, and AI summaries remain out of scope.
- Presentation mode displays one dashboard at a time; cycling through a playlist is deferred.
- Digest images use a light appearance for consistent email rendering, regardless of the owner's dashboard theme.
- A template gallery is not required for the initial release; it may be considered later.
- The 24-widget maximum applies to all workspaces for the initial release.
- Public visitors can view aggregate dashboard values and download chart images, but cannot download CSVs containing work-item data. This resolves the PRD's general export-menu language in favor of its explicit public-data privacy requirement.
- Dashboard and widget access follows the workspace's existing sign-in, membership, guest, and project-visibility rules. Workspace or instance administrators may disable public sharing or external metric widgets. The feature depends on the existing workspace membership, project visibility, public-page, and email delivery capabilities.
- Digest snapshots intentionally use the owner's accessible project data and are identical for every recipient, including external recipients; dashboard owners are responsible for choosing appropriate recipients.
- The initial release is optimized for workspace dashboards and their public pages and embeds; a mobile-specific dashboard authoring experience is not specified by the PRD.
- The 90% first-time creator task-completion threshold is a proposed release-validation target because the PRD specifies no usability threshold.
