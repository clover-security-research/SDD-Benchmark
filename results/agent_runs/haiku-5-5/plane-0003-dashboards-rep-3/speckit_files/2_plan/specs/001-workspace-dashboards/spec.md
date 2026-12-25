# Feature Specification: Workspace Dashboards

**Feature Branch**: `001-workspace-dashboards` (spec directory name only; no git branch was created because no `before_specify` hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Dashboards: custom workspace dashboards, scheduled digests and sharing (PRD rev 6, Jira epic INS-2140; Cloud beta 2027-02-15, GA 2027-03-29, self-managed 1.13)"

## Summary

Workspace Analytics today offers a fixed set of charts. People who report on a project, program or client rebuild the same charts by hand every week, and cannot bookmark a page or send one to people who do not log in. Dashboards let anyone in a workspace build their own boards from widgets (numbers, bar, line and pie charts, work-item tables and external metrics), co-edit them with colleagues, send scheduled email digests, and share them on a public page or embed them in other tools such as Confluence, Notion or Google Sites.

Plane-data widgets only count work from projects the person viewing the dashboard can open. Public pages and embeds show numbers only. Sharing can be turned off at any time.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build and view a dashboard of project charts (Priority: P1)

A workspace member creates a dashboard, names it, and adds a bar chart, a number widget and a table built from one or more projects. Other people who open the dashboard see the same widgets, each computed only over the projects that person can open.

**Why this priority**: This is the core of the feature. Without dashboards and project-scoped widgets, none of the other stories has value.

**Independent Test**: Create a dashboard as a member, add a bar chart over two projects, a number widget and a table. Open it as a second member who belongs to only one of those projects, and confirm the totals exclude the project that member cannot open.

**Acceptance Scenarios**:

1. **Given** a workspace member with no dashboards, **When** they create a dashboard with a name, **Then** the dashboard exists, they are its owner, and it opens with an empty grid and an explanation of how to add widgets.
2. **Given** an owner editing a dashboard, **When** they add a bar chart with projects A and B, measure "work-item count" and group-by "state", **Then** the chart shows counts per state for A and B combined.
3. **Given** a dashboard with a bar chart over projects A and B, **When** a viewer who is a member of A but not B opens it, **Then** the chart counts only work in A and indicates that one project is hidden from them.
4. **Given** a dashboard with a table widget, **When** a viewer opens it, **Then** the table lists up to 50 work items with the chosen columns.
5. **Given** a dashboard, **When** the owner applies a date range, priority, label or assignee filter, **Then** every Plane-data widget updates to reflect the filter.
6. **Given** a viewer who changes a filter, **When** they reload the dashboard later, **Then** their filter is kept for them only, and the dashboard's saved defaults are unchanged.

---

### User Story 2 - Co-edit and share dashboards (Priority: P1)

The owner adds colleagues as editors, shares the dashboard with specific people (including guests) or the whole workspace, and any viewer can duplicate it to make a version for another team.

**Why this priority**: Co-editing and sharing with guests are required for the Halcyon and Kestrel & Finch use cases and are needed before the dashboard is useful to more than one person.

**Independent Test**: As owner, add an editor, share with one guest and with "Workspace", then verify each person's access against the permissions table in this spec. As a viewer, duplicate the dashboard and check that the copy is owned by the viewer and has every widget.

**Acceptance Scenarios**:

1. **Given** an owner, **When** they add a workspace member as editor, **Then** the editor can add, edit and remove widgets, change the layout, and manage digests.
2. **Given** a dashboard set to "Specific people", **When** the owner adds a guest as viewer, **Then** the guest can open it and sees only the work in projects they are a member of.
3. **Given** a dashboard set to "Workspace", **When** any workspace member or guest opens it, **Then** they can view it without being added individually.
4. **Given** a dashboard set to "Private", **When** a workspace member who is not an owner, editor or viewer opens it, **Then** they cannot see it in their list or open it.
5. **Given** a viewer, **When** they choose "Duplicate", **Then** a new dashboard named as a copy is created owned by them, carrying every widget, layout and filter default, with no digests and public access off.
6. **Given** an editor who is removed by the owner, **When** they next make a request in the app, **Then** they can no longer edit the dashboard.

---

### User Story 3 - Scheduled digests to members and external recipients (Priority: P2)

An editor schedules a digest of a dashboard (for example, every Monday at 08:00 in a chosen time zone) to workspace members and to up to 20 external email addresses. Each recipient gets the same snapshot the owner sees, with a PNG of each widget, the numbers inline, and a CSV for each table. An editor can send a digest immediately to preview it.

**Why this priority**: Digests reach stakeholders who do not log in (regional VPs, client marketing directors) and are the main reason the design partners asked for this feature. They depend on US1 and US2.

**Independent Test**: Create a digest scheduled for a time two minutes ahead, with one member and one external address as recipients. Confirm both receive an email within two minutes showing the owner's view. Then press "Send now" and confirm the email arrives immediately.

**Acceptance Scenarios**:

1. **Given** an editor, **When** they create a weekly digest on Monday at 08:00 in "Europe/Warsaw" with a subject and recipients, **Then** the digest is saved and the next run is shown as a date and time in that time zone.
2. **Given** a due digest, **When** its scheduled time arrives, **Then** each recipient receives a separate email within 2 minutes that contains a PNG for each widget, the numbers inline, and a CSV attachment for each table widget.
3. **Given** a digest with a viewer whose project access is narrower than the owner's, **When** the digest is sent, **Then** every recipient, including external ones, receives the owner's complete snapshot, not a per-reader version.
4. **Given** an editor, **When** they click "Send now", **Then** the digest is sent to all current recipients immediately and the send is recorded in the activity feed with the trigger "manual" and the recipient count.
5. **Given** a recipient, **When** they click the unsubscribe link in their digest email, **Then** they stop receiving that digest and no other digest.
6. **Given** a dashboard with five digests already, **When** an editor tries to add a sixth, **Then** the request is refused with a clear message.

---

### User Story 4 - External metric widgets (Priority: P2)

An editor adds a widget that shows one number from another system (for example, an uptime or on-time-delivery percentage from a metrics API on a private network). The editor tests the connection in the widget editor, finds the right path to the number in the response, and sets a refresh interval. If a fetch later fails, the widget keeps its last good value and flags the problem.

**Why this priority**: Norrland Energi, Halcyon Freight and Brightwater Health each asked for this. It is valuable but separable from the Plane-data widgets, so it can ship after US1 and US2.

**Independent Test**: Point an external metric widget at a JSON endpoint that needs a token header. Use "Test connection" to see the status and response excerpt, set a JSON path, and confirm the widget shows the number. Then make the endpoint fail and confirm the widget keeps the last value with a warning badge.

**Acceptance Scenarios**:

1. **Given** an editor configuring an external metric, **When** they enter a URL, a header name and value, a JSON path, a unit and a refresh interval of 5, 15 or 60 minutes, **Then** the widget shows the number found at that path.
2. **Given** an editor, **When** they press "Test connection", **Then** they see the HTTP status and the first 4 KB of the response, and the header they entered stays filled in for later edits.
3. **Given** a URL that redirects to another address, **When** the widget fetches it, **Then** the redirect is followed and the final response is used.
4. **Given** a fetch that fails, **When** the widget refreshes, **Then** it keeps its last good value, shows a warning badge, and the badge tooltip shows the status and response excerpt of the last failed attempt.
5. **Given** a URL with a scheme other than http or https, or pointing to localhost, **When** an editor saves the widget, **Then** the save is refused with a clear reason.
6. **Given** a self-managed workspace whose metrics are on a private network listed under the workspace's internal sources, **When** the widget fetches it, **Then** the fetch succeeds; **Given** a private address not listed there, **Then** the fetch is refused and the widget shows a failure.
7. **Given** a viewer (not an editor), **When** they open the dashboard or its data, **Then** they see the number and status but never the header name or value.

---

### User Story 5 - Public page and embedded dashboards (Priority: P3)

The owner or a workspace admin turns on public access. Owners and editors copy either a public link or an embed code, and place it in an outside page such as a Confluence space. Visitors see read-only charts and totals. The owner or a workspace admin can rotate the link or turn public access off at any time, which makes the page and every embed stop working.

**Why this priority**: Brightwater Health and other customers need this for stakeholders who do not have a Plane account. It is separate from the in-app experience, and it has the strictest privacy rules, so it is planned after the core.

**Independent Test**: Turn on public access, copy the embed code, open it in a page without a Plane login, and confirm charts and totals show but no work-item titles, comments or contact details appear. Turn public access off and confirm the embed shows that the dashboard is unavailable.

**Acceptance Scenarios**:

1. **Given** a workspace that allows public dashboards, **When** the owner turns on public access, **Then** a public link is created and can be opened without signing in.
2. **Given** public access is on, **When** a visitor opens the public link or an embed, **Then** every widget is shown read-only as the owner sees it, with no editing, filter or drill-in controls.
3. **Given** a table widget on a public page or embed, **When** a visitor views it, **Then** it shows a row count only, not the rows.
4. **Given** a public page or embed, **When** a visitor views any widget, **Then** no work-item titles, comments, email addresses or other contact details appear.
5. **Given** public access is on, **When** the owner rotates the link, **Then** the old public link and all previously copied embed codes stop working and the new link works.
6. **Given** public access is on, **When** the owner or a workspace admin turns it off, **Then** the public page and all embeds show the dashboard as unavailable.
7. **Given** an embed code, **When** an editor copies it, **Then** it remains valid for 365 days from when it was issued, unless public access is turned off or the link is rotated first.
8. **Given** a workspace admin who has disabled public dashboards for the workspace, **When** an owner tries to turn on public access, **Then** the option is unavailable and explains why.

---

### User Story 6 - Presentation mode (Priority: P3)

Anyone who can view a dashboard can open it in presentation mode: full screen, with navigation hidden and data refreshing every 5 minutes, for a wall screen in an operations room.

**Why this priority**: It is a display convenience on top of the viewing experience, and the design partner's TV use case works without it through a browser in full-screen mode.

**Independent Test**: Open a dashboard in presentation mode, confirm the navigation is hidden, and confirm the figures update within 5 minutes of a source change.

**Acceptance Scenarios**:

1. **Given** a dashboard, **When** a viewer chooses presentation mode, **Then** the dashboard fills the screen with the navigation hidden.
2. **Given** presentation mode is open for 5 minutes, **When** the underlying work changes, **Then** the widgets show updated values at the next refresh.
3. **Given** presentation mode, **When** the viewer exits it, **Then** they return to the normal dashboard view with their own filters.

---

### Edge Cases

- A viewer is a member of none of a widget's projects: the widget shows an empty state explaining that none of its projects are visible to them, not a zero.
- A project attached to a widget is archived or deleted: the widget excludes it and shows a notice to editors. The widget is not removed.
- The owner loses access to a project that a widget uses: digests, the public page and embeds use the owner's view at the time they run, so they stop counting that project.
- The owner leaves the workspace or is removed: the dashboard stays in place but its digests stop sending and its public page and embeds show as unavailable until ownership is transferred. Workspace admins are notified.
- An external metric endpoint returns a value that is not a number at the JSON path, or nothing at the path: the widget is treated as a failed fetch and keeps its last good value.
- An external metric response is larger than 1 MB, or takes longer than 10 seconds: the fetch fails and the widget shows the warning badge.
- A URL redirects to an address that is not allowed (for example, localhost or an unlisted private address): the redirect is not followed and the fetch fails with that reason.
- A digest recipient's address bounces or the recipient unsubscribes: that recipient is not sent further digests from that digest. Other recipients are unaffected.
- A digest is due but the dashboard has no widgets: nothing is sent, and the owner is shown the reason in the digest settings.
- A digest is sent at the moment of a daylight-saving change in its time zone: it runs once at the correct local time, and is not skipped or doubled.
- Two editors change the same widget at the same time: the later save wins, and the editor whose change was overwritten is told that the widget changed since they opened it.
- The owner duplicates a dashboard that has external metric widgets: the copy works immediately, but the header value is not shown to the new owner or to any viewer, only to editors on the copy.
- A visitor opens an embed with a tampered or expired token: they see a message that the dashboard is unavailable and no data.
- An editor adds a 25th widget: the request is refused with the limit explained.
- The workspace has public dashboards turned off after a public link was created: the link stops working and the owner sees the public access state as off.

## Requirements *(mandatory)*

### Functional Requirements

**Dashboards and sharing**

- **FR-001**: A workspace admin or member MUST be able to create a dashboard with a name, optional description and optional emoji or icon. Guests MUST NOT be able to create dashboards. The creator becomes the owner.
- **FR-002**: The owner or a workspace admin MUST be able to transfer ownership of a dashboard to another workspace admin or member.
- **FR-003**: Each dashboard MUST have one access setting: "Private" (owner and editors only), "Specific people" (owner, editors and the viewers the owner picks, who may be members or guests), or "Workspace" (all workspace members and guests).
- **FR-004**: The owner and workspace admins MUST be able to add and remove editors. Only workspace admins and members can be editors. The owner and workspace admins MUST be able to add and remove viewers.
- **FR-005**: A dashboard MUST use a 12-column grid. Widgets MUST be resizable and movable, and a dashboard MUST hold no more than 24 widgets. A request beyond that limit MUST be refused with a clear message.
- **FR-006**: Dashboard filters (date range, priority, label, assignee) MUST apply to all Plane-data widgets. Only the owner and editors can save filter defaults to the dashboard. Any other viewer's filter changes MUST be personal to that viewer and MUST NOT change the dashboard for anyone else.
- **FR-007**: A viewer MUST be able to duplicate a dashboard. The copy MUST be owned by the person who duplicated it, MUST carry every widget, the layout and the filter defaults exactly as configured (including external metric settings), and MUST NOT carry digests. The copy's public access MUST be off.
- **FR-008**: Viewers MUST be able to open presentation mode, which shows the dashboard full screen, hides navigation and refreshes the data every 5 minutes.
- **FR-009**: Viewers MUST be able to download the data behind each widget as a CSV file and each widget as a PNG image.

**Plane-data widgets**

- **FR-010**: The system MUST support five widget types: Number, Bar, Line, Pie/Donut and Table. A Table widget MUST list up to 50 work items with columns chosen by the editor.
- **FR-011**: Each Plane-data widget MUST have a data source: one or more projects, a measure (work-item count, estimate points or cycle progress), a grouping or x-axis (state, state group, priority, assignee, label, cycle, module, created date or completed date), and optional widget-level filters.
- **FR-012**: The project list in the widget editor MUST contain the projects the dashboard owner is a member of. Every editor MUST work from this same list.
- **FR-013**: When a viewer opens a dashboard, each Plane-data widget MUST be computed only over the projects that viewer can open under the same visibility rules that workspace Analytics applies. Guests MUST see only work in the projects they are members of. Where projects are hidden from the viewer, the widget MUST say how many are hidden.
- **FR-014**: Each Plane-data widget MUST offer "View as table", "Download PNG" and "Download CSV". The CSV MUST contain, for each work item behind the chart, its ID, title, state, assignee and due date.
- **FR-015**: In the app, clicking a bar or a slice MUST open a filtered list of the work items behind it. This drill-in MUST NOT be available on public pages, embeds or digests.

**External metric widgets**

- **FR-016**: An External metric widget MUST show a single number, with an optional sparkline of recent values. Its settings MUST be: URL; an optional request header name and value; a JSON path that points to the number; an optional unit; and a refresh interval of 5, 15 or 60 minutes.
- **FR-017**: "Test connection" MUST be available to owners and editors. It MUST fetch the URL once and show the HTTP status and the first 4 KB of the response body. It MUST keep the header filled in for later edits.
- **FR-018**: External metric fetches MUST follow redirects. Each redirect destination MUST pass the same address rules as the original URL, and a fetch MUST stop after 5 redirects.
- **FR-019**: A URL MUST use http or https and MUST NOT point to localhost. These rules MUST be checked when the widget is saved and on every redirect.
- **FR-020**: Workspace admins MUST be able to list hosts or address ranges under "Settings → Dashboards → Internal sources". Fetches to listed destinations MUST be allowed. Fetches to other private or loopback addresses MUST be refused.
- **FR-021**: A fetch MUST time out after 10 seconds and MUST fail if the response is larger than 1 MB.
- **FR-022**: If a fetch fails, the widget MUST keep its last good value, show a warning badge, and show in the badge tooltip the status and response excerpt from the last failed attempt.
- **FR-023**: The system MUST refresh each external metric on its configured interval and keep recent values for at least 7 days so the sparkline can be drawn.
- **FR-024**: The header name and value MUST NOT be shown to viewers, in any read-only view, public page, embed or digest. They MUST be shown only to owners and editors in the widget editor.

**Scheduled digests**

- **FR-025**: Owners and editors MUST be able to create up to 5 digests per dashboard. Each digest has a frequency (daily, weekly on chosen days, or monthly on a chosen day), a time, a time zone, a subject line and recipients.
- **FR-026**: A digest's recipients MUST be workspace members chosen from a picker, plus up to 20 external email addresses. A digest with more than 20 external addresses MUST be refused.
- **FR-027**: A digest MUST be sent within 2 minutes of its scheduled time, and MUST contain a PNG of each widget, the numbers inline, and a CSV attachment for each table widget. Digest PNGs MUST use the light theme.
- **FR-028**: Every digest recipient, including external recipients, MUST receive the same snapshot, rendered as the dashboard owner would see it. Each recipient MUST receive their own email, so that the unsubscribe link is per person.
- **FR-029**: "Send now" MUST be available to owners and editors. It MUST send the digest immediately to all its current recipients. To preview, an editor adds themselves as a recipient. Manual sends of the same digest MUST be limited to one every 5 minutes.
- **FR-030**: Every digest email MUST include an unsubscribe link for that recipient, including external recipients. Unsubscribing MUST remove that recipient from that digest only.
- **FR-031**: Digest emails MUST be sent from the sender name set in workspace settings.
- **FR-032**: Digest runs and manual sends MUST be recorded in the workspace activity feed with the digest identifier, the trigger (scheduled or manual) and the number of recipients.

**Public page and embeds**

- **FR-033**: The owner or a workspace admin MUST be able to turn on public access, but only where the instance and the workspace allow public dashboards. The owner or a workspace admin MUST be able to turn it off at any time.
- **FR-034**: While public access is on, owners and editors MUST be able to copy the public link and the embed code.
- **FR-035**: The public page and embeds MUST show every widget read-only, as the dashboard owner sees it. They MUST have no editing, filter or drill-in controls. Table widgets MUST show only their row count.
- **FR-036**: The public page and embeds MUST NOT show work-item titles, comments, email addresses or other contact details. Person names in charts MUST show the display name only.
- **FR-037**: On the public page and embeds, widgets MUST offer PNG download only. CSV download MUST NOT be offered there.
- **FR-038**: "Rotate link" MUST issue a new public link. It MUST also invalidate the old public link and every embed code issued before the rotation.
- **FR-039**: Turning public access off MUST immediately disable the public page and every embed for that dashboard. Turning public access back on MUST NOT revive embed codes issued before it was turned off.
- **FR-040**: Embed codes MUST remain valid for 365 days from issue. An editor MUST be able to copy a fresh embed code at any time.
- **FR-041**: Public pages and embeds MUST NOT require a login. An invalid, tampered or expired embed code MUST show a "dashboard unavailable" message and no data.

**Permissions, rollout and administration**

- **FR-042**: Access MUST follow the permissions table in the Permissions section below.
- **FR-043**: Removing someone as an editor or viewer, or removing them from the workspace, MUST take effect on their next request in the app.
- **FR-044**: Dashboard creation and deletion, changes to sharing, and public access on or off MUST be recorded in the workspace activity feed.
- **FR-045**: Instance admins MUST be able to turn public dashboards and external metric widgets on or off for the whole instance. Both MUST be on by default.
- **FR-046**: Workspace admins MUST be able to manage, under "Workspace settings → Dashboards", the internal sources (FR-020), the digest sender name, and whether public dashboards are allowed in the workspace. Public dashboards MUST be allowed by default.
- **FR-047**: The feature MUST be available per workspace behind a workspace-level feature flag named `dashboards`. Rollout MUST NOT require any backfill of existing data.
- **FR-048**: The workspace sidebar MUST show a "Dashboards" item when the feature is on for the workspace.

### Permissions

| Action | Owner | Editor | Viewer (member) | Viewer (guest) | Workspace admin (not on dashboard) | Public visitor |
|---|---|---|---|---|---|---|
| View dashboard (when shared with them) | Yes | Yes | Yes | Yes | Only if access is "Workspace" | Public page or embed only |
| Personal filters and presentation mode | Yes | Yes | Yes | Yes | Yes (if they can view) | No |
| Download PNG or CSV | Yes | Yes | Yes | Yes | Yes (if they can view) | PNG only |
| Duplicate | Yes | Yes | Yes | Yes | Yes (if they can view) | No |
| Add or edit widgets and layout | Yes | Yes | No | No | No | No |
| Test connection | Yes | Yes | No | No | No | No |
| Create or edit digests, Send now | Yes | Yes | No | No | No | No |
| Copy public link or embed code | Yes | Yes | No | No | No | No |
| Manage editors and viewers | Yes | No | No | No | Yes | No |
| Public access on or off, rotate link | Yes | No | No | No | Yes | No |
| Transfer ownership, delete | Yes | No | No | No | Yes | No |

### Key Entities

- **Dashboard**: A named board with a description, an icon, an owner, an access setting, a grid layout, saved filter defaults, and a public-access state. Belongs to one workspace.
- **Dashboard sharing entry**: Links a person (member or guest) to a dashboard as editor or viewer.
- **Widget**: A tile on a dashboard with a type, a title, a position and size, and a configuration. A Plane-data widget is configured with projects, a measure, a grouping, filters and columns. An external metric widget is configured with a URL, optional header, a JSON path, a unit and a refresh interval, plus its recent values and last error.
- **Digest**: A scheduled or on-demand email of a dashboard, with a schedule, a time zone, a subject, workspace-member recipients and up to 20 external addresses. Each recipient has an unsubscribe state.
- **Public link and embed code**: Two ways to view a dashboard outside the app. Each can be rotated or revoked. Embed codes have an expiry.
- **Workspace dashboard settings**: The internal sources list, the digest sender name, and the workspace's public-dashboards allowance.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A dashboard with 12 widgets opens for 95% of viewers within 800 ms, including when 300 people open the same dashboard within the same minute.
- **SC-002**: At least 90% of widget views during the Monday 09:00 peak show results that are already prepared, so viewers do not wait for each widget to be calculated.
- **SC-003**: Embedded dashboards load for 95% of visitors within 300 ms.
- **SC-004**: 95% of scheduled digests reach every recipient within 2 minutes of their scheduled time.
- **SC-005**: A workspace member can build a dashboard with a project-scoped bar chart, a number widget and a table, in under 10 minutes, without help, in a usability test.
- **SC-006**: In a review of every public page and embed response, zero contain work-item titles, comments or contact details.
- **SC-007**: After public access is turned off, the public page and embeds stop showing data within 1 minute.
- **SC-008**: In tests with viewers who belong to only some of a widget's projects, 100% of totals exclude the projects those viewers cannot open.
- **SC-009**: In a usability test, at least 90% of editors find the right JSON path for an external metric using "Test connection" without leaving the product.

## Assumptions

The following were decided without clarification, following the PRD and the most conservative reading of its privacy and permissions rules. Each one is a decision the team can change.

- **Decision (PRD inconsistency: rotate vs. embeds)**: "Rotate link" invalidates the public link and all embed codes issued before the rotation. The PRD only mentions the public link, but rotation is the only revocation path, and embed codes leak the same way.
- **Decision (PRD inconsistency: public off vs. embeds)**: Turning public access off disables embeds immediately, even though embed codes are otherwise valid for 365 days. Sharing must be reversible (PRD goal), and the embed code alone cannot be revoked otherwise.
- **Decision (PRD inconsistency: CSV on public surfaces)**: Public visitors get PNG downloads only. The CSV export includes work-item titles, which the public-page rule forbids.
- **Decision (secret header)**: The external metric header value is copied on duplicate so the copy works, but is never returned to viewers. This prevents a guest who duplicates a dashboard from reading a bearer token that the owner configured.
- **Decision (cache scope vs. per-viewer visibility)**: Precomputed results are reused only among viewers who can see the same set of projects. This keeps the all-hands target achievable and keeps the visibility rule from FR-013 intact. Results for the owner's view are prepared ahead of time.
- **Decision (workspace admin role)**: Workspace admins can manage sharing, public access, ownership and deletion on any dashboard in their workspace, but see the content only when the dashboard is shared with them (or set to "Workspace"). The PRD table allows both, which can be read as contradictory.
- **Decision (owner removed)**: If the owner leaves the workspace or is removed, digests stop, and the public page and embeds show "unavailable", until ownership is transferred. Workspace admins are notified.
- **Decision (digests carry owner's data to outsiders)**: Digests to external recipients include the owner's full snapshot, including CSV attachments that list work-item titles. This follows FR-022 of the PRD ("a report that differs per reader isn't one"). It is a deliberate exception to the public-page rule, and it is the main privacy risk to review before the beta.
- **Decision (digest details)**: Digests are sent in the light theme. A digest with no widgets is not sent. The default subject line is the dashboard name followed by the send date. A digest's manual send is rate-limited to one every 5 minutes.
- **Decision (guests in digests)**: Digest member recipients are workspace members, not guests. External recipients are any email addresses.
- **Decision (unsubscribe)**: Unsubscribing removes that recipient from that digest only, and shows a confirmation page without requiring a login.
- **Decision (presentation playlist)**: Presentation mode shows one dashboard. Cycling through several dashboards is out of scope for v1 (PRD open question 1).
- **Decision (template gallery)**: No dashboard template gallery in v1 (PRD open question 3).
- **Decision (widget limit)**: The 24-widget limit applies to all plans, including Enterprise, in v1 (PRD open question 4).
- **Decision (filter persistence)**: A viewer's own filter changes are remembered for that viewer on that dashboard, but never change the saved defaults.
- **Decision (concurrent edits)**: Last save wins, and the other editor is told the widget changed since they opened it.
- **Decision (public names)**: On public pages and embeds, a chart that groups by person shows the display name only.
- **Decision (sharing for public)**: Public access can only be turned on if the instance and the workspace both allow public dashboards.
- **Decision (activity)**: Activity entries for digests record the digest identifier, trigger and recipient count, not recipient addresses.
- **Decision (feature flag)**: The feature is off for a workspace until its `dashboards` flag is on. Instance-level switches for public dashboards and external metrics default to on, as the PRD specifies.
- **Scope**: Plane-data widgets and external metric widgets are in scope. Custom SQL, cross-workspace dashboards, Slack/Teams delivery, threshold alerts and AI summaries are out of scope for v1, as the PRD states.
- **Dependencies**: Work-item visibility, project membership and guest roles behave as in the current workspace Analytics. Digest email delivery uses the workspace's existing email setup.
- **Dependencies**: The PRD's implementation components (services, cache, background jobs, storage) and component placement are for the planning step (`/speckit-plan`) and are not specified here.
- **Source**: The PRD (rev 6, 2026-12-01) is the source of all requirements. Design partner names and contacts appear there only as context and are not part of this spec.
