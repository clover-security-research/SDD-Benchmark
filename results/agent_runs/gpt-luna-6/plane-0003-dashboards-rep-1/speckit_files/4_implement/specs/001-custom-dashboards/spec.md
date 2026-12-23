# Feature Specification: Custom Workspace Dashboards

**Feature Branch**: `Not assigned (no pre-specify branch hook is configured)`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Product requirements for custom workspace dashboards, scheduled digests, and sharing.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build a dashboard (Priority: P1)

A workspace member or admin creates a named dashboard and assembles a useful view from work-item counts, charts, and tables. They arrange the widgets to match the way they report on their work.

**Why this priority**: Creating a tailored dashboard is the foundation for all other dashboard value and replaces repeated spreadsheet and slide work.

**Independent Test**: Create a dashboard, add and configure multiple widgets, arrange them, and reopen it to confirm the saved dashboard presents the configured view.

**Acceptance Scenarios**:

1. **Given** a workspace member or admin with dashboards enabled, **When** they create a dashboard with a name and optional description and icon, **Then** the dashboard is created and they become its owner.
2. **Given** a dashboard with fewer than 24 widgets, **When** its owner or editor adds, resizes, or moves a widget, **Then** the dashboard saves the widget and its position in the 12-column layout.
3. **Given** a dashboard already has 24 widgets, **When** an editor attempts to add another widget, **Then** the dashboard remains unchanged and explains that the limit has been reached.

---

### User Story 2 - Share and view a dashboard (Priority: P1)

An owner chooses who can see a dashboard, invites co-editors, and lets teammates or guests view it. Each viewer sees Plane work only from projects they can access, and can adjust personal filters without changing anyone else's view.

**Why this priority**: Sharing turns a personal report into a reliable team view while preserving project access boundaries.

**Independent Test**: Share a dashboard with selected people and with the workspace, then compare views for users with different project access and confirm personal filters do not alter saved defaults.

**Acceptance Scenarios**:

1. **Given** a dashboard owner, **When** they set access to private, selected people, or the workspace, **Then** only the permitted people can open it; workspace access includes guests.
2. **Given** a dashboard owner, **When** they add a workspace admin or member as an editor, **Then** that person can change widgets and digests while viewers cannot.
3. **Given** two viewers who belong to different subsets of the dashboard's projects, **When** they open the same Plane-data widgets, **Then** each sees results limited to projects they can access.
4. **Given** a viewer changes a date, priority, label, or assignee filter, **When** another viewer opens the dashboard, **Then** the second viewer sees the saved defaults or their own filters, not the first viewer's changes.
5. **Given** a viewer with access to a dashboard, **When** they duplicate it, **Then** a separately owned copy is created with the widgets and their settings intact.

---

### User Story 3 - Explore and export widget data (Priority: P1)

A dashboard viewer uses number, bar, line, pie or donut, and table widgets to understand project activity, then inspects or downloads the underlying work where permitted.

**Why this priority**: Clear, interactive views and useful exports are the core reporting experience for dashboard viewers.

**Independent Test**: Configure widgets with different measures and groupings, view the resulting charts or table, and exercise the available in-app drill-in and exports.

**Acceptance Scenarios**:

1. **Given** a dashboard editor, **When** they configure a Plane-data widget with projects, a measure, a grouping, and filters, **Then** the widget displays results for the selected work-item count, estimate points, or cycle progress.
2. **Given** a viewer opens a dashboard, **When** they set dashboard-level date, priority, label, or assignee filters, **Then** the filters apply to every Plane-data widget for that viewer.
3. **Given** an in-app viewer opens a widget menu, **When** they choose view as table, download PNG, or download CSV, **Then** they receive the corresponding representation or file; CSV includes the work-item ID, title, state, assignee, and due date.
4. **Given** a viewer selects a chart bar or slice, **When** the chart represents Plane work, **Then** the app opens the matching filtered work-item list.

---

### User Story 4 - Add an external metric (Priority: P2)

An editor adds a single metric from a JSON-based service, tests its connection, and places the result alongside Plane data. Administrators can allow trusted internal metric sources for self-managed workspaces.

**Why this priority**: External measures let teams see operational or business context next to their project progress.

**Independent Test**: Configure a metric source, test its response and value path, then verify the displayed value, refresh behavior, and failure state.

**Acceptance Scenarios**:

1. **Given** an editor configuring an external metric, **When** they provide a URL, optional request header, JSON value path, unit, and supported refresh interval, **Then** the widget displays the selected number and optional sparkline.
2. **Given** an editor tests a source, **When** the source responds, **Then** the editor sees the HTTP status and up to the first 4 KB of the response body to help identify the value path.
3. **Given** a configured source redirects to another URL, **When** the source is fetched, **Then** the redirect is followed.
4. **Given** a workspace administrator has added an internal host or network range to allowed sources, **When** an external metric targets that destination, **Then** it can be fetched; unsupported URL schemes and unapproved local destinations are rejected.
5. **Given** a source fetch fails after a successful fetch, **When** a viewer opens the widget, **Then** the last good value remains visible with a warning and the latest error details.

---

### User Story 5 - Schedule a dashboard digest (Priority: P2)

An owner or editor schedules dashboard snapshots for workspace members and external email recipients, or sends one immediately. Recipients receive the same owner-level report and can unsubscribe individually.

**Why this priority**: Scheduled delivery makes dashboard reporting useful to stakeholders who do not regularly use Plane.

**Independent Test**: Set up a digest with a schedule and mixed recipients, trigger it immediately, and confirm the snapshot, table attachments, and per-recipient unsubscribe behavior.

**Acceptance Scenarios**:

1. **Given** an owner or editor, **When** they create a digest with a schedule, timezone, subject, and recipients, **Then** it is saved; a dashboard can have up to five digests and each digest can include up to 20 external email addresses.
2. **Given** a scheduled digest is due, **When** it is sent, **Then** recipients receive PNGs and inline numbers for its widgets, plus a CSV attachment for each table widget.
3. **Given** a dashboard with project-specific visibility, **When** a digest is rendered, **Then** all recipients receive the same complete snapshot as the dashboard owner.
4. **Given** an owner or editor chooses send now, **When** delivery completes, **Then** the digest is sent to its configured recipients immediately.
5. **Given** a digest recipient, **When** they use their unsubscribe link, **Then** that recipient is unsubscribed without changing other recipients' subscriptions.
6. **Given** a digest send, **When** delivery is recorded, **Then** the activity record identifies the digest, whether it was scheduled or sent immediately, and the recipient count.

---

### User Story 6 - Present and publish a dashboard (Priority: P2)

An owner presents a dashboard on a shared screen or publishes a read-only version for people outside the workspace. They can embed it in another site, rotate its link, or turn public access off.

**Why this priority**: Presentation and public sharing serve meetings and stakeholders who cannot or should not sign in to the workspace.

**Independent Test**: Open a dashboard in presentation mode and then publish it, view the public page and embed as an unauthenticated visitor, rotate the link, and disable public access.

**Acceptance Scenarios**:

1. **Given** a dashboard viewer, **When** they enter presentation mode, **Then** the dashboard fills the screen, hides navigation chrome, and refreshes automatically every five minutes.
2. **Given** an owner or workspace admin, **When** they enable public access, **Then** a public page becomes available; the owner and editors can copy a public link and embed code.
3. **Given** an unauthenticated visitor viewing a public dashboard or embed, **When** its widgets are displayed, **Then** charts and totals are read-only, table rows are replaced by a row count, and no work-item titles, comments, or people's contact details are shown.
4. **Given** public access is enabled, **When** the owner or a workspace admin rotates the link, **Then** the old link no longer works and a new link is available.
5. **Given** public access is enabled, **When** the owner or a workspace admin disables it, **Then** the public page and its embeds stop displaying the dashboard.
6. **Given** an editor requests embed code, **When** the code is created, **Then** its access remains valid for 365 days.
7. **Given** an administrator changes the instance or workspace dashboard settings, **When** they disable public dashboards or external metric widgets, **Then** the corresponding feature is unavailable in the affected scope.
8. **Given** a dashboard is created, deleted, shared differently, or has public access changed, **When** the change is saved, **Then** the corresponding action appears in workspace activity.

### Edge Cases

- A viewer has no access to any project selected for a widget; the widget shows no accessible results and does not reveal inaccessible project data.
- A dashboard reaches the 24-widget limit; adding another widget is prevented without losing existing configuration.
- A metric source times out, returns an unsuccessful status, an oversized response, or a body that does not match its configured JSON path; the last good value remains visible when available and the widget reports an understandable warning.
- A public link is rotated or public access is disabled while an embed is in use; prior access stops working.
- A recipient unsubscribes, an external email address is invalid, or a scheduled send cannot be completed; the recipient's status and send outcome remain clear to the digest manager.
- A dashboard is deleted or a user loses dashboard or project access; the next request reflects the change and does not expose data the user can no longer access.
- The requested refresh interval or digest schedule crosses a daylight-saving time change; the selected timezone continues to determine the intended local send or refresh time.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Workspace admins and members MUST be able to create a dashboard with a name and optional description and icon; its creator is the owner.
- **FR-002**: The owner or a workspace admin MUST be able to transfer ownership; the owner or a workspace admin MUST be able to delete the dashboard.
- **FR-003**: The owner MUST be able to set dashboard access to private (owner and editors only), selected workspace members or guests, or everyone in the workspace, including guests.
- **FR-004**: The owner MUST be able to add workspace admins and members as editors. Editors MUST be able to edit widgets and manage digests; viewers MUST NOT be able to do so.
- **FR-005**: Owners and editors MUST be able to arrange widgets in a 12-column grid, resize and move them, and add no more than 24 widgets to a dashboard.
- **FR-006**: Dashboards MUST support Number, Bar, Line, Pie/Donut, Table, and External metric widgets. Tables MUST support up to 50 work items and configurable columns.
- **FR-007**: Plane-data widgets MUST let editors choose one or more projects, a measure (work-item count, estimate points, or cycle progress), and widget-level filters. Groupings and time axes MUST include state, state group, priority, assignee, label, cycle, module, and created or completed date.
- **FR-008**: A widget's available projects MUST be drawn from projects the dashboard owner belongs to. For each viewer, Plane-data results MUST be limited to selected projects the viewer can access.
- **FR-009**: Dashboard-level date range, priority, label, and assignee filters MUST apply to Plane-data widgets. Changes to these filters MUST be personal to the viewer and MUST NOT change saved dashboard defaults.
- **FR-010**: Each in-app widget MUST offer view-as-table, PNG download, and CSV download. CSV exports MUST include work-item ID, title, state, assignee, and due date. Selecting a chart bar or slice MUST open a matching filtered work-item list in the app. Public pages and embeds MUST NOT offer work-item data exports.
- **FR-011**: A viewer MUST be able to duplicate a dashboard into a copy they own, preserving all widget configuration, including external metric settings.
- **FR-012**: Presentation mode MUST hide dashboard navigation chrome, display the dashboard full-screen, and refresh it every five minutes.
- **FR-013**: An external metric MUST support a JSON HTTP source, an optional request header, a configurable path to a number, a unit, optional sparkline, and refresh intervals of 5, 15, or 60 minutes. Fetches MUST follow redirects.
- **FR-014**: Testing an external source MUST show its HTTP status and no more than the first 4 KB of its response body. The configured request header MUST remain available in the editor while the source is adjusted.
- **FR-015**: External source URLs MUST use HTTP or HTTPS. Workspace administrators MUST be able to allow internal hosts or network ranges for external sources. Unapproved local destinations MUST be rejected.
- **FR-016**: When an external metric fetch fails, the widget MUST retain its last good value when available and show a warning with the latest status and response excerpt.
- **FR-017**: Owners and editors MUST be able to create and manage up to five digests per dashboard. Each digest MUST support daily frequency, weekly frequency on chosen days, or monthly frequency on a chosen day, as well as selected time and timezone, subject, workspace-member recipients, and up to 20 external email recipients.
- **FR-018**: Digest emails MUST include a PNG and inline number for each widget and a CSV attachment for each table widget. They MUST be rendered as the dashboard owner so every recipient receives the same complete snapshot.
- **FR-019**: Owners and editors MUST be able to send a digest immediately. Every digest recipient MUST have an individual unsubscribe option.
- **FR-020**: The owner or a workspace admin MUST be able to enable or disable public access. While enabled, the owner and editors MUST be able to copy the public link and embed code; editors MUST be able to request fresh embed code.
- **FR-021**: Public pages and embeds MUST be read-only and MUST show charts and totals only. They MUST omit work-item rows and must not expose work-item titles, comments, or people's contact details.
- **FR-022**: The owner or a workspace admin MUST be able to rotate the public link; the previous link MUST stop working. Disabling public access MUST make the public page and embeds unavailable.
- **FR-023**: Embed access MUST expire after 365 days.
- **FR-024**: Administrators MUST be able to control whether public dashboards and external metric widgets are enabled for the instance, both enabled by default. Workspace administrators MUST be able to control public dashboards for their workspace, enabled by default, and set the digest sender name.
- **FR-025**: Dashboard creation and deletion, sharing changes, public access changes, and digest sends MUST be recorded for workspace activity and operational reporting.

### Key Entities *(include if feature involves data)*

- **Dashboard**: A workspace report with an owner, sharing scope, saved layout and filter defaults, and a collection of widgets.
- **Dashboard member**: A workspace member or guest associated with a dashboard as an editor or viewer.
- **Widget**: A configured number, chart, table, or external metric displayed on a dashboard.
- **External metric source**: A JSON-based source with request details, a selected numeric value, refresh preference, and latest value or error state.
- **Digest**: A scheduled or immediately sent snapshot of a dashboard, with its schedule, subject, recipients, and send history.
- **Public dashboard access**: A revocable public link or time-limited embed permission for a read-only dashboard view.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can create a dashboard with at least three configured widgets and reopen it with its saved layout in under 10 minutes.
- **SC-002**: A dashboard with 12 widgets loads in under 800 ms at the 95th percentile for 300 concurrent viewers when its results are current.
- **SC-003**: In every tested viewer and project-access combination, Plane-data results contain only work from projects that viewer can access.
- **SC-004**: A configured digest is delivered within two minutes of its scheduled time, with the same dashboard snapshot for all recipients.
- **SC-005**: Public dashboard embeds load in under 300 ms at the 95th percentile and display no work-item rows or sensitive details.
- **SC-006**: At least 90% of design-partner participants can complete a core task—build, share, or schedule a dashboard report—without help after onboarding.

## Assumptions

- Version 1 supports dashboard playlists, templates, larger enterprise widget limits, alerts, cross-workspace dashboards, Slack or Teams delivery, and AI-generated digest summaries in a later release or not at all; each dashboard is limited to 24 widgets.
- Presentation mode displays one dashboard at a time; cycling among dashboards is outside version 1.
- Digest images use a light appearance for reliable rendering across email clients.
- Dashboard templates are not included in version 1; the template-gallery question is deferred beyond this specification.
- The 24-widget limit applies to every workspace and is not raised for Enterprise in version 1.
- Public page and embed views always use the owner's complete dashboard data and never expose work-item rows, titles, comments, or people's contact details.
- External metric request headers and settings are retained with the dashboard so duplication and editing do not require re-entering the configured credential.
- Feature availability is controlled by workspace and instance administrators during rollout; existing Plane sign-in and workspace membership determine in-app access.
- Performance goals apply under the conditions stated in the PRD and assume the dashboard has current results available.
