# Feature Specification: Workspace Dashboards — Custom Dashboards, Scheduled Digests & Sharing

**Feature Branch**: `001-workspace-dashboards`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Dashboards — Custom Workspace Dashboards, Scheduled Digests & Sharing (doc rev 6, 2026-12-01, Jira epic INS-2140). Let anyone in a workspace build dashboards from widgets (numbers, bar/line/pie charts, work-item tables, external metrics), co-edit them, schedule email digests, and share them on a public page or as an embed."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build a dashboard from Plane data and view it (Priority: P1)

A workspace admin or member creates a dashboard, gives it a name, description and icon, and adds widgets from pickers: a number, a bar, line or pie/donut chart, or a table of work items. Each widget chooses projects, a measure, a grouping and filters. Widgets are arranged on a grid by dragging and resizing. When the dashboard is opened, every widget shows figures calculated for the person looking at it.

**Why this priority**: This is the core of the feature and the smallest slice that replaces the Monday spreadsheet. Everything else (sharing, digests, public pages) builds on it.

**Independent Test**: A member creates a dashboard with one widget of each Plane-data type over two projects, reloads the page, and sees the same layout and correct figures compared with the projects' work-item lists.

**Acceptance Scenarios**:

1. **Given** a workspace member with no dashboards, **When** they choose *New dashboard*, enter a name and save, **Then** the dashboard exists, they are its owner, and it appears in their dashboard list.
2. **Given** a dashboard, **When** the owner adds a bar chart with Projects = A and B, Measure = work-item count, Group by = state, Filter = priority high or above, **Then** the chart shows one bar per state with counts matching the filtered work items of A and B that the owner can see.
3. **Given** a dashboard with 24 widgets, **When** the owner tries to add another, **Then** the action is refused with a message stating the 24-widget limit.
4. **Given** a table widget, **When** it is displayed, **Then** it shows at most 50 work items with the chosen columns.
5. **Given** a dashboard with date-range, priority, label and assignee filters saved, **When** it is opened, **Then** all Plane-data widgets reflect those filters.
6. **Given** a workspace guest, **When** they look for a way to create a dashboard, **Then** none is offered and a direct attempt is refused.

---

### User Story 2 - Share with colleagues and co-edit (Priority: P2)

The owner chooses who can see the dashboard — only themselves and editors, specific people (including guests), or the whole workspace — and adds co-editors. Each person who opens the dashboard sees widgets calculated only over the projects and work items they themselves can open. Viewers can change filters for themselves, and members can duplicate the dashboard to make their own.

**Why this priority**: Dashboards are a reporting tool; their value comes from being seen by a team. Getting visibility right here is what makes it safe to share at all.

**Independent Test**: Share one dashboard with an editor, a member viewer outside one of its projects and a guest; confirm each sees only figures from work they can open and only the controls their role allows.

**Acceptance Scenarios**:

1. **Given** a dashboard over projects A and B shared with the workspace, **When** a member who belongs only to A opens it, **Then** every widget's figures exclude B's work, and nothing in the dashboard reveals B's name or contents to them.
2. **Given** the same dashboard, **When** a member of both A and B opens it a few seconds after the member from scenario 1, **Then** they see figures including B, and the A-only member still sees figures without B.
3. **Given** a guest who can see only part of a project's work, **When** they open a dashboard shared with them, **Then** counts, tables and downloads include only the work items they can open in the app.
4. **Given** a *Private* dashboard, **When** someone who is not the owner or an editor requests it, its widgets or its data by direct address, **Then** the request is refused and the dashboard does not appear in their list.
5. **Given** an editor, **When** they add or edit widgets and layout, **Then** the changes are saved; **When** they try to change sharing, editors, ownership or public access, or delete the dashboard, **Then** the action is refused.
6. **Given** an editor who belongs to project A but not B, and an owner who belongs to both, **When** the editor opens a widget's project picker, **Then** only A is offered and the editor cannot save a widget that adds B.
7. **Given** a viewer, **When** they change a dashboard filter, **Then** only their own view changes; the saved dashboard and other people's views are unaffected.
8. **Given** a member viewer, **When** they duplicate a dashboard, **Then** they own a private copy with the same widgets, without the original's editors, viewers, digests or public access, and with any external-source secret left blank.
9. **Given** a person removed as editor or viewer, or removed from the workspace, **When** they make their next request for that dashboard, **Then** it is refused.
10. **Given** an owner, **When** they (or a workspace admin) transfer ownership to another workspace admin or member, **Then** the new owner has all owner controls and the previous owner retains only what they are subsequently granted.

---

### User Story 3 - Show a number from an external system (Priority: P3)

An owner or editor adds an *External metric* widget that reads one number from a JSON web address, optionally sending one request header for sources that need a token. *Test connection* shows the response so they can pick the right path to the number. The widget refreshes on an interval and shows the last good value with a warning if the source fails.

**Why this priority**: Requested by three of four design partners, but only useful once dashboards exist, and it carries the most risk because the service contacts addresses supplied by users.

**Independent Test**: Configure an external widget against a test JSON endpoint requiring a token; confirm the value appears, refreshes on the chosen interval, degrades gracefully when the endpoint fails, and that disallowed destinations are refused.

**Acceptance Scenarios**:

1. **Given** the widget editor, **When** an editor enters a web address, a path to the number, a unit and a refresh interval of 5, 15 or 60 minutes and saves, **Then** the widget shows the number with its unit and, if enabled, a sparkline of recent values.
2. **Given** a configured source, **When** the editor chooses *Test connection*, **Then** they see the response status and at most the first 4 KB of the response body.
3. **Given** a saved widget with a header value, **When** any person (including the owner) reopens the editor, views the dashboard, duplicates it, or opens its public page or embed, **Then** the header value is never shown or returned; the editor only indicates that a value is set.
4. **Given** a saved header value, **When** an editor changes the address to a different host, **Then** they must re-enter the header value before saving or testing.
5. **Given** an address that is, resolves to, or redirects to the service's own machine, a private or link-local network, or a cloud metadata address not covered by an approved internal source, **When** it is saved, tested or refreshed, **Then** no request reaches that destination, and the user sees a "destination not allowed" message with no response content.
6. **Given** a self-managed instance whose administrator has allowed internal sources and a workspace admin who has listed `10.20.0.0/16`, **When** an editor in that workspace configures a source inside that range, **Then** it is fetched; a source in another private range, or the same address used from another workspace, is refused.
7. **Given** a source that redirects to another host, **When** it is fetched, **Then** the redirect is followed only if the new destination passes the same checks, and the configured header is not sent to the new host.
8. **Given** a source that starts failing, **When** the widget is shown, **Then** it displays the last good value with a warning badge; owners and editors see the failure status and a short response excerpt in the tooltip, while viewers and public visitors see only that the value may be out of date.

---

### User Story 4 - Send scheduled email digests (Priority: P4)

An owner or editor schedules a digest — daily, weekly on chosen days, or monthly on a day, at a time in a timezone — to workspace members and up to 20 outside email addresses. Each email carries an image of every widget, the key numbers, and a spreadsheet attachment per table widget. Every recipient gets the same report. *Send now* sends it straight away.

**Why this priority**: Reaches stakeholders who never log in, which two design partners need, but depends on dashboards and on widget rendering being in place.

**Independent Test**: Create a weekly digest to one member and one outside address, use *Send now*, and confirm both receive identical content with working per-recipient unsubscribe links.

**Acceptance Scenarios**:

1. **Given** a dashboard, **When** an editor creates a digest for "every Monday 08:00 Europe/Warsaw" with a subject and recipients, **Then** recipients receive it within 2 minutes of that local time each Monday, including across daylight-saving changes.
2. **Given** a dashboard with 5 digests, or a digest with 20 outside addresses, **When** someone tries to add one more, **Then** the action is refused with the limit stated.
3. **Given** an owner in projects A and B and a digest last saved by an editor in both, **When** it is sent, **Then** every recipient receives the same report covering A and B as the owner sees them.
4. **Given** a digest last saved by an editor who belongs to A but not B, **When** it is sent (scheduled or by *Send now*), **Then** the report covers only A, and the editor is told in the digest settings that B is left out and why.
5. **Given** a recipient, **When** they follow the unsubscribe link in their email, **Then** only that recipient stops receiving only that digest, without signing in, and the link cannot be used to affect any other recipient or digest.
6. **Given** a member recipient who has since been removed from the workspace, **When** the digest is next sent, **Then** they do not receive it.
7. **Given** an editor, **When** they use *Send now* repeatedly, **Then** sends beyond 5 per digest per hour are refused.
8. **Given** an owner who is no longer an active admin or member of the workspace, **When** a digest falls due, **Then** it is not sent and workspace admins are prompted to transfer ownership.

---

### User Story 5 - Publish a public page and embed it (Priority: P5)

The owner or a workspace admin turns on public access. This gives the dashboard a public link that anyone can open without signing in, and lets owners and editors copy an embed code for wikis such as Confluence, Notion or Google Sites. Visitors see read-only charts and totals. Public access can be turned off, or the link rotated, at any time.

**Why this priority**: High value for agencies and steering committees, but the widest exposure; it must follow the visibility rules of the earlier stories.

**Independent Test**: Turn public access on, open the link and the embed in a signed-out browser, verify only charts and totals appear, then turn it off and verify both stop working.

**Acceptance Scenarios**:

1. **Given** a dashboard, **When** the owner turns on public access, **Then** a public link exists and a signed-out visitor opening it sees the dashboard's widgets as the owner sees them with the dashboard's saved filters.
2. **Given** a public page or embed, **When** a visitor inspects everything delivered to their browser, **Then** they find no work-item titles, descriptions, comments, email addresses, project identifiers, filter definitions, external-source addresses or header values, and no editors, viewers or digest recipients.
3. **Given** a public page or embed with a table widget, **When** it is shown, **Then** it displays the row count only.
4. **Given** a public page or embed, **When** a visitor uses a widget's menu, **Then** *View as table* (chart totals only) and *Download PNG* are available, and work-item downloads, filters, drill-in and editing are neither offered nor obtainable by direct request.
5. **Given** a public page or embed, **When** a visitor supplies their own filters, widget identifiers from another dashboard, or an altered embed code, **Then** the request is refused or the extra input is ignored.
6. **Given** public access is on and an embed is live in a wiki, **When** the owner turns public access off, **Then** the public link and every embed of that dashboard stop showing data within 1 minute and show a neutral "no longer available" message.
7. **Given** public access is on, **When** the owner chooses *Rotate link*, **Then** the old link and all previously copied embed codes stop working within 1 minute and a new link and embed code are available.
8. **Given** public access is off, **When** an editor tries to copy a public link or embed code, **Then** none is issued.
9. **Given** an embed code copied 365 days ago, **When** the embedding page is loaded, **Then** the embed shows an "expired" message; a code copied more recently on the same dashboard continues to work.
10. **Given** an editor, **When** they try to turn public access on or off or rotate the link, **Then** the action is refused.

---

### User Story 6 - Present, download and drill in (Priority: P6)

Anyone who can open a dashboard in the app can show it full-screen on a wall display with automatic refresh, view any widget as a table, download a widget as an image or as a spreadsheet of the work items behind it, and click a bar or slice to open the matching work-item list.

**Why this priority**: Conveniences that complete the in-app experience (the "TV in the ops room" case) but are not needed for the first usable release.

**Independent Test**: Open a shared dashboard as a viewer, enter presentation mode, wait for a refresh, download a chart's image and spreadsheet, and click a bar.

**Acceptance Scenarios**:

1. **Given** a dashboard, **When** a viewer enters presentation mode, **Then** it fills the screen without navigation chrome and refreshes its data every 5 minutes.
2. **Given** presentation mode left running, **When** the signed-in person loses access to the dashboard, **Then** the next refresh shows no data.
3. **Given** a chart widget in the app, **When** a viewer chooses *Download CSV*, **Then** they receive the work items behind the chart that they can open — ID, title, state, assignee name and due date — and nothing from projects or work items they cannot open.
4. **Given** a chart widget in the app, **When** a viewer clicks a bar or slice, **Then** the app opens a work-item list filtered to that segment, subject to the viewer's normal permissions.
5. **Given** a work item whose title begins with a spreadsheet formula character, **When** it is downloaded or attached to a digest, **Then** it opens in a spreadsheet program as plain text.

---

### User Story 7 - Administer dashboards (Priority: P7)

Instance administrators decide whether public dashboards, external metric widgets and internal sources are available on the instance. Workspace admins decide whether public dashboards are allowed in their workspace, set the digest sender name, and (where the instance permits) list internal sources. Dashboards as a whole are released per workspace.

**Why this priority**: Needed for a controlled rollout and for customers with stricter policies, but only meaningful once the features being governed exist.

**Independent Test**: Toggle each setting and confirm the governed capability appears, disappears, and stops working for existing dashboards.

**Acceptance Scenarios**:

1. **Given** a workspace without the dashboards feature enabled, **When** any person or visitor tries to reach dashboards, digests, public pages or embeds for it, **Then** nothing is served and no digests are sent.
2. **Given** existing public dashboards, **When** an instance administrator turns off public dashboards, or a workspace admin turns them off for the workspace, **Then** existing public links and embeds stop working within 1 minute and public access cannot be turned on.
3. **Given** existing external metric widgets, **When** an instance administrator turns off external metric widgets, **Then** no further requests are made to external sources and the widgets show that the capability is disabled.
4. **Given** an instance where internal sources are not permitted, **When** a workspace admin opens dashboard settings, **Then** the internal-sources list is not offered and any stored list has no effect.
5. **Given** a workspace member who is not an admin, **When** they try to view or change workspace dashboard settings, **Then** the action is refused.
6. **Given** a workspace admin who is not on a private dashboard, **When** they open the workspace's dashboard administration, **Then** they can see that it exists and who owns it, manage its people, transfer or delete it and switch its public access, without seeing its widget data.

---

### Edge Cases

- A widget's projects are all outside the viewer's visibility: the widget shows an empty state ("no data you can access"), not an error and not zeroes that imply the projects are empty.
- A project used by a widget is archived or deleted, or the owner leaves it: the project silently drops out of that widget for everyone, including digests, public pages and embeds.
- The owner is deactivated, removed from the workspace or becomes a guest: the dashboard stays visible to its audience in the app, but digests, the public page and embeds pause until a workspace admin transfers ownership.
- A widget is edited while others are viewing: viewers see results for the new definition on their next load or refresh and never a mix of old and new results.
- An external source returns a non-JSON body, a body over 1 MB, a value at the path that is not a number, or takes longer than 10 seconds: treated as a failed fetch (last good value plus warning).
- An external source responds with content that looks like markup or script: it is shown to editors as plain text only, in *Test connection* and in tooltips.
- A workspace admin lists an internal source that covers the service's own machine, link-local or cloud metadata addresses: the entry is refused.
- A digest is scheduled for a day that does not exist in a month (for example the 31st): it is sent on the last day of that month.
- A digest has no remaining recipients after unsubscribes and removals: it is skipped and shown as having no recipients.
- A digest email would exceed common attachment limits: widget images are kept, oversized table attachments are omitted with a note in the email.
- A recipient unsubscribes and is later re-added: an outside address stays unsubscribed; a workspace member can be re-added only by themselves.
- A dashboard is deleted while public: its public link, embeds and digests stop immediately; a later dashboard never inherits the old link.
- Two editors move widgets at the same time: the last saved layout wins and neither loses widgets.
- An embed is placed on a page the dashboard owner does not control: it shows only what the public page would show.
- A dashboard that has not been opened for more than 7 days is opened: it loads correctly, possibly more slowly on the first view.

## Requirements *(mandatory)*

References in parentheses point to the PRD's own numbering (for example "PRD FR-10"). Requirements marked **[Decision]** resolve a gap or conflict in the PRD; each is explained under Assumptions.

### Functional Requirements

**Dashboards and layout**

- **FR-001**: Workspace admins and members MUST be able to create a dashboard with a name, description and emoji or icon; the creator becomes its owner. Workspace guests MUST NOT be able to create dashboards. (PRD FR-1)
- **FR-002**: The owner or a workspace admin MUST be able to transfer ownership to another active workspace admin or member of the same workspace. (PRD FR-1)
- **FR-003**: A dashboard MUST have one sharing setting: *Private* (owner and editors), *Specific people* (chosen workspace members and guests as viewers) or *Workspace* (everyone in the workspace, including guests). New dashboards are *Private*. (PRD FR-2)
- **FR-004**: The owner MUST be able to add and remove editors chosen from workspace admins and members; guests MUST NOT be editors. Workspace admins MUST also be able to manage a dashboard's editors and viewers. (PRD FR-3, §10)
- **FR-005**: Widgets MUST be placed on a 12-column grid, be draggable and resizable, and be limited to 24 per dashboard. (PRD FR-4)
- **FR-006**: Dashboards MUST support saved dashboard-level filters (date range, priority, label, assignee) that apply to all Plane-data widgets. Only the owner and editors can save them; changes by anyone else are personal and not saved to the dashboard. (PRD FR-5)
- **FR-007**: Editors MUST be able to change a dashboard's name, description, icon, layout, saved filters and widgets, and MUST NOT be able to change its sharing, people, ownership or public access, or delete it. (PRD §9, §10)
- **FR-008**: Duplicating a dashboard MUST create a *Private* copy owned by the person duplicating, containing the same widgets, layout and saved filters. The copy MUST NOT carry over editors, viewers, digests, public access, embed codes, or the secret header value of external metric widgets. **[Decision]** (PRD FR-6)
- **FR-009**: Duplicating MUST be available to anyone who can view the dashboard and is allowed to create dashboards (workspace admins and members). **[Decision]** (PRD §10)
- **FR-010**: Presentation mode MUST show the dashboard full-screen without navigation chrome and refresh its data every 5 minutes, applying the same access checks on every refresh. (PRD FR-7)

**Plane-data widgets**

- **FR-011**: The system MUST offer Number, Bar, Line, Pie/Donut and Table widgets; a Table shows up to 50 work items with chosen columns. (PRD FR-8)
- **FR-012**: Each Plane-data widget MUST have a data source built only from pickers: one or more projects; a measure (work-item count, estimate points or cycle progress); a group-by or x-axis (state, state group, priority, assignee, label, cycle, module, created date or completed date); and widget-level filters. (PRD FR-9)
- **FR-013**: The project picker MUST offer only projects that both the dashboard owner and the person editing belong to, and the system MUST refuse to save a widget that adds a project outside that set. Projects already on a widget that the editing person cannot see MUST be preserved but not named to them. **[Decision]** (PRD FR-10)
- **FR-014**: Whenever a person views a widget's figures, table rows or downloads, they MUST be calculated over the widget's projects narrowed to the projects that person currently belongs to, using the same rule workspace Analytics applies today; for guests they MUST further be limited to the work items the guest can open in those projects. (PRD FR-11)
- **FR-015**: A result calculated for one person MUST NOT be shown to another person unless both are entitled to exactly the same underlying data for that widget and are using the same filters. This applies equally to results prepared in the background ahead of time. **[Decision]** (PRD §7.2, §7.3, §8.5)
- **FR-016**: What a person receives about a dashboard MUST be limited to what their role needs: viewers MUST NOT receive names or identifiers of projects, labels, cycles, modules or people outside their own visibility. **[Decision]** (PRD §9)
- **FR-017**: In the app, every widget MUST offer *View as table*, *Download PNG* and *Download CSV*. *Download CSV* exports the work items behind the widget that the requesting person can open: ID, title, state, assignee name and due date. (PRD FR-12)
- **FR-018**: In the app, clicking a bar or slice MUST open a work-item list filtered to that segment under the person's normal permissions. Drill-in MUST NOT exist on public pages, embeds or digests. (PRD FR-13)
- **FR-019**: Downloaded and attached spreadsheets MUST present user-entered text as plain text, so that values beginning with formula characters are not executed by spreadsheet programs.

**External metric widget**

- **FR-020**: An External metric widget MUST show a single number, with an optional sparkline, read from a JSON web address. Its settings are: address, optional single request header (name and value), path to the number, unit, and refresh interval of 5, 15 or 60 minutes. (PRD FR-14)
- **FR-021**: The header value MUST be treated as a secret: stored protected, used only to contact the configured source, and never returned to any person or surface after it is saved — including the owner, the widget editor, duplicates, digests, public pages, embeds, activity records and logs. The editor MUST show only that a value is set and allow replacing or clearing it; adjusting the path to the number MUST NOT require re-entering it. **[Decision]** (PRD FR-15)
- **FR-022**: If the address is changed to a different host, the stored header value MUST be cleared unless the person re-enters it. **[Decision]**
- **FR-023**: *Test connection* MUST be available to the owner and editors only, fetch the source once using the saved or newly entered settings, and show the response status and at most the first 4 KB of the body as plain text. (PRD FR-15)
- **FR-024**: Addresses MUST use `http` or `https`. On save, on test and on every refresh, the system MUST refuse to contact the service's own machine, private, link-local, shared-address or otherwise non-public network ranges, and cloud metadata addresses, judged by where the address actually resolves at the moment of the request. Refusals MUST return no response content. **[Decision]** (PRD FR-17)
- **FR-025**: Redirects MUST be followed up to a small fixed limit (5), with every hop subject to FR-024 and FR-026; the configured header MUST NOT be sent to a different host than the one configured. **[Decision]** (PRD FR-16)
- **FR-026**: Where the instance administrator has enabled internal sources, workspace admins MUST be able to list hosts or network ranges for their workspace, and fetches from that workspace's dashboards to those destinations MUST be allowed. The list MUST have no effect on other workspaces, MUST NOT be able to include the service's own machine, link-local or cloud metadata addresses, and MUST be recorded in the workspace activity feed when changed. **[Decision]** (PRD FR-18)
- **FR-027**: Each fetch MUST be limited to 10 seconds and 1 MB of response. (PRD §7.4)
- **FR-028**: When a fetch fails, the widget MUST show its last good value with a warning badge. The failure status and a short response excerpt MUST be shown only to the owner and editors; viewers, digest recipients and public visitors see only that the value may be out of date. **[Decision]** (PRD FR-19)
- **FR-029**: The system MUST limit how often *Test connection* can be used (30 per person per hour) and MUST NOT refresh a source more often than its chosen interval. **[Decision]**

**Scheduled digests**

- **FR-030**: The owner and editors MUST be able to keep up to 5 digests per dashboard, each with a frequency (daily, weekly on chosen days, or monthly on a day), a time and timezone, a subject line, and recipients: workspace members chosen from a picker plus up to 20 outside email addresses. (PRD FR-20)
- **FR-031**: A digest email MUST contain an image of each widget, the key numbers inline, and a spreadsheet attachment for each Table widget. (PRD FR-21)
- **FR-032**: Every recipient of a digest MUST receive the same content. The content MUST be the dashboard as the owner sees it with the saved filters, narrowed to the projects that the person who last saved the digest also belongs to at the time of sending. **[Decision]** (PRD FR-22)
- **FR-033**: The digest settings MUST show, to the person saving, when their own access will leave some of the owner's projects out of the report.
- **FR-034**: *Send now* MUST send the digest immediately to its saved recipients, be available to the owner and editors, and be limited to 5 sends per digest per hour. (PRD FR-23)
- **FR-035**: Every digest email MUST include an unsubscribe link specific to that recipient and digest, usable without signing in, hard to guess, and unable to affect any other recipient or digest. Unsubscribed outside addresses MUST stay unsubscribed if re-added. (PRD FR-24)
- **FR-036**: Digests MUST NOT be sent to member recipients who are no longer active in the workspace, MUST NOT be sent while the owner is not an active admin or member of the workspace, and MUST stop when the dashboard is deleted or the dashboards feature is turned off for the workspace. **[Decision]**
- **FR-037**: Digest emails MUST be sent from the instance's configured sending address; the workspace's *Digest sender name* changes only the display name. User-entered text in emails (names, titles, subject) MUST be displayed as text only.
- **FR-038**: Scheduled digests MUST be sent within 2 minutes of their scheduled local time. (PRD §13)

**Public page and embeds**

- **FR-039**: The owner or a workspace admin MUST be able to turn public access on and off. Turning it on creates a public page at a link that is hard to guess, using the same publishing mechanism as published projects. Editors MUST NOT be able to turn it on or off. (PRD FR-25, FR-29)
- **FR-040**: While public access is on, the owner and editors MUST be able to copy the public link and an embed code; none may be issued while it is off. (PRD FR-26)
- **FR-041**: The public page and embeds MUST show widgets as the owner sees them with the dashboard's saved filters, read-only, in the same visual frame as the app, with no editing, filtering or drill-in. Visitor-supplied filters or parameters MUST NOT change which data is shown. (PRD FR-27)
- **FR-042**: Public pages and embeds MUST deliver charts and totals only. They MUST NOT deliver, by any route, work-item titles, descriptions or comments, table rows, work-item downloads, email addresses, project identifiers, widget filter definitions, external-source addresses, header names or values, fetch error details, or the dashboard's people or digest settings. Table widgets show their row count only. **[Decision]** (PRD §3, FR-27, §9)
- **FR-043**: On public pages and embeds the widget menu MUST offer only *View as table* (the chart's totals) and *Download PNG*. **[Decision]** (PRD FR-12, §10)
- **FR-044**: A public link or embed code MUST give access only to the widgets of its own dashboard (and, for an embed, only the widgets the code was issued for), and an altered or forged embed code MUST be refused.
- **FR-045**: *Rotate link* MUST issue a new public link and MUST stop the old link and all previously issued embed codes from working. **[Decision]** (PRD FR-28)
- **FR-046**: Turning public access off, deleting the dashboard, or disabling public dashboards for the workspace or the instance MUST stop the public page and every embed of the dashboard from showing data within 1 minute. **[Decision]** (PRD §3, FR-29, FR-30)
- **FR-047**: An embed code MUST remain valid for 365 days from when it was copied unless stopped earlier under FR-045 or FR-046; editors can copy a fresh code at any time while public access is on. (PRD FR-30)
- **FR-048**: The public page and embeds MUST pause, showing a neutral unavailable message, while the owner is not an active admin or member of the workspace. **[Decision]**
- **FR-049**: Only the embed view MUST be displayable inside other sites' pages; the rest of the product's framing rules are unchanged.

**Access enforcement**

- **FR-050**: Every request for a dashboard, widget, widget data, download, digest or setting MUST be checked against the permissions table below at the time of the request, so that removal from a dashboard or workspace takes effect on the person's next request. (PRD §10)
- **FR-051**: A dashboard, widget or digest MUST be reachable only within its own workspace and through its own dashboard; guessing or substituting identifiers MUST NOT give access. Requests for dashboards a person cannot view MUST be answered the same way as requests for dashboards that do not exist.
- **FR-052**: Viewers, editors and digest member-recipients MUST be active members of the dashboard's workspace when added and when served.

| Action | Owner | Editor | Viewer (member) | Viewer (guest) | Workspace admin not on the dashboard | Public visitor |
|---|---|---|---|---|---|---|
| View dashboard | ✓ | ✓ | ✓ | ✓ | ✓ if shared with Workspace | public page / embed only |
| Personal filters, presentation mode | ✓ | ✓ | ✓ | ✓ | ✓ if they can view | — |
| View as table, Download PNG | ✓ | ✓ | ✓ | ✓ | ✓ if they can view | ✓ (totals only) |
| Download CSV of work items | ✓ | ✓ | ✓ | ✓ | ✓ if they can view | — |
| Duplicate | ✓ | ✓ | ✓ | — | ✓ if they can view | — |
| Add / edit widgets, layout, saved filters | ✓ | ✓ | — | — | — | — |
| Test connection | ✓ | ✓ | — | — | — | — |
| Create / edit digests, Send now | ✓ | ✓ | — | — | — | — |
| Copy public link / embed code (while public) | ✓ | ✓ | — | — | — | — |
| Manage editors and viewers, sharing setting | ✓ | — | — | — | ✓ | — |
| Public access on / off, rotate link | ✓ | — | — | — | ✓ | — |
| Transfer ownership, delete | ✓ | — | — | — | ✓ | — |

**Rollout, administration and records**

- **FR-053**: Dashboards MUST be switchable per workspace. While off, no dashboard, digest, public page or embed of that workspace is served or sent. (PRD §11)
- **FR-054**: Instance administrators MUST be able to switch *public dashboards* (default on), *external metric widgets* (default on) and *internal sources* (default off) for the instance. Switching one off MUST stop the capability for existing dashboards, not only prevent new use. **[Decision]** (PRD §11)
- **FR-055**: Workspace admins — and only they — MUST be able to manage workspace dashboard settings: *Allow public dashboards in this workspace* (default on), *Digest sender name*, and, where the instance permits, *Internal sources*. (PRD §11)
- **FR-056**: A "Dashboards" entry MUST appear in the workspace sidebar for workspaces with the feature on, replacing the existing empty state. All new interface text MUST be available in every supported language. (PRD §11)
- **FR-057**: The workspace activity feed MUST record: dashboard created and deleted, ownership transferred, sharing and people changed, public access switched on or off, link rotated, embed code issued, digest created or changed (including recipient changes), and internal sources changed — each with who did it and when. (PRD §12)
- **FR-058**: Each digest send MUST be recorded with the digest, whether it was scheduled or manual, who triggered a manual send, and the number of recipients. (PRD §12)
- **FR-059**: The system MUST make available the adoption, performance and external-source measures listed in PRD §12 (dashboards created, weekly viewers, digests sent, share of public dashboards, embeds loaded, widget calculation time, reuse rate of prepared results, background preparation duration, fetch success and latency). These records MUST NOT contain header values or work-item content.
- **FR-060**: Recently opened dashboards (opened within the last 7 days in the app, presentation mode, public page or embed) MUST have their widget results prepared in the background about every 10 minutes so that first views in busy periods are fast, subject to FR-015. (PRD §7.3)
- **FR-061**: Widget results shown to anyone MUST be no more than 10 minutes old, and a change to a widget's definition MUST take effect on the next view. (PRD §7.2)
- **FR-062**: Public pages, embeds, unsubscribe links, *Test connection* and *Send now* MUST be protected against excessive automated use in line with the product's existing limits for unauthenticated and sensitive actions.

### Key Entities *(include if feature involves data)*

- **Dashboard**: A named board belonging to one workspace, with a description, icon, one owner, a sharing setting (private, specific people, workspace), a grid layout, saved filters, a public-access state and the time it was last opened.
- **Dashboard member**: A person attached to a dashboard as editor or viewer. Each person appears at most once per dashboard.
- **Widget**: One tile on a dashboard of type number, bar, line, pie, table or external. Holds a title, grid position, a definition (for Plane data: projects, measure, grouping, filters, columns; for external: address, header name, protected header value, path, unit, interval), a version that changes whenever the definition changes, and for external widgets the last value, recent history and last failure.
- **Widget result**: The calculated series for a widget under a given definition version, set of filters and data entitlement, with the time it was calculated. Short-lived (10 minutes).
- **Digest**: A schedule (frequency, days, time, timezone), subject, member recipients, up to 20 outside addresses, the person who last saved it, the time last sent, and per-recipient unsubscribe state.
- **Public link**: The published address of a dashboard, with an enabled/disabled state; reuses the product's existing publishing record. One per dashboard; replaced on rotation.
- **Embed code**: A time-limited (365 days) grant to show a named set of a dashboard's widgets, in a given theme, inside another site. Tied to the dashboard's current public link so it stops when that link is rotated or disabled.
- **Workspace dashboard settings**: Per-workspace list of internal sources, digest sender name, and whether public dashboards are allowed.
- **Instance dashboard settings**: Instance-wide switches for public dashboards, external metric widgets and internal sources.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A member can go from *New dashboard* to a saved dashboard with four widgets in under 5 minutes without documentation.
- **SC-002**: A 12-widget dashboard is fully displayed in under 800 ms for 95% of loads while 300 people open it within the same minute.
- **SC-003**: During the Monday 09:00 peak, at least 90% of widget views are served from already-prepared results.
- **SC-004**: Background preparation of results completes within 5 minutes for 20,000 active dashboards.
- **SC-005**: An embedded dashboard is displayed in under 300 ms for 95% of loads.
- **SC-006**: 99% of scheduled digests arrive within 2 minutes of their scheduled local time.
- **SC-007**: In testing with people of differing project membership and guest restrictions viewing the same dashboard at the same time, 100% of figures, table rows and downloads contain only work each person can open in the app; zero cross-person leaks.
- **SC-008**: Inspection of everything delivered to a signed-out visitor on public pages and embeds finds zero work-item titles, comments, email addresses, source addresses or header values.
- **SC-009**: After public access is turned off or the link is rotated, 100% of old public links and embed codes stop showing data within 1 minute.
- **SC-010**: A saved header value cannot be retrieved by any person or visitor through any screen, download, email or response, in 100% of test attempts.
- **SC-011**: 100% of attempts to make the service contact a disallowed destination — directly, through name resolution tricks, or through redirects — are refused without returning any response content.
- **SC-012**: Every action in the permissions table is allowed for the roles marked and refused for all others, verified for every cell.
- **SC-013**: Within one quarter of general availability, support tickets mentioning "dashboard", "custom chart" or "report" fall by 50% from the 212-ticket baseline, and weekly use of *Analytics → Export* by Cloud Business workspace admins falls from 38% to under 20%.
- **SC-014**: All four design partners complete their primary scenario (wall display plus Monday digest; per-client guest dashboard plus weekly digest; internal metric next to Plane charts; dashboard embedded in a wiki) during the beta.

## Assumptions

### Decisions that depart from the PRD's stated mechanism

The PRD's goals (§3) say dashboards respect project visibility, public pages share "numbers, not work", and sharing is reversible. Several mechanisms in PRD §6–§9 would not achieve those goals as written. Nobody was available to consult, so each conflict is resolved in favour of the goals with the smallest change to behaviour. Planning MUST follow the requirements above where they differ from PRD §7–§9, and these decisions should be confirmed with the PRD author (Marisol Ventura) and engineering lead (Kofi Asante).

1. **Prepared results are not shared across people with different access (FR-015).** PRD §7.2/§8.5 identify a stored result by widget, version and filters only, and §7.3 fills that store with the owner's view. A member outside a project would then be shown the owner's totals, contradicting PRD FR-11. Results are therefore reusable only between people entitled to the same data. The performance targets (SC-002, SC-003) are kept on the expectation that most viewers of a team dashboard share the same project access.
2. **Editors can only add projects they belong to (FR-013).** PRD FR-10 offers every editor all of the owner's projects. Combined with owner-rendered digests and public pages, an editor could read work from projects they are not in, and would see those projects' names. The picker is narrowed to projects common to the owner and the person editing.
3. **Digests are narrowed to what the person who saved them can also see (FR-032, FR-033).** PRD FR-22 renders digests as the owner for all recipients, and FR-23 lets an editor add themselves and *Send now*. To keep "one identical report for every recipient" without letting an editor mail themselves or outsiders data they cannot open, the report is the owner's view limited to projects the digest's last saver shares. In the PRD's own flow (owner and editor on the same projects) recipients get exactly the owner's snapshot. Sending work-item table attachments to outside addresses is kept as the PRD's deliberate choice.
4. **Header values are write-only (FR-021, FR-022).** PRD FR-15 pre-fills the header in the editor and PRD §9 returns each widget's full definition to everyone who can view, and to public pages and embeds through the same payload. That would disclose tokens to viewers, guests and the public. The convenience FR-15 wanted — adjusting the path without pasting the token again — is preserved by reusing the stored value without revealing it. Changing the host requires re-entry so a stored token cannot be redirected to another server.
5. **Duplicates do not carry the header value (FR-008).** PRD FR-6 copies external settings "exactly" so the copy works immediately. Because any viewer may duplicate and becomes owner of the copy, this would hand the token to them. The address, path, unit and interval are copied; the new owner re-enters the token.
6. **Guests cannot duplicate (FR-009).** PRD §10 lets guest viewers duplicate, while PRD FR-1 and §4 limit creating and owning dashboards to admins and members. Duplicating creates an owned dashboard, so the stricter rule applies.
7. **Destination checks go beyond "no localhost" (FR-024, FR-025).** PRD FR-17 asks for the workspace-webhook save-time check and FR-16 follows redirects; *Test connection* returns response content. Together these would let any member read from the service's internal network. The product's existing protected-fetch behaviour (checks at request time, on every redirect hop) is assumed, with the PRD's redirect support kept.
8. **Internal sources need instance-level permission (FR-026, FR-054).** PRD FR-18 lets any workspace admin allow private ranges. On the shared Cloud service that would expose the service operator's own internal network to customers, so the capability is off unless the instance administrator enables it (expected for self-managed, such as Norrland Energi; expected to stay off on Cloud). Entries can never cover the service's own machine, link-local or metadata addresses.
9. **Failure details are for owners and editors only (FR-028).** PRD FR-19 shows the response excerpt in a tooltip on the shared widget frame, which also appears on public pages.
10. **Public pages and embeds get a reduced payload and menu (FR-016, FR-042, FR-043).** PRD §9 reuses the in-app dashboard payload and exposes "the same widget actions" publicly, which includes the work-item CSV and widget definitions; PRD §3 forbids exactly that. Public surfaces receive display-ready charts and totals only; *Download CSV* is in-app only. Assignee-grouped charts may show display names but never email addresses.
11. **Turning public access off, or rotating, also stops embeds (FR-045, FR-046).** PRD §7.6 makes embed codes self-contained and valid for 365 days with nothing checked per load, so they would outlive *Public access off*, contradicting "sharing is reversible". Revocation within 1 minute takes precedence over the PRD's aim of no per-load lookup; planning should meet SC-005 with a short-lived record of each dashboard's public state rather than by skipping the check.
12. **Owner-rendered outputs pause when the owner leaves (FR-036, FR-048).** The PRD does not say what happens to digests, public pages and embeds when the owner is removed from the workspace; continuing to publish "as" a departed person is not acceptable.

### Other assumptions

- The PRD's open questions are resolved as: presentation "playlists" are out of scope for v1; digest images always use the light theme; no template gallery at GA; the 24-widget limit is the same on every plan.
- Out of scope for v1, per the PRD: custom queries or a query language, cross-workspace dashboards, chat-tool digest delivery, threshold alerts and AI-written summaries.
- "Workspace admin", "member" and "guest" are the existing workspace roles; guest visibility within a project follows the product's existing guest rules.
- A workspace admin who is not on a dashboard can administer it (FR-002, FR-004, FR-039 and deletion) from a list showing its name and owner, but sees its widgets only if they can view it.
- Rate limits not given by the PRD (*Send now* 5 per digest per hour, *Test connection* 30 per person per hour, redirect limit 5) are starting values that can be tuned.
- Sparkline history for external widgets keeps the most recent 30 values.
- Digest timing is evaluated in the digest's own timezone; members' email addresses are those on their accounts.
- Existing email delivery, the existing publishing mechanism for public pages, existing chart rendering and the existing Analytics visibility rule are reused. The existing "Dashboards" sidebar wording and empty-state text are reused.
- Only new data is introduced; no existing data needs converting.
- Release dates (Cloud beta 2027-02-15, GA 2027-03-29, self-managed 1.13) and help-centre articles are tracked outside this specification.
- The component locations, stored-result identification, embed-code format and shared payload described in PRD §7–§9 are inputs to planning, to be adjusted where the decisions above require.
