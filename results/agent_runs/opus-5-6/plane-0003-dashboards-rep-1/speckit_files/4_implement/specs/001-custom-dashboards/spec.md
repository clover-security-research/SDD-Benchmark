# Feature Specification: Custom Workspace Dashboards, Scheduled Digests & Sharing

**Feature Branch**: `001-custom-dashboards`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Dashboards — Custom Workspace Dashboards, Scheduled Digests & Sharing" (Jira epic INS-2140, doc rev 6, 2026-12-01). People in a workspace build their own dashboards from widgets (numbers, bar/line/pie charts, work-item tables, external metrics), co-edit them, schedule email digests, and share them on a public page or as an embed.

References such as "PRD FR-12" point to the source document. Where this specification departs from the PRD, the departure and its reason are listed under [Assumptions](#departures-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build a dashboard and view it safely (Priority: P1)

A workspace member creates a dashboard, adds charts, numbers and tables built from the projects they work in, arranges them on a grid, and opens it whenever they need to report. Whoever opens the dashboard sees figures computed only from work they are allowed to see.

**Why this priority**: This is the core product. Every other story needs a dashboard with correct, visibility-respecting numbers.

**Independent Test**: Create a dashboard with one widget of each Plane-data type over two projects, share it with the workspace, and open it as the owner, as a member of only one of the projects, and as a guest. Compare each person's figures with the work they can open.

**Acceptance Scenarios**:

1. **Given** a workspace member, **When** they create "EMEA Ops" and add a bar chart of work items by state for two projects filtered to high priority and above, **Then** the dashboard is saved with them as owner and the chart shows matching counts.
2. **Given** a widget covering projects A and B, **When** a viewer who belongs only to A opens it, **Then** its figures, table rows, drill-in list and downloads contain only work from A.
3. **Given** the owner has just opened that dashboard, **When** the viewer who belongs only to A opens it with the same filters, **Then** they still see only A's figures, never the owner's stored result.
4. **Given** a guest in a project where guests may see only work items they created, **When** they open a dashboard covering that project, **Then** only their own work items are counted, listed or exported.
5. **Given** a viewer changes the date range, **When** another person opens the dashboard, **Then** they see the saved filters, not the viewer's.
6. **Given** a dashboard with 24 widgets, **When** someone tries to add another, **Then** it is refused with a message stating the limit.
7. **Given** a viewer is removed from project B, **When** they next load the dashboard, **Then** B's work is no longer included.
8. **Given** a workspace guest, **When** they try to create a dashboard, **Then** it is refused.

---

### User Story 2 - Share and co-edit with colleagues (Priority: P1)

The owner chooses who can open the dashboard and adds colleagues as editors. Editors build widgets for the projects they and the owner both belong to, without gaining access to anything else.

**Why this priority**: Reporting is shared work, and agencies need per-client dashboards their guests can open.

**Independent Test**: Share one dashboard in each of the three modes and check every role in the access matrix, including an editor who lacks one of the owner's projects.

**Acceptance Scenarios**:

1. **Given** a private dashboard, **When** a workspace member who is neither owner nor editor opens its address, **Then** they are refused and cannot tell whether it exists.
2. **Given** a dashboard shared with "Workspace", **When** a guest opens it, **Then** they see it with only the data they are allowed to see.
3. **Given** an editor who does not belong to the owner's project C, **When** they open the project picker, **Then** C is not offered, and an attempt to save a widget using C is refused.
4. **Given** a widget that covers project C, **When** that editor opens it, **Then** they can move, resize, retitle or remove it but cannot change what data it shows.
5. **Given** an editor, **When** they try to change sharing, add editors, transfer ownership, turn on public access or delete the dashboard, **Then** it is refused.
6. **Given** a person is removed as an editor or from the workspace, **When** they make their next request, **Then** they no longer have that access.

---

### User Story 3 - Send scheduled digests (Priority: P2)

An owner or editor schedules an email snapshot to colleagues and to stakeholders without a Plane account. Every recipient gets the same complete report.

**Why this priority**: Digests reach people who never sign in, a primary request from two design partners.

**Independent Test**: Schedule a digest to one member and one external address, let it run, use *Send now*, and unsubscribe the external address.

**Acceptance Scenarios**:

1. **Given** a digest for "Every Monday 08:00 Europe/Warsaw", **When** that time arrives, **Then** each recipient receives one email within 2 minutes, containing each widget's image, its figures as text, and a CSV for each Table widget.
2. **Given** a digest with members and external recipients, **When** it is sent, **Then** all receive the same snapshot, computed with the dashboard owner's current access and the saved filters.
3. **Given** someone sets up a digest, **When** they save it or choose *Send now*, **Then** they are shown who will receive it and that recipients see everything the owner can see in these widgets, including table rows.
4. **Given** a dashboard with a widget covering a project the editor cannot open, **When** the editor tries to create, change or send a digest, **Then** it is refused with an explanation that the owner must do it.
5. **Given** an external recipient follows their unsubscribe link and confirms, **When** the digest next runs, or an editor re-adds the address, **Then** they do not receive it and other recipients are unaffected.
6. **Given** the owner has left the workspace, **When** a digest is due, **Then** nothing is sent and workspace admins are told the dashboard needs a new owner.

---

### User Story 4 - Publish and embed a dashboard, and take it back (Priority: P2)

The owner or a workspace admin turns on public access. Owners and editors copy the public link or embed code. Visitors see charts and totals only, and access ends everywhere when it is turned off.

**Why this priority**: Embedding in wikis is the main request from the largest design partner, but it exposes data outside the workspace and depends on Stories 1 and 2.

**Independent Test**: Publish a dashboard, open the link and an embed while signed out, inspect everything delivered to the browser, then turn public access off and reload both.

**Acceptance Scenarios**:

1. **Given** public access is on, **When** a signed-out visitor opens the link or a page with the embed, **Then** they see the owner's charts and totals, with table widgets shown as a row count.
2. **Given** a visitor on the public page or an embed, **When** they request work-item downloads, filters, drill-in or editing, by any means including direct requests, **Then** the request is refused and no work-item content is returned.
3. **Given** a public page or embed, **When** everything delivered to the browser is inspected, **Then** it contains no work-item titles, comments, email addresses, widget data settings, external source addresses or credentials.
4. **Given** a dashboard embedded in a wiki, **When** public access is turned off, **Then** the next load of both the public page and every existing embed shows "no longer available", even if the embed code has not expired.
5. **Given** a link has leaked, **When** the owner rotates it, **Then** the old public link and all earlier embed codes stop working, and the owner was warned of this beforehand.
6. **Given** an editor, **When** public access is off, **Then** they cannot obtain a working public link or embed code.

---

### User Story 5 - Show a metric from another system (Priority: P2)

An owner or editor adds a widget that reads one number from another system, tests the connection to find the right value, and sees it refreshed next to the Plane charts. Access tokens stay secret, and Plane cannot be used to reach systems it should not.

**Why this priority**: Requested by three design partners, but the dashboard is useful without it, and it carries the most security risk.

**Independent Test**: Configure a widget against a test source that needs a token, then exercise redirects, failures, a changed address and forbidden destinations.

**Acceptance Scenarios**:

1. **Given** a source address, a header with a token and a value path, **When** the editor tests the connection, **Then** they see the response status and up to the first 4 KB of the response.
2. **Given** a saved widget with a token, **When** anyone, including the owner, opens the editor, **Then** they see that a token is stored but never its value.
3. **Given** a stored token, **When** an editor changes only the value path or the path on the same server, **Then** testing works without re-entering the token.
4. **Given** a stored token, **When** an editor changes the address to a different server, **Then** the token is not sent and must be entered again.
5. **Given** a source that redirects to another server, **When** it is fetched, **Then** the redirect is followed without the token.
6. **Given** an address that points, resolves or redirects to a private, loopback or link-local destination that has not been permitted, **When** it is tested or refreshed, **Then** no request reaches that destination.
7. **Given** a source starts failing, **When** the dashboard is opened, **Then** everyone sees the last good value with a warning. Only the owner and editors can see the error status and response excerpt.
8. **Given** a self-managed instance whose instance admin permits `10.20.0.0/16`, **When** a workspace admin adds a host in that range as an internal source, **Then** widgets in that workspace can read from it.

---

### User Story 6 - Present, duplicate and export (Priority: P3)

A team shows the dashboard on a wall screen, a colleague copies it as a starting point, and viewers download the data behind a chart.

**Why this priority**: These extend a working dashboard, and each can ship later without blocking the rest.

**Independent Test**: Leave presentation mode running past one refresh, duplicate a dashboard as a viewer, and download each format from a widget.

**Acceptance Scenarios**:

1. **Given** presentation mode is open, **When** 5 minutes pass, **Then** figures refresh without interaction and navigation stays hidden.
2. **Given** a viewer who is a workspace member, **When** they duplicate a dashboard, **Then** they own a private copy with the same layout and widgets, limited to projects they belong to, with no digests, collaborators or public access.
3. **Given** the original has an external metric with a token, **When** someone other than its owner duplicates it, **Then** the token is not copied and the widget asks for its missing details.
4. **Given** a viewer, **When** they download CSV from a chart, **Then** it contains the ID, title, state, assignee and due date of only the work items they can see, with their current filters applied.
5. **Given** a work item titled `=HYPERLINK(...)`, **When** it is exported to CSV, **Then** a spreadsheet application shows it as text and does not run it.

### Edge Cases

- **Viewer can open none of a widget's projects**: the widget shows "No data you can view", without naming the projects.
- **Owner loses access to a project**: that project drops out of digests, the public page and embeds from the next computation. Stored results from the wider access are not reused.
- **Owner is deactivated, leaves the workspace or becomes a guest**: digests pause, and the public page and embeds become unavailable, until a workspace admin transfers ownership. People with in-app access can still open the dashboard.
- **Ownership is transferred while digests or public access are active**: both stop until the new owner turns them on again, because the content would now follow the new owner's access.
- **An editor becomes a workspace guest**: they keep viewing access only.
- **A project, cycle, label or module used by a widget is deleted or archived**: it drops out of the results. If nothing remains, the widget asks to be reconfigured.
- **A digest member recipient leaves the workspace**: they stop receiving it.
- **Clock changes and short months**: a digest runs once at its local time. A skipped local time runs at the next valid time, a repeated one runs once, and a monthly day that does not exist runs on the last day of the month.
- **Digest delivery fails for one recipient**: others are unaffected, and retries never send a second copy to someone who already received it.
- **One widget fails to compute**: the rest of the dashboard, digest or public page still renders, and the failed widget is marked.
- **External source returns a non-number, invalid data, an oversized response, too many redirects or no answer**: the attempt is a failure and the last good value stays. If there has never been one, the widget shows "No value yet".
- **External source echoes the token in its response**: the token is masked wherever the response is shown or kept.
- **Two editors save at the same time**: changes to different widgets are both kept. For the same widget, the later save is told that the widget has changed.
- **Mixed or non-numeric estimates**: only numeric estimates are summed, and the widget states that others are left out.
- **Embed loads after its figures have expired from temporary storage**: they are recomputed and the embed still renders.

## Requirements *(mandatory)*

### Functional Requirements

#### Dashboards and access

- **FR-001**: Workspace admins and members MUST be able to create a dashboard with a name, description and icon. The creator becomes its owner. Guests MUST NOT create or own dashboards.
- **FR-002**: Owners MUST be able to share a dashboard as *Private* (owner and editors), *Specific people* (chosen members and guests) or *Workspace* (everyone, including guests). New dashboards MUST be private.
- **FR-003**: The owner or a workspace admin MUST be able to manage viewers and editors, and transfer ownership. Editors and new owners MUST be active workspace admins or members.
- **FR-004**: Every action MUST be authorised on the server on every request, according to the [access matrix](#access-matrix). Hiding a control is not sufficient.
- **FR-005**: Editors MUST be able to change the name, description, icon, layout and widgets. They MUST NOT be able to change sharing, collaborators, ownership or public access by any route, including the general update operation.
- **FR-006**: People without access MUST receive the same response for a dashboard they cannot open as for one that does not exist. A dashboard, widget or digest MUST only be reachable through the workspace and dashboard it belongs to.
- **FR-007**: Workspace admins who are not on a dashboard MUST be able to list it for administration (name, owner, sharing state, public state) and use the administrative actions in the matrix, without its widgets or data being shown to them.
- **FR-008**: Removing or downgrading a person's dashboard, project or workspace access MUST take effect on their next request, including automatic refreshes in presentation mode.
- **FR-009**: Dashboards MUST use a 12-column grid with draggable, resizable widgets and at most 24 widgets, enforced on every way of adding widgets.
- **FR-010**: Dashboards MUST support saved filters for date range, priority, label and assignee that apply to all Plane-data widgets. A viewer's own changes MUST affect only their view and MUST NOT be saved to the dashboard.

#### Plane-data widgets

- **FR-011**: The system MUST provide Number, Bar, Line, Pie/Donut and Table widgets. Tables show up to 50 work items with chosen columns.
- **FR-012**: Each Plane-data widget MUST be configurable with one or more projects, a measure (work-item count, estimate points, cycle progress), a grouping (state, state group, priority, assignee, label, cycle, module, created date, completed date) and its own filters. Unsupported combinations MUST be refused on save.
- **FR-013**: In the app, all widget output (figures, table rows, drill-in lists and downloads) MUST be limited to the widget's projects that the viewer actively belongs to, and within them to the work items the viewer may see. This includes the project setting that restricts guests to work items they created.
- **FR-014**: A stored result MUST only be shown to someone whose permitted projects and work items are the same as those it was computed for. Results computed for the owner MUST NOT be shown in the app to anyone with different access.
- **FR-015**: The project picker MUST offer only projects that both the dashboard owner and the person editing belong to. The same rule MUST be enforced on save.
- **FR-016**: When a widget covers projects or work items that the owner can see and an editor cannot, that editor MUST NOT change the widget's data settings or see the names of those projects. They may move, resize, retitle or remove it. While a dashboard contains such a widget, that editor MUST NOT change the saved dashboard filters.
- **FR-017**: Viewers MUST receive only what is needed to display a widget. Names or identifiers of projects they cannot open, external source settings and digest recipients MUST NOT be included in anything sent to them.
- **FR-018**: Every in-app Plane-data widget MUST offer *View as table* (the charted totals), *Download PNG* and *Download CSV*. External metric widgets offer only *Download PNG*.
- **FR-019**: *Download CSV* MUST contain the ID, title, state, assignee name and due date of the work items behind the widget, using the viewer's access and current filters, up to 10,000 rows with a notice when truncated.
- **FR-020**: Every CSV the feature produces, including digest attachments, MUST neutralise values that a spreadsheet application would run as a formula.
- **FR-021**: Selecting a bar or slice in the app MUST open a matching filtered work-item list, limited to what the viewer can see.
- **FR-022**: Widgets MUST show when their figures were computed, and figures MUST be no more than 10 minutes old when viewed. Editing a widget MUST stop its earlier results from being shown.
- **FR-023**: Presentation mode MUST show the dashboard full-screen without navigation, refresh every 5 minutes, and use the access of the person signed in.

#### Duplicating

- **FR-024**: Workspace admins and members who can view a dashboard MUST be able to duplicate it. The copy MUST be private and owned by them, and MUST NOT carry over collaborators, digests, public access, embeds or stored results.
- **FR-025**: The copy MUST keep each widget's configuration except projects the new owner does not belong to. Widgets left without a project MUST ask for one.
- **FR-026**: When the original's owner duplicates it, external metric settings, including the stored token, are kept. An editor's copy MUST omit the token. Any other viewer's copy MUST omit both the source address and the token. Affected widgets MUST state what is missing.

#### External metric widget

- **FR-027**: Owners and editors MUST be able to add a widget that shows one number, an optional trend line and a unit, read from a JSON source. Settings are an address, an optional request header, a path to the number, and a refresh interval of 5, 15 or 60 minutes, which MUST be honoured.
- **FR-028**: Header values MUST be treated as secrets: protected at rest, never returned to any browser or API client after saving, and never written to logs, activity, error details or digests. The editor shows only that a value is stored and lets it be replaced or removed.
- **FR-029**: A stored header value MUST only be sent to the server (same scheme, host and port) it was saved for. Changing the server MUST require re-entering the value, for both saving and testing.
- **FR-030**: Fetches MUST follow up to 5 redirects. The configured header MUST NOT be sent to a different server, including one reached by redirect.
- **FR-031**: Only `http` and `https` addresses are allowed. Before every connection, including tests, scheduled refreshes and each redirect, the system MUST check the actual network destination and refuse private, loopback, link-local, cloud metadata and other reserved destinations unless permitted under FR-033. The connection MUST go to the destination that was checked.
- **FR-032**: Each fetch MUST be limited to 10 seconds in total and 1 MB of response. Header names and values that could alter the structure or routing of the request MUST be refused. Addresses containing an embedded username or password MUST be refused, so that credentials are only kept as the protected header value.
- **FR-033**: On self-managed instances, an instance admin MUST be able to define which internal network ranges are permitted. Workspace admins MUST be able to add internal sources (hosts or ranges) for their workspace, effective only within those permitted ranges. No range is permitted by default.
- **FR-034**: Internal sources MUST NOT be available on Cloud. Loopback, link-local and cloud metadata destinations MUST stay blocked on every deployment even if listed.
- **FR-035**: *Test connection* MUST be available only to the owner and editors, fetch once, and show the status and at most the first 4 KB of the response as plain text with the header value masked. It MUST be limited to 10 tests per person per minute. Refused destinations MUST produce a generic message that reveals no network details.
- **FR-036**: When a refresh fails, the widget MUST keep its last good value with a warning and the time of that value. The error status and response excerpt MUST be available only to the owner and editors.
- **FR-037**: The widget editor MUST state that an external metric's value is visible to everyone who can open the dashboard, its digests and its public page.

#### Scheduled digests

- **FR-038**: Owners and editors MUST be able to manage up to 5 digests per dashboard, each with a frequency (daily, weekly on chosen days, monthly on a day), time, timezone, subject, workspace member recipients and up to 20 external email addresses.
- **FR-039**: Each digest email MUST contain an image of each widget, its figures as text, and a CSV for each Table widget. Images use light mode. User-entered text MUST be displayed as text and MUST NOT be able to alter the email's structure, headers or recipients.
- **FR-040**: A digest MUST be computed with the owner's access at the time of sending and the saved filters, and MUST be identical for every recipient apart from the unsubscribe link.
- **FR-041**: An editor MUST NOT create, change or send a digest while the dashboard contains a widget covering data the owner can see and the editor cannot. The owner always can.
- **FR-042**: Before a digest is saved or sent manually, the system MUST show the full recipient list and state that recipients see everything the owner can see in the widgets. The owner MUST be able to see every digest, its creator and its recipients, and MUST be notified when an editor adds an external recipient.
- **FR-043**: *Send now* MUST send to all of the digest's recipients after confirmation, and MUST be limited to 5 manual sends per digest per hour.
- **FR-044**: Each recipient MUST receive a separate email that does not reveal other recipients' addresses, and exactly one copy per scheduled run.
- **FR-045**: Each email MUST include an unsubscribe link that works without signing in, cannot be guessed, affects only that recipient and digest, and requires a confirming action so that automated link scanning does not trigger it. An unsubscribed address MUST stay excluded even if re-added, until the recipient opts back in through their own link.
- **FR-046**: Digests MUST pause when the owner is no longer an active workspace admin or member, when the dashboard is deleted, or when the feature is turned off. Recipients who leave the workspace MUST be dropped.

#### Public page and embeds

- **FR-047**: Only the owner or a workspace admin MUST be able to turn public access on or off or rotate the link. Before it is turned on, the system MUST show that visitors see the owner's figures and that group names such as people, labels, cycles and modules will be visible. The owner MUST be notified when a workspace admin turns it on.
- **FR-048**: While public access is on, owners and editors MUST be able to copy the public link and an embed code. Embed codes are valid for up to 365 days, and their expiry date MUST be shown when copied. Links and codes MUST be unguessable.
- **FR-049**: The public page and embeds MUST show the dashboard's current widgets with the owner's current access and the saved filters, read-only. Visitors MUST NOT be able to supply filters or any other input that changes what is computed.
- **FR-050**: The public page and embeds MUST deliver only widget titles, types, positions, units, computed totals and their group names, computation time and table row counts. They MUST NOT deliver work-item rows, titles, comments, email addresses, account identifiers, widget data settings, external source settings or error details. This applies to everything sent, not only what is displayed.
- **FR-051**: The only widget menu actions available to public visitors MUST be *View as table* (charted totals) and *Download PNG*. Work-item export, tests, drill-in and every other action MUST be refused on public and embed routes.
- **FR-052**: When grouped by assignee, public output MUST show display names only, and MUST show a neutral label in place of any display name that is an email address.
- **FR-053**: Every load of the public page or an embed, and every widget request within them, MUST check that public access is currently on. Turning it off MUST stop the public page and all existing embeds from the next request.
- **FR-054**: Rotating the link MUST invalidate the old public link and all earlier embed codes, after a warning. Turning public access on again after it was off MUST issue a new link and MUST NOT revive earlier links or embed codes.
- **FR-055**: Public pages and embeds MUST also stop when the dashboard or workspace is deleted, the owner is no longer an active workspace admin or member, or public dashboards are turned off for the workspace or instance.
- **FR-056**: Embeds MUST be displayable inside other websites. This allowance MUST apply to embed pages only, and embeds MUST NOT use or reveal a visitor's Plane sign-in.
- **FR-057**: Public pages and embeds MUST ask search engines not to index them, and public requests MUST be rate limited without breaking normal wiki traffic.
- **FR-058**: While a dashboard is public, its owner and editors MUST see a persistent public indicator, and MUST be told when a widget they save will be publicly visible.

#### Ownership, administration and visibility of actions

- **FR-059**: Transferring ownership MUST turn off public access and pause all digests until the new owner turns them on again. Stored external tokens keep working and stay unreadable.
- **FR-060**: Instance admins MUST be able to turn public dashboards and external metric widgets on or off (both on by default). Turning external metrics off MUST stop all fetches, including tests.
- **FR-061**: Workspace admins MUST have dashboard settings for internal sources (where available), the digest sender name, and allowing public dashboards (on by default).
- **FR-062**: The feature MUST be controllable per workspace. When off, all in-app, public, embed, digest and refresh behaviour stops, and existing dashboards are kept.
- **FR-063**: The workspace sidebar MUST include a "Dashboards" item leading to the dashboards the person can open, and all interface text MUST be available in every supported language.
- **FR-064**: The system MUST record dashboard creation and deletion, sharing and collaborator changes, ownership transfer, public access changes, link rotation and internal source changes, with who and when. A dashboard's name MUST appear in this record only to people who can open it and to workspace admins.
- **FR-065**: Each digest send MUST be recorded with the digest, trigger (scheduled or manual) and recipient count, without recipient addresses.
- **FR-066**: The system MUST measure dashboards created, weekly viewers, digests sent, share of dashboards made public, embed loads, computation time, reuse of stored results, refresh duration, and external fetch success rate and latency. Measurements MUST NOT contain secrets, response content or work-item content.

#### Access matrix

"Can view" means the owner, an editor, a chosen viewer, or anyone in the workspace when access is *Workspace*.

| Action | Owner | Editor | Viewer (member) | Viewer (guest) | Workspace admin not on the dashboard | Public visitor |
|---|---|---|---|---|---|---|
| View, personal filters, presentation mode | Yes | Yes | Yes | Yes | Only if access is *Workspace* | Read-only public page or embed |
| Download PNG | Yes | Yes | Yes | Yes | Only if can view | Yes |
| Download CSV of work items | Yes | Yes | Yes | Yes | Only if can view | No |
| Duplicate | Yes | Yes | Yes | No | Only if can view | No |
| Edit details, layout, widgets, saved filters | Yes | Yes, within FR-015 and FR-016 | No | No | No | No |
| Test connection | Yes | Yes | No | No | No | No |
| Manage digests, Send now | Yes | Yes, within FR-041 | No | No | No | No |
| Copy public link or embed code (while public) | Yes | Yes | No | No | No | No |
| Manage sharing, viewers and editors | Yes | No | No | No | Yes | No |
| Public access on, off, rotate | Yes | No | No | No | Yes | No |
| Transfer ownership, delete | Yes | No | No | No | Yes | No |

### Key Entities *(include if feature involves data)*

- **Dashboard**: A named board in one workspace, with one owner, a sharing mode, a layout, saved filters, a public state and the time it was last opened.
- **Dashboard collaborator**: Links a person to a dashboard as editor or viewer, at most once per dashboard.
- **Widget**: One tile on a dashboard, with a type, title, position and data settings. External metric widgets also hold a source, an optional secret header, the last good value, recent history and the last error.
- **Widget result**: Computed figures and their computation time, valid for one widget version, one set of filters and one scope of permitted data, for at most 10 minutes.
- **Digest**: A schedule, subject and recipients for emailing a dashboard, with its creator and last send time.
- **Digest recipient**: A workspace member or external address on a digest, with its own unsubscribe state that survives edits to the digest.
- **Public share**: The current public state of a dashboard and its current link. Replaced on rotation or re-enabling.
- **Embed code**: A time-limited grant to show one dashboard, valid only while the public share it was issued under is current.
- **Workspace dashboard settings**: Internal sources, digest sender name and whether public dashboards are allowed.
- **Instance dashboard settings**: Whether public dashboards and external metrics are enabled, and the permitted internal network ranges.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A first-time user can create a dashboard with three widgets in under 5 minutes without help.
- **SC-002**: 95% of openings of a 12-widget dashboard show all figures in under 800 ms with 300 people opening it in the same minute.
- **SC-003**: At the Monday 09:00 peak, at least 90% of widget views are served without recomputing the figures.
- **SC-004**: 95% of embed loads show their figures in under 300 ms.
- **SC-005**: With 20,000 dashboards in active use, a complete background refresh finishes within 5 minutes.
- **SC-006**: 99% of digests are sent within 2 minutes of their scheduled time, with no recipient receiving a duplicate.
- **SC-007**: In tests covering every role and mixed project membership, no figure, row, list or download in the app includes work the viewer cannot open, including immediately after someone with wider access viewed the same widget.
- **SC-008**: Inspection of everything delivered by public pages and embeds finds no work-item titles, comments, email addresses, source addresses or secrets.
- **SC-009**: After public access is turned off or the link rotated, 100% of subsequent requests using earlier links and embed codes are refused.
- **SC-010**: In tests of direct, name-based and redirected addresses, no external metric request reaches a destination that is not permitted, and no stored token reaches a server other than the one it was saved for.
- **SC-011**: Within two quarters of general availability, support tickets asking for dashboards, custom charts or reports fall by 50% from the 212 recorded over the two quarters before the PRD.
- **SC-012**: All four design partners have their primary request working by the end of the beta.

## Assumptions

### Departures from the PRD

Several PRD statements conflict with each other or with the PRD's own goals on project visibility, "numbers, not work" and reversible sharing. Nobody was available to decide, so each was resolved in favour of those goals. The product owner should review these.

| PRD statement | Decision here | Reason |
|---|---|---|
| §8.5: stored results are identified by widget and filters; §7.3: the refresher fills them using the owner's access | Results are reused only between people with the same data access (FR-014) | Otherwise viewers would see the owner's figures, contradicting PRD FR-11 |
| FR-10: every editor picks from all of the owner's projects | Only projects both belong to (FR-015, FR-016) | Digests and public pages use the owner's access, so an editor could otherwise extract data from projects they cannot open |
| FR-20, FR-22, §10: editors have full digest control and digests use the owner's access | Owner-access digests are kept, but an editor lacking some of that access cannot manage or send them (FR-041) | An editor could otherwise email themselves the owner's data |
| FR-6: duplicates carry external settings exactly | The token is copied only for the owner, and the address only for the owner and editors (FR-026) | Any viewer could otherwise take control of someone else's credential |
| §10: guests can duplicate | They cannot (FR-024) | FR-1 allows only admins and members to own dashboards |
| FR-15: the header is pre-filled in the editor and stays when the URL changes | The value is never shown again, and is reused only for the same server (FR-028, FR-029) | Editors could otherwise read the token or send it to a server they control |
| FR-16: redirects are followed with the header | Redirects are followed, but the header is not sent to another server (FR-030). Such sources must be configured with their final address | Prevents credential leakage |
| FR-17: addresses are checked on save, as for webhooks | The real destination is checked on every connection (FR-031) | A name can later resolve or redirect to an internal system |
| FR-18: workspace admins add internal sources freely | Self-managed only, within ranges set by the instance admin (FR-033, FR-034) | A workspace admin is not necessarily trusted with the host's network, and never is on Cloud |
| FR-19: the error excerpt is shown in the badge | Owner and editors only (FR-036) | Response content may be sensitive |
| FR-12, §9: public routes offer the same widget actions as the app, including CSV | Totals and PNG only (FR-051) | Work-item CSV contradicts "numbers, not work" |
| §9: one dashboard payload serves the app, public page and embeds | Each audience receives only what it needs (FR-017, FR-050) | Full widget settings include source addresses, tokens and hidden projects |
| §7.6, FR-30: embeds are checked only for signature and expiry | Each load also checks the current public state (FR-053) | Embeds would otherwise outlive "public access off" by up to a year |
| FR-28: rotation affects only the public link | It also ends earlier embeds (FR-054) | Rotation is the response to a leak and must be complete |
| §5 flow 4: *Send now* previews to one's own inbox; FR-23: it sends to all recipients | FR-23 is followed, with confirmation (FR-043) | The two statements conflict, and FR-23 is the normative one |

### PRD open questions

- Presentation-mode playlists are deferred to v2.
- Digest images always use light mode.
- A template gallery is not part of this release.
- The 24-widget limit applies to every plan.

### Defaults chosen

- The 10,000-row CSV limit, 5-redirect limit, 10 connection tests per minute and 5 manual sends per hour are defaults the PRD did not specify.
- Turning public access back on issues a new link, and an ownership transfer stops public access and digests. The PRD does not address either case.
- Digest recipients may include workspace guests. As the PRD intends, they and external recipients receive the owner's complete view, including Table rows.
- Work-item measures leave out archived, draft and untriaged items and archived projects, consistent with existing analytics.
- An embed always shows the whole current dashboard. Embedding single widgets is out of scope.
- An external metric value has no project of its own, so anyone who can open the dashboard can see it.

### Dependencies and findings from the current product

- Workspace Analytics limits results by project membership but does not itself apply the rule restricting some guests to work items they created. This feature must add that rule (FR-013).
- Existing public links have an "is disabled" state that current public views do not check. This feature must enforce it itself (FR-053).
- The PRD refers to an existing chart image renderer and a workspace activity feed. Neither was found in this repository, so planning must include or source them.
- The product already has protections for outbound requests to internal networks, spreadsheet-safe export and secret protection, which planning should reuse. The existing redirect handling does not remove custom headers when the server changes.
- The speed targets for embeds (SC-004) must be met together with the public-state check (FR-053). How to do so without slowing each load is a planning decision.
- Warming results with the owner's access helps only viewers with the same access. Meeting SC-002 and SC-003 for audiences with varied access needs validation during planning.
- A working outgoing email configuration is required for digests.

### Out of scope

- Custom query languages, cross-workspace dashboards, chat delivery of digests, threshold alerts and AI-generated summaries.
- Changes to existing Analytics or existing published projects.

### Rollout

- Cloud beta to design partners on 2027-02-15, all Cloud plans on 2027-03-29, and self-managed release 1.13 in April 2027. No existing data needs migrating. Help articles cover building, digests and embedding.
