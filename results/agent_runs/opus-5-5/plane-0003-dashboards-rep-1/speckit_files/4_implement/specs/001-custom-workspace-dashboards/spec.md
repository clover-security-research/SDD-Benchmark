# Feature Specification: Custom Workspace Dashboards, Scheduled Digests & Sharing

**Feature Branch**: `001-custom-workspace-dashboards`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Dashboards — Custom Workspace Dashboards, Scheduled Digests & Sharing (PRD rev 6, 2026-12-01, Jira epic INS-2140). Anyone in a workspace can build boards from widgets (numbers, bar/line/pie charts, work-item tables, external metrics), co-edit them, schedule email digests and share them on a public page or embed them in external wikis."

## Overview

Plane's built-in Analytics shows a fixed set of charts. Team leads rebuild the same charts in spreadsheets every week, agencies paste screenshots into client decks, and executives want a page they can bookmark. Dashboards lets workspace admins and members build their own boards from widgets, co-edit them, send them to inboxes on a schedule, and publish them as a read-only public page or embed.

The PRD sets these product principles, and this specification treats them as binding:

1. **Visibility is respected.** Nobody sees Plane work data through a dashboard that they could not already see in Plane.
2. **Public surfaces share numbers, not work.** Public pages, embeds and content sent to people outside the relevant projects contain only charts and totals. They never contain work-item titles, comments or people's contact details.
3. **Sharing is reversible.** When the owner or a workspace admin turns sharing off, every public surface stops working.

Some individual PRD requirements, read literally, conflict with these principles. Section *PRD conflict resolutions* under Assumptions records each conflict and the decision taken. The requirements below already include those decisions.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build a dashboard and view it with my own visibility (Priority: P1)

A workspace member (Lena, Halcyon Freight) creates a dashboard named "EMEA Ops". She lays out Plane-data widgets on a grid: a bar chart of work items by state for two projects filtered to high priority and above, a number for overdue items, and a table of the ten oldest open items. Her teammates open the dashboard. Each of them sees every widget computed only over work they can see in Plane, so a teammate who is not in "EMEA Customs" sees totals without that project's work.

**Why this priority**: This is the core value and the minimum viable product. Without building and viewing there is nothing to co-edit, send or share. It also sets the visibility rule that every other story depends on.

**Independent Test**: Create a dashboard with each Plane-data widget type over two projects. Open it as the owner, as a member of only one of the projects, and as a guest. Check that each person's numbers, chart series and table rows match what they would see in those projects in Plane.

**Acceptance Scenarios**:

1. **Given** a workspace member, **When** they click *New dashboard* and enter a name, optional description and optional emoji/icon, **Then** the dashboard is created, they become its owner, and it starts as *Private*.
2. **Given** an owner editing a dashboard, **When** they add Number, Bar, Line, Pie/Donut and Table widgets and drag or resize them on the 12-column grid, **Then** the layout is saved and looks the same on reload.
3. **Given** a dashboard with 24 widgets, **When** an editor tries to add a 25th, **Then** the action is refused with a message that says the limit is 24.
4. **Given** a widget over projects A and B and a viewer who is a member of A only, **When** the viewer opens the dashboard, **Then** the widget's values include work from A only, and the widget shows a note that some of its projects are not visible to them.
5. **Given** a guest in project A who may only see work items they created, **When** they open the dashboard, **Then** widgets over A count only the work items that guest can see in project A.
6. **Given** a viewer who changes the dashboard date range, priority, label or assignee filters, **When** they reload or another person opens the dashboard, **Then** the change applies only to that viewer's session and the saved filters stay unchanged.
7. **Given** a viewer who clicks a bar or pie slice, **When** the drill-in opens, **Then** they see the in-app work-item list filtered to that segment, limited to work they can see.

---

### User Story 2 - Share and co-edit a dashboard inside the workspace (Priority: P1)

Lena adds Tomasz as an editor and shares the dashboard with the whole workspace. Tomasz adds a line chart for EMEA Customs throughput. Kestrel & Finch shares a dashboard with the whole workspace so its client, who is a guest, can open it without a paid seat.

**Why this priority**: Co-editing and in-workspace sharing are named goals and design-partner asks (Kestrel & Finch). They also define who may do what for every later story.

**Independent Test**: With one dashboard, check each row of the permissions matrix (FR-007) for owner, editor, member viewer, guest viewer, workspace admin not on the dashboard, and a workspace member it is not shared with.

**Acceptance Scenarios**:

1. **Given** an owner, **When** they set access to *Private*, *Specific people* (choosing members and guests as viewers) or *Workspace*, **Then** only the people the matrix allows can find and open the dashboard.
2. **Given** an owner, **When** they add a workspace admin or member as an editor, **Then** that person can add, edit and arrange widgets and manage digests. Trying to add a guest as an editor is refused.
3. **Given** an editor building a widget, **When** they open the project picker, **Then** it lists only projects that both the dashboard owner and that editor are active members of.
4. **Given** an editor, **When** they try to save a widget that refers to a project they are not a member of (for example by changing the request directly), **Then** the save is refused.
5. **Given** a person removed as editor or viewer, or removed from the workspace, **When** they make their next request, **Then** they lose the corresponding access.
6. **Given** the owner or a workspace admin, **When** they transfer ownership to another workspace admin or member, **Then** the new owner gets owner rights, the former owner becomes an editor, and the change is recorded in the workspace activity feed.
7. **Given** a viewer, **When** they choose *Duplicate*, **Then** they get a new private dashboard that they own, with every widget's layout and configuration copied, except stored external-source credentials (see User Story 4).

---

### User Story 3 - Download and inspect widget data (Priority: P2)

A viewer opens a widget's ⋯ menu to view the data as a table, download a PNG, or download a CSV of the work items behind the chart to paste into a report.

**Why this priority**: This replaces the current "export and paste into slides" habit (38% of Business workspace admins use Analytics Export every week). It depends on User Story 1.

**Independent Test**: For each widget type, use *View as table*, *Download PNG* and *Download CSV* as viewers with different visibility, and compare the output with what they can see in Plane.

**Acceptance Scenarios**:

1. **Given** a viewer in the app, **When** they choose *Download CSV*, **Then** they receive the work items behind the widget (ID, title, state, assignee, due date), limited to the work items they can see in Plane.
2. **Given** a CSV whose cell values start with a spreadsheet formula character (`=`, `+`, `-`, `@`), **When** it is opened in a spreadsheet application, **Then** those values show as text and are not run as formulas.
3. **Given** a widget on a public page or embed, **When** a visitor opens its ⋯ menu, **Then** only *View as table* (the aggregated series) and *Download PNG* are offered, and no request on that surface returns work-item rows.

---

### User Story 4 - Show an external metric next to Plane charts (Priority: P2)

Norrland Energi adds an External metric widget that reads its Prometheus incident count from its private network. Halcyon adds an on-time-delivery percentage from its metrics API, which needs an API key header.

**Why this priority**: Three of the four design partners asked for this. It is the riskiest subsystem, because it makes the server request URLs that users supply, so its safeguards are specified in detail.

**Independent Test**: Configure an External metric against a public JSON endpoint with a header, an endpoint behind a redirect, a blocked destination, and (on an instance that allows internal sources) an allow-listed private host. Check the values, Test connection output, failure badges, and where the secret is and is not visible.

**Acceptance Scenarios**:

1. **Given** an editor, **When** they configure URL, optional request header (name and value), JSON path, unit and refresh interval (5, 15 or 60 minutes) and save, **Then** the widget shows the extracted number with an optional sparkline and refreshes at that interval.
2. **Given** an editor, **When** they click *Test connection*, **Then** they see the HTTP status and up to the first 4 KB of the response body. Viewers cannot run Test connection.
3. **Given** a saved widget with a header, **When** anyone loads the dashboard, the widget editor, a duplicate, the activity feed, an export, a digest, a public page or an embed, **Then** the header value is never shown or returned. The editor shows that a value is stored (masked) and keeps it unless the editor replaces or clears it.
4. **Given** a saved widget with a stored header, **When** an editor changes the URL to a different scheme, host or port, **Then** the stored header value is discarded and must be entered again before the widget can fetch with a header.
5. **Given** a URL whose host is, or resolves to, a loopback, link-local (including cloud metadata addresses), private, or otherwise reserved address that is not in the workspace's allowed internal sources, **When** the widget is saved, tested or refreshed, **Then** the request is refused before it connects.
6. **Given** an allowed public URL that redirects, **When** the fetch follows the redirect, **Then** every hop is checked against the same rules, at most 5 redirects are followed, and a hop to a blocked destination ends the fetch with an error.
7. **Given** an instance where the instance admin allows internal sources and a workspace admin has added `10.20.0.0/16`, **When** a widget points at `10.20.4.7`, **Then** the fetch is allowed. Loopback and link-local addresses stay blocked even if listed.
8. **Given** a failed refresh, **When** anyone views the widget, **Then** it shows the last good value with a warning badge. Owners and editors see the status and a response excerpt in the tooltip. Viewers and public visitors see only "Couldn't refresh, showing value from <time>".
9. **Given** a viewer who duplicates a dashboard with a header-protected External metric, **When** the copy is created, **Then** the copied widget keeps URL, JSON path, unit and interval but not the header value, and shows "Credentials needed" until the new owner enters them.

---

### User Story 5 - Send a scheduled digest (Priority: P2)

Tomasz schedules "Every Monday 08:00 Europe/Warsaw" to three regional VPs (workspace members) and to an external address, then clicks *Send now* with himself added as a recipient to preview it. Kestrel & Finch sends a weekly digest to a client marketing director who is not in Plane.

**Why this priority**: Digests reach stakeholders who don't log in. That is a primary ask of two design partners, and it depends on User Stories 1 and 2.

**Independent Test**: Create a digest with member and external recipients, trigger it on schedule and with *Send now*, and inspect each email's images, inline numbers, attachments and unsubscribe link.

**Acceptance Scenarios**:

1. **Given** an owner or editor, **When** they create a digest with frequency (daily, weekly on chosen days, or monthly on a day), time, timezone, subject, member recipients and up to 20 external addresses, **Then** it is saved. A 6th digest on the same dashboard or a 21st external address is refused.
2. **Given** a digest whose time arrives, **When** it is sent, **Then** each recipient gets their own email with an image of each widget and the key numbers inline, all computed as the dashboard owner, and the same for every recipient.
3. **Given** a dashboard with a Table widget, **When** the digest is sent, **Then** a CSV of that table's rows is attached only for recipients who are active workspace members and can see every project the table covers. Everyone else, including all external recipients, sees the table's row count and no rows.
4. **Given** an editor, **When** they click *Send now*, **Then** the digest is sent at once to its current recipients and logged as a manual send.
5. **Given** any recipient, **When** they click the unsubscribe link in their email, **Then** without signing in they stop receiving that digest only, and other recipients are not affected.
6. **Given** a member recipient who has left the workspace, **When** the next digest is sent, **Then** they are skipped.
7. **Given** a dashboard whose owner has been removed from the workspace or deactivated, **When** a digest becomes due, **Then** it is not sent, and workspace admins and editors are told that ownership must be transferred.

---

### User Story 6 - Publish a public page and embed it (Priority: P3)

Brightwater Health turns on public access and embeds the program dashboard in Confluence. Halcyon puts the public page on an ops-room TV and turns public access off when the quarter closes.

**Why this priority**: This is a high-value ask, but it builds on every earlier story and has the largest data exposure, so it ships last.

**Independent Test**: Turn public access on, open the public link and an embed, rotate the link, turn public access off, and change the workspace and instance switches. Check what is shown and returned, and how quickly old links and embeds stop working.

**Acceptance Scenarios**:

1. **Given** the owner or a workspace admin, where public dashboards are allowed at instance and workspace level, **When** they turn on *Public access*, **Then** a read-only public page becomes available at a unique, unguessable link. Editors cannot turn public access on or off.
2. **Given** public access is on, **When** an owner or editor copies the public link or the embed code, **Then** they get a working link or embed snippet. Embed codes are valid for 365 days unless revoked first.
3. **Given** a public page or embed, **When** a visitor loads it, **Then** they see each widget's title, type and computed chart or number as the owner sees them. Table widgets show only their row count. There are no edit, filter or drill-in controls. No response contains work-item titles, comments, people's names, emails or avatars, project IDs, filter internals, external URLs or header values.
4. **Given** public access is on, **When** the owner or a workspace admin clicks *Rotate link*, **Then** the old public link and all previously issued embed codes stop working within 1 minute, and new ones must be copied.
5. **Given** public access is on, **When** the owner or a workspace admin turns it off, or the dashboard is deleted, or the workspace or instance setting disallows public dashboards, or the feature is disabled for the workspace, **Then** the public page and every embed stop showing data within 1 minute.
6. **Given** a dashboard owner removed from the workspace or deactivated, **When** a visitor loads its public page or embed, **Then** no data is shown until a workspace admin transfers ownership.
7. **Given** a tampered, expired or revoked embed code, **When** it is loaded, **Then** a generic "This dashboard is not available" message is shown without data.

---

### User Story 7 - Present on a TV (Priority: P3)

The Halcyon ops room shows "EMEA Ops" full screen on a TV all day.

**Why this priority**: This is a named design-partner case. It is cheap to deliver on top of User Story 1.

**Independent Test**: Start presentation mode and leave it running for 30 minutes. Check that app chrome is hidden and that data refreshes every 5 minutes.

**Acceptance Scenarios**:

1. **Given** someone who can view the dashboard, **When** they start presentation mode, **Then** the dashboard fills the screen without navigation chrome and refreshes its data every 5 minutes with that person's visibility.
2. **Given** presentation mode is running, **When** the viewer's access is revoked, **Then** the next refresh stops showing data.

---

### Edge Cases

- **Owner loses access to a project**: owner-rendered surfaces (digests, public page, embeds, background refresh) narrow to the owner's current visibility, so that project's data drops out.
- **Owner leaves the workspace or is deactivated**: digests pause, public page and embeds show no data, and workspace admins can transfer ownership. In-app viewers still see their own computed views.
- **Widget project deleted or archived**: the widget excludes it and shows "Some projects are no longer available".
- **Viewer is a member of none of a widget's projects**: the widget shows "No data you can access" rather than zero, so viewers don't mistake missing access for no work.
- **External source returns non-JSON, too large a body (over 1 MB), times out (10 s), or the JSON path doesn't resolve to a number**: the fetch is a failure, and the last good value and warning badge are shown.
- **External metric never succeeded**: the widget shows "No data yet" with the badge.
- **DNS answers change between the address check and the connection**: the connection uses the checked address, so a change between the two steps cannot bypass the check.
- **Digest timezone and daylight-saving changes**: the send time follows local wall-clock time in the chosen timezone. A local time that does not exist on a given day sends at the next valid minute. A repeated local time sends once.
- **Monthly digest on day 29–31**: it sends on the last day of shorter months.
- **Duplicate of a dashboard with 24 widgets**: allowed, because the copy has the same count.
- **Instance admin disables external metric widgets**: existing external widgets stop fetching and show "Disabled by administrator", and new ones cannot be added.
- **Concurrent layout edits by two editors**: the last save wins for layout, and widget configuration edits are saved per widget.
- **Unsubscribe link reused or forwarded**: it only ever unsubscribes the address it was issued for, from that digest.
- **Workspace admin who is not on a private dashboard**: they don't see its content, but can list it in an admin view to manage members, transfer ownership, turn public access off or delete it.

## Requirements *(mandatory)*

### Functional Requirements

#### Dashboards & access

- **FR-001**: Workspace admins and members MUST be able to create a dashboard with a name, optional description and optional emoji/icon. The creator MUST become the owner. Guests MUST NOT be able to create dashboards.
- **FR-002**: The owner or a workspace admin MUST be able to transfer ownership to another active workspace admin or member. The previous owner MUST become an editor.
- **FR-003**: Dashboards MUST support three access levels: *Private* (owner and editors), *Specific people* (owner, editors and chosen members and guests as viewers) and *Workspace* (all active workspace admins, members and guests as viewers). New dashboards MUST default to *Private*.
- **FR-004**: The owner and workspace admins MUST be able to add and remove editors (workspace admins and members only) and viewers.
- **FR-005**: Removing an editor or viewer, changing access level, or removing a person from the workspace MUST take effect on that person's next request, including data, export and presentation refresh requests.
- **FR-006**: Every dashboard action MUST be checked on the server against the permission matrix in FR-007, whatever the client shows.
- **FR-007**: Permissions MUST follow this matrix:

  | Action | Owner | Editor | Viewer (member) | Viewer (guest) | Workspace admin not on dashboard | Public visitor |
  |---|---|---|---|---|---|---|
  | View dashboard (own visibility) | ✓ | ✓ | ✓ | ✓ | ✓ only if access = Workspace | Public page / embed only (aggregates) |
  | Personal filters, presentation mode | ✓ | ✓ | ✓ | ✓ | ✓ if can view | — |
  | View as table, Download PNG | ✓ | ✓ | ✓ | ✓ | ✓ if can view | ✓ (aggregates only) |
  | Download CSV of work items | ✓ | ✓ | ✓ | ✓ | ✓ if can view | — |
  | Duplicate | ✓ | ✓ | ✓ | ✓ | ✓ if can view | — |
  | Add / edit widgets, layout, saved filters | ✓ | ✓ | — | — | — | — |
  | Test connection | ✓ | ✓ | — | — | — | — |
  | Create / edit / delete digests, Send now | ✓ | ✓ | — | — | — | — |
  | Copy public link / embed code (while public) | ✓ | ✓ | — | — | — | — |
  | Manage editors & viewers, access level | ✓ | — | — | — | ✓ | — |
  | Public access on / off, rotate link | ✓ | — | — | — | ✓ | — |
  | Transfer ownership, delete | ✓ | — | — | — | ✓ | — |

- **FR-008**: The dashboard list MUST show only dashboards the requesting person can view, plus, for workspace admins, an administrative listing of all workspace dashboards (name, owner, access level, public status) without widget content.

#### Layout, filters, presentation, duplication

- **FR-009**: The layout MUST be a 12-column grid with draggable, resizable widgets, at most 24 widgets per dashboard (for all plans in v1), enforced on the server.
- **FR-010**: Dashboards MUST support saved default filters (date range, priority, label, assignee) that apply to all Plane-data widgets. Owners and editors can change them.
- **FR-011**: Viewers MUST be able to change dashboard filters for themselves only. Their changes MUST NOT change the saved filters or anyone else's view.
- **FR-012**: Presentation mode MUST show the dashboard full screen without app chrome and refresh data every 5 minutes, with the presenting person's visibility and permissions checked on each refresh.
- **FR-013**: *Duplicate* MUST create a new *Private* dashboard owned by the duplicating person, with the original's name suffixed "(copy)", layout, saved filters and every widget's configuration. Exceptions: external-source header values MUST NOT be copied (the copied widget is marked "Credentials needed"), and members, digests and public access MUST NOT be copied.

#### Plane-data widgets & visibility

- **FR-014**: The system MUST offer Number, Bar, Line, Pie/Donut and Table widgets. Table widgets show up to 50 work items with columns the editor chooses.
- **FR-015**: Each Plane-data widget MUST have a data source: one or more projects, a measure (work-item count, estimate points, cycle progress), a group-by/x-axis (state, state group, priority, assignee, label, cycle, module, created date, completed date) and widget-level filters. Custom queries are out of scope.
- **FR-016**: The widget editor's project picker MUST list only active, non-archived projects that both the dashboard owner and the person editing are active members of. The server MUST refuse to save a widget that refers to a project the saving person is not an active member of.
- **FR-017**: When a person views a dashboard in the app (including presentation mode, View as table, drill-in and CSV download), every Plane-data widget MUST be computed only over work that person can see in Plane. That means the widget's projects narrowed to the person's active project memberships, and within each project the person's role-based visibility rules, including guest restrictions such as "guests see only work items they created".
- **FR-018**: Computed results MAY be reused between people to meet performance targets, but a result MUST only be served to a person whose effective visibility (accessible projects and per-project visibility rules) is identical to the visibility it was computed with. Results computed with the owner's visibility for owner-rendered surfaces MUST NOT be served to in-app viewers with different visibility.
- **FR-019**: Editing a widget's configuration or the dashboard's saved filters MUST stop any earlier computed results for that widget from being shown.
- **FR-020**: When a viewer's visibility excludes some of a widget's projects, the widget MUST say that some projects are not included, without naming projects the viewer cannot access.
- **FR-021**: Every widget MUST have a ⋯ menu. In the app it offers *View as table*, *Download PNG* and *Download CSV*. *Download CSV* exports ID, title, state, assignee and due date of the work items behind the widget, under FR-017's visibility. Exported values MUST be neutralised against spreadsheet formula execution.
- **FR-022**: Clicking a bar or slice in the app MUST open the in-app work-item list filtered to that segment, under the viewer's normal visibility. Drill-in MUST NOT be available on public pages, embeds or digests.

#### External metric widgets

- **FR-023**: Owners and editors MUST be able to configure an External metric widget with URL, optional single request header (name and value), JSON path to a numeric value, unit, and refresh interval of 5, 15 or 60 minutes. The widget MUST show the latest value and an optional sparkline of recent values.
- **FR-024**: The header value MUST be treated as a secret. It MUST be stored protected at rest and MUST NOT be returned by any read, list, duplicate, export, activity, log, digest, public or embed output. The editor MUST show that a value is stored and keep it unless the editor replaces or clears it.
- **FR-025**: Changing the URL's scheme, host or port MUST discard a stored header value unless a new value is supplied in the same save.
- **FR-026**: Only `http` and `https` URLs MUST be accepted. Embedded credentials in the URL (`user:pass@`) MUST be refused.
- **FR-027**: Before connecting, on save, on Test connection, on every scheduled refresh and on every redirect hop, the system MUST resolve the destination and refuse it if any resolved address is loopback, link-local (including cloud instance-metadata addresses), private, unique-local, multicast, unspecified or otherwise reserved, unless it falls in the workspace's allowed internal sources (FR-029). The connection MUST use the address that was checked.
- **FR-028**: Fetches MUST use GET only, follow at most 5 redirects (each re-checked per FR-027, and the configured header MUST NOT be sent to a redirect target on a different origin), time out after 10 seconds, and stop reading after 1 MB.
- **FR-029**: Workspace admins MUST be able to manage *Internal sources* (hosts and CIDR ranges) under workspace Dashboards settings, but only on instances where the instance admin has enabled internal sources. This instance setting MUST default to off. Loopback and link-local ranges (including metadata addresses) MUST NOT be allowed even if listed. Changes to internal sources MUST be recorded in the workspace activity feed.
- **FR-030**: *Test connection* MUST be available only to owners and editors. It MUST return the HTTP status and at most the first 4 KB of the response body, and it MUST be rate-limited per user and per workspace (default 10 tests per user per minute).
- **FR-031**: Test connection with the stored header MUST only be allowed against the saved URL's origin. Testing a different origin requires a new header value to be entered.
- **FR-032**: On fetch failure the widget MUST keep showing its last good value with a warning badge. Owners and editors MUST see the failure status and a short response excerpt (at most 512 characters). Viewers, digest recipients and public visitors MUST see only a generic "Couldn't refresh, showing value from <time>" message.
- **FR-033**: Instance admins MUST be able to disable External metric widgets for the whole instance (default on). When disabled, no external fetches happen and existing widgets show "Disabled by administrator".

#### Scheduled digests

- **FR-034**: Owners and editors MUST be able to create up to 5 digests per dashboard, each with frequency (daily, weekly on chosen weekdays, monthly on a day of month), time, IANA timezone, subject, member recipients (active workspace members by picker) and up to 20 syntactically valid external email addresses.
- **FR-035**: A digest MUST be computed with the dashboard owner's visibility, so that every recipient receives the same charts and numbers.
- **FR-036**: Each digest email MUST contain an image of each widget (light theme) and the key numbers inline. Table widgets MUST show their row count. A CSV attachment of a Table widget's rows MUST be included only for recipients who are active workspace members and can see every project in that widget. External recipients and members without that access MUST NOT receive work-item rows.
- **FR-037**: Digests MUST NOT include work-item titles, comments or people's contact details in the email body for any recipient.
- **FR-038**: *Send now* MUST send the digest at once to its current recipients. It MUST be rate-limited (default 5 manual sends per digest per hour).
- **FR-039**: Each email MUST be sent individually and contain a per-recipient unsubscribe link that works without signing in, cannot be guessed, and unsubscribes only that address from that digest. Unsubscribed addresses MUST NOT be re-added silently. Re-adding requires an explicit editor action that the recipient is told about in the next email.
- **FR-040**: Digest subject lines MUST be limited to 200 characters and MUST NOT contain line breaks.
- **FR-041**: Scheduled digests MUST NOT be sent while the dashboard owner is removed from the workspace or deactivated, or while the feature is disabled for the workspace. Workspace admins and editors MUST see that the digest is paused and why.
- **FR-042**: Each send MUST be logged with digest identifier, trigger (scheduled or manual), sender (for manual), recipient count and outcome. Recipient addresses are not written to general logs.

#### Public page & embeds

- **FR-043**: The owner or a workspace admin MUST be able to turn *Public access* on, but only when the instance setting *Enable public dashboards* (default on) and the workspace setting *Allow public dashboards in this workspace* (default on) are both on. Turning it on MUST create a public page at an unguessable link using the same publishing mechanism as published projects.
- **FR-044**: While public access is on, owners and editors MUST be able to copy the public link and an embed code. Embed codes MUST expire after 365 days.
- **FR-045**: Public pages and embeds MUST show widgets computed with the dashboard owner's visibility, read-only, using the same widget frame as the app, with no edit, filter or drill-in controls. Table widgets MUST show only their row count.
- **FR-046**: Public page and embed responses MUST contain only what is needed to render: dashboard name and icon, layout, and each widget's title, type, display options and aggregated series. They MUST NOT contain work-item titles or rows, comments, people's names, emails or avatars, project identifiers, filter internals, external URLs, header values or error excerpts. Aggregated series grouped by assignee MUST use a generic label ("Assignee 1", "Assignee 2", …) on public surfaces.
- **FR-047**: Of the widget frame's ⋯ menu actions, public surfaces MUST offer only *View as table* (aggregated series) and *Download PNG*. No public endpoint may return CSV or work-item-level data.
- **FR-048**: *Rotate link* MUST issue a new public link and immediately invalidate the old link and all previously issued embed codes.
- **FR-049**: Turning public access off, rotating, deleting the dashboard, transferring ownership, disabling public dashboards at workspace or instance level, disabling the feature for the workspace, or the owner leaving the workspace MUST make the public page and all embed codes stop showing data within 1 minute.
- **FR-050**: Public page and embed endpoints MUST be rate-limited per client and MUST NOT tell a revoked, expired, tampered or unknown link apart in their responses.
- **FR-051**: Embed pages MUST be allowed in third-party frames. The in-app dashboard and the public page MUST NOT be.

#### Settings, rollout & audit

- **FR-052**: The feature MUST be controlled by a workspace-level `dashboards` feature flag. When off, all dashboard UI, API, digests, refreshes, public pages and embeds for that workspace MUST be unavailable.
- **FR-053**: Workspace Dashboards settings (workspace admins only) MUST include *Internal sources* (when allowed by the instance), *Digest sender name* and *Allow public dashboards in this workspace*. Instance admin settings MUST include *Enable public dashboards*, *Enable external metric widgets* and *Allow workspace internal sources*.
- **FR-054**: Dashboard created and deleted, ownership transferred, access level and member changes, public access turned on or off, link rotated, and internal-source changes MUST be recorded in the workspace activity feed with actor and time.
- **FR-055**: A "Dashboards" item MUST appear in the workspace sidebar (using the existing `workspace_dashboards` label) when the feature flag is on. The existing empty state MUST lead to *New dashboard*.
- **FR-056**: All new user-facing text MUST be translatable and present in every supported locale.

### Key Entities *(include if feature involves data)*

- **Dashboard**: A workspace-scoped board. Name, description, icon, owner, access level (private / specific / workspace), layout, saved default filters, public-access status, last-opened time.
- **Dashboard Member**: A person's role on a dashboard: editor (workspace admins and members only) or viewer (members and guests). One active role per person per dashboard.
- **Dashboard Widget**: A widget on a dashboard. Type (number, bar, line, pie, table, external), title, configuration, configuration version, grid position. Plane-data configuration: projects, measure, x-axis/group-by, filters, table columns. External configuration: URL, header name, protected header value, JSON path, unit, refresh interval. External state: last good value, recent history, last attempt time and error (status and excerpt).
- **Dashboard Digest**: A schedule (frequency, days, time, timezone), subject, member recipients, external recipient addresses (≤ 20), last sent time, paused state and reason, and creator.
- **Digest Recipient Subscription**: Per-recipient unsubscribe state and unsubscribe credential for a digest.
- **Public Publication**: The existing publishing record that links a dashboard to its current public link, with enabled/disabled state. It also holds the revocation marker that invalidates earlier embed codes.
- **Embed Code**: A time-limited (365 days) credential that identifies a dashboard and its publication generation. It is only valid while that generation is current and public access is on.
- **Workspace Dashboard Settings**: Internal sources (hosts/CIDRs), digest sender name, allow-public-dashboards switch.
- **Computed Widget Result**: A short-lived (10 minutes) stored result for a widget configuration version, filter set and visibility scope.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A new user can create a dashboard with three Plane-data widgets in under 5 minutes, without help, in usability testing.
- **SC-002**: 95% of loads of a 12-widget dashboard complete in under 800 ms while 300 people open it in the same minute.
- **SC-003**: At the Monday 09:00 peak, at least 90% of widget loads are served from already-computed results.
- **SC-004**: Embedded dashboards load in under 300 ms for 95% of loads.
- **SC-005**: 99% of scheduled digests are delivered to the mail provider within 2 minutes of their scheduled time.
- **SC-006**: Background refresh of 20,000 recently opened dashboards completes within 5 minutes per cycle.
- **SC-007**: Visibility tests find zero cases where an in-app viewer, CSV export, drill-in or presentation refresh shows work that person cannot see in Plane, across owner, editor, member, guest (with and without guest restrictions) and removed-user cases.
- **SC-008**: Security tests find zero cases where a public page, embed, digest sent to an external recipient, or a viewer-facing response contains work-item titles or rows, people's contact details, external-source header values or response excerpts.
- **SC-009**: Security tests find zero successful external fetches to loopback, link-local/metadata, or non-allow-listed private addresses, including through redirects and DNS answers that change.
- **SC-010**: After public access is turned off or the link is rotated, 100% of old public links and embed codes stop showing data within 1 minute.
- **SC-011**: Within 60 days of GA, 25% of active Business-plan workspaces have at least one dashboard, and weekly use of Analytics Export falls by 30%.
- **SC-012**: Each design partner (Halcyon, Kestrel & Finch, Norrland, Brightwater) confirms in beta that its primary ask works end to end.

## Assumptions

### PRD conflict resolutions

The PRD's goals (respect project visibility; public pages share numbers, not work; sharing is reversible) conflict with some of its detailed requirements. Nobody was available to answer questions, so each conflict was resolved in favour of the stated goals while keeping the user-facing capability. The planning and review stages should confirm these decisions with the PM and Eng lead.

1. **Project picker (PRD FR-10)**: the PRD offers editors all of the owner's projects. Combined with owner-rendered digests, public pages and embeds, an editor could then see data from projects they are not in. **Decision**: the picker offers the intersection of owner and editor memberships, enforced on save (FR-016).
2. **Shared computed results (PRD §7.2, §8.5)**: the PRD's stored-result key does not include who the result was computed for, so one viewer's (or the owner's) numbers would be served to others with less access. **Decision**: results are reused only between identical visibility scopes (FR-018). Most viewers of a team dashboard share a scope, so the 90% reuse target is still expected. Planning must confirm this.
3. **Guest visibility (PRD FR-11)**: the existing Analytics narrowing covers project membership only, not guest restrictions inside a project. **Decision**: dashboards also apply per-project role visibility rules (FR-017).
4. **Download CSV on public surfaces (PRD FR-12, §9 "same widget actions")**: this would expose work-item titles and assignees publicly. **Decision**: public surfaces offer only aggregated *View as table* and *Download PNG* (FR-047).
5. **Same serializer for public and in-app (PRD §9)**: the full widget definition includes external URLs, header secrets, project IDs and filters. **Decision**: public surfaces get a render-only representation (FR-046). Looking the same comes from sharing the widget frame, not from sharing the payload.
6. **Header pre-filled in the editor (PRD FR-15) and full config in GET (PRD §9)**: this would return the token to every viewer, including guests. **Decision**: the header value is write-only (FR-024), changing the origin discards it (FR-025), and Test connection with the stored header is limited to the saved origin (FR-031).
7. **Duplicate copies external settings (PRD FR-6)**: any viewer, including a guest, could duplicate the dashboard, become owner of the copy, and redirect the token to a server they control. **Decision**: header values are not copied, and copies show "Credentials needed" (FR-013). Unauthenticated sources still work at once.
8. **Server-side fetching (PRD FR-15–FR-18, §7.4)**: checking only on save, following redirects without re-checking, and returning 4 KB bodies would let users reach and read internal services, such as cloud metadata and, on Cloud, Plane's own private network. **Decision**: every hop is checked against resolved addresses with the connection pinned to the checked address (FR-027, FR-028), and loopback and link-local are always blocked. Internal sources need an instance-level opt-in that defaults to off (FR-029), so on Cloud workspace admins cannot open Plane's private network, while self-managed instance admins (Norrland) can turn it on.
9. **Error tooltip (PRD FR-19)**: response excerpts from internal sources would reach viewers and public visitors. **Decision**: excerpts are shown to owners and editors only (FR-032).
10. **Owner-rendered digests with table CSVs (PRD FR-21, FR-22)**: this would send work-item titles to external addresses and to members outside the projects. **Decision**: charts and numbers stay owner-rendered and identical for everyone, as the PRD intends. Table rows (CSV) go only to recipients with access to all of the table's projects (FR-036). This meets Kestrel & Finch's and Halcyon's "status report" need with numbers.
11. **Self-contained 365-day embed tokens (PRD §7.6, FR-30)**: tokens without any revocation check would keep working after public access is turned off or the link is rotated, which breaks "sharing is reversible". **Decision**: embed codes are tied to the current publication generation and the dashboard's public status, and stop working within 1 minute of revocation (FR-048, FR-049). This must be checked without per-load database work to meet SC-004, for example through a short-lived revocation status that is refreshed when sharing changes. The 365-day lifetime is kept.
12. **Assignee grouping on public surfaces**: assignee names count as people's details. **Decision**: on public surfaces they are replaced with generic labels (FR-046).
13. **Owner departure**: the PRD does not say what happens to owner-rendered surfaces when the owner leaves. **Decision**: they pause until ownership is transferred (FR-041, FR-049).
14. **Editors and public access**: the PRD lets editors copy embed codes. This is kept, but only while public access is on, and only owners and admins control public access (FR-043, FR-044).

### Open-question decisions

- Presentation-mode playlists are out of scope for v1 (v2).
- Digest images always use the light theme for email-client compatibility.
- A dashboard template gallery is out of scope for v1.
- The 24-widget limit applies to all plans in v1.

### Other assumptions

- Viewer personal filters last for the browser session or device and are not stored on the server as dashboard state.
- Background refresh precomputes owner-scope results for dashboards opened in the last 7 days, every 10 minutes. It also warms results for the most common viewer visibility scopes of each dashboard so that SC-003 is met.
- External-metric history keeps the last 288 values (24 hours at 5-minute intervals) for the sparkline.
- Digest emails use the existing instance mail configuration. The sender display name comes from the workspace's *Digest sender name*, with "Plane" as the fallback.
- Emails to external recipients are not address-verified before the first send. Each email shows which workspace and dashboard sent it and has a working unsubscribe link.
- Slack/Teams delivery, threshold alerts, AI summaries, custom SQL and cross-workspace dashboards are out of scope (PRD non-goals).
- Plane-data widgets use the existing analytics query and charting capabilities. No new data warehouse is introduced.
- The release schedule (Cloud beta 2027-02-15, GA 2027-03-29, self-managed 1.13) and adoption metrics follow the PRD. New data is new tables only, with no backfill.
- The project constitution (`.specify/memory/constitution.md`) is still an unfilled template, so no extra governance constraints were applied beyond the repository's AGENTS.md, which requires unit tests, i18n parity and copyright headers.
