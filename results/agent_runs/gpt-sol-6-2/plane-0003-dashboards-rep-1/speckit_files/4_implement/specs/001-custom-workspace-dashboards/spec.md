# Feature Specification: Custom Workspace Dashboards

**Feature Branch**: Detached HEAD

**Created**: 2026-12-08

**Status**: Draft

**Input**: Approved Dashboards PRD, revision 6 (INS-2140).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build and co-edit an operations dashboard (Priority: P1)

A regional lead builds a dashboard for the work they report on and gives a colleague access to maintain it.

**Why this priority**: A reusable report replaces the recurring spreadsheet work.

**Independent Test**: Create a private dashboard, add a co-editor and configure Plane-data widgets using projects the owner belongs to.

**Acceptance Scenarios**:

1. **Given** a workspace member, **when** they create a named dashboard, **then** they own a private dashboard and can configure, resize and move widgets.
2. **Given** an editor who belongs to fewer projects than the owner, **when** they configure a widget, **then** the picker offers the owner's projects and the editor's results reflect only their eligible projects.
3. **Given** 24 widgets, **when** an editor attempts to add another, **then** the dashboard retains its existing layout and widgets.

### User Story 2 - View, investigate and reuse a shared dashboard (Priority: P1)

A teammate or client guest opens a shared dashboard and investigates the work visible to them. A regional viewer duplicates the report and adapts it to another region.

**Why this priority**: Shared reporting only works if viewers can trust that each result follows existing project access.

**Independent Test**: Open the same dashboard as two viewers with different project access, including a guest, and compare totals, exports and drill-in results.

**Acceptance Scenarios**:

1. **Given** a workspace-shared dashboard spanning two projects, **when** a guest who belongs to one opens it after the owner, **then** all Plane-data output reflects only that project.
2. **Given** a viewer applying a personal priority filter, **when** they drill into a bar or download its source CSV, **then** the resulting work items match their access and effective filters, and another viewer's dashboard is unaffected.
3. **Given** a viewer with dashboard access, **when** they duplicate it, **then** their private copy has the original layout and widget configuration and changes to the copy leave the original intact.
4. **Given** presentation mode is open, **when** five minutes elapse, **then** it refreshes the fullscreen dashboard under the current viewer's access.

### User Story 3 - Send a scheduled report to stakeholders (Priority: P2)

An editor schedules a weekly email for workspace members and external stakeholders, and sends a manual run to the configured recipients.

**Why this priority**: Stakeholders can follow progress from their inboxes without a Plane session.

**Independent Test**: Schedule one digest to a member and an external address, trigger a manual send, then unsubscribe one recipient before the next run.

**Acceptance Scenarios**:

1. **Given** a Monday 08:00 Europe/Warsaw digest, **when** it is due, **then** subscribed recipients receive the same owner-scoped snapshot, with widget images, inline numbers and table CSVs.
2. **Given** a digest whose sole recipient is the editor, **when** the editor selects Send now, **then** the editor receives the same report format as a scheduled send.
3. **Given** a recipient unsubscribes, **when** a later scheduled or manual send occurs, **then** the other subscribed recipients still receive it.

### User Story 4 - Publish and embed a dashboard (Priority: P2)

An owner publishes a dashboard and an editor embeds it in a wiki. The owner or workspace admin later withdraws access.

**Why this priority**: Steering committees can bookmark or embed aggregate reporting and the workspace can withdraw publication.

**Independent Test**: Open a public link and embed with no Plane session, exercise anonymous widget actions, then rotate the link and disable sharing.

**Acceptance Scenarios**:

1. **Given** a published dashboard with charts and a work-item table, **when** a visitor opens it or its embed, **then** charts and totals use the owner's eligible projects and the table displays its row count. Anonymous actions expose the same aggregate data.
2. **Given** an active public link, **when** an authorized user rotates it, **then** the new link works and the prior link is denied.
3. **Given** an active public page and iframe, **when** public access is disabled, **then** their next requests, including widget actions, are denied.

### User Story 5 - Add an external metric (Priority: P3)

An editor displays a value from a metrics provider next to Plane charts. A self-managed workspace can authorize an internal metrics source.

**Why this priority**: Teams can review work and service metrics on the same screen.

**Independent Test**: Connect a controlled JSON source, select a numeric value and simulate a failed refresh.

**Acceptance Scenarios**:

1. **Given** an approved source with a numeric field, **when** the editor tests and saves the widget, **then** they see status and a bounded response preview for choosing the field, and the widget displays the selected value and unit.
2. **Given** a successful reading followed by a failed refresh, **when** a viewer opens the widget, **then** the last good value remains visible with a warning.
3. **Given** a self-managed deployment, **when** a workspace admin authorizes an internal metrics destination permitted by instance policy, **then** the external widget can read it. Unapproved destinations are rejected, including after redirects.

### Edge Cases

- A viewer with no eligible projects receives an empty work-item result and zero for count measures. Scope changes apply on the next request even when a result was recently displayed.
- Removing a dashboard grant ends access conferred by that grant on the next request. Workspace-wide visibility still applies to users who remain members or guests. Removal from the workspace ends all in-app access.
- When the owner changes or loses project access, subsequent owner-scoped output uses current access. If the owner is inactive in the workspace, owner-scoped publishing and digest sends are suspended until an eligible owner takes over.
- A missing, nonnumeric or invalid external value is a failed refresh. With no prior good reading the widget shows an unavailable state. A stale reading is labeled wherever it is shown.
- A monthly schedule for a missing calendar day runs on the last day of that month. A skipped local time runs at the first valid time after the gap, and a repeated local time runs once at its first occurrence.
- An expired embed, a deleted dashboard and a disabled publication return an unavailable state to anonymous visitors. Re-enabling publication requires fresh sharing credentials.
- When an aggregate grouping could reveal personal contact details, the published label is redacted. Work-item rows and identifying fields remain restricted even through direct download requests.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Workspace admins and members MUST be able to create a dashboard with a name, description and emoji or icon, and become its owner. Owners and workspace admins MUST be able to transfer ownership to an eligible admin or member and delete a dashboard.
- **FR-002**: Owners and workspace admins MUST be able to manage dashboard grants. Internal visibility MUST support Private (owner and editors), Specific people (selected members and guests, plus owner and editors), and Workspace (all members and guests). Listing and opening MUST follow current access. An admin's administrative controls MUST be available independently of permission to view dashboard data.
- **FR-003**: Owners MUST be able to grant co-editor access to workspace admins and members. Workspace admins MUST be able to manage those grants. Owners and editors MUST be able to update dashboard details, saved filters, widgets and layout and manage digests, subject to workspace role and feature availability.
- **FR-004**: Editors and owners MUST be able to arrange and resize up to 24 widgets on a 12-column grid.
- **FR-005**: Date range, priority, label and assignee dashboard filters MUST combine with widget filters across all Plane-data widgets. Personal filter changes MUST leave saved defaults intact unless an authorized user explicitly saves new defaults.
- **FR-006**: An authorized viewer MUST be able to duplicate the dashboard into a private copy they own, with the layout, saved filters and every widget configuration preserved. The copy MUST start with fresh grants, publication and scheduling settings. External metrics MUST retain permission to use the configured credential for its approved source without revealing the credential or broadening its use.
- **FR-007**: Authorized in-app viewers MUST be able to enter fullscreen presentation mode with navigation hidden and automatic refresh every five minutes.
- **FR-008**: Plane-data widgets MUST support Number, Bar, Line, Pie/Donut and Table. Tables MUST display up to 50 work items and allow column selection.
- **FR-009**: Widget configuration MUST offer one or more projects, work-item count, estimate points or cycle progress as applicable, widget filters and compatible grouping or axes for state, state group, priority, assignee, label, cycle, module and created or completed date.
- **FR-010**: The project picker MUST offer projects the current owner belongs to, consistently for all editors.
- **FR-011**: In-app results MUST intersect configured projects with the current viewer's project memberships using the same visibility rule as workspace Analytics. This rule MUST cover cached and fresh results, table rows, downloads, drill-in and presentation mode.
- **FR-012**: In-app widget menus MUST offer View as table, PNG and CSV for applicable widget types. Plane-data CSV MUST include the work items behind the result with ID, title, state, assignee and due date. External metric CSV MUST contain displayed metric readings.
- **FR-013**: Selecting an in-app bar or slice MUST open a matching filtered work-item list under the current viewer's access.
- **FR-014**: External metric configuration MUST accept an HTTP or HTTPS JSON source, one optional request header, a JSON path to a number, a unit and a refresh interval of 5, 15 or 60 minutes. The widget MUST show the value and an optional sparkline. Credentials MUST be write-only and available for reuse at their approved source when editing or duplicating.
- **FR-015**: Test connection MUST show HTTP status when available and a preview of the first 4 KB of the response, with secrets redacted, to an authorized owner or editor. Existing credential configuration MUST be indicated without revealing its value, and changes to the source must require authorization before a stored credential can be used there.
- **FR-016**: External fetches MUST support redirects to permitted destinations and check each destination before contacting it. A configured credential MUST remain scoped to its approved origin.
- **FR-017**: The system MUST validate source URLs at save and enforce destination policy for test and refresh, rejecting unsupported schemes, localhost and unauthorized private or reserved destinations. Fetches MUST time out after 10 seconds and cap responses at 1 MB.
- **FR-018**: On self-managed installations, workspace admins MUST be able to configure approved internal source hosts or CIDR ranges within instance policy. Cloud MUST disallow internal sources.
- **FR-019**: Failed external refreshes MUST preserve the last good reading and show a warning. Authorized editors and owners MUST see a sanitized status, when available, and a bounded sanitized error excerpt. Other viewers MUST see a generic warning.
- **FR-020**: Owners and editors MUST be able to create and manage up to five digests per dashboard. Each supports daily, selected weekdays or a monthly day, local time and timezone, subject, workspace member recipients and up to 20 external email addresses.
- **FR-021**: Each digest MUST contain a PNG of each widget, inline numbers and a CSV attachment per Table widget.
- **FR-022**: Digests MUST use the current owner's eligible projects and saved dashboard filters. All subscribed recipients of a run, including external stakeholders, MUST receive the same snapshot. Digest setup MUST make the owner-scoped data and table attachments clear before recipients are saved.
- **FR-023**: Send now MUST send to all current subscribed recipients of the selected digest. An editor MUST be able to test delivery by configuring themselves as the only recipient.
- **FR-024**: Each recipient MUST receive an individual unsubscribe link that suppresses future scheduled and manual sends for that digest, including for external recipients. Repeat delivery attempts for a scheduled occurrence MUST avoid duplicate mail.
- **FR-025**: Owners and workspace admins MUST be able to enable public access and obtain a shareable public page when instance and workspace policy permits it.
- **FR-026**: While publication is active, owners and editors MUST be able to copy the public URL and generate iframe code suitable for Confluence, Notion or Google Sites where the host permits iframe embeds.
- **FR-027**: Public pages and embeds MUST show read-only owner-scoped charts and totals using saved dashboard filters. Table widgets MUST show row counts. Anonymous View as table and downloads MUST contain aggregate results only. All anonymous output MUST exclude work-item titles, comments and people's contact details, external source configuration and credentials. Anonymous viewers MUST have no edit, filter or drill-in controls.
- **FR-028**: Owners and workspace admins MUST be able to rotate the public link. Rotation MUST revoke the previous link and existing embeds on their next request.
- **FR-029**: Owners and workspace admins MUST be able to turn off public access. All public and embed requests, including widget actions, MUST enforce current publication and instance/workspace policy even for previously prepared results.
- **FR-030**: Embed codes MUST remain valid for 365 days from issue while the publication remains active and unrevoked. Owners and editors MUST be able to generate a fresh code before expiry.
- **FR-031**: The workspace-level Dashboards feature flag MUST control feature availability and the workspace sidebar entry. Instance admins MUST have independent default-on controls for public dashboards and external metric widgets. Workspace admins MUST have a default-on public sharing control and a digest sender name setting. Disabling external metrics MUST prevent further fetches.
- **FR-032**: Dashboards used in the preceding seven days through the app, presentation mode, public page or embed MUST receive background preparation of saved-filter results on a ten-minute cadence. Prepared Plane-data results MUST preserve the access boundary for each request. Prepared results MUST expire within ten minutes, and widget changes MUST take effect on the next read, and external refreshes MUST honor their configured cadence.
- **FR-033**: The product MUST measure dashboard creation per workspace, weekly viewers per dashboard, weekly digests sent, publication share, weekly embed loads, widget computation p50/p95, peak result reuse, refresh duration and external fetch success rate and latency per workspace. The workspace activity feed MUST record creation, deletion, sharing changes and public access toggles. Digest send logs MUST record digest identifier, scheduled or manual trigger and recipient count.
- **FR-034**: Rollout MUST support the design-partner Cloud beta on 2027-02-15, all Cloud plans on 2027-03-29 and self-managed release 1.13 in April 2027. Existing workspaces begin without generated dashboards. Help documentation MUST cover building dashboards, scheduling digests and embedding.

### Key Entities

- **Dashboard** — Workspace-owned report with an accountable owner, metadata, layout, saved filters, visibility, publication state and last-opened time.
- **Dashboard grant** — A workspace user's editor or viewer relationship to a dashboard.
- **Widget** — Dashboard panel with type, title, position, configuration and, for external metrics, reading history and last attempt status.
- **External source** — Approved JSON destination and optional credential scoped to its permitted use.
- **Digest and recipient subscription** — Dashboard schedule, timezone, subject, recipients, delivery state and individual unsubscribe state.
- **Publication and embed code** — Revocable public sharing grant with an associated link and expiring embed access.
- **Dashboard settings** — Workspace publication policy, digest sender name and approved self-managed internal sources, governed by instance settings.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With 300 concurrent viewers, the 95th-percentile time to display a 12-widget dashboard is under 800 ms. At least 90% of eligible widget requests reuse a prepared result during the Monday 09:00 peak.
- **SC-002**: Background refresh for 20,000 active Cloud dashboards completes within five minutes per cycle.
- **SC-003**: The 95th-percentile load time for an active embed is under 300 ms during steady-state wiki traffic.
- **SC-004**: Scheduled digest emails are handed off for delivery within two minutes of their scheduled time under normal operating conditions.
- **SC-005**: Across acceptance tests with different project memberships, there are zero unauthorized work-item disclosures in in-app results or anonymous output, including after access changes and when a previously prepared result exists.
- **SC-006**: At least 90% of design-partner participants in a moderated test create a dashboard, add a chart and share it with a teammate without moderator assistance.

## Assumptions

- Presentation playlists and a template gallery are deferred beyond v1. All plans keep the 24-widget cap at GA. Digest PNGs use a light theme.
- Custom SQL and query languages, cross-workspace reports, Slack and Teams delivery, threshold alerts and AI summaries are out of scope.
- New dashboards and duplicates start private. Guest duplication creates a private copy with limited ownership: the guest can edit its Plane-data widgets and layout within their project scope. Publishing, inviting collaborators, transferring ownership, testing external connections and sending digests require admin or member status.
- Duplication preserves external settings through use of the same approved source. Editing the copy's source or credential does not change the original. The copied widget shows unavailable if its source authorization is revoked.
- The PRD's charts-and-totals rule governs all anonymous actions. The detailed widget menu and configuration apply in the app, and the public rendering surface exposes only the information needed to display and export aggregate output.
- Immediate public revocation applies to embeds as well as public pages. Rotation revokes both, so a wiki maintainer must replace its iframe code after rotation.
- Existing workspace identity, project visibility, email delivery and public publishing capabilities are dependencies. Email delivery timing measures handoff because arrival time depends on the recipient's provider.
- The design-partner usability threshold is an assumed validation target. Peak performance is measured with representative access scopes, saved filters and a mix of prepared and fresh results.
