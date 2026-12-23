# Feature Specification: Custom Workspace Dashboards

**Feature Branch**: `001-custom-dashboards`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Product requirements document “Dashboards — Custom Workspace Dashboards, Scheduled Digests & Sharing” (approved for build, revision 6, 2026-12-01).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build and view a dashboard (Priority: P1)

A workspace member creates a dashboard, arranges up to 24 number, chart, and work-item table widgets, and shares it with colleagues. Each viewer can adjust personal filters and sees only Plane work from projects they can access.

**Why this priority**: A useful custom dashboard and trustworthy, viewer-appropriate results are the foundation for every other dashboard scenario.

**Independent Test**: Create a dashboard with multiple widget types, share it with a member and a project-limited guest, and verify each can open it and sees results limited to projects they can access.

**Acceptance Scenarios**:

1. **Given** a workspace member with access to projects, **When** they create a dashboard and add a configured number, chart, and table widget, **Then** the dashboard displays those widgets in a movable, resizable 12-column layout.
2. **Given** a dashboard with projects the owner can access, **When** a viewer who belongs to only some of those projects opens it, **Then** Plane-data widgets include only the projects that viewer can access.
3. **Given** a shared dashboard with saved default filters, **When** a viewer changes a date, priority, label, or assignee filter, **Then** the widgets reflect the viewer's choice and the saved dashboard defaults remain unchanged for others.
4. **Given** a viewer opens a table widget, **When** they view it in the app, **Then** it displays no more than 50 work items and the configured columns.
5. **Given** a viewer drills into a chart point, **When** they select it, **Then** the app opens the matching filtered work-item list.
6. **Given** a dashboard has been viewed within the past seven days, **When** ten minutes have passed since its last data refresh, **Then** its displayed results are updated using the saved dashboard defaults.

---

### User Story 2 - Co-edit, duplicate, and present a dashboard (Priority: P2)

An owner invites workspace members as editors. Editors can configure widgets and digests. A viewer can duplicate a dashboard into a separately owned copy, and a presenter can show a dashboard full-screen on a shared display.

**Why this priority**: Collaboration and reuse make dashboards practical for teams and recurring operational reviews.

**Independent Test**: Add an editor and verify their edit access, duplicate a dashboard as a viewer and verify ownership and widget settings, then run the duplicate in presentation mode.

**Acceptance Scenarios**:

1. **Given** a dashboard owner, **When** they add an eligible workspace member as an editor, **Then** that person can edit widgets and manage digests but cannot transfer ownership or change public access.
2. **Given** a viewer who can open a dashboard, **When** they duplicate it, **Then** the duplicate is owned by them, retains the widget configurations, and can be independently edited.
3. **Given** an open dashboard, **When** a viewer enters presentation mode, **Then** it fills the screen, hides dashboard controls, and refreshes at five-minute intervals.
4. **Given** a dashboard is created, deleted, shared, or has public access changed, **When** the action completes, **Then** the workspace activity or audit history identifies the dashboard and action.

---

### User Story 3 - Add an external metric (Priority: P2)

An editor adds a single-value metric from a JSON endpoint, tests the connection, and chooses the value and refresh interval to display alongside Plane data.

**Why this priority**: Teams need operational metrics from systems outside Plane to understand project progress in context.

**Independent Test**: Configure a reachable JSON source and a JSON value path, test it, and verify the selected value appears and can refresh; then make the endpoint fail and verify the previous value remains visible with an error indication.

**Acceptance Scenarios**:

1. **Given** an editor configuring an external metric, **When** they enter a permitted HTTP or HTTPS URL, optional request header, JSON path, unit, and 5-, 15-, or 60-minute interval, **Then** the widget displays the number at that path and may show its recent history as a sparkline.
2. **Given** an editor tests a source, **When** the request completes, **Then** they see the HTTP status and at most the first 4 KB of the response body to help choose a JSON path.
3. **Given** a configured source that later fails, **When** its next fetch is attempted, **Then** the widget retains its last good value and shows a warning with the latest error status and response excerpt.
4. **Given** a self-managed workspace that has approved internal hosts or network ranges, **When** an editor configures a source at one of those destinations, **Then** the source can be fetched under the same limits as other sources.
5. **Given** an instance admin disables external metric widgets, **When** an editor opens the widget picker, **Then** they cannot add or test an external metric widget.

---

### User Story 4 - Schedule a dashboard digest (Priority: P2)

An owner or editor schedules a recurring email snapshot for workspace colleagues and external stakeholders, or sends it immediately. Recipients receive the same dashboard snapshot as the owner and can unsubscribe individually.

**Why this priority**: Scheduled reports reach stakeholders who do not regularly sign in to Plane and remove the need to assemble recurring status emails manually.

**Independent Test**: Create a digest for workspace and external recipients, trigger an immediate send, and verify each gets the same snapshot, table attachments, and an individual unsubscribe option.

**Acceptance Scenarios**:

1. **Given** an owner or editor, **When** they create a digest with a daily, weekly, or monthly schedule, time, timezone, subject, and recipients, **Then** it is saved and sent on the selected schedule.
2. **Given** a digest, **When** it is sent, **Then** the email contains an image and inline numbers for each widget and a CSV attachment for each table widget.
3. **Given** recipients with different project access or no Plane account, **When** the digest is rendered, **Then** each receives the same complete owner-based snapshot.
4. **Given** a digest recipient, **When** they use their unsubscribe link, **Then** future digests stop for that recipient without unsubscribing other recipients.
5. **Given** an editor wants to preview a digest, **When** they add themselves as a recipient and choose “Send now,” **Then** the digest is sent immediately to its configured recipients.

---

### User Story 5 - Publish and embed read-only dashboards (Priority: P2)

An owner or workspace admin enables public access. The owner and editors can copy a link or embed code for a public, read-only dashboard, and an authorized person can rotate or disable access later.

**Why this priority**: Public pages and embeds let clients and stakeholders see progress in the tools they already use, while keeping dashboard access reversible.

**Independent Test**: Enable public access, open the page and embed without signing in, verify their content is aggregate-only, rotate the link and confirm the old one fails, then disable public access and verify the page no longer opens.

**Acceptance Scenarios**:

1. **Given** an owner or workspace admin in a workspace where public dashboards are allowed, **When** they enable public access, **Then** a public page becomes available and owners and editors can copy its link and an embed code.
2. **Given** a public page or embed, **When** an unauthenticated visitor opens it, **Then** they see read-only charts and totals computed using the owner's project access, without work-item rows, titles, comments, contact details, filter controls, or drill-in controls.
3. **Given** public access is enabled, **When** the owner or an editor requests a new embed code, **Then** the code remains valid for 365 days from issue.
4. **Given** a public link is active, **When** the owner or a workspace admin rotates it, **Then** the prior link stops working and the replacement link opens the dashboard.
5. **Given** public access is enabled, **When** the owner or a workspace admin disables it, **Then** the public page and associated embeds stop serving dashboard content.
6. **Given** a workspace or instance admin disables public dashboards, **When** someone tries to enable public access in that scope, **Then** public access cannot be enabled.
7. **Given** the workspace dashboards feature is enabled, **When** a workspace member opens the workspace navigation, **Then** they can find the Dashboards entry; when the feature is disabled, dashboard access is unavailable.

---

### Edge Cases

- A viewer has no access to any project configured in a Plane-data widget: show an empty or zero result without exposing project names or work items they cannot access.
- A viewer is removed from the workspace, loses project access, or is removed from a dashboard: apply the changed access on their next request.
- The owner is transferred, removed from the workspace, or becomes unavailable: only a workspace admin or current owner can transfer ownership; dashboards continue to have a valid owner before owner-based public and digest rendering occurs.
- The dashboard already has 24 widgets: prevent adding another and keep existing widgets editable and removable.
- A JSON endpoint is unreachable, returns an error, redirects, exceeds response limits, or does not contain a number at the configured path: preserve the last good value when one exists and expose a useful error to editors and the widget warning to viewers.
- A redirect points to a destination that is not allowed: do not fetch that destination; report the failure to the editor.
- A digest has no eligible recipients, an invalid schedule, or more than 20 external addresses: do not schedule or send it, and explain what must be corrected.
- A dashboard contains a table widget when opened publicly: show its row count only and never reveal its rows or downloadable work-item data.
- An embed token is expired, malformed, or associated with disabled public access: do not return dashboard data.
- A dashboard owner cannot access every project that an editor would otherwise want to use: the widget project picker remains limited to the projects the owner belongs to.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Workspace admins and members MUST be able to create dashboards with a name, description, and icon; the creator MUST become the owner.
- **FR-002**: The owner or a workspace admin MUST be able to transfer dashboard ownership. The owner MUST be able to delete the dashboard, and a workspace admin MUST be able to delete any dashboard.
- **FR-003**: A dashboard MUST support Private, Specific people, and Workspace access. Specific people MUST include selected workspace members and guests. Workspace access MUST include all workspace members and guests.
- **FR-004**: The owner MUST be able to add workspace admins and members as editors. Editors MUST be able to edit dashboard content and manage digests, but MUST NOT be able to transfer ownership or enable, disable, or rotate public access.
- **FR-005**: A dashboard MUST support a movable, resizable 12-column layout and no more than 24 widgets.
- **FR-006**: A dashboard MUST support saved default filters for date range, priority, label, and assignee. Each viewer's filter changes MUST be personal and MUST NOT change saved defaults.
- **FR-007**: Any dashboard viewer MUST be able to duplicate a dashboard. The copy MUST be owned by the person duplicating it and retain the source widget configurations, including external metric settings.
- **FR-008**: Viewers MUST be able to enter presentation mode, which hides dashboard controls, fills the screen, and refreshes dashboard data every five minutes.
- **FR-009**: Plane-data widget types MUST include Number, Bar, Line, Pie/Donut, and Table. A table MUST display at most 50 work items and allow the editor to choose columns.
- **FR-010**: Plane-data widgets MUST support one or more projects, work-item count, estimate points, or cycle progress as a measure, grouping or time axis by state, state group, priority, assignee, label, cycle, module, or created/completed date, and widget-level filters.
- **FR-011**: The widget project picker MUST offer projects the dashboard owner belongs to. For each viewer, Plane-data results MUST be limited to the intersection of the widget's configured projects and the projects that viewer can access.
- **FR-012**: In the app, viewers MUST be able to view widget data as a table and download widget imagery and CSV data. CSV exports for Plane-data widgets MUST contain the underlying work items' ID, title, state, assignee, and due date. Viewers MUST be able to drill into a chart point or slice to open the matching work-item list in the app.
- **FR-013**: An external metric widget MUST support a JSON HTTP endpoint, optional request header, JSON path to a number, unit, optional sparkline, and a refresh interval of 5, 15, or 60 minutes.
- **FR-014**: Editors MUST be able to test an external metric source and see its HTTP status and no more than the first 4 KB of its response body. The editor MUST retain the configured request header while adjusting the source or JSON path.
- **FR-015**: External metric destinations MUST use HTTP or HTTPS and MUST NOT target localhost. Requests MUST follow redirects only when each destination is allowed. A workspace admin MUST be able to allow internal hosts or CIDR ranges for self-managed sources. Requests MUST time out after 10 seconds and MUST NOT read more than 1 MB of response content.
- **FR-016**: When an external metric fetch fails, the widget MUST retain its last good value when available and show a warning with the latest error status and response excerpt.
- **FR-017**: Owners and editors MUST be able to configure up to five digests per dashboard with daily, weekly-on-selected-days, or monthly-on-a-selected-day frequency, time, timezone, subject, workspace member recipients, and up to 20 external email recipients.
- **FR-018**: A digest MUST contain an image of each widget, its numbers inline, and a CSV attachment for each Table widget. Digests MUST be rendered with the dashboard owner's project access so all recipients receive the same snapshot.
- **FR-019**: Owners and editors MUST be able to send a digest immediately. Each recipient MUST have an individual unsubscribe option that stops future delivery to that recipient.
- **FR-020**: The owner or a workspace admin MUST be able to enable public access when allowed by workspace and instance settings. Owners and editors MUST be able to copy the active public link and embed code.
- **FR-021**: Public pages and embeds MUST show read-only charts and aggregate totals rendered with the owner's project access. They MUST NOT show work-item rows, titles, comments, or people's contact details, and MUST NOT provide editing, filtering, or drill-in controls. Public table widgets MUST show only a row count.
- **FR-022**: The owner or a workspace admin MUST be able to rotate a public link so the old link no longer works, or disable public access so its page and embeds stop serving content. Embed codes MUST expire 365 days after issue.
- **FR-023**: The workspace sidebar MUST provide access to dashboards, and the feature MUST be controllable by a workspace-level feature setting. Instance and workspace admins MUST be able to disable public dashboards; instance admins MUST also be able to disable external metric widgets.
- **FR-024**: Data for dashboards opened in the preceding seven days MUST be refreshed at least every 10 minutes using the dashboard's saved defaults, so recently active dashboards show current results without requiring a viewer to be the first to load them.
- **FR-025**: Dashboard creation, deletion, sharing changes, public access changes, and digest sends MUST be recorded in the workspace activity or audit history with enough detail to identify the affected dashboard and action.

### Key Entities *(include if feature involves data)*

- **Dashboard**: A named, owned workspace report with an access level, layout, saved filter defaults, and optional public availability.
- **Dashboard member**: A workspace member or guest associated with a dashboard as an editor or viewer.
- **Widget**: A configured number, chart, table, or external metric displayed on a dashboard, with its own position and settings.
- **Dashboard filter set**: Saved dashboard defaults and each viewer's temporary choices for date range, priority, label, and assignee.
- **Digest**: A scheduled or manually sent email snapshot associated with a dashboard, with a schedule, timezone, subject, and recipients.
- **External metric source**: A JSON endpoint and its optional request header, value path, unit, refresh interval, latest value, history, and latest error.
- **Public dashboard link and embed code**: Revocable or expiring ways to view a read-only dashboard without signing in.
- **Workspace dashboard settings**: Administrative controls for internal metric destinations, public dashboard availability, and external metric availability.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A member can create a dashboard and configure at least four widgets in 10 minutes or less without help from support.
- **SC-002**: 100% of tested Plane-data widget results exclude projects the viewer cannot access, including for guests with project-limited access.
- **SC-003**: A 12-widget dashboard opens within 800 ms at the 95th percentile with 300 concurrent viewers.
- **SC-004**: Public dashboard embeds open within 300 ms at the 95th percentile and require no sign-in.
- **SC-005**: At least 95% of scheduled digests are delivered within two minutes of their configured send time.
- **SC-006**: 100% of tested public pages and embeds omit work-item rows, titles, comments, and contact details, including when the dashboard contains a table widget.
- **SC-007**: Disabling public access or rotating a link prevents subsequent use of the disabled page or old link on the next request.
- **SC-008**: When a previously working external metric source fails, viewers continue to see its last good value and can identify that it is stale from a warning.
- **SC-009**: Results for dashboards viewed within the previous seven days are no more than 10 minutes old.

## Assumptions

- New dashboards default to Private access until the owner explicitly shares them.
- “Workspace” sharing includes guests, as stated in the PRD; guests still see only work from projects they can access.
- Project visibility for interactive views is calculated for the current viewer. Digests, public pages, and embeds use the owner's project visibility as the PRD specifies.
- The PRD's privacy goal (“numbers, not work”) governs public access: public visitors receive no work-item exports or rows, even though signed-in viewers can use widget exports.
- Dashboard templates and multi-dashboard presentation playlists are outside v1. The 24-widget limit remains in effect for v1.
- Digest images use a light theme for email compatibility. This resolves the PRD's open theme question.
- A scheduled digest sends one email per recipient so each recipient's unsubscribe choice is independent. “Send now” uses the configured recipient list; an editor previews it by adding themselves first.
- External request header values are treated as credentials: they are retained for authorized editors when editing the widget but are not exposed to viewers, public visitors, or digest recipients.
- Redirects are followed only when each redirected destination passes the same destination rules as the configured URL. This prevents an approved URL from redirecting to an unapproved internal destination.
- Empty results are shown when a viewer has no accessible project in a widget. Dashboard structure remains visible according to the dashboard's sharing rules.
- A usability target of completing a four-widget dashboard in 10 minutes is used for beta evaluation because the PRD does not provide a task-completion baseline.
- Feature availability depends on the workspace feature setting and instance/workspace administrative settings described in the PRD.

