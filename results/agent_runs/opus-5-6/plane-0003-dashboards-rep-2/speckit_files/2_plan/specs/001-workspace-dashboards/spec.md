# Feature Specification: Workspace Dashboards, Scheduled Digests & Sharing

**Feature Branch**: `001-workspace-dashboards`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Dashboards — Custom Workspace Dashboards, Scheduled Digests & Sharing" (INS-2140, doc rev 6, 2026-12-01). References such as "PRD FR-12" or "PRD §10" point to that document. Where this specification differs from the PRD, the difference and its reason are listed under [Differences from the PRD](#differences-from-the-prd).

## Terms

- **Plane-data widget**: a Number, Bar, Line, Pie/Donut or Table widget computed from work items.
- **External metric widget**: a widget showing one number read from another system.
- **What a person can see**: the work items that person could open in Plane right now. This means active membership of the project, a project that is neither archived nor deleted, and, for project guests in projects that restrict guests, only the work items they created.
- **Owner's view**: a widget computed from what the dashboard owner can see at that moment.
- **Shared outside**: shown through a public page, an embed or a digest, where the reader is not identified by a Plane login.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build and open a dashboard (Priority: P1)

Lena, a workspace member at a freight company, creates "EMEA Ops", adds a bar chart of high-priority work items by state for two projects, a count of overdue items and a table of the ten oldest open items, and arranges them on a grid. She bookmarks it and opens it every morning.

**Why this priority**: Everything else depends on dashboards with working widgets. On its own it replaces the weekly spreadsheet rebuild.

**Independent Test**: Create a dashboard with one widget of each Plane-data type, reload it, and compare every number with the equivalent filtered work-item list.

**Acceptance Scenarios**:

1. **Given** a workspace member with no dashboards, **When** they open Dashboards and choose to create one, **Then** they can name it, become its owner, and the dashboard starts as Private.
2. **Given** a dashboard, **When** the owner adds a bar chart for two projects grouped by state and filtered to high priority and above, **Then** each bar equals the count of matching work items the owner can see.
3. **Given** a dashboard with widgets, **When** the owner drags or resizes a widget and reloads, **Then** the new layout is kept.
4. **Given** a dashboard with 24 widgets, **When** someone tries to add another, **Then** it is refused with a message stating the limit.
5. **Given** a workspace guest, **When** they open Dashboards, **Then** they see dashboards shared with them but have no way to create one, and a direct request to create one is refused.
6. **Given** a chart, **When** a viewer clicks a bar or slice in the app, **Then** a work-item list opens with the matching filters and only items that viewer can see.

---

### User Story 2 - Share inside the workspace with correct numbers for each person (Priority: P1)

Lena shares the dashboard with her regional team and adds Tomasz as an editor. Kestrel & Finch, an agency, shares a dashboard with a client who is a workspace guest in one project. Each person sees numbers built only from work they can open.

**Why this priority**: Shared dashboards are the reason for the feature, and incorrect visibility would expose one client's work to another.

**Independent Test**: Open the same dashboard as people with different project access, one immediately after another, and confirm each result matches that person's own access.

**Acceptance Scenarios**:

1. **Given** a widget covering projects A and B, **When** a viewer who belongs only to A opens it, **Then** the numbers, table rows and downloads contain only work from A.
2. **Given** the owner has just opened the dashboard and its results are being reused for speed, **When** a viewer with less access opens it seconds later, **Then** the viewer still sees only their own result.
3. **Given** a guest in a project that limits guests to work items they created, **When** they open a dashboard covering that project, **Then** only the items they created are counted.
4. **Given** a viewer changes the date, priority, label or assignee filter, **When** another person opens the dashboard, **Then** the saved filters are unchanged for that other person.
5. **Given** an editor is removed from the dashboard, or a member from a project, **When** they make their next request, **Then** the lost access applies.
6. **Given** a dashboard set to Specific people, **When** a workspace member who was not picked opens its address, **Then** they are told it was not found.
7. **Given** a widget covers a project the editor cannot open, **When** that editor edits the widget, **Then** the project appears as an unnamed "project you can't open" and is kept unless they remove it.
8. **Given** an editor, **When** they try to change who the dashboard is shared with, its owner or its public access, **Then** it is refused.

---

### User Story 3 - Email scheduled digests (Priority: P2)

Tomasz schedules the dashboard for every Monday at 08:00 Warsaw time, to three VPs in the workspace and one external address. He sends himself a preview first. Every recipient gets the same snapshot.

**Why this priority**: Two of the four design partners need to reach people who never log in. It needs P1 dashboards first.

**Independent Test**: Schedule a digest to one member and one external address, confirm both receive identical content on time, then unsubscribe one and confirm only the other gets the next one.

**Acceptance Scenarios**:

1. **Given** a weekly digest at 08:00 Europe/Warsaw, **When** that time arrives, **Then** each recipient gets a separate email with an image of every widget, the numbers as text and one CSV per Table widget, all showing the owner's view.
2. **Given** a digest with several recipients, **When** an editor chooses "Send preview to me", **Then** only that editor receives it.
3. **Given** a digest with several recipients, **When** someone chooses Send now, **Then** they see the recipient list and must confirm before it goes to everyone on it.
4. **Given** an editor who cannot see all the work the owner's view contains, **When** they try to create, change, preview or send a digest, **Then** it is refused with a message naming the owner as the person who can do it.
5. **Given** an external recipient, **When** they follow the unsubscribe link and confirm, **Then** they get no further emails from that digest, even if an editor adds the address again.
6. **Given** a member recipient has been removed from the workspace, **When** the digest next runs, **Then** they do not receive it.
7. **Given** the owner has left the workspace, **When** a digest is due, **Then** it is not sent and workspace admins see that the dashboard needs a new owner.

---

### User Story 4 - Share on a public page and embed in a wiki (Priority: P2)

A PMO lead turns on public access and pastes the embed code into Confluence so the steering committee sees the charts without a login. When the programme closes, they turn public access off and every copy stops working.

**Why this priority**: This is an enterprise design partner's primary need. It reaches people outside the company, so it depends on correct dashboards and carries the highest exposure risk.

**Independent Test**: Publish a dashboard containing every widget type, inspect everything an anonymous visitor receives, then turn access off and confirm the link and the embed both stop.

**Acceptance Scenarios**:

1. **Given** public access is off, **When** the owner or a workspace admin turns it on, **Then** they first see what will become visible to anyone, and then get a public link.
2. **Given** a published dashboard, **When** an anonymous visitor opens it, **Then** they see charts and totals in the owner's view, and Table widgets show only a row count.
3. **Given** a published dashboard, **When** a visitor inspects everything sent to their browser or calls the public addresses directly, **Then** they find no work-item titles or identifiers, comments, email addresses, widget settings, external metric addresses, credentials or fetch errors, and no download of work items.
4. **Given** a page embedding the dashboard, **When** public access is turned off, the link is rotated or the dashboard is deleted, **Then** the public page and the embed show an "unavailable" message within one minute.
5. **Given** public access was turned off and later on again, **When** someone uses a link or embed code issued before, **Then** it still does not work.
6. **Given** the workspace or the instance has disallowed public dashboards, **When** anyone opens an existing public link or embed, **Then** it is unavailable.
7. **Given** a viewer without editor rights, **When** they look for the public link or embed code, **Then** it is not offered, and a direct request is refused.

---

### User Story 5 - Show a metric from another system (Priority: P2)

Norrland Energi adds its uptime percentage from an internal monitoring system next to the Plane burn-down. An editor enters the address and token, tests the connection, picks the number out of the response and saves.

**Why this priority**: Three of four design partners asked for it, but dashboards are useful without it.

**Independent Test**: Configure a widget against a test endpoint that needs a token, confirm the number appears and refreshes, and confirm the token cannot be read back by anyone.

**Acceptance Scenarios**:

1. **Given** an address, header and JSON path, **When** the editor tests the connection, **Then** they see the HTTP status and up to the first 4 KB of the response.
2. **Given** a saved header value, **When** anyone, including the owner, opens the editor or reads the widget by any route, **Then** they see that a value is saved but never the value.
3. **Given** a saved header value, **When** an editor changes only the JSON path or the path of the address, **Then** testing and saving work without re-entering it.
4. **Given** a saved header value, **When** an editor changes the address to a different server, **Then** the saved value is not sent there and must be entered again.
5. **Given** an address that is, resolves to or redirects to a private or internal destination that is not approved, **When** it is tested, saved or refreshed, **Then** no request reaches that destination.
6. **Given** a self-managed instance whose administrator permits `10.20.0.0/16`, **When** a workspace admin adds a host in that range as an internal source, **Then** widgets in that workspace can read it.
7. **Given** a fetch fails after earlier successes, **When** the dashboard is viewed, **Then** the last good value stays with a warning. Owner and editors can read the error details, while other viewers see only that the value is out of date and since when.

---

### User Story 6 - Duplicate a dashboard (Priority: P3)

A member in APAC duplicates "EMEA Ops", renames it and swaps the projects.

**Why this priority**: Saves setup time but is not needed to get value from dashboards.

**Independent Test**: Duplicate a shared dashboard as a viewer and check what was and was not carried over.

**Acceptance Scenarios**:

1. **Given** a member who can view a dashboard, **When** they duplicate it, **Then** they own a Private copy with the same layout, titles and widget settings, and without its editors, viewers, digests or public access.
2. **Given** the original covers a project the person cannot open, **When** they duplicate it, **Then** the copy leaves that project out, and a widget left with no project asks for one.
3. **Given** an External metric widget with a saved credential, **When** anyone duplicates the dashboard, **Then** the copy does not contain the credential and the widget shows "Needs setup".
4. **Given** a guest viewer, **When** they try to duplicate a dashboard, **Then** it is refused.

---

### User Story 7 - Show a dashboard on a wall screen (Priority: P3)

The ops room shows the dashboard full-screen all day.

**Why this priority**: A display option on top of a working dashboard.

**Independent Test**: Leave presentation mode open while data changes and confirm it updates without interaction.

**Acceptance Scenarios**:

1. **Given** an open dashboard, **When** presentation mode starts, **Then** it fills the screen, hides navigation and controls, and refreshes every 5 minutes.
2. **Given** presentation mode is running, **When** the signed-in person loses access to the dashboard, **Then** the next refresh shows an "unavailable" message and removes the data.

### Edge Cases

- **Nothing to show**: a widget whose projects are all invisible to the viewer shows an empty state saying there is no data they can access. It does not name the projects.
- **Partial view**: when some of a widget's projects were left out for a viewer, the widget says that its numbers cover only projects they can open. No names are given.
- **Owner loses access to a project**: that project's work leaves the public page, embeds and later digests within 10 minutes.
- **Owner leaves, is deactivated or becomes a guest**: public access and digests stop. People with in-app access keep it, and a workspace admin can transfer ownership.
- **Ownership transfer**: the new owner may see more or less than the old one, so public access turns off and digests pause until the new owner turns them on again.
- **Editor becomes a guest**: they lose editor rights and keep viewer rights.
- **Deleted project, state, label, cycle, module or person**: the widget keeps working without the missing item and tells editors what needs attention.
- **Table with more than 50 matches**: 50 rows are shown with the full total. A public page or embed shows the total only.
- **Two editors save at once**: the second one is told the widget changed and can reload. The first change is not silently lost.
- **Monthly digest on day 29–31**: sent on the last day of shorter months.
- **Daylight-saving changes**: a skipped local time runs at the next valid time, and a repeated local time runs once.
- **Digest service interrupted**: a missed digest is sent once after recovery, and nobody receives the same scheduled digest twice.
- **One widget fails in a digest**: the digest is still sent, with that widget marked unavailable.
- **External source returns something unusable** (not JSON, no number at the path, over 1 MB, over 10 seconds, too many redirects): treated as a failed fetch.
- **Digest recipient who is both a member and typed as an external address**: receives one email.

## Requirements *(mandatory)*

### Functional Requirements

#### Dashboards and access

- **FR-001**: Workspace admins and members MUST be able to create dashboards with a name, description and icon. The creator becomes the owner. Guests MUST NOT be able to create or own one.
- **FR-002**: A dashboard MUST have one sharing level: Private (owner and editors), Specific people (plus chosen workspace members and guests) or Workspace (everyone in the workspace, including guests). New dashboards MUST be Private.
- **FR-003**: Permissions MUST follow this table, and every request MUST be checked on the server, whatever the interface shows.

| Action | Owner | Editor | Viewer (member) | Viewer (guest) | Workspace admin not on the dashboard | Public visitor |
|---|---|---|---|---|---|---|
| View contents | Yes | Yes | Yes | Yes | Only if shared with Workspace | Public page or embed |
| Personal filters, presentation mode, downloads | Yes | Yes | Yes | Yes | Only if they can view it | Chart image only |
| Duplicate | Yes | Yes | Yes | No | Only if they can view it | No |
| Edit name, description, icon, saved filters, layout, widgets | Yes | Yes | No | No | No | No |
| Test an external connection | Yes | Yes | No | No | No | No |
| Create, change, preview or send digests | Yes | Yes, subject to FR-037 | No | No | No | No |
| Copy public link or embed code | Yes | Yes | No | No | No | No |
| Manage editors, viewers and sharing level | Yes | No | No | No | Yes | No |
| Turn public access on or off, rotate the link | Yes | No | No | No | Yes | No |
| Transfer ownership, delete | Yes | No | No | No | Yes | No |

- **FR-004**: Editors MUST be active workspace admins or members. Viewers MUST be active members or guests of the same workspace. A new owner MUST be an active admin or member of it.
- **FR-005**: Workspace admins MUST be able to find every dashboard in the workspace for administration, showing name, owner, sharing level and public status. For a dashboard not shared with them, this MUST NOT show its contents.
- **FR-006**: Losing a dashboard role, a project membership or workspace membership MUST take effect in the app on the person's next request.
- **FR-007**: A dashboard a person may not view MUST be indistinguishable from one that does not exist. Any widget, digest, project, person or filter value named in a request MUST be checked to belong to that dashboard or workspace.
- **FR-008**: Widgets MUST be laid out on a 12-column grid, be movable and resizable, and be limited to 24 per dashboard.
- **FR-009**: Saved dashboard filters (date range, priority, label, assignee) MUST apply to every Plane-data widget. A viewer's own changes MUST affect only that viewer and never be saved to the dashboard.
- **FR-010**: Presentation mode MUST show the dashboard full-screen without navigation or controls and refresh every 5 minutes, with access checked at each refresh.
- **FR-011**: Duplicating MUST create a Private copy owned by the person duplicating it, with layout, saved filters and widget settings. It MUST NOT copy editors, viewers, digests, public access or saved credentials, and MUST leave out projects the person cannot open, along with filter values that exist only in them.
- **FR-012**: When the person duplicating is not the owner or an editor, the copy MUST also leave out the external metric's address, because addresses can contain access keys and viewers are never shown them.
- **FR-013**: Transferring ownership MUST turn public access off and pause digests until the new owner turns them back on.

#### Plane-data widgets

- **FR-014**: The system MUST offer Number, Bar, Line, Pie/Donut and Table widgets. Tables show up to 50 work items with chosen columns.
- **FR-015**: A widget MUST be configurable with one or more projects, a measure (work-item count, estimate points, cycle progress), a grouping (state, state group, priority, assignee, label, cycle, module, created date, completed date) and its own filters.
- **FR-016**: For every signed-in person, every widget result, table row, drill-in and download MUST include only work that person can see, as defined under Terms. This includes the restriction on project guests.
- **FR-017**: Results reused between people for speed MUST be reused only between people for whom the result would be identical. Results prepared in advance from the owner's view MUST NOT be shown to a viewer who can see less, or different, work.
- **FR-018**: The project picker MUST offer only projects the dashboard owner belongs to and in which the person editing can see at least as much as the owner. Projects already on a widget that the editor cannot open MUST be kept on save and shown without a name.
- **FR-019**: In the app, every widget menu MUST offer View as table and Download PNG, and Plane-data widgets MUST also offer Download CSV of the work items behind the chart (ID, title, state, assignee, due date), using the filters the viewer currently has applied.
- **FR-020**: Clicking a bar or slice in the app MUST open the matching filtered work-item list.
- **FR-021**: CSV files, whether downloaded or emailed, MUST neutralise values that spreadsheet programs would run as formulas, and MUST show assignees by display name, not email address.
- **FR-022**: Each widget MUST show when its data was computed. Plane data shown on a dashboard MUST be no more than 10 minutes old when loaded.
- **FR-023**: People who cannot edit a dashboard MUST NOT receive widget settings that reveal projects they cannot open or any external metric setting other than title, unit and display options.

#### External metric widget

- **FR-024**: Owners and editors MUST be able to configure a widget with an address, an optional request header (name and value), a JSON path, a unit, an optional sparkline and a refresh interval of 5, 15 or 60 minutes. Each widget MUST refresh on its own interval.
- **FR-025**: A saved header value MUST be protected at rest and MUST NOT be returned to anyone by any route, including the editor, exports, duplicates, public pages, embeds, digests, error messages and logs. The editor MUST show that a value is saved and allow replacing or removing it.
- **FR-026**: A saved header value MUST be reused for tests and fetches only while the address keeps the same scheme, host and port. Any change to those MUST require entering it again.
- **FR-027**: Addresses MUST use `http` or `https` and MUST NOT contain a username or password. They MUST meet the same destination rules as workspace webhooks when saved and again at every fetch.
- **FR-028**: Fetches MUST follow up to 5 redirects. Every redirect destination MUST be checked like the original address, the destination checked MUST be the one actually contacted, and the header MUST NOT be sent to a different scheme, host or port.
- **FR-029**: Fetches MUST stop after 10 seconds in total or 1 MB of response.
- **FR-030**: Test connection MUST follow every rule that applies to scheduled fetches, return the status and at most the first 4 KB of the response, and be limited to 10 tests per person per minute. The response MUST NOT be stored.
- **FR-031**: Private and internal destinations MUST be refused unless approved as internal sources. Internal sources MUST be available only on self-managed instances: the instance administrator sets the permitted ranges (none by default), and workspace admins add hosts or ranges within them for their workspace. Cloud workspaces MUST NOT have this setting.
- **FR-032**: Loopback, link-local and cloud metadata destinations MUST always be refused, even if they fall in a permitted range.
- **FR-033**: When a fetch fails, the widget MUST keep the last good value and show a warning. Owner and editors MUST be able to see the last status and a response excerpt with any saved header value removed. All other people MUST see only that the value is out of date and since when.

#### Digests

- **FR-034**: Owners and editors MUST be able to add up to 5 digests per dashboard, each with a schedule (daily, weekly on chosen days, monthly on a day), time, timezone, subject, workspace-member recipients and up to 20 external email addresses.
- **FR-035**: Each digest email MUST contain an image of each widget in light colours, the numbers as text, and a CSV for each Table widget. All recipients of a run MUST get the same content in the owner's view, using saved filters.
- **FR-036**: Each recipient MUST receive a separate email that does not reveal the other recipients.
- **FR-037**: Creating, changing, resuming, previewing or sending a digest MUST be allowed only to the owner, or to an editor who can currently see all the work the owner's view of the dashboard contains. Any editor MUST be able to pause or delete a digest.
- **FR-038**: "Send preview to me" MUST send only to the person asking. Send now MUST list the recipients and require confirmation. Together they MUST be limited to 10 per dashboard per hour.
- **FR-039**: Every email MUST carry an unsubscribe link that is unique to the recipient and digest, cannot be guessed, needs no login, and requires a confirming action so that automatic link scanners do not trigger it. Unsubscribing MUST persist until the recipient reverses it, even if the address is added again.
- **FR-040**: At each run, the system MUST skip members who are no longer active in the workspace, and MUST NOT send if the dashboard is deleted, the feature is off for the workspace, or the owner is no longer an active workspace admin or member.
- **FR-041**: Text written by users (names, titles, subject, sender name) MUST appear in emails as plain text and MUST NOT be able to change the email's formatting, headers or sender address.

#### Public pages and embeds

- **FR-042**: Only the owner or a workspace admin MUST be able to turn on public access, after seeing a summary of what becomes visible. Links MUST be impossible to guess, and public pages MUST ask search engines not to index them.
- **FR-043**: While public access is on, owners and editors MUST be able to copy the public link and an embed code. No embed code can be issued while it is off. An embed code MUST expire after 365 days, and the person copying it MUST be shown the expiry date.
- **FR-044**: Public pages and embeds MUST show the owner's view with saved filters, read-only. Visitors MUST NOT be able to change filters, drill in, edit or affect which work is counted.
- **FR-045**: Public pages and embeds MUST receive only the dashboard name, icon, description and layout, and each widget's title, type, display options, computed totals and time computed. Work-item titles and identifiers, table rows, comments, email addresses, internal identifiers of people, project lists, filters, external metric settings and fetch errors MUST NOT be sent.
- **FR-046**: The widget menu on public pages and embeds MUST offer only View as table (the chart's totals) and Download PNG. Work-item CSV MUST be refused there even if requested directly.
- **FR-047**: Charts grouped by assignee MUST use display names on public pages and embeds. A display name that is itself an email address MUST be replaced with a neutral label.
- **FR-048**: Turning public access off, rotating the link, deleting the dashboard, or disallowing public dashboards for the workspace or instance MUST stop the public link and every embed code issued so far within one minute. Turning access back on MUST issue a new link and MUST NOT revive old links or embed codes.
- **FR-049**: Before rotating, the person MUST be told that existing embeds will also stop and need a new code.
- **FR-050**: An embed MUST show the widgets that were on the dashboard when the code was copied and are still there. Results MUST be computed when none are ready, so a rarely visited embed still works.
- **FR-051**: While a dashboard is public, editors MUST see that it is public whenever they edit it.
- **FR-052**: Only embed pages MUST be loadable inside other sites. The app and public pages MUST NOT be. Embeds MUST work without a Plane login and ignore one if present.
- **FR-053**: Anonymous requests MUST be rate limited so that one visitor cannot slow dashboards for others, without blocking normal wiki traffic at the volume in SC-005.

#### Administration, rollout and measurement

- **FR-054**: The feature MUST be switchable per workspace. While it is off, dashboards, digests, public pages, embeds and external fetches MUST all be inactive.
- **FR-055**: Instance administrators MUST be able to turn off public dashboards and external metric widgets (both on by default). Turning external metrics off MUST stop fetches and connection tests.
- **FR-056**: Workspace admins MUST have a Dashboards settings page with the digest sender name, whether public dashboards are allowed (on by default) and, on self-managed instances, internal sources.
- **FR-057**: Dashboards MUST appear in the workspace sidebar, use the existing empty state, and be available in every language the product supports.
- **FR-058**: The system MUST record, with who and when: dashboard creation and deletion, sharing and role changes, ownership transfer, public access on, off and rotation, embed codes issued, and internal source changes. Workspace admins MUST be able to view these records.
- **FR-059**: Digest sends MUST be recorded with digest, trigger (scheduled, manual or preview), who triggered it and recipient count, without recipient addresses.
- **FR-060**: The system MUST measure dashboards created, weekly viewers, digests sent, share of dashboards that are public, embed loads, widget computation time, rate of reused results, refresh duration, and external fetch success and latency per workspace.

### Key Entities

- **Dashboard**: a named board in one workspace, with one owner, a sharing level, a layout, saved filters, public status and when it was last opened.
- **Dashboard member**: a person's role (editor or viewer) on one dashboard. One role per person.
- **Widget**: a titled tile of one type with its settings and position. External metric widgets also hold a protected credential, last good value, recent history and last error.
- **Digest**: a schedule, subject and recipient list belonging to one dashboard, with its paused or active state and last send.
- **Digest opt-out**: a recipient's lasting choice not to receive a digest.
- **Public link**: the current unguessable address of a published dashboard. It can be replaced or ended.
- **Embed code**: a read-only pass to a set of widgets on one dashboard. It expires and ends with the public access it was issued under.
- **Workspace dashboard settings**: sender name, whether public dashboards are allowed, and internal sources.
- **Dashboard audit record**: who changed sharing, ownership, public access or internal sources, and when.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A first-time user can create a dashboard with three widgets and share it with a colleague in under 5 minutes.
- **SC-002**: 95% of loads of a 12-widget dashboard show all widgets within 800 ms while 300 people open it in the same minute.
- **SC-003**: At the Monday 09:00 peak, at least 90% of widget results are served without being recomputed.
- **SC-004**: In tests covering every role, guest restriction and viewing order, no person ever receives a number, row or name derived from work they cannot see in the app, with the owner's-view snapshot in digests, public pages and embeds as the only exception.
- **SC-005**: 95% of embeds show all widgets within 300 ms at 10,000 loads per day for one dashboard.
- **SC-006**: 100% of public links and embed codes stop working within one minute of public access being turned off or rotated.
- **SC-007**: An inspection of everything sent to anonymous visitors finds no item prohibited by FR-045.
- **SC-008**: No saved credential can be recovered through any screen, response, download, email or log, and no fetch reaches an unapproved internal destination in security testing, including through redirects and changing name lookups.
- **SC-009**: 99% of scheduled digests are sent within 2 minutes of their scheduled time, with no duplicates.
- **SC-010**: Results for 20,000 active dashboards are refreshed within 5 minutes per cycle.
- **SC-011**: Within two quarters of general availability, support tickets mentioning "dashboard", "custom chart" or "report" fall by 50% from the 212 recorded over the two quarters before the PRD.

## Assumptions

### Differences from the PRD

These decisions were made without a stakeholder available. The product manager should confirm them, but planning can proceed on them.

| PRD | This specification | Reason |
|---|---|---|
| §7.2–7.3, §8.5: results are stored under a key without the viewer's access, and are prepared in advance as the owner | Results are shared only between people with identical visibility (FR-017) | Otherwise the owner's numbers would be shown to every viewer, contradicting PRD FR-11 |
| FR-11: guests are narrowed "the same" way as Analytics | Guest restrictions inside a project are applied too (FR-016) | Existing Analytics narrowing checks project membership only and is not open to guests. It does not cover projects that limit guests to their own items |
| FR-10: editors can pick any of the owner's projects | Only projects the editor can also open (FR-018) | Adding a project and sending oneself a digest would reveal work the editor has no access to |
| FR-20, FR-22: any editor can send the owner's view to anyone | The owner's view is kept, but the sender must be able to see that work themselves (FR-037) | Same reason. The complete snapshot for all recipients is unchanged |
| FR-23, flow 4: Send now is also the preview | A separate preview goes only to the person asking (FR-038) | Send now would deliver the preview to every recipient |
| FR-6: copies carry external settings and work immediately | Copies never carry the credential, and viewers' copies also omit the address (FR-011, FR-012) | A viewer could otherwise use someone else's token through their own copy |
| §10: guests can duplicate | Guests cannot (FR-003) | It would make a guest an owner, contradicting PRD FR-1 and §4 |
| FR-15, §9: the header is pre-filled and widget settings go to every reader, including public pages | The value is write-only, tied to its server, and settings go only to editors (FR-023, FR-025, FR-026, FR-045) | The token would reach viewers and anonymous visitors. Path edits still need no re-entry |
| FR-16: redirects are followed | Followed, with each step checked and the header withheld from other servers (FR-028) | A redirect could reach internal systems or leak the token. Sources that redirect to a different server and need the header there must be configured with the final address |
| FR-17: webhook checks on save | Also at every fetch (FR-027) | A name can point elsewhere after saving |
| FR-18: any workspace admin can add internal sources | Self-managed only, within ranges set by the instance administrator (FR-031, FR-032) | On Cloud, a customer could reach Plane's own network. Norrland's need is still met |
| FR-19: the tooltip shows the error to everyone | Details go to owner and editors only (FR-033) | Responses can contain internal information |
| FR-12, §9: Download CSV works wherever the widget appears | Not on public pages or embeds (FR-046) | It lists titles and assignees, contradicting the goal "share numbers, not work" |
| FR-28 to FR-30, §7.6: embed codes stay valid for 365 days regardless | They end with public access or rotation (FR-048) | Contradicts the goal that sharing can be turned off at any time |
| §7.3: refresh runs every 10 minutes | External metrics refresh on their own interval (FR-024) | A 5-minute interval cannot be met by a 10-minute cycle |

### Open questions in the PRD

- Presentation-mode playlists are left to v2.
- Digest images always use light colours.
- There is no template gallery in v1.
- The 24-widget limit is the same on all plans.

### Scope

- Out of scope for v1: custom SQL or a query language, dashboards across workspaces, Slack or Teams digests, threshold alerts and AI-generated summaries.
- Embeds are authorised by possession of the code. Restricting them to particular websites is not included in v1.
- Rate limits in FR-030 and FR-038 are starting values and can be tuned during beta.
- Date ranges and groupings use the workspace timezone. Digest schedules use the digest's own timezone.
- Estimate points count numeric estimates only. Work items without one count as zero.

### Dependencies found in the repository

- Published-project links and their unique address are reusable, but no existing public endpoint checks the "disabled" state. Dashboards must enforce it themselves.
- The webhook protections already cover private destinations and checked redirects. The existing redirect handling sends headers on to every step, so FR-028 needs additional work.
- The PRD's "existing chart renderer" for digest images was not found, and neither were the shared dashboard widget frame, a workspace activity feed or a per-workspace feature switch. Planning must treat these as new work or identify where they are supplied.
- The existing empty state and the "Dashboards" sidebar text are present and can be reused.
- Public addresses starting with `/dashboards/` and `/embed/` overlap with the public site's existing workspace/project address pattern, and neither word is currently a reserved workspace name. Planning must prevent collisions, including with existing workspaces using those names.
- Email delivery must be configured on the instance for digests to work.
- The project constitution is still an unfilled template, so it adds no constraints.
