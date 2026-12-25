# Feature Specification: Workspace Dashboards — Custom Dashboards, Scheduled Digests & Sharing

**Feature Branch**: `001-workspace-dashboards`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Dashboards — Custom Workspace Dashboards, Scheduled Digests & Sharing' (doc rev 6, 2026-12-01, Jira epic INS-2140)." The PRD lets anyone in a workspace build dashboards from widgets (numbers, bar/line/pie charts, work-item tables, external metrics), co-edit them, schedule email digests, and share them on a public page or as an embed.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build a dashboard from work data (Priority: P1)

Lena, a workspace member, creates a dashboard called "EMEA Ops", adds a bar chart of work items grouped by state for two projects filtered to high priority, a number for overdue items and a table of the ten oldest open items, and arranges them on a grid.

**Why this priority**: Without a dashboard and widgets nothing else in the feature exists. On its own it already replaces the Monday spreadsheet rebuild.

**Independent Test**: A member creates a dashboard, adds one widget of each work-data type, rearranges them, reloads the page and sees the same layout and correct numbers for their projects.

**Acceptance Scenarios**:

1. **Given** a workspace admin or member, **When** they create a dashboard with a name, description and icon, **Then** it is saved, they are its owner, and it is private.
2. **Given** a workspace guest, **When** they look for a way to create a dashboard, **Then** none is offered and a direct attempt is refused.
3. **Given** a dashboard owner, **When** they add a bar chart choosing projects, a measure, a group-by and a filter, **Then** the chart shows values matching the same filter applied in the work-item list.
4. **Given** a dashboard with 24 widgets, **When** the owner tries to add another, **Then** the request is refused with a clear message.
5. **Given** a dashboard, **When** the owner drags and resizes widgets on the 12-column grid, **Then** the layout persists for everyone who opens it.
6. **Given** a chart widget in the app, **When** a person clicks a bar or slice, **Then** they land on a work-item list filtered to that segment, showing only items they are allowed to see.

---

### User Story 2 - Share inside the workspace with per-viewer visibility (Priority: P1)

Lena adds Tomasz as an editor and shares the dashboard with the workspace. Each person who opens it sees totals computed only from the work they are allowed to see. A teammate outside one project sees that project left out; a client guest sees only what a guest may see.

**Why this priority**: A dashboard only one person can open is of little value, and showing someone numbers from work they cannot open would break Plane's project visibility promise.

**Independent Test**: Share a dashboard with two people who have different project memberships and a guest; each sees different, correct totals, and none of them can obtain another person's totals by any route.

**Acceptance Scenarios**:

1. **Given** a private dashboard, **When** someone who is not its owner or editor tries to open it by its address, **Then** they are refused and learn nothing about its contents.
2. **Given** a dashboard shared with "Specific people", **When** the owner picks members and guests as viewers, **Then** only those people, the editors and the owner can open it.
3. **Given** a dashboard shared with "Workspace", **When** any active workspace admin, member or guest opens it, **Then** it opens.
4. **Given** a widget covering projects A and B, **When** a viewer who belongs only to A opens the dashboard, **Then** every number, chart, table and export reflects project A only, whether or not someone with wider access opened the dashboard moments earlier.
5. **Given** a guest viewer in a project where guests may only see work items they created, **When** they open the dashboard, **Then** counts, tables and exports include only those work items.
6. **Given** a viewer, **When** they change the dashboard filters, **Then** the change applies only to their own view and is not saved.
7. **Given** an editor, **When** they add or edit a widget, **Then** the project picker offers only projects they themselves belong to.
8. **Given** an editor, **When** they try to change sharing, editors and viewers, ownership or public access by any means, **Then** they are refused.
9. **Given** a person removed as editor or viewer, or removed from the workspace, **When** they make their next request, **Then** they no longer have that access.
10. **Given** a viewer, **When** they open the dashboard, **Then** they receive nothing about widgets beyond what is needed to display them: no names of projects they cannot open and no external-source address or credentials.

---

### User Story 3 - Present, download and duplicate (Priority: P2)

The regional team shows the dashboard on the ops-room TV in presentation mode. A viewer downloads a chart as an image and the underlying work items as a spreadsheet file. A colleague in APAC duplicates the dashboard and swaps the projects.

**Why this priority**: These are the everyday uses once a dashboard exists and is shared; they need no external systems.

**Independent Test**: Open presentation mode and confirm it refreshes unattended; download a PNG and a CSV; duplicate a dashboard and edit the copy without affecting the original.

**Acceptance Scenarios**:

1. **Given** a dashboard, **When** a person starts presentation mode, **Then** it fills the screen, hides surrounding navigation and refreshes every 5 minutes, re-checking that person's access each time.
2. **Given** a work-data widget in the app, **When** a viewer chooses *Download CSV*, **Then** they get the work items behind the widget (ID, title, state, assignee, due date) limited to items they are allowed to see.
3. **Given** a work item whose title starts with a spreadsheet formula character, **When** it is exported, **Then** the file opens in a spreadsheet as text, not as a formula.
4. **Given** a workspace member who can view a dashboard, **When** they duplicate it, **Then** they own a private copy with the same widgets and layout, without the original's editors, viewers, digests or public access.
5. **Given** a duplicated dashboard, **When** the person duplicating cannot open some of a widget's projects, **Then** those projects are not carried into the copy.
6. **Given** a dashboard with an external metric that uses a secret header, **When** someone who is not its owner or editor duplicates it, **Then** the copy's external metric has no secret and is marked as needing credentials.
7. **Given** a guest viewer, **When** they look for *Duplicate*, **Then** it is not offered and a direct attempt is refused.

---

### User Story 4 - External metric widget (Priority: P2)

Lena adds a widget that shows the on-time-delivery percentage from her company's metrics service next to the Plane charts. She enters the address, an access token header and the path to the number, tests the connection, and saves.

**Why this priority**: Three of four design partners asked for it, but dashboards deliver value without it, and it introduces outbound connections that need careful limits.

**Independent Test**: Configure an external metric against a test endpoint; the value appears and refreshes on its interval; attempts to point it at internal or local destinations are refused.

**Acceptance Scenarios**:

1. **Given** an owner or editor, **When** they configure an address, optional header, value path, unit and refresh interval (5, 15 or 60 minutes) and save, **Then** the widget shows the number and updates on that interval.
2. **Given** the widget editor, **When** the user clicks *Test connection*, **Then** they see the response status and at most the first 4 KB of the response.
3. **Given** a saved secret header value, **When** anyone reopens the widget editor or inspects anything the product sends them, **Then** the value is shown only as "saved" and is never revealed.
4. **Given** a saved secret header value, **When** an editor changes only the value path, unit or interval, **Then** they do not need to re-enter the secret.
5. **Given** a saved secret header value, **When** an editor changes the address to a different host, **Then** the stored secret is discarded and must be entered again.
6. **Given** an address that points, directly, through name lookup or through a redirect, at the local machine, a private or link-local network, or a cloud metadata service, **When** it is saved, tested or refreshed, **Then** the fetch is refused and no response content is shown.
7. **Given** a source that redirects to another host, **When** it is fetched, **Then** the redirect is followed only if the new destination passes the same checks, and the secret header is not sent to the other host.
8. **Given** a self-managed instance whose instance administrator has allowed internal sources for stated network ranges, **When** a workspace admin lists a host or range inside those ranges, **Then** external metrics in that workspace may fetch from it.
9. **Given** a failing source, **When** a person views the widget, **Then** it shows the last good value with a warning; owners and editors can see the status and response excerpt of the last attempt, and viewers see only that the source is failing.

---

### User Story 5 - Scheduled digests (Priority: P2)

Tomasz, an editor, schedules "Every Monday 08:00 Europe/Warsaw" to three regional VPs who are workspace members and to one external address. Each recipient gets an email with an image of each widget, the numbers inline and a spreadsheet file for each table.

**Why this priority**: It reaches the stakeholders who never log in, a primary ask of two design partners. It depends on dashboards and widgets existing.

**Independent Test**: Create a digest with one member and one external recipient, use *Send now*, and confirm both receive the same snapshot with working unsubscribe links.

**Acceptance Scenarios**:

1. **Given** an owner or editor, **When** they create a digest with a frequency, time, timezone, subject and recipients, **Then** it is delivered within 2 minutes of each scheduled time.
2. **Given** a dashboard with 5 digests, or a digest with 20 external addresses, **When** another is added, **Then** it is refused.
3. **Given** a digest, **When** it is sent, **Then** every recipient receives the same snapshot, and that snapshot covers only projects that both the dashboard owner and the person responsible for the digest can open at that moment.
4. **Given** a person setting up a digest, **When** they add recipients, **Then** they are told plainly that recipients will receive this data regardless of the recipients' own project access.
5. **Given** an owner or editor, **When** they click *Send now*, **Then** the digest goes to its recipients immediately, and repeated use is limited to a reasonable rate.
6. **Given** any recipient, **When** they use the unsubscribe link in their email, **Then** only they stop receiving that digest, and the link reveals nothing about other recipients or the dashboard.
7. **Given** an unsubscribed address, **When** an editor adds it to the same digest again, **Then** it still receives nothing.
8. **Given** a member recipient who has since been removed from the workspace, **When** the digest is next sent, **Then** they are skipped.
9. **Given** a digest whose responsible person is no longer the owner or an editor of the dashboard, or a dashboard whose owner is no longer an active workspace admin or member, **When** the digest comes due, **Then** it is not sent, and the owner and workspace admins can see why.

---

### User Story 6 - Public page and embeds (Priority: P3)

Lena turns on public access, copies the embed code into the Confluence "Ops Weekly" page, and turns public access off when the quarter closes.

**Why this priority**: It is the widest exposure of workspace data and the one with the most to get right, and it depends on everything above.

**Independent Test**: Turn on public access, open the public link and an embed while signed out and see charts and totals only; turn public access off and confirm both stop working within a minute.

**Acceptance Scenarios**:

1. **Given** a dashboard owner or workspace admin, **When** they turn on public access, **Then** a public page exists at a hard-to-guess address; editors and viewers cannot turn it on.
2. **Given** public access is on, **When** an owner or editor copies the public link or embed code, **Then** they get a working link and an embed snippet; when public access is off, no embed code can be obtained.
3. **Given** a public visitor, **When** they open the public page or an embed, **Then** they see read-only charts and totals as of the dashboard's saved filters, with table widgets shown as a row count.
4. **Given** a public visitor, **When** they request anything else by any means (work-item rows, spreadsheet export, widget settings, filters of their own, another dashboard's widgets), **Then** they are refused.
5. **Given** a public page or embed, **When** its content is inspected, **Then** it contains no work-item titles, comments, email addresses, project lists, external-source addresses, credentials or error details.
6. **Given** public access is turned off, the dashboard is deleted, or public dashboards are disabled for the workspace or the instance, **When** a visitor loads the public link or any previously copied embed, **Then** within 1 minute it shows only that the dashboard is not available.
7. **Given** an owner or workspace admin uses *Rotate link*, **When** a visitor loads the old public link or an embed copied before the rotation, **Then** it no longer works.
8. **Given** an embed code, **When** 365 days have passed since it was copied, **Then** it stops working until a fresh code is copied.
9. **Given** a widget removed from the dashboard, **When** an older embed is loaded, **Then** that widget is no longer shown.

---

### User Story 7 - Administration and rollout (Priority: P3)

Instance and workspace administrators decide whether public dashboards, external metrics and internal sources are allowed, set the digest sender name, and can see what has been shared.

**Why this priority**: Controls are needed before general availability but not to demonstrate the feature.

**Independent Test**: Turn each control off and confirm the matching capability, including already-published dashboards, stops working.

**Acceptance Scenarios**:

1. **Given** a workspace without the dashboards feature enabled, **When** anyone tries to use dashboards there, **Then** nothing is offered and direct attempts are refused.
2. **Given** an instance administrator turns off public dashboards or external metric widgets, **When** people use the product, **Then** the capability is unavailable everywhere, and existing public pages, embeds and external fetches stop.
3. **Given** a workspace admin, **When** they open workspace dashboard settings, **Then** they can set the digest sender name, allow or disallow public dashboards, and (where the instance allows it) manage internal sources.
4. **Given** a dashboard is created or deleted, its sharing, members, ownership or public access changes, or a digest's recipients change, **When** a workspace admin reviews activity, **Then** the event, the person and the time are recorded.

---

### Edge Cases

- A viewer belongs to none of a widget's projects: the widget shows an empty state, not an error and not someone else's numbers.
- A project in a widget is archived or deleted: it is left out of results; the widget keeps working.
- The owner leaves the workspace or becomes a guest: digests pause and the public page and embeds become unavailable until ownership is transferred to an active admin or member; the dashboard stays visible in the app to those it is shared with.
- Ownership is transferred: the new owner must be an active workspace admin or member and is notified; the previous owner keeps no rights unless added as an editor.
- An external source returns a very large, slow, non-JSON or non-numeric response: the fetch stops at the size and time limits, the widget keeps its last good value and shows a warning.
- An external source's name resolves to an allowed address when saved and a forbidden one later: the fetch is refused at fetch time.
- An editor edits a widget that already contains projects they cannot open: those projects stay as they were; the editor cannot see their names or add further ones.
- A dashboard, widget, digest or member belonging to another workspace or another dashboard is referenced in a request: it is treated as not found.
- Two editors save the same widget at once: the last save wins and both see the result on next load.
- A widget is edited: results computed for the previous configuration are never shown again.
- A digest's scheduled time falls in a daylight-saving gap or on a day that does not exist in the month (e.g. the 31st): it is sent at the next valid time, or the last day of the month.
- A dashboard name, widget title or digest subject contains markup or line breaks: it is shown as plain text everywhere, including emails and public pages.
- Public access is turned off and on again: old public links and embeds stay dead; new ones are issued.

## Requirements *(mandatory)*

### Functional Requirements

**Dashboards**

- **FR-001**: Workspace admins and members MUST be able to create a dashboard with a name, description and icon; the creator becomes its owner. Guests MUST NOT be able to create or own dashboards.
- **FR-002**: The owner or a workspace admin MUST be able to transfer ownership to another active workspace admin or member, who is notified.
- **FR-003**: A dashboard MUST have one of three sharing levels: Private (owner and editors), Specific people (chosen workspace members and guests as viewers), or Workspace (all active workspace admins, members and guests). New dashboards are Private.
- **FR-004**: The owner or a workspace admin MUST be able to add and remove editors (workspace admins and members only) and viewers. Everyone added MUST belong to the same workspace.
- **FR-005**: Editors MUST be able to change a dashboard's name, description, icon, layout, saved filters, widgets and digests, and nothing else. Sharing level, editors and viewers, ownership, public access and deletion MUST be reserved to the owner and workspace admins, whichever route a change arrives by.
- **FR-006**: Dashboards MUST lay widgets out on a 12-column grid, draggable and resizable, with at most 24 widgets per dashboard.
- **FR-007**: Dashboards MUST offer filters (date range, priority, label, assignee) applied to all work-data widgets. Owners and editors can save defaults; any other person's changes apply to their own view only.
- **FR-008**: Workspace admins and members who can view a dashboard MUST be able to duplicate it. The copy is private and owned by them, carries widgets, layout and saved filters, and MUST NOT carry editors, viewers, digests, public access, projects the person cannot open, or (unless they are the original's owner or an editor) external-metric secrets.
- **FR-009**: Presentation mode MUST show a dashboard full-screen without surrounding navigation and refresh it every 5 minutes under the presenting person's current access.
- **FR-010**: Every permission in this specification MUST be evaluated against the person's current workspace role, project memberships and dashboard role at the time of each request; removal takes effect on the next request.
- **FR-011**: Workspace admins who are not on a dashboard MUST be able to see that it exists (name, owner, sharing and public state) in order to manage it, and MUST NOT see its widgets or data unless it is shared with them.

**Work-data widgets**

- **FR-012**: The system MUST offer Number, Bar, Line, Pie/Donut and Table widgets; Table shows up to 50 work items with chosen columns.
- **FR-013**: Each work-data widget MUST have a data source: one or more projects in the workspace, a measure (work-item count, estimate points, cycle progress), a grouping (state, state group, priority, assignee, label, cycle, module, created date, completed date) and widget-level filters, all chosen from pickers.
- **FR-014**: When a person adds or edits a widget, the project picker MUST offer only projects that person belongs to, and saving MUST refuse any newly added project they do not belong to. Projects already on the widget that they cannot open are kept unchanged and not named to them.
- **FR-015**: In the app, every result for a work-data widget (numbers, series, table rows, exports, drill-in lists) MUST be limited to the widget's projects that the requesting person currently belongs to, and, for guests, to the work items a guest may see in each project. This is the same rule workspace Analytics and work-item lists follow.
- **FR-016**: Any reuse of previously computed results MUST NOT weaken FR-015: a person MUST never be shown results computed for a different set of visible work than their own. Results prepared in the background for the owner's view MUST NOT be shown to other people in the app unless their visible work for that widget is identical.
- **FR-017**: Every widget MUST offer *View as table*, *Download PNG* and, in the app only, *Download CSV*. The CSV lists the work items behind the widget (ID, title, state, assignee, due date) under FR-015, with values written so spreadsheet programs do not treat them as formulas.
- **FR-018**: In the app, clicking a bar or slice MUST open a work-item list filtered to that segment.
- **FR-019**: What a person receives about a widget MUST depend on their role: owners and editors get its settings (except secrets, FR-023); viewers get only what is needed to display it.

**External metric widgets**

- **FR-020**: Owners and editors MUST be able to add an External metric widget showing one number, with optional trend line, read from a web address that returns structured data. Settings: address, optional single request header (name and value), a path selecting the number, a unit, and a refresh interval of 5, 15 or 60 minutes.
- **FR-021**: The system MUST refresh each external metric on its interval, keep a short history for the trend line, and on failure keep showing the last good value with a warning.
- **FR-022**: *Test connection* MUST be available to owners and editors only, fetch the address once under the same rules as a scheduled refresh, and show the response status and at most the first 4 KB of the response.
- **FR-023**: A saved header value MUST be treated as a secret: stored protected, never sent back to any person or included in any page, export, email, log or activity record, and shown in the editor only as "saved". Editors can change other settings without re-entering it.
- **FR-024**: Changing the address to a different host MUST discard the saved header value, so that a secret can never be redirected to a destination it was not entered for.
- **FR-025**: Addresses MUST use web protocols only. Every fetch (on save, on test, on each refresh, and on each redirect step) MUST be refused when the destination is, or resolves to, the local machine, a private, link-local or otherwise non-public network address, or a cloud metadata service. The check MUST apply to the address actually connected to. This matches the rule workspace webhooks follow.
- **FR-026**: Fetches MUST follow redirects up to a small fixed limit, MUST apply FR-025 to each step, and MUST NOT send the secret header to a different host than the one configured.
- **FR-027**: Fetches MUST be limited to 10 seconds and 1 MB of response; the value path MUST only select a value and never execute anything.
- **FR-028**: Internal sources: where the instance administrator has enabled internal sources and stated the permitted network ranges (off by default; not available on Plane Cloud), workspace admins MUST be able to list hosts or ranges within those permitted ranges, and fetches by that workspace's dashboards to listed destinations are exempt from the private-network part of FR-025. The local machine, link-local addresses and cloud metadata services MUST never be permitted.
- **FR-029**: The status and response excerpt of the last failed fetch MUST be visible to the dashboard's owner and editors only. Viewers, digest recipients and public visitors see at most a generic warning.
- **FR-030**: *Test connection* and manual refreshes MUST be rate limited per person and per workspace.

**Scheduled digests**

- **FR-031**: Owners and editors MUST be able to create up to 5 digests per dashboard, each with a frequency (daily, weekly on chosen days, monthly on a day), time, timezone, subject, and recipients: active workspace users chosen from a picker plus up to 20 valid external email addresses.
- **FR-032**: A digest email MUST contain an image of each widget, the numbers inline, and a CSV file for each Table widget, using the dashboard's saved filters.
- **FR-033**: Every recipient of a digest MUST receive the same snapshot. The snapshot MUST be computed with the dashboard owner's current access, further limited to projects that the digest's responsible person (whoever created or last changed it) can currently open, so nobody can send out work they cannot see themselves.
- **FR-034**: The digest setup screen MUST state that recipients receive the snapshot regardless of their own project access, and MUST list the external addresses for confirmation.
- **FR-035**: A digest MUST NOT be sent while its responsible person is not the owner or an editor of the dashboard, or while the owner is not an active workspace admin or member. The paused state and reason MUST be visible to the owner, editors and workspace admins; an owner or editor resumes it by confirming it, becoming its responsible person.
- **FR-036**: *Send now* MUST send the digest immediately to its current recipients and MUST be rate limited per digest.
- **FR-037**: Each email MUST carry an unsubscribe link that is unique to that recipient and digest, cannot be guessed, stops only that recipient's deliveries, and reveals nothing else. An unsubscribed address stays unsubscribed from that digest even if added again.
- **FR-038**: Member recipients who are no longer active in the workspace MUST be skipped.
- **FR-039**: Digests MUST be sent within 2 minutes of their scheduled time in the digest's timezone, and each send MUST be recorded with the digest, trigger (scheduled or manual) and recipient count.
- **FR-040**: Emails MUST show the workspace's digest sender name, and all user-entered text in them MUST be treated as plain text.

**Public page and embeds**

- **FR-041**: Only the owner or a workspace admin MUST be able to turn public access on or off or rotate the link, and only when public dashboards are allowed for both the instance and the workspace. Turning it on creates a public page at a hard-to-guess address, using the same publishing mechanism as published projects.
- **FR-042**: While public access is on, owners and editors MUST be able to copy the public link and an embed code. Embed codes MUST NOT be obtainable while public access is off.
- **FR-043**: Public pages and embeds MUST be read-only and show widgets computed with the owner's current access and the dashboard's saved filters. Visitors MUST NOT be able to supply filters or any other input that changes what is computed.
- **FR-044**: Public pages and embeds MUST expose only aggregated values (numbers, chart series and their labels, row counts for Table widgets), widget titles, layout, units and the dashboard's name and icon. They MUST NOT expose, in what is displayed or in anything sent to the visitor: work-item rows, titles or comments; CSV export; email addresses or other contact details; widget settings such as project lists, filters, external-source addresses, header names or values; or error details. This MUST hold for every request a visitor can make, not only for what the page displays.
- **FR-045**: On public pages and embeds the widget menu MUST offer only *View as table* (of the aggregated series) and *Download PNG*; there is no editing, filtering, drill-in or CSV.
- **FR-046**: A public link or embed MUST give access only to widgets currently on its own dashboard.
- **FR-047**: Turning public access off, deleting the dashboard, disabling public dashboards for the workspace or instance, or the owner ceasing to be an active workspace admin or member MUST make the public page and every embed code issued for that dashboard unavailable within 1 minute.
- **FR-048**: *Rotate link* MUST issue a new public address and invalidate the old address and all embed codes issued before the rotation. Turning public access off and on again has the same effect.
- **FR-049**: Embed codes MUST be impossible to forge or alter, valid for one dashboard only, and expire 365 days after they are issued.
- **FR-050**: Public pages and embeds MUST work without sign-in, MUST NOT use or reveal a visitor's Plane session, and MUST be rate limited so they cannot be used to overload the service.

**Administration, rollout and records**

- **FR-051**: Dashboards MUST be controlled by a per-workspace feature switch; when off, no dashboard capability is reachable in that workspace.
- **FR-052**: Instance administrators MUST have settings for *Enable public dashboards* (default on), *Enable external metric widgets* (default on) and *Allow internal sources* with permitted ranges (default off). Turning a setting off MUST stop the capability for existing dashboards too.
- **FR-053**: Workspace admins MUST have settings for *Digest sender name*, *Allow public dashboards in this workspace* (default on) and, where permitted, *Internal sources*.
- **FR-054**: The system MUST record, with person and time: dashboard created, deleted, duplicated; sharing level, editors, viewers or ownership changed; public access turned on, off or rotated; embed code issued; digest created, changed (including recipients) or deleted; internal sources changed. Records about a dashboard MUST be visible only to people who can see that dashboard and to workspace admins.
- **FR-055**: The system MUST measure adoption (dashboards created, weekly viewers, digests sent, share of dashboards public, embed loads), speed (widget computation time, share of loads served from prepared results, background refresh duration) and external-source health (success rate and latency per workspace). Measurements and logs MUST NOT contain secrets, embed codes or unsubscribe links.
- **FR-056**: A "Dashboards" entry MUST appear in the workspace sidebar when the feature is on, replacing the existing empty state.
- **FR-057**: The system MUST keep recently opened dashboards (opened in the app, presentation mode, public page or embed in the last 7 days) prepared in the background so that they open quickly, subject to FR-016.

### Key Entities *(include if feature involves data)*

- **Dashboard**: A named board in one workspace with a description, icon, owner, sharing level, grid layout, saved filter defaults, public-access state and last-opened time.
- **Dashboard member**: A workspace user attached to a dashboard as editor or viewer; one role per person per dashboard.
- **Widget**: An item on a dashboard with a type (number, bar, line, pie, table, external), title, position and settings. Work-data settings: projects, measure, grouping, filters, columns. External settings: address, header name, secret header value, value path, unit, refresh interval, plus last value, history and last error.
- **Digest**: A schedule (frequency, days, time, timezone), subject, member recipients, up to 20 external addresses, responsible person, unsubscribed recipients, paused state and last-sent time, belonging to one dashboard.
- **Public link**: The hard-to-guess address under which a dashboard is published, with an enabled/disabled state; reuses the existing publishing record used for projects.
- **Embed code**: A time-limited credential for one dashboard that lets a web page display it without sign-in; tied to the dashboard's current public link.
- **Workspace dashboard settings**: Digest sender name, whether public dashboards are allowed, and the list of internal sources.
- **Instance dashboard settings**: Whether public dashboards, external metrics and internal sources are enabled, and the permitted internal ranges.
- **Activity record**: Who did what to which dashboard and when (FR-054).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A member can create a dashboard with four widgets and share it with a colleague in under 5 minutes without help.
- **SC-002**: A 12-widget dashboard opens in under 800 ms for 95% of loads while 300 people open it in the same minute.
- **SC-003**: During the Monday 09:00 peak, at least 90% of widget loads are served from already prepared results.
- **SC-004**: Background preparation of all recently opened dashboards completes within 5 minutes with 20,000 active dashboards.
- **SC-005**: An embedded dashboard displays in under 300 ms for 95% of loads.
- **SC-006**: 99% of digests arrive in the sending queue within 2 minutes of their scheduled time.
- **SC-007**: In testing with people of differing project access, including guests, 100% of in-app numbers, tables and exports match what each person could count by hand from the work they can open; zero cases show work they cannot open.
- **SC-008**: In testing, 0 public page or embed responses contain work-item titles, comments, email addresses, widget settings or credentials.
- **SC-009**: After public access is turned off or a link is rotated, 100% of old public links and embed codes stop working within 1 minute.
- **SC-010**: In testing, 100% of attempts to fetch local, private, link-local or metadata destinations (directly, by name or by redirect) are refused outside explicitly permitted internal sources, and a saved secret is never retrievable by any person.
- **SC-011**: Within two quarters of general availability, support tickets mentioning "dashboard", "custom chart" or "report" fall by 50% from the 212 baseline, and weekly use of Analytics export by Cloud Business workspace admins falls from 38%.
- **SC-012**: At the end of beta, all four design partners have at least one dashboard in weekly use for their stated primary need.

## Assumptions

**Decisions where this specification departs from, or tightens, the PRD.** Each was made because the PRD text, taken literally, conflicts with the PRD's own goals ("dashboards respect Plane's project visibility", "public pages share numbers, not work", "sharing is reversible") or would expose secrets or internal networks. Nobody was available to confirm them; they should be reviewed by the PM and eng lead before planning is finalised.

- **Reused results are per visible-work scope (PRD §7.2, §7.3, §8.5).** The PRD describes one shared result per widget and filter set, refreshed as the owner. That would show every viewer the owner's (or the first opener's) numbers and defeat per-viewer narrowing. FR-016 requires that reuse never crosses differing visibility. People with the same visible projects still share results, so the all-hands speed target remains reachable.
- **Project picker shows the editing person's projects (PRD FR-10).** Offering editors the owner's project list would reveal project names and let editors chart, then email or publish, work they cannot open. FR-014 limits each person to their own projects.
- **Guest visibility goes beyond project membership (PRD FR-11).** The Analytics narrowing checks project membership only; Plane elsewhere limits guests to work items they created unless the project lets guests view everything. FR-015 applies that rule, which matters because exports list work-item titles.
- **Guests cannot duplicate (PRD §4, §10).** A copy is owned by the person duplicating, and only admins and members may own dashboards (PRD FR-1).
- **Duplicates do not carry everything (PRD FR-6).** Secrets are copied only for the original's owner and editors, and projects the person cannot open are dropped; otherwise any viewer could gain use of another person's access token or widen their reach by copying.
- **Secret header values are never shown again (PRD FR-15, §9).** The PRD has the editor pre-fill the header and one shared payload serve the app, public page and embeds, which would hand the token to every viewer and public visitor. FR-019, FR-023 and FR-044 replace this with role-specific content and a "saved" indicator; FR-024 covers the address-change case.
- **Fetch destinations are checked at connection time, on every hop, including Test connection (PRD FR-15 to FR-17, §7.4).** The existing webhook rule in this product already refuses private and local addresses, not only `localhost`; this specification follows the existing behaviour and extends it to redirects and name resolution.
- **Internal sources are bounded by the instance administrator and unavailable on Cloud (PRD FR-18, §11).** Letting any workspace admin exempt arbitrary ranges would let a Cloud workspace reach Plane's own internal network. Norrland's case (self-managed, `10.20.0.0/16`) is still met.
- **Fetch error details are for owners and editors only (PRD FR-19).** Response excerpts from a customer's systems can contain sensitive content.
- **Editors cannot change sharing through general dashboard updates (PRD §9 vs §10).** The endpoint table allows editors to update a dashboard; the permission table reserves sharing, members, ownership and public access. FR-005 follows the permission table.
- **Digests are limited to what the responsible person can open (PRD FR-22, FR-23).** Every recipient still gets one identical report as the PRD intends. Without the limit, an editor could mail themselves the owner's full view. Where the editor and owner share the projects (the PRD's Halcyon example) the result is the same as the PRD's.
- **Public pages and embeds expose no export or work-item data on any request (PRD FR-12, FR-27, §9).** The PRD makes the widget menu, including CSV, available wherever the widget appears and mirrors all widget actions publicly, which contradicts "numbers, not work". FR-044 and FR-045 resolve this in favour of the stated goal.
- **Embeds are revocable (PRD FR-29, FR-30, §7.6).** As described, an embed code would keep working for up to a year after public access is turned off, a link rotated or a dashboard deleted. FR-047 and FR-048 require revocation within 1 minute. How this is reconciled with the embed speed target is a planning matter; a brief delay is accepted for that reason.
- **Rotate link also invalidates embed codes.** The PRD mentions only the public link; rotation is the owner's remedy for a leaked link or code, so it covers both.
- **Chart labels for people on public pages are display names only.** Grouping by assignee is an owner's choice; email addresses and avatars are never included.
- **Workspace admins can see that a dashboard exists (FR-011)**, since the PRD lets them manage dashboards they are not on.
- **Unsubscribed addresses stay unsubscribed (FR-037)** and *Send now*, *Test connection* and public loads are rate limited; exact limits are set in planning.

**Other assumptions**

- PRD open questions are resolved as: presentation-mode playlists are out of scope for v1; digest images always use the light theme; no template gallery at general availability; the 24-widget limit is the same on all plans.
- Out of scope for v1, per the PRD: custom queries, cross-workspace dashboards, digest delivery to chat tools, threshold alerts, AI summaries.
- Member digest recipients may be any active workspace user, including guests.
- The existing workspace roles, project membership rules, publishing mechanism, email delivery, activity feed and chart rendering are reused.
- Only new data is introduced; no existing data needs converting.
- Rollout dates (Cloud beta 2027-02-15, general availability 2027-03-29, self-managed 1.13) and help-center articles are tracked outside this specification.
- The project constitution (`.specify/memory/constitution.md`) is still an unfilled template, so no constitution constraints were applied.
