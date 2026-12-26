# Feature Specification: Custom Workspace Dashboards, Scheduled Digests & Sharing

**Feature Branch**: `001-custom-dashboards`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD: Dashboards — Custom Workspace Dashboards, Scheduled Digests & Sharing" (Jira epic INS-2140, doc rev 6, 2026-12-01). Workspace members build dashboards from widgets (numbers, charts, work-item tables, external metrics), co-edit them, schedule email digests, and share them on a public page or as embeds.

References such as "PRD FR-10" point to the source document's own numbering. Where this specification deliberately differs from the PRD, the difference is listed under [Changes from the PRD](#changes-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build and view a dashboard (Priority: P1)

Lena, a workspace member, creates "EMEA Ops", adds charts, a number and a work-item table for the projects she reports on, and arranges them on a grid. She shares it with colleagues. Each person who opens it sees figures computed only from work they are allowed to see.

**Why this priority**: This is the core product. Every other story depends on it, and it is useful alone. Correct per-viewer visibility is part of the minimum, not an enhancement.

**Independent Test**: Create a dashboard over two projects and share it with the workspace. Open it as the owner, as a member of only one project, and as a guest. Compare each result with the work that person can open in the app.

**Acceptance Scenarios**:

1. **Given** a workspace member, **When** they create a dashboard and add a bar chart of work items by state filtered to priority high and above, **Then** the chart matches the equivalent filtered work-item list and the member is the dashboard's owner.
2. **Given** a widget covering projects A and B, **When** a member of only A opens it, **Then** B's work is absent from every total, category, table row and export.
3. **Given** the owner has just opened that dashboard, **When** the member of only A opens it moments later with identical filters, **Then** they still get only their own results, never the owner's.
4. **Given** a guest in a project where guests see only the work items they created, **When** they open the dashboard, **Then** only those work items are counted or listed.
5. **Given** a viewer, **When** they change the dashboard filters, **Then** only their own view changes and the saved filters stay the same.
6. **Given** a dashboard with 24 widgets, **When** an editor adds another, **Then** it is refused with a message stating the limit.
7. **Given** a private dashboard, **When** a workspace member who is neither owner nor editor requests it by its address, **Then** they get the same "not found" response as for a dashboard that does not exist.
8. **Given** any widget, **When** a viewer chooses *Download CSV*, **Then** the file contains only work items that viewer can see, with ID, title, state, assignee and due date.

---

### User Story 2 - Co-edit and manage access (Priority: P2)

Lena adds Tomasz as an editor. He adds a line chart for EMEA Customs. Lena, or a workspace admin, manages viewers and editors and can transfer ownership.

**Why this priority**: Shared upkeep is what turns a personal page into a team report, but one person can already get value from Story 1.

**Independent Test**: Add an editor, confirm what they can and cannot do, then remove them and confirm that access ends on their next request.

**Acceptance Scenarios**:

1. **Given** Tomasz is an editor and belongs to EMEA Customs, **When** he opens the project picker, **Then** he can pick EMEA Customs and build a widget from it.
2. **Given** an editor who does not belong to one of the owner's projects, **When** they use the picker or submit that project directly, **Then** the project is not offered or named, and the submission is refused.
3. **Given** a widget that includes a project the editor cannot access, **When** they open it, **Then** they can rename, move or remove the widget but cannot change its data settings, and the hidden project is not named.
4. **Given** an editor, **When** they try to change sharing, membership, ownership or public access, or delete the dashboard, **Then** the action is refused.
5. **Given** a member or guest removed from the dashboard or workspace, **When** they make their next request, **Then** access is denied.
6. **Given** a guest, **When** someone tries to make them an editor or owner, **Then** it is refused.

---

### User Story 3 - Share on a public page and in embeds (Priority: P2)

Lena turns on public access and pastes the embed code into a Confluence page. The steering committee sees the charts without signing in. When the quarter closes she turns public access off, and both the page and the embeds stop showing data.

**Why this priority**: It is a main request from two design partners. It also exposes data outside the workspace, so it must follow a correct permission model.

**Independent Test**: Publish a dashboard containing every widget type. Inspect everything an anonymous visitor can see or request, then turn public access off and reload both the page and the embed.

**Acceptance Scenarios**:

1. **Given** public access is on, **When** an anonymous visitor opens the link or a page with the embed, **Then** they see read-only charts and totals from the owner's view.
2. **Given** a published table widget, **When** the visitor loads it, **Then** they receive the row count only. No work-item rows are delivered, even in data not shown on screen.
3. **Given** a published widget, **When** the visitor requests the work-item CSV, by menu or directly, **Then** it is refused.
4. **Given** a published external metric, **When** the visitor inspects what was delivered, **Then** it contains no source address, header, JSON path, error text or response excerpt.
5. **Given** a page with a working embed, **When** the owner turns public access off, **Then** the public page and all existing embeds stop showing data within 60 seconds.
6. **Given** a leaked link, **When** the owner rotates it, **Then** the old link and all earlier embed codes stop working, and the owner was told this before confirming.
7. **Given** public access is off, **When** an editor asks for an embed code, **Then** it is refused.

---

### User Story 4 - Email scheduled digests (Priority: P2)

Tomasz schedules a digest for Mondays at 08:00 Europe/Warsaw to three members and one external address. Each receives the owner's snapshot in their inbox and can unsubscribe.

**Why this priority**: It reaches stakeholders who never sign in and replaces the weekly manual report.

**Independent Test**: Schedule a digest to a member and an external address, wait for the scheduled time, check both emails, then unsubscribe one recipient and send again.

**Acceptance Scenarios**:

1. **Given** a weekly digest at 08:00 Europe/Warsaw, **When** that time arrives, **Then** each recipient gets one individual email within 2 minutes, with an image of each widget, the numbers inline and a CSV per table widget.
2. **Given** recipients with different project access, **When** the digest is sent, **Then** all receive the same snapshot, computed as the owner with the saved filters.
3. **Given** an editor who cannot access every project used on the dashboard, **When** they try to create, change or send a digest, **Then** it is refused with an explanation that the owner can do it.
4. **Given** a digest with several recipients, **When** an editor clicks *Send now*, **Then** a confirmation shows how many people, and how many external addresses, will receive it before anything is sent.
5. **Given** a recipient who unsubscribes without signing in, **When** the digest next runs, **Then** they receive nothing, and other recipients are unaffected.
6. **Given** a member recipient who has left the workspace, **When** the digest runs, **Then** they are skipped.

---

### User Story 5 - Show an external metric (Priority: P3)

Sigrid, on a self-managed instance, adds an uptime number from an internal monitoring system next to Plane charts. She tests the connection, picks the number from the response, and saves.

**Why this priority**: Three design partners want it, but dashboards are valuable without it.

**Independent Test**: Configure a metric that needs a token, test it, save it, and view it as owner, editor and viewer. Repeat against a disallowed destination.

**Acceptance Scenarios**:

1. **Given** a reachable JSON source, **When** an editor tests the connection, **Then** they see the status and up to the first 4 KB of the response.
2. **Given** a saved token, **When** anyone, including the owner, reopens the editor, **Then** the token is shown as saved but its value is never displayed or delivered.
3. **Given** a saved token, **When** an editor changes only the JSON path or the path within the same source, **Then** testing works without re-entering the token.
4. **Given** a saved token, **When** an editor points the widget at a different host, **Then** the token is not sent and must be entered again.
5. **Given** a source that redirects to a private or otherwise disallowed address, **When** it is fetched, **Then** the fetch stops before contacting that address and reports "destination not allowed".
6. **Given** a self-managed instance whose instance admin permits `10.20.0.0/16`, **When** a workspace admin lists a source in that range, **Then** the metric loads.
7. **Given** a failing source, **When** a viewer opens the dashboard, **Then** they see the last good value with a warning and its age. Only the owner and editors see the status and response excerpt.

---

### User Story 6 - Duplicate a dashboard (Priority: P3)

A member in APAC duplicates "EMEA Ops" to "APAC Ops" and swaps the projects.

**Why this priority**: It speeds adoption but only saves setup time.

**Independent Test**: Duplicate a dashboard with Plane widgets and an authenticated external metric as the owner, as an editor and as a viewer, and compare the copies.

**Acceptance Scenarios**:

1. **Given** a member who can view a dashboard, **When** they duplicate it, **Then** they own a private copy with the same layout and widgets and no members, digests or public access.
2. **Given** a source widget with projects the person cannot access, **When** they duplicate it, **Then** those projects are left out and they are told that some widgets need attention, without the projects being named.
3. **Given** an external metric with a saved token, **When** a viewer duplicates the dashboard, **Then** the copy contains neither the token nor the source address, and the widget asks for a source.
4. **Given** a guest viewer, **When** they try to duplicate, **Then** the option is absent and a direct request is refused.

---

### User Story 7 - Present on a shared screen (Priority: P3)

An operations team opens a dashboard full-screen on the ops-room TV, where it stays current without attention.

**Why this priority**: A small addition to Story 1 that serves one design partner's main use.

**Independent Test**: Open presentation mode, change underlying work, and confirm that the screen updates unattended.

**Acceptance Scenarios**:

1. **Given** a dashboard, **When** a viewer enters presentation mode, **Then** it fills the screen without application navigation and refreshes every 5 minutes.
2. **Given** presentation mode is running, **When** the signed-in person loses access, **Then** the next refresh removes the data and shows an access message.

### Edge Cases

- **No visible projects**: a viewer with no access to any of a widget's projects sees an empty state, not an error and not other people's figures.
- **Owner loses a project**: its work disappears from digests, the public page and embeds the next time they are produced.
- **Owner leaves, is deactivated or becomes a guest**: public access, embeds and digests pause until a workspace admin transfers ownership. Remaining viewers can still open the dashboard in the app.
- **Archived or deleted project, cycle, module, label or state**: archived and deleted projects are not counted. A widget whose configuration no longer resolves shows "needs attention" to editors and an empty state to others.
- **A project is removed from a widget's list until none remain**: the widget shows no data. It never falls back to all projects.
- **Recipient lists**: duplicate and malformed addresses are rejected on save. Someone listed both as a member and by email receives one copy.
- **Unsubscribed address added again**: it stays unsubscribed from that digest, and the editor is told so.
- **Monthly digest on day 29–31**: it runs on the last day of shorter months.
- **Clock changes**: a digest runs once per scheduled occurrence. A skipped local time runs at the next valid time, and a repeated one runs once.
- **Overlapping or retried sends**: a recipient does not get two copies of the same occurrence.
- **Email delivery fails for one recipient**: the others still receive theirs, and the failure is recorded.
- **External source is slow, oversized, not JSON, or the path gives no number**: the fetch is treated as failed and the last good value is kept. With no previous value, the widget shows "no data yet".
- **External source loops through redirects**: the fetch stops at the redirect limit and is treated as failed.
- **Two editors save the same widget**: the last save wins. Edits to different widgets do not overwrite each other.
- **Text beginning with a formula character in a work-item title**: it opens as plain text in spreadsheet programs.
- **Widget deleted after an embed code was copied**: it disappears from the embed. Widgets added later need a fresh code.
- **Dashboard deleted**: its page, embeds, digests and external fetches all stop.

## Requirements *(mandatory)*

### Functional Requirements

#### Dashboards and access

- **FR-001**: Workspace admins and members MUST be able to create a dashboard with a name, description and icon. The creator becomes the owner. Guests MUST NOT create or own dashboards.
- **FR-002**: The owner or a workspace admin MUST be able to transfer ownership to an active workspace admin or member.
- **FR-003**: Dashboards MUST support three sharing levels: *Private* (owner and editors), *Specific people* (chosen members and guests as viewers) and *Workspace* (everyone in the workspace, including guests). New dashboards MUST start as *Private*.
- **FR-004**: The owner or a workspace admin MUST be able to add and remove editors and viewers. Editors MUST be active workspace admins or members.
- **FR-005**: The system MUST enforce the following permissions on every request, regardless of what the interface shows:

  | Action | Owner | Editor | Viewer (member) | Viewer (guest) | Workspace admin not on the dashboard | Public visitor |
  |---|---|---|---|---|---|---|
  | View dashboard | Yes | Yes | Yes | Yes | Only if shared with Workspace | Public page or embed only |
  | Personal filters, presentation mode | Yes | Yes | Yes | Yes | Only if they can view | No |
  | Download PNG, view chart figures as a table | Yes | Yes | Yes | Yes | Only if they can view | Yes |
  | Download work-item CSV | Yes | Yes | Yes | Yes | Only if they can view | **No** |
  | Duplicate | Yes | Yes | Yes | **No** | Only if they can view | No |
  | Edit name, description, layout, saved filters and widgets | Yes | Yes, within FR-016 and FR-017 | No | No | No | No |
  | Test connection | Yes | Yes | No | No | No | No |
  | Manage or send digests | Yes | Yes, within FR-038 | No | No | No | No |
  | Copy public link or embed code | Yes | Yes | No | No | No | No |
  | Manage sharing, editors and viewers | Yes | No | No | No | Yes | No |
  | Public access on, off, rotate | Yes | No | No | No | Yes | No |
  | Transfer ownership, delete | Yes | No | No | No | Yes | No |

- **FR-006**: Requests for a dashboard the person can neither view nor manage MUST be indistinguishable from requests for one that does not exist. Dashboards and their widgets, digests and members MUST be reachable only through the workspace and dashboard they belong to.
- **FR-007**: Workspace admins MUST be able to find every dashboard in the workspace in order to manage it. For dashboards they cannot view, they MUST see only the name, owner, sharing level and public status, not the widgets or data.
- **FR-008**: Removing someone from a dashboard, project or workspace, or changing their role, MUST take effect on their next request, including for results already computed.
- **FR-009**: The layout MUST be a 12-column grid with resizable, draggable widgets and at most 24 widgets per dashboard.
- **FR-010**: Saved dashboard filters (date range, priority, label, assignee) MUST apply to all Plane-data widgets. A viewer's changes MUST affect only their own view. Filters MUST only narrow the work a person can already see.
- **FR-011**: Presentation mode MUST show the dashboard full-screen without application navigation and refresh it every 5 minutes, rechecking access each time.

#### Plane-data widgets and visibility

- **FR-012**: The system MUST offer Number, Bar, Line, Pie/Donut and Table widgets. Tables show up to 50 work items with chosen columns.
- **FR-013**: Each Plane-data widget MUST be configurable, using pickers only, with one or more projects, a measure (work-item count, estimate points or cycle progress), a grouping (state, state group, priority, assignee, label, cycle, module, created date or completed date) and its own filters.
- **FR-014**: In the app, every Plane-data result MUST be computed only from work the current viewer can see: the widget's projects, limited to active projects where the viewer is an active member, and further limited to work items they created where a project restricts guests to their own work. This applies equally to totals, categories, rows, filter choices, *View as table*, exports and drill-in.
- **FR-015**: A stored result MUST be reused only for people with exactly the same effective visibility and the same filters. A result computed for the owner, or in the background, MUST NOT be shown to an in-app viewer with different visibility.
- **FR-016**: The project picker MUST offer projects that both the dashboard owner and the person editing belong to. The system MUST refuse any other project on save.
- **FR-017**: An editor MUST NOT be able to change the data settings of a widget that includes a project they cannot access. They MAY rename, move, resize or remove it. The widget MUST indicate that it includes projects they cannot access, without naming them.
- **FR-018**: Viewers MUST receive only what is needed to display a widget. Project references, filters or names that the viewer cannot access MUST NOT be delivered to them.
- **FR-019**: Every widget in the app MUST have a menu with *View as table* (the chart's figures), *Download PNG* and *Download CSV* (the underlying work items: ID, title, state, assignee, due date). External metrics have no underlying work items, so they MUST NOT offer *Download CSV*.
- **FR-020**: Clicking a bar or slice in the app MUST open the matching filtered work-item list, subject to that person's normal access.
- **FR-021**: All CSV files, both downloaded and emailed, MUST be protected so that spreadsheet programs treat work-item text as text, not formulas.
- **FR-022**: Displayed Plane data MUST be no more than 10 minutes old and MUST show when it was computed. Widget edits MUST appear on the next load.

#### Duplicating

- **FR-023**: Any admin or member who can view a dashboard MUST be able to duplicate it. The copy MUST be private, owned by them, and carry the layout, saved filters and widgets, but not members, digests, public access or embed codes.
- **FR-024**: The copy MUST leave out projects, and filter values belonging to them, that the new owner cannot access, and MUST flag the affected widgets without naming what was removed.
- **FR-025**: For external metrics, a saved header value MUST be carried over only when the dashboard owner makes the copy. Editors get the source address but must enter the header value again. Viewers get neither the address nor the header, only the title, display settings and position.

#### External metrics

- **FR-026**: An External metric widget MUST show one number, with an optional sparkline, read from a JSON web address. Its settings are the address, an optional header name and value, the JSON path, a unit and a refresh interval of 5, 15 or 60 minutes. Values MUST be refreshed at the chosen interval.
- **FR-027**: A saved header value MUST be treated as a secret. It MUST be stored encrypted, and MUST never be returned to anyone, including the owner, or appear in logs, activity, error text, metrics or emails. The editor MUST show only that a value is saved, with options to replace or remove it.
- **FR-028**: Owners and editors MUST be able to test the connection and see the status and at most the first 4 KB of the response, with any occurrence of the header value removed.
- **FR-029**: A saved header value MUST be usable for tests and fetches only against the scheme, host and port it was entered for. Changing any of these MUST require entering it again.
- **FR-030**: Fetches MUST follow up to 5 redirects. The configured header MUST NOT be sent to a different scheme, host or port from the one it was entered for.
- **FR-031**: Addresses MUST use `http` or `https` and MUST NOT contain embedded sign-in details. They MUST be checked on save, and every destination, including each redirect, MUST be checked again at the time of contact against the actual network address being contacted.
- **FR-032**: Fetches to private, loopback, link-local, cloud-metadata and other non-public addresses MUST be refused by default. Loopback, link-local and cloud-metadata addresses MUST be refused always, even if listed as an internal source.
- **FR-033**: On self-managed instances, the instance admin MUST be able to define which internal networks may be used (none by default). Within those networks, workspace admins MUST be able to list hosts or address ranges under *Internal sources* for their workspace. A fetch to a private address MUST be allowed only when both lists permit it. *Internal sources* MUST NOT be available on Cloud.
- **FR-034**: Each fetch MUST be limited to 10 seconds in total and 1 MB of response. *Test connection* MUST be rate-limited per person and per workspace.
- **FR-035**: When a fetch fails, the widget MUST keep its last good value with a warning and the value's age. The owner and editors MUST be able to see the status and a response excerpt with the header value removed. Other viewers and public visitors MUST see only that the value is out of date.
- **FR-036**: The source address, header name and JSON path MUST be delivered only to the owner and editors. The editor MUST state that everyone who can see the dashboard, including public visitors, sees the resulting number.

#### Digests

- **FR-037**: Owners and editors MUST be able to manage up to 5 digests per dashboard, each with a frequency (daily, weekly on chosen days, or monthly on a day), time, timezone, subject and recipients: people in the workspace, plus up to 20 external email addresses.
- **FR-038**: Creating, changing or sending a digest MUST require that the person can access every project used by the dashboard's widgets, with no guest restriction on what they see there. The owner is exempt because the digest shows their own view.
- **FR-039**: Digests MUST be computed as the owner at the time of sending, using the saved filters, and every recipient MUST receive the same content. Before saving or sending, the person MUST be told that recipients, including external ones, will see the owner's full view, including work-item details from tables.
- **FR-040**: Each email MUST contain an image of each widget, the numbers inline, a CSV for each Table widget (the rows shown, up to 50) and that recipient's unsubscribe link. It MUST NOT contain external source addresses, headers or error text. User-entered text MUST be shown as text and MUST NOT alter the email's structure, sender address or recipients.
- **FR-041**: Each recipient MUST get an individual email that does not reveal the other recipients.
- **FR-042**: *Send now* MUST send to all current recipients of the digest after a confirmation showing how many there are, and MUST be rate-limited per digest and per workspace.
- **FR-043**: Each unsubscribe link MUST be unguessable, work without signing in, affect only that recipient and digest, and require a confirming click so that automated link scanners do not trigger it. The unsubscribe MUST persist when the digest is edited, and only the recipient can reverse it.
- **FR-044**: Before each send, the system MUST check that the dashboard and digest still exist, the owner is still eligible, and member recipients are still active in the workspace. Each scheduled occurrence MUST be sent at most once per recipient.

#### Public page and embeds

- **FR-045**: Public access MUST be off by default. When the owner or a workspace admin turns it on, they MUST first be told that anyone with the link will see totals from the owner's view. The system then creates a public page at an unguessable address under `/dashboards/`.
- **FR-046**: While public access is on, owners and editors MUST be able to copy the public link and an embed code. Embed codes MUST be tamper-proof, limited to one dashboard and the widgets on it when copied, and valid for at most 365 days.
- **FR-047**: Public pages and embeds MUST be read-only, use the owner's view and saved filters, and offer no edit, filter or drill-in controls. Visitors MUST NOT be able to supply their own filters or settings.
- **FR-048**: Everything delivered to a public visitor MUST be limited to an explicit list: dashboard name, description and icon; layout; widget title, type and display settings; chart category labels and figures; external metric value, unit, sparkline and out-of-date marker; and time computed. Any new field MUST be excluded unless deliberately added to this list.
- **FR-049**: Public visitors MUST never receive work-item titles, identifiers, rows or comments; email addresses, avatars or account identifiers; or project, filter or source configuration. Table widgets MUST deliver only a row count. When a chart is grouped by assignee, only display names are shown, and a display name that is an email address MUST be replaced with a neutral label.
- **FR-050**: The public widget menu MUST offer only *View as table* (chart figures) and *Download PNG*. Work-item export MUST be refused for public visitors even when requested directly.
- **FR-051**: Turning public access off MUST stop the public page and every embed code issued for the dashboard within 60 seconds. The same MUST happen when the dashboard is deleted, when the owner is no longer an active workspace admin or member, or when public dashboards or the feature are disabled for the workspace or instance.
- **FR-052**: *Rotate link* MUST issue a new public link and stop the old link and all earlier embed codes within 60 seconds, after warning that existing embeds will need fresh codes. Turning public access on again MUST issue a new link and MUST NOT revive earlier links or embed codes.
- **FR-053**: If the system cannot establish that public access is currently on, it MUST NOT show dashboard data. Refusals MUST use one neutral message that does not reveal the reason or whether the dashboard exists.
- **FR-054**: A dashboard's public link MUST give access only to that dashboard, and MUST NOT work on any other public page or public data source in the product.
- **FR-055**: Embeds MUST be displayable inside other websites. Other application pages MUST NOT become embeddable because of this feature. Public pages and embeds MUST ask search engines not to index them.
- **FR-056**: Public pages and embeds MUST be protected against abusive request volumes without blocking many legitimate visitors who share one office network address.
- **FR-057**: While a dashboard is public, owners and editors MUST see a clear indicator, because widget changes are published immediately.

#### Administration, rollout and records

- **FR-058**: The feature MUST be switchable per workspace. Switching it off MUST hide dashboards and stop public pages, embeds, digests and external fetches without deleting anything.
- **FR-059**: Instance admins MUST be able to turn public dashboards and external metric widgets on or off (both on by default), and on self-managed instances set the permitted internal networks.
- **FR-060**: Workspace admins MUST be able to set *Allow public dashboards* (on by default) and *Digest sender name*, and *Internal sources* where available. Only workspace admins can change these settings.
- **FR-061**: The system MUST record who did what and when for: dashboard created or deleted, sharing or membership changed, ownership transferred, public access turned on, turned off or rotated, embed code issued, digest created, changed or deleted, and internal sources changed. Entries about a dashboard MUST be visible only to people who can view or manage it.
- **FR-062**: Each digest send MUST be recorded with the digest, trigger (scheduled or manual), person who triggered it if manual, recipient count and failures.
- **FR-063**: The product MUST report adoption (dashboards created, weekly viewers, digests sent, share of dashboards made public, embed loads), performance (time to compute, share of results reused, background refresh duration) and external fetch success and speed per workspace. These reports MUST NOT contain secrets, external responses, or public link or embed codes.
- **FR-064**: A "Dashboards" item MUST appear in the workspace sidebar where the feature is on, and the existing empty state MUST lead to creating a dashboard. All new interface text MUST be available in every language the product supports.

### Key Entities *(include if feature involves data)*

- **Dashboard**: A named board in one workspace. Has an owner, description, icon, sharing level, layout, saved filters, public status and last-opened time.
- **Dashboard member**: A person's role on a dashboard, editor or viewer. One active role per person per dashboard.
- **Widget**: One item on a dashboard. Has a type, title, position and either a Plane-data configuration or an external source.
- **External source**: A widget's address, optional header, JSON path, unit and interval, with its last good value, recent history and last error. The header value is a secret tied to the source it was entered for.
- **Widget result**: A computed set of figures with its time, valid only for a specific widget version, set of filters and effective visibility.
- **Digest**: A schedule, subject and recipient list belonging to a dashboard, with its last send time.
- **Digest recipient**: A workspace person or an external address on a digest, with their own subscription status.
- **Digest send record**: One scheduled or manual send, with trigger, recipient count and outcome.
- **Public share**: A dashboard's current public link and whether it is active. Embed codes belong to one public share and stop working when it is turned off or rotated.
- **Workspace dashboard settings**: Whether public dashboards are allowed, the digest sender name and the internal sources.
- **Instance dashboard settings**: Whether public dashboards and external metrics are enabled, and the permitted internal networks.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A first-time user can create a dashboard with three widgets and share it in under 5 minutes.
- **SC-002**: 95% of loads of a 12-widget dashboard finish in under 800 ms with 300 people opening it in the same minute, including when those people have differing project access.
- **SC-003**: At least 90% of widget views at the Monday 09:00 peak are served without recomputing.
- **SC-004**: In tests covering every role, widget type and output (screen, table view, CSV, drill-in), 100% of in-app results contain only work the viewer can open, including when people with different access view the same dashboard within the same 10 minutes.
- **SC-005**: Inspection of everything delivered to public visitors, for every widget type, finds zero work-item titles, identifiers or rows, email addresses, source addresses and secrets.
- **SC-006**: After public access is turned off or the link is rotated, 100% of old links and embeds stop showing data within 60 seconds.
- **SC-007**: 95% of embed loads show their charts in under 300 ms at 10,000 loads per day for one dashboard.
- **SC-008**: 99% of digests are sent within 2 minutes of their scheduled time, with no duplicate emails for the same occurrence.
- **SC-009**: Saved header values appear in zero responses, logs, emails or activity entries across all tests, and no test causes one to be sent to a host other than the one it was entered for.
- **SC-010**: 100% of attempts to reach disallowed internal addresses, whether directly, by redirect or by a host name that changes its address, are blocked before contact.
- **SC-011**: With 20,000 active dashboards, a full background refresh completes within 5 minutes.
- **SC-012**: All four design partners can complete their primary request (Appendix A of the PRD) during beta without exporting to spreadsheets or taking screenshots.

## Assumptions

### Changes from the PRD

The PRD contains statements that conflict with each other or with its own goals. No one was available to decide, so these were resolved as follows. **The product owner should review them before planning is finalized.**

1. **Stored results are separated by visibility** (PRD §7.2, §7.3, §8.5; FR-015). The PRD identifies a stored result by widget and filters only, and pre-computes it as the owner. Viewers would then receive the owner's figures, contradicting PRD FR-11. People with the same effective visibility can still share results.
2. **Guests' own-work restriction applies** (PRD FR-11; FR-014). The PRD cites the existing Analytics narrowing, which checks project membership only. It does not apply the project setting limiting guests to work they created, though the PRD also says guests count only what they can see. The stricter reading is used.
3. **The project picker is limited to projects the editor can also access** (PRD FR-10; FR-016, FR-017). Offering all the owner's projects would let an editor extract data from projects they cannot open, through owner-rendered digests or the public page. Flow 2 still works when Tomasz belongs to EMEA Customs.
4. **Digests stay owner-rendered, but not every editor can send them** (PRD FR-20, FR-22, FR-23; FR-038). Identical content for all recipients is an explicit product decision and is kept. An editor must already have access to all the content before choosing who receives it.
5. **Public visitors cannot download work-item CSVs** (PRD FR-12, §9, §10; FR-050). Making the full menu available everywhere conflicts with the goal "share numbers, not work".
6. **Public pages do not receive the in-app dashboard definition** (PRD §9; FR-018, FR-048). The shared payload includes header values, source addresses and project configuration. Viewers in the app also receive a reduced version.
7. **Header values are never shown again, and are tied to their source** (PRD FR-15; FR-027, FR-029, FR-030). "Pre-filled" becomes "saved". The JSON path, or an address on the same host, can still be changed without pasting the token. A new host requires it, since otherwise an editor could send the token to a server they control. Sources that redirect to another host will not receive the header there and must be configured with the final host.
8. **Duplicates do not always work immediately** (PRD FR-6; FR-024, FR-025). Copying credentials and inaccessible projects to any viewer would hand over access they were never given.
9. **Guests cannot duplicate** (PRD §10; FR-005). The PRD allows it in the permission table but reserves creating and owning dashboards for admins and members.
10. **Turning public access off also stops embeds** (PRD FR-29, FR-30, §7.6; FR-051, FR-052). As designed, embed codes would keep working for up to 365 days, contradicting the goal that sharing is reversible. Rotating also ends embeds, since it is the response to a leak. The "no per-load database query" target remains a planning constraint; the 60-second allowance leaves room to meet it.
11. **Destinations are checked at every contact, not only on save** (PRD FR-16, FR-17; FR-031, FR-032). A save-time check does not cover redirects or host names that later point elsewhere.
12. **Internal sources need instance-admin permission and are self-managed only** (PRD FR-18; FR-033). On Cloud, "internal" would mean the provider's own network. On a self-managed instance, a workspace admin is not necessarily trusted with the company network.
13. **Error excerpts are for owners and editors only** (PRD FR-19; FR-035). External responses can contain internal details.
14. **Workspace admins see private dashboards' management details, not their content** (PRD §10; FR-007). The PRD lets them manage but not view such dashboards. An admin who needs the content can transfer ownership to themselves, which is recorded.

### Defaults chosen

- **PRD open questions**: playlists are deferred to v2; digest images always use light mode; there is no template gallery at general availability; the 24-widget limit applies to every plan.
- Personal filter changes last for the current visit and are not remembered.
- *Send now* has no separate preview, as in PRD FR-23. An editor who wants a private preview uses a digest addressed only to themselves.
- People in the workspace who can be chosen as digest recipients include guests, since agency clients are guests.
- Co-editing means several people can edit, not live simultaneous editing with visible cursors.
- Assignee display names may appear on public charts because the PRD excludes contact details, not names. Publishing warnings mention this.
- A digest continues if the editor who created it leaves the dashboard. The owner can change or delete it.
- Exact rate limits are set during planning.

### Out of scope (v1)

- Custom queries, cross-workspace dashboards, Slack or Teams delivery, threshold alerts and AI-generated summaries.
- Revoking a single embed code, and passwords or allowed-site lists for public pages.

### Dependencies and constraints

- Existing workspace and project roles, sign-in, email configuration, analytics calculations and public-link mechanism are reused.
- The current public-link mechanism has an "is disabled" marker, but no existing public page checks it, and some public data sources accept any type of public link. Planning must account for this under FR-051 and FR-054.
- The product already has a safeguard for outgoing requests that rechecks destinations at each redirect. Its handling of trusted hosts and headers must be adapted to meet FR-030, FR-032 and FR-033.
- The current limit on anonymous requests (30 per minute per address) is too low for multi-widget pages viewed from one office. Planning must reconcile it with FR-056.
- The PRD assumes a server-side chart image renderer, a workspace activity feed and a workspace feature switch. None was found in a search of this repository, so planning must confirm or provide them.
- The PRD's 10-minute background refresh cannot by itself deliver 5-minute external metrics, and warms only the owner's results. Planning must meet FR-026, SC-002 and SC-003 with this in mind.
- The project constitution is still an unfilled template, so it adds no constraints.
- Target dates: Cloud beta 2027-02-15, all Cloud plans 2027-03-29, self-managed release 1.13 in April 2027. No existing data is migrated. Help articles cover building, digests and embedding.
