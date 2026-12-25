# Feature Specification: Workspace Dashboards (Custom Dashboards, Scheduled Digests & Sharing)

**Feature Branch**: `001-workspace-dashboards` (no branch created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Dashboards — Custom Workspace Dashboards, Scheduled Digests & Sharing' (Jira epic INS-2140, doc rev 6)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build a dashboard from project widgets and see it respect project visibility (Priority: P1)

A workspace member (for example, a regional ops lead) creates a named dashboard and adds Plane-data widgets to it: Number, Bar, Line, Pie/Donut and Table. Each widget reads work items from one or more of the dashboard's projects, can be grouped by a field such as state or assignee, and can be narrowed with widget-level filters. Dashboard-level filters (date range, priority, label, assignee) apply to every Plane-data widget. When someone opens the dashboard, each widget is computed only over the projects that person can open, so a teammate who is not in a project does not see that project's work counted in the totals.

**Why this priority**: This is the core value of the feature. Without a dashboard that can be built and that respects project visibility, none of the other stories (sharing, digests, public pages) have anything to show. It also replaces the spreadsheets that leads rebuild every Monday.

**Independent Test**: Create a dashboard as a member, add a Bar chart over two projects and a Number widget, then open it as (a) a member of both projects and (b) a member of only one of them. Confirm that the totals differ exactly by the work in the project the second person cannot open. Confirm that dashboard-level filters change every Plane-data widget at once and that a viewer's own filter changes do not persist to the dashboard for other people.

**Acceptance Scenarios**:

1. **Given** a workspace member, **When** they create a dashboard with a name, description and icon, **Then** they become its owner and it appears in their dashboard list.
2. **Given** a dashboard with a Bar chart over projects A and B grouped by state, **When** the owner opens it, **Then** the chart shows work items from both projects grouped by state.
3. **Given** the same dashboard, **When** a viewer who is a member of A but not B opens it, **Then** the chart counts only work items from project A and the viewer cannot see project B's work.
4. **Given** a dashboard with a Number, a Table and a Line widget, **When** the owner applies a priority filter at dashboard level, **Then** all three Plane-data widgets update to reflect the filter.
5. **Given** a viewer who changes a filter on a dashboard, **When** another person opens the same dashboard, **Then** the other person sees the dashboard's saved filters, not the viewer's changes.
6. **Given** a Table widget configured with chosen columns and a limit, **When** it is viewed, **Then** it shows at most 50 work items with only the chosen columns.
7. **Given** a bar or pie slice in the app, **When** the user clicks it, **Then** they land on a filtered work-item list in the app that matches the slice.

---

### User Story 2 - Share a dashboard and invite co-editors (Priority: P1)

The owner decides who can see the dashboard (Private, Specific people, or Workspace-wide, including guests) and adds co-editors from workspace admins and members. Editors can build and change widgets and layout, and set up digests. Ownership can be transferred to another eligible person by the owner or a workspace admin. Guests (such as an agency's client) can open a dashboard shared with them without taking a paid seat and see only the projects they belong to.

**Why this priority**: Co-editing and sharing inside the workspace are needed before a dashboard is useful to a team, and guest access is what lets agencies serve clients from Plane at all. It is required for the first beta.

**Independent Test**: As the owner, set access to Specific people with one member and one guest, add one editor, then check each person's ability to view, edit and manage sharing. Change access to Private and confirm the guest and the non-listed member lose access on their next request.

**Acceptance Scenarios**:

1. **Given** a dashboard set to Private, **When** a workspace member who is neither owner nor editor opens it, **Then** they cannot see it.
2. **Given** a dashboard set to Specific people with a guest listed, **When** the guest opens the dashboard, **Then** they see it, and they see only widget data from projects they belong to.
3. **Given** a dashboard set to Workspace, **When** any workspace guest opens it, **Then** the guest can view it without needing a seat.
4. **Given** an editor, **When** they add, edit, reorder or delete a widget, **Then** the change is saved and visible to others.
5. **Given** a viewer, **When** they attempt to add or edit a widget, **Then** the action is refused and nothing changes.
6. **Given** the owner transfers ownership to an eligible member, **When** the transfer completes, **Then** the new person is the owner and the previous owner becomes an editor.
7. **Given** a person removed as editor or viewer, or removed from the workspace, **When** they make their next request, **Then** access is denied.

---

### User Story 3 - Show an external metric next to Plane charts (Priority: P2)

An owner or editor adds an External metric widget that shows one number read from another system's JSON endpoint (for example, a Grafana uptime number or a metrics gateway value). They enter the URL, an optional request header for tokens, the path to the number inside the response, a unit and a refresh interval. Before saving, they use Test connection to see the HTTP status and the start of the response body, and adjust the path without re-entering the token. If a later fetch fails, the widget keeps showing its last good value with a warning badge that explains the error.

**Why this priority**: Three of four design partners asked for this. It is differentiating, but the dashboard works without it, so it follows the core build and sharing stories.

**Independent Test**: Configure an external widget against a test JSON endpoint that requires a header. Confirm Test connection returns the status and body excerpt, that the value shows after save, and that after making the endpoint fail the widget shows the last good value with a badge whose tooltip gives the status and body excerpt of the failure.

**Acceptance Scenarios**:

1. **Given** a JSON endpoint behind a redirect, **When** the widget fetches it, **Then** the fetch follows the redirect and shows the number at the configured path.
2. **Given** the editor is adjusting the path, **When** they press Test connection, **Then** they see the HTTP status and up to the first 4 KB of the response body, and the header they entered earlier is still filled in.
3. **Given** a URL that points to localhost, **When** the owner tries to save it, **Then** the save is refused with a clear message, as it is for webhook URLs.
4. **Given** a private-network address listed in the workspace's Internal sources, **When** the widget fetches it, **Then** the fetch is allowed.
5. **Given** an address not listed in Internal sources that resolves to a private network, **When** the widget fetches it, **Then** the fetch is refused.
6. **Given** a fetch that fails after a previous success, **When** a viewer looks at the widget, **Then** they see the last good value with a warning badge, and the tooltip shows the status and response excerpt from the last attempt.
7. **Given** a viewer (in-app, on the public page or in an embed), **When** they look at the widget or its configuration, **Then** the header name and value are never shown to them.

---

### User Story 4 - Receive a scheduled digest by email, including people outside Plane (Priority: P2)

An owner or editor sets up up to five digests for a dashboard. Each digest has a frequency (daily, weekly on chosen days or monthly on a day), a time and time zone, a subject and recipients: workspace members picked from a list plus up to 20 external email addresses. At the scheduled time each recipient receives an email with a picture of each widget, the numbers in the text, and a CSV attachment for each Table widget. Editors can press Send now to deliver it immediately, and can add themselves as a recipient to preview it. Every recipient has an unsubscribe link.

**Why this priority**: Digests are how leads and executives who do not log in receive status (Halcyon's regional VPs, Kestrel & Finch's client marketing directors). They rely on the dashboard and sharing stories being in place.

**Independent Test**: Create a digest scheduled one minute ahead with one member and one external address, wait for delivery, and confirm both receive an email with the expected widget pictures and numbers and a CSV for the Table widget. Press Send now and confirm it is delivered at once. Use an unsubscribe link and confirm that recipient no longer receives that digest, while the other recipient still does.

**Acceptance Scenarios**:

1. **Given** a digest set to weekly on Monday at 08:00 in Europe/Warsaw, **When** that time arrives, **Then** each recipient receives the email within 2 minutes of the scheduled time.
2. **Given** an external recipient with no Plane account, **When** the digest is delivered, **Then** they receive it at their email address without needing to sign in.
3. **Given** a digest with a Table widget, **When** it is delivered, **Then** the email carries a CSV attachment listing the work items behind that Table.
4. **Given** a digest whose owner can see projects A and B and whose external recipient cannot, **When** it is delivered, **Then** every recipient receives the same complete snapshot the owner sees, as the PRD requires for status reports (see Assumptions for the risk this creates).
5. **Given** a digest with 20 external addresses already, **When** an editor tries to add a 21st, **Then** the addition is refused.
6. **Given** a dashboard that already has five digests, **When** an editor tries to add a sixth, **Then** the addition is refused.
7. **Given** Send now is pressed, **When** the send completes, **Then** every recipient receives the digest and the send is recorded with its trigger (scheduled or manual) and recipient count.
8. **Given** a recipient who clicks their unsubscribe link, **When** the next digest is due, **Then** that recipient is no longer sent this digest and the other recipients are unaffected.

---

### User Story 5 - Publish a dashboard on a public page or embed it in a wiki (Priority: P2)

The owner or a workspace admin turns on Public access. This creates a public, read-only page and an embed code that can be pasted into wiki pages (Confluence, Notion, Google Sites). The page and embed show charts and totals only: no work-item titles, comments or people's contact details. The owner or workspace admin can rotate the link so the old one stops working, and can turn Public access off at any time, which immediately stops the page and all embeds from working. Embed codes stay valid for 365 days so a wiki page does not break mid-quarter.

**Why this priority**: Brightwater's steering committee and executive audiences depend on it, and agencies share numbers with clients. It has a sensitive data boundary, so it is delivered after the in-app rules are settled.

**Independent Test**: Turn on Public access, open the public page in a logged-out browser and load the embed code in a test page. Confirm the charts render, the numbers match the owner's view, and no work-item titles, comments or contact details appear. Rotate the link and confirm the old link fails. Turn off Public access and confirm both the page and the embed stop working.

**Acceptance Scenarios**:

1. **Given** a dashboard with Public access on, **When** an anonymous visitor opens the public link, **Then** they see the read-only charts and totals with no sign-in.
2. **Given** a public or embedded view, **When** a Table widget is shown, **Then** it shows the number of rows and no work-item rows.
3. **Given** a public or embedded view, **When** a visitor looks for export, drill-in or edit actions, **Then** none are offered, and no work-item export is available to them.
4. **Given** Public access turned on, **When** an editor copies the embed code, **Then** the embed code loads the dashboard in an iframe.
5. **Given** a rotated link, **When** someone opens the old link, **Then** it no longer works and the new link works.
6. **Given** Public access turned off, **When** anyone opens the public page or an embed made earlier, **Then** they get a "not available" response and nothing is shown.
7. **Given** an embed code minted 365 days earlier, **When** it is loaded, **Then** it no longer works and the editor can copy a fresh code.
8. **Given** a workspace where Allow public dashboards is off, **When** an owner or workspace admin tries to turn on Public access, **Then** the option is unavailable with an explanation.

---

### User Story 6 - Duplicate a dashboard and present it on a screen (Priority: P3)

A viewer duplicates a dashboard (for example, "EMEA Ops" to "APAC Ops") and gets their own copy with all widgets, including external metric settings, so they only change the projects or other details that differ. Anyone who can view a dashboard can switch it to presentation mode: full screen, chrome hidden, and refreshed every 5 minutes, for use on a TV in an operations room.

**Why this priority**: Both save time and expand reach, but they are conveniences over the core dashboard, digests and sharing.

**Independent Test**: Duplicate a dashboard with an external metric widget and confirm the copy has the same widgets and settings, is owned by the person who duplicated it, and does not carry over digests, public access or editors. Open presentation mode and confirm it fills the screen and refreshes every 5 minutes.

**Acceptance Scenarios**:

1. **Given** a viewer who can see a dashboard, **When** they duplicate it, **Then** the copy is owned by them, carries every widget exactly as configured, and does not carry over digests, public access, or other people's editor and viewer roles.
2. **Given** a duplicated external metric widget, **When** the copy is created, **Then** the header value is retained for the new owner's editors without being shown to viewers.
3. **Given** a dashboard open in presentation mode, **When** 5 minutes pass, **Then** the data refreshes automatically without the viewer doing anything.
4. **Given** presentation mode, **When** it is open, **Then** navigation and editing controls are hidden.

---

### Edge Cases

- A widget's project is archived or the owner leaves the project: the widget shows a notice for that project and the other projects still compute.
- The dashboard owner loses access to a project or leaves the workspace: widgets are still computed under the owner's rights until ownership is transferred; when the owner is removed from the workspace, ownership passes to the workspace admin who processed the removal (see Assumptions).
- A widget is edited while others are viewing it: viewers see the newly saved configuration after their next refresh, and no stale results from the old configuration appear after that.
- An external endpoint returns a non-JSON body, a body over 1 MB, or no value at the JSON path: the widget keeps its last good value and shows a warning badge with a clear reason; the 1 MB limit is enforced on the response.
- An external endpoint redirects to an address that is not allowed (for example, an unlisted private address or a link-local address): the redirect is refused and the failure is shown in the badge.
- An external endpoint takes longer than 10 seconds: the attempt fails with a timeout reason.
- A digest's scheduled time falls in a daylight-saving change: the digest is sent once at the local time as close as possible to the scheduled time and not twice.
- A recipient's email bounces: the digest is still sent to others; the bounce is recorded against the digest for the owner to see.
- A large dashboard opened at the same moment by hundreds of people: after the first load, everyone else gets results without waiting for fresh computation for up to 10 minutes.
- An owner turns Public access off while a viewer has the page open: the next refresh shows the "not available" state.
- A dashboard owner is removed from the workspace before any transfer: see Assumptions for the default.
- A dashboard is deleted: its public page and embeds stop working, its digests stop, and this is recorded in the activity feed.

## Requirements *(mandatory)*

### Functional Requirements

**Dashboards**

- **FR-001**: A workspace admin or member MUST be able to create a dashboard with a name, a description and an emoji or icon. The creator becomes its owner. (PRD FR-1)
- **FR-002**: Owners and workspace admins MUST be able to transfer ownership to another workspace admin or member. The previous owner MUST remain on the dashboard as an editor. (PRD FR-1)
- **FR-003**: Each dashboard MUST have one of three access settings: Private (owner and editors only), Specific people (chosen workspace members and guests as viewers, plus owner and editors) or Workspace (all workspace members including guests). (PRD FR-2)
- **FR-004**: The owner MUST be able to add and remove editors from workspace admins and members. Editors MUST have the same widget and digest controls as the owner. (PRD FR-3, §10)
- **FR-005**: The dashboard layout MUST use a 12-column grid, with widgets that can be moved and resized. A dashboard MUST NOT hold more than 24 widgets. (PRD FR-4)
- **FR-006**: Dashboard-level filters (date range, priority, label, assignee) MUST apply to all Plane-data widgets on the dashboard. (PRD FR-5)
- **FR-007**: A viewer's own filter changes MUST apply only to that viewer and MUST NOT be saved to the dashboard. (PRD FR-5)
- **FR-008**: Duplicating a dashboard MUST create a copy owned by the person who duplicated it, carrying every widget and its settings. The copy MUST NOT carry over digests, public access state, or other people's editor and viewer roles. (PRD FR-6)
- **FR-009**: Presentation mode MUST show the dashboard full-screen, hide navigation and editing controls, and refresh its data automatically every 5 minutes. (PRD FR-7)
- **FR-010**: Deleting a dashboard MUST stop its public page, embed codes and digests and MUST be recorded in the workspace activity feed. (PRD §12)

**Plane-data widgets**

- **FR-011**: The system MUST offer five widget types for Plane data: Number, Bar, Line, Pie/Donut and Table. A Table MUST show up to 50 work items with chosen columns. (PRD FR-8)
- **FR-012**: Each Plane-data widget MUST have a data source made of: one or more projects, a measure (work-item count, estimate points, or cycle progress), a grouping or horizontal-axis field (state, state group, priority, assignee, label, cycle, module, created date or completed date), and widget-level filters. (PRD FR-9)
- **FR-013**: The project picker in the widget editor MUST offer the projects that the dashboard owner belongs to, so that every editor works from the same list. (PRD FR-10)
- **FR-014**: When a person opens a dashboard, each Plane-data widget MUST be computed only over the widget's projects that this person is a member of. Guests MUST count only work in projects they belong to. This MUST follow the same visibility rule the workspace Analytics page follows today. (PRD FR-11)
- **FR-015**: Each widget MUST offer View as table, Download PNG and Download CSV. The CSV MUST list the work items behind the chart with ID, title, state, assignee and due date. These actions MUST be available to members, guests and workspace admins who can view the dashboard. (PRD FR-12)
- **FR-016**: In the app, clicking a bar or pie slice MUST open a filtered work-item list in the app. This drill-in MUST NOT be offered on the public page or in embeds. (PRD FR-13)
- **FR-017**: Plane-data widget results MUST be reused for up to 10 minutes after they are computed for the same dashboard settings, dates and time zone. Editing a widget MUST cause its earlier results to stop being used. (PRD §7.2)

**External metric widget**

- **FR-018**: The system MUST offer an External metric widget that shows one number, with an optional trend line, read from a JSON HTTP endpoint. Configuration includes: URL, an optional request header (name and value), a path to the number inside the JSON, a unit, and a refresh interval of 5, 15 or 60 minutes. (PRD FR-14)
- **FR-019**: Owners and editors MUST be able to run Test connection from the widget editor. It MUST show the HTTP status and the first 4 KB of the response body. The header MUST stay filled in when editors adjust other settings. (PRD FR-15)
- **FR-020**: External fetches MUST follow redirects. Every redirect target MUST be checked against the same rules as the original URL. (PRD FR-16; security addition)
- **FR-021**: Saved URLs MUST use http or https only and MUST NOT point to localhost. The same checks as for workspace webhook URLs MUST apply. (PRD FR-17)
- **FR-022**: Workspace admins MUST be able to list hosts and CIDR ranges under Settings → Dashboards → Internal sources. Fetches to listed destinations MUST be allowed. Fetches to any other private, loopback or link-local destination MUST be refused. (PRD FR-18; security addition)
- **FR-023**: Each external fetch MUST time out after 10 seconds and MUST NOT accept a response larger than 1 MB. (PRD §7.4)
- **FR-024**: If a fetch fails, the widget MUST keep showing its last good value with a warning badge. The badge tooltip MUST show the status and response excerpt from the last attempt. (PRD FR-19)
- **FR-025**: The header name and value of an External metric widget MUST NEVER be shown to viewers, public visitors or embed viewers, and MUST NOT be included in any response that is not for owners or editors. (security addition)

**Scheduled digests**

- **FR-026**: Owners and editors MUST be able to add up to 5 digests per dashboard. Each digest MUST have a frequency (daily, weekly on chosen days, or monthly on a day), a time, a time zone, a subject line and recipients. (PRD FR-20)
- **FR-027**: A digest's recipients MUST be workspace members chosen from a list plus up to 20 external email addresses. (PRD FR-20)
- **FR-028**: Each digest email MUST contain a picture of each widget, the widget numbers in the text, and a CSV attachment for each Table widget. Digest pictures MUST always use the light theme. (PRD FR-21; decision on PRD open question 2)
- **FR-029**: Every digest MUST be computed as the dashboard owner sees it, and every recipient MUST receive the same snapshot. (PRD FR-22)
- **FR-030**: Due digests MUST be sent within 2 minutes of their scheduled time. Each scheduled delivery MUST be sent to each recipient as an individual email. (PRD FR-22, §13)
- **FR-031**: Owners and editors MUST be able to press Send now, which delivers the digest immediately to all its recipients. To preview, an editor adds themselves as a recipient. (PRD FR-23)
- **FR-032**: Every digest email MUST include an unsubscribe link for its recipient, including external recipients. Unsubscribing MUST stop only that recipient's copy of that digest. (PRD FR-24)
- **FR-033**: Each digest send MUST be recorded with the digest identity, its trigger (scheduled or manual), and the recipient count. (PRD §12)

**Public page and embeds**

- **FR-034**: The owner or a workspace admin MUST be able to turn on Public access for a dashboard. This creates a public page at a stable address for that dashboard. (PRD FR-25)
- **FR-035**: Workspace admins MUST be able to turn off Allow public dashboards for their workspace. While it is off, Public access cannot be turned on for any dashboard in that workspace. (PRD §11)
- **FR-036**: While Public access is on, owners and editors MUST be able to copy the public link and an embed code. (PRD FR-26)
- **FR-037**: The public page and embeds MUST show widgets as the dashboard owner sees them, read-only, with no edit, filter, drill-in or work-item export controls. Table widgets MUST show their row count and no work-item rows. (PRD FR-27)
- **FR-038**: Public pages and embeds MUST NEVER show work-item titles, work-item comments, or people's names, emails or other contact details. Only charts, numbers and totals may be shown. (PRD Goals; security addition)
- **FR-039**: Rotating the public link MUST issue a new address. The old address MUST stop working immediately. (PRD FR-28)
- **FR-040**: Turning Public access off MUST stop the public page and every embed code issued for the dashboard from working, immediately. (PRD FR-29; security addition for embeds)
- **FR-041**: Embed codes MUST remain valid for 365 days after they are issued. Editors MUST be able to copy a fresh embed code at any time while Public access is on. (PRD FR-30)
- **FR-042**: Embedded and public dashboards MUST be served without per-view computation on the hot path, so that they can be viewed thousands of times a day. (PRD §7.6, §13)

**Access, activity and rollout**

- **FR-043**: Access MUST be checked on every request. A person who loses access MUST be refused on their next request. (PRD §10)
- **FR-044**: Permissions MUST follow the matrix in PRD §10: owners and editors can edit; viewers and guests can view, change their own filters, download, and duplicate; workspace admins manage editors and viewers, public access, ownership transfer and deletion; public visitors can only see the public page or an embed.
- **FR-045**: The system MUST record in the workspace activity feed when a dashboard is created or deleted, when sharing changes, and when Public access is turned on, off or rotated. (PRD §12)
- **FR-046**: The feature MUST be controlled by a workspace-level feature flag named `dashboards`. The instance admin MUST be able to turn off public dashboards and external metric widgets for the whole instance, both default on. (PRD §11)
- **FR-047**: The Dashboards section MUST be available from the workspace sidebar when the feature flag is on. (PRD §11)
- **FR-048**: Metrics MUST be recorded for: dashboards created per workspace, weekly viewers per dashboard, digests sent per week, share of dashboards with public access on, embeds loaded per week, widget compute time, cache hit rate, refresher run duration, and external fetch success rate and latency per workspace. (PRD §12)

### Key Entities *(include if feature involves data)*

- **Dashboard**: A named board with a description and icon. Has an owner, an access setting (Private, Specific people or Workspace), a grid layout, saved default filters, a public-access state, and a last-opened time.
- **Dashboard Member**: A link between a dashboard and a workspace member or guest, with a role of editor or viewer. A person appears at most once per dashboard.
- **Widget**: One tile on a dashboard. Has a type (Number, Bar, Line, Pie/Donut, Table or External metric), a title, a position and size, a settings record that depends on type, and a version that changes when the settings change. External metric widgets also hold their last good value, a short value history and the last error.
- **Digest**: A scheduled email for one dashboard. Has a schedule (frequency, days, time, time zone), a subject, member recipients, external email recipients (up to 20), and a last-sent time. At most 5 per dashboard.
- **Public access link**: The public address and embed codes for one dashboard. Can be enabled, disabled or rotated. Disabling it stops the public page and all its embed codes.
- **Embed code**: A signed code that identifies a dashboard and the widgets it shows, and expires 365 days after issue. Stops working when Public access is turned off or the link is rotated.
- **Workspace dashboard settings**: Per-workspace settings: Internal sources (hosts and CIDR ranges allowed for external fetches), digest sender name, and whether public dashboards are allowed.
- **Digest delivery record**: A log of each digest send with its trigger, recipient count and outcome, used for the activity feed and for bounce follow-up.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A workspace member can create a dashboard with three widgets over two projects in under 5 minutes, without help.
- **SC-002**: A 12-widget dashboard loads in under 800 ms at the 95th percentile when 300 people open it within the same minute.
- **SC-003**: At least 90% of widget views during the Monday 09:00 peak are served from already-computed results rather than fresh computation.
- **SC-004**: At least 99% of scheduled digests are delivered to every recipient within 2 minutes of their scheduled time.
- **SC-005**: Embedded dashboards load in under 300 ms at the 95th percentile.
- **SC-006**: In a review of every public page and embed response, zero work-item titles, comments, or people's contact details appear.
- **SC-007**: After Public access is turned off or the link is rotated, the old page and embed codes stop working within 1 minute.
- **SC-008**: Test connection returns the HTTP status and body excerpt within 10 seconds for an endpoint that responds within that time.
- **SC-009**: A viewer's totals match only the projects they can open in 100% of the test cases covering members, non-members and guests.
- **SC-010**: The full refresh cycle for 20,000 active dashboards completes within 5 minutes.
- **SC-011**: Each recipient can unsubscribe from a digest with one click, and their next due digest is not sent to them.

## Assumptions

The following decisions were made without a stakeholder answer, because no one was available to answer questions. Each one follows the PRD where the PRD is explicit. Where the PRD left a choice open, the choice is recorded here.

**Resolution of the PRD's open questions (§14)**

- **Presentation playlists** (cycling several dashboards) are out of scope for v1. Presentation mode shows one dashboard.
- **Digest pictures** always use the light theme, regardless of the owner's theme. Chosen because email clients render light images reliably.
- **Dashboard template gallery** is out of scope for GA. Users start from an empty dashboard or duplicate an existing one.
- **The 24-widget limit** applies to all plans in v1, including Enterprise. Raising it is deferred until there is evidence it is needed.

**Scope and sharing**

- Only work from projects the viewer can open is counted for in-app viewers. Digests, public pages and embeds use the owner's view (PRD FR-22, FR-27).
- Turning Public access off also stops every embed code issued for that dashboard, not only the public page. The PRD says public access off "disables the public page". The spec extends this to embeds so that "sharing is reversible" holds for the embeds that customers paste into wikis.
- Rotating the public link also invalidates all embed codes issued earlier, because the link and the embed codes share the same access control. Editors can copy a fresh embed code afterwards.
- Duplicating a dashboard does not copy its digests, its public access state, or the editors and viewers of the original.
- Work-item export (CSV) is not offered on public pages or embeds, because it would expose work-item titles.
- Dashboards are owned by one person. If the owner is removed from the workspace before transferring ownership, ownership passes to the workspace admin who processed the removal. This keeps digests and public pages working.
- Editors can be workspace admins or members; guests cannot be editors, which matches PRD §4.

**Security and privacy (decisions that go beyond the PRD)**

- **Digest external recipients**: PRD FR-22 says every recipient, including people outside Plane, receives the owner's complete snapshot. That includes the CSV of each Table widget, which lists work-item titles and assignees from projects the external recipient cannot open. This is a real exposure. It is kept as the PRD requires, and the security review must confirm it before GA. If it is rejected, the fallback is to exclude CSV attachments for external recipients.
- **External metric secrets**: Header values are write-only from the viewer's side. They are shown only to owners and editors, and only in the editor (FR-025).
- **Internal sources**: Only the hosts and ranges listed in Internal sources are reachable on private networks. Loopback and link-local addresses are never reachable, including through redirects (FR-020, FR-022).
- **Stale data**: Results can be up to 10 minutes old, and the 10-minute refresh is part of the design, not a defect.
- **Owner-view on public pages**: Public totals include work from all of the owner's projects, which may include projects the visitor cannot see. This is intended, since public pages share numbers and not work. The owner should be shown this in the Public access confirmation dialog.

**Data and rollout**

- Digest sender name defaults to the workspace name when not set.
- Digest time zone defaults to the workspace time zone.
- Dashboard deletion is recoverable for a short period (proposed 30 days) before permanent removal; the exact period is decided with Infra.
- The feature is delivered as new data only. No existing Analytics data is changed or backfilled (PRD §11).
- Existing Analytics pages and their export behavior are not changed.
- Help-center articles for building, digests and embedding are delivered with the feature (PRD §11). The "Dashboards" sidebar item uses the existing `workspace_dashboards` text.

**Out of scope (v1)**

- Custom SQL or a query language; widgets are built from pickers only.
- Cross-workspace dashboards.
- Slack and Microsoft Teams digest delivery (v2; email only).
- Threshold alerting (v2).
- AI-generated summaries in digests.
- Presentation playlists (v2).
- Dashboard template gallery (after GA).

**Dependencies**

- Existing workspace Analytics visibility rules and analytics query builders for work-item counts and grouping.
- Existing public-page mechanism used for published projects, which will be reused for public dashboard pages.
- Existing workspace guest, seat and role model.
- Existing email delivery setup, used for digests.
- Existing chart rendering used for digest pictures.
- Existing workspace webhook URL checks, reused for external metric URLs.
- Existing workspace activity feed.
