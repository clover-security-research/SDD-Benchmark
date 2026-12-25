# Feature Specification: Workspace Dashboards

**Feature Branch**: `001-workspace-dashboards` (spec directory only; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Dashboards — Custom Workspace Dashboards, Scheduled Digests & Sharing" (PRD rev 6, INS-2140)

## Scope and sources

This specification is derived from the approved PRD (INS-2140, doc rev 6). It covers the product behavior of custom dashboards: building, co-editing, viewing with per-person project visibility, external-metric widgets, scheduled digests, and public and embedded sharing. Technical design from the PRD (storage, caching internals, background jobs, endpoint paths, component locations) is intentionally left out and belongs to the planning step. Where the PRD's requirements conflict with each other or with the stated goals, the resolution is recorded under **Assumptions and decisions**.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build and view a dashboard of Plane work (Priority: P1)

A workspace admin or member creates a dashboard, names it, and adds Plane-data widgets (number, bar, line, pie/donut, table). Each widget is built from pickers: projects, a measure, a grouping, and filters. When anyone opens the dashboard, every widget shows numbers computed only from the projects that person can open.

**Why this priority**: This is the core value. Without it, no other story is meaningful. It also replaces the spreadsheets leads rebuild each week.

**Independent Test**: Create a dashboard with a bar chart covering two projects, open it as a member of one project and as a non-member, and confirm that the totals differ exactly by the work in the project the second person cannot open.

**Acceptance Scenarios**:

1. **Given** a workspace member, **When** they create a dashboard with a name and description, **Then** they become its owner and it opens empty with an add-widget action.
2. **Given** an owner editing a dashboard, **When** they add a bar chart using two projects, a measure of work-item count, grouping by state and a priority filter, **Then** the chart shows counts for those projects that match the filter.
3. **Given** a dashboard with a bar chart over projects A and B, **When** a viewer who is a member of A but not B opens it, **Then** the chart counts only work in A and the viewer cannot see project B's work in any widget, table row or export.
4. **Given** an owner adding a table widget, **When** they choose up to 50 rows and a set of columns, **Then** the table shows at most 50 work items ordered by the chosen rule, and only items from projects the viewer can open.
5. **Given** a dashboard with 24 widgets, **When** an editor tries to add a 25th, **Then** the add is refused with a clear message.
6. **Given** a viewer who applies a date range or priority filter on a dashboard, **When** they reload the page or open it on another device, **Then** their filter is not saved to the dashboard and other people see the saved defaults.

---

### User Story 2 - Co-edit and control who can see a dashboard (Priority: P1)

The owner adds editors (workspace admins or members) who can change widgets, layout and digests. The owner decides who can see the dashboard: only owner and editors (Private), named members and guests (Specific people), or everyone in the workspace including guests (Workspace).

**Why this priority**: Co-editing and access control are required before a dashboard can be handed to a team or to clients. Guests are the core of the agency use case.

**Independent Test**: Share a dashboard with one guest and one member, confirm each can open it, confirm a guest who is not on it cannot, and confirm that switching to Private immediately removes the others' access.

**Acceptance Scenarios**:

1. **Given** an owner, **When** they add a workspace member as editor, **Then** the editor can add and edit widgets and layout, but cannot transfer ownership, delete the dashboard, or turn public access on.
2. **Given** a dashboard set to Specific people with a guest included, **When** the guest opens it, **Then** the guest sees it and sees only work from the guest's own projects.
3. **Given** a dashboard set to Workspace, **When** a guest who is not named on it opens the workspace dashboard list, **Then** the dashboard is listed and opens for them.
4. **Given** a dashboard set to Private, **When** a non-editor viewer tries to open it, **Then** access is denied and the dashboard is absent from their list.
5. **Given** a removed editor or viewer, or a person removed from the workspace, **When** they make their next request, **Then** access is denied.
6. **Given** an owner, **When** they transfer ownership to another workspace admin or member, **Then** the new owner has full owner rights and the previous owner becomes an editor.

---

### User Story 3 - Scheduled digests to members and outside recipients (Priority: P2)

Owners and editors schedule up to 5 digests per dashboard (daily, weekly on chosen days, or monthly on a day, at a time in a chosen timezone). Each digest goes to chosen workspace members and up to 20 external email addresses. The email shows a picture of each widget, the numbers inline, and a CSV for each table. Every recipient receives the same snapshot the owner sees, and each email has its own unsubscribe link. An editor can send a digest immediately.

**Why this priority**: It delivers value to people who do not log in (regional VPs, client marketing directors), but it depends on dashboards and widgets existing first.

**Independent Test**: Schedule a digest for one minute from now with one member and one external address; confirm both receive the same numbers within two minutes and that each unsubscribe link removes only that person.

**Acceptance Scenarios**:

1. **Given** an editor, **When** they schedule "every Monday 08:00 Europe/Warsaw" with three members and one external address, **Then** the digest is created and listed with its next send time in that timezone.
2. **Given** a digest recipient who is a member with no access to project B, **When** the digest is sent, **Then** the email shows the same complete numbers the owner sees, including project B's work (as the owner's view), per the owner-view rule in Assumptions.
3. **Given** a digest with 20 external addresses, **When** an editor tries to add a 21st, **Then** the addition is refused.
4. **Given** a digest, **When** an editor clicks Send now, **Then** the email is sent immediately to all its recipients and the send is recorded as manual.
5. **Given** an external recipient, **When** they click their unsubscribe link, **Then** they stop receiving that digest without signing in, and other recipients are unaffected.
6. **Given** a scheduled digest, **When** its time arrives, **Then** it is sent within 2 minutes of the scheduled time.
7. **Given** a digest with a Table widget, **When** the email is sent, **Then** each Table widget has a CSV attachment with the work items behind it.

---

### User Story 4 - External metric widgets (Priority: P2)

An editor adds an External metric widget that shows one number read from a JSON HTTP endpoint (optionally with a sparkline), with a unit and a refresh interval of 5, 15 or 60 minutes. They can add a request header for tokens. Test connection shows the status and the first 4 KB of the response so they can locate the number. Admins can allow internal hosts or address ranges for self-managed customers.

**Why this priority**: Requested by three of four design partners, but it is an add-on to the Plane-data widgets and can ship after them.

**Independent Test**: Point a widget at a JSON endpoint that returns a known value, use Test connection to find the path, save, and confirm the widget shows that value after the refresh interval.

**Acceptance Scenarios**:

1. **Given** an editor, **When** they enter a URL, a JSON path, a unit and a 15-minute interval, **Then** the widget shows the value at that path after the next refresh.
2. **Given** a URL that redirects to another address, **When** the widget fetches it, **Then** the redirect is followed and the final response is used.
3. **Given** an editor who enters an address that is not `http` or `https`, or a `localhost` address, **When** they save, **Then** the save is refused with a reason.
4. **Given** a self-managed workspace whose admin added `10.20.0.0/16` under Internal sources, **When** a widget points to a host in that range, **Then** the fetch succeeds.
5. **Given** a fetch that fails, **When** the widget is shown, **Then** it displays its last good value with a warning badge, and the badge tooltip shows the status and response excerpt to owners and editors (a generic message to others).
6. **Given** an editor who edits only the JSON path, **When** they save, **Then** the stored request header is kept without them re-entering it.
7. **Given** a viewer, **When** they look at an External metric widget, **Then** they never see the request header value or the URL's secret parts.

---

### User Story 5 - Public page and embeds (Priority: P3)

The owner or a workspace admin turns on Public access. This creates a read-only public page and an embed code for wikis. The page and embeds show charts and totals, rendered as the owner sees them, but never work-item titles, comments or people's contact details. Public access can be turned off or rotated at any time, and embed codes last 365 days.

**Why this priority**: It serves the Confluence and steering-committee case, and it depends on dashboards being stable first. It also carries the most data-exposure risk, so it is last.

**Independent Test**: Turn on public access, open the public page and an embed in a logged-out browser, confirm there are no work-item titles or CSV links, then turn public access off and confirm both stop working within one minute.

**Acceptance Scenarios**:

1. **Given** the owner or a workspace admin, **When** they turn on Public access, **Then** a public link and embed code become available to the owner and editors.
2. **Given** a logged-out visitor with the public link, **When** they open it, **Then** they see the read-only widgets with no edit, filter, drill-in, table rows or CSV download.
3. **Given** a Table widget on a public page or embed, **When** a visitor views it, **Then** it shows only the row count.
4. **Given** an embed code, **When** it is placed in a wiki page and loaded, **Then** the page renders read-only without the visitor signing in.
5. **Given** public access is turned off, **When** anyone opens the public page or an embed made before, **Then** it no longer renders, within 1 minute.
6. **Given** the owner rotates the link, **When** someone opens the old public link, **Then** it no longer works and the new link does.
7. **Given** an editor, **When** they copy an embed code, **Then** the code is valid for 365 days from issue, and a new code can be copied at any time.

---

### User Story 6 - Duplicate and presentation mode (Priority: P3)

Any person who can view a dashboard can duplicate it. The copy belongs to them and keeps the widgets, so they change only what differs. Presentation mode shows a dashboard full-screen, hides the navigation, and refreshes every 5 minutes.

**Why this priority**: Both are convenience features that depend on the core dashboard and widget behavior.

**Independent Test**: As a viewer, duplicate a dashboard, confirm the copy has the same widgets and that you own it; separately, open presentation mode and confirm it refreshes without reloading the page manually.

**Acceptance Scenarios**:

1. **Given** a viewer of a dashboard, **When** they duplicate it, **Then** they own the copy, it has every widget exactly as configured, and it is Private by default.
2. **Given** a dashboard with an External metric widget that has a request header, **When** a viewer who is not an editor duplicates it, **Then** the copy keeps the URL and settings but not the header value, and the widget is marked as needing credentials.
3. **Given** a dashboard, **When** anyone opens presentation mode, **Then** the dashboard fills the screen with navigation hidden and refreshes its data every 5 minutes.
4. **Given** a dashboard that is publicly shared, **When** it is duplicated, **Then** the copy has no public link, no embed codes and no digests.

---

### Edge Cases

- A viewer is a member of none of a widget's projects: the widget shows an explicit "no projects you can open" state rather than zero, so it does not look like a real zero.
- A project is archived or deleted after a widget was built: the widget drops it and the editor sees a notice on the widget.
- The dashboard owner leaves the workspace or loses access to a project: owner-view outputs (digests, public page, embeds) pause and the workspace admins are notified until ownership is transferred.
- A widget is edited while cached results exist: viewers see the new configuration's results, never the old ones.
- A cached result from a viewer with broader project access must never be served to a viewer with narrower access.
- An external endpoint returns a body larger than 1 MB, takes longer than 10 seconds, or returns non-JSON: the widget keeps its last good value and shows a warning.
- An external endpoint redirects to a private or metadata address that is not allowed: the fetch fails and is reported as blocked.
- A digest's recipient is a workspace member who is later removed from the workspace: they stop receiving the digest.
- An external digest recipient's address bounces repeatedly: the digest keeps sending to the others; the bounced address is not removed automatically in v1.
- The 365-day embed code is still valid after the owner changes: it remains valid until public access is turned off or rotated (see Assumptions).
- A dashboard with no widgets can still be shared, but public and embed views show an empty-state message.

## Requirements *(mandatory)*

### Functional Requirements

**Dashboards and access**

- **FR-001**: A workspace admin or member MUST be able to create a dashboard with a name, description and emoji or icon. The creator becomes its owner. (PRD FR-1)
- **FR-002**: The owner or a workspace admin MUST be able to transfer ownership to a workspace admin or member. (PRD FR-1)
- **FR-003**: Sharing MUST offer three levels: Private (owner and editors), Specific people (chosen workspace members and guests as viewers), and Workspace (all workspace members including guests). (PRD FR-2)
- **FR-004**: The owner MUST be able to add and remove editors from workspace admins and members. Editors MUST have the same widget, layout, digest and copy-link controls as the owner, but not the controls listed in FR-037. (PRD FR-3, §10)
- **FR-005**: A dashboard MUST use a 12-column grid, with widgets that can be moved and resized. A dashboard MUST NOT hold more than 24 widgets. (PRD FR-4)
- **FR-006**: The dashboard MUST offer shared filters (date range, priority, label, assignee) that apply to all Plane-data widgets. A viewer's changes to these filters MUST apply only to their own view and MUST NOT be saved to the dashboard. (PRD FR-5)
- **FR-007**: Presentation mode MUST show the dashboard full-screen, hide the navigation, and refresh its data every 5 minutes. (PRD FR-7)
- **FR-008**: Any person who can view a dashboard MUST be able to duplicate it. The copy MUST belong to the person who duplicated it, keep every widget and its configuration, and be Private. Digests, public links, embed codes, editors and viewers MUST NOT be copied. Header values for external metrics follow Assumption 10. (PRD FR-6)

**Plane-data widgets**

- **FR-009**: The dashboard MUST support these widget types: Number, Bar, Line, Pie/Donut and Table (up to 50 work items with chosen columns). (PRD FR-8)
- **FR-010**: Each Plane-data widget MUST have a data source made of one or more projects, a measure (work-item count, estimate points or cycle progress), a grouping (state, state group, priority, assignee, label, cycle, module, created date or completed date), and widget-level filters, all chosen from pickers. Custom query languages are out of scope. (PRD FR-9, Non-goals)
- **FR-011**: The project picker in the widget editor MUST offer the projects of the dashboard's owner. Any editor MUST be able to use that same list. (PRD FR-10)
- **FR-012**: When a person views a dashboard, every Plane-data widget MUST be computed only over the widget's projects that the viewer can open. Guests MUST count only work in projects they can see. This is the same visibility rule the workspace Analytics page applies. (PRD FR-11)
- **FR-013**: Every widget MUST offer a menu with View as table, Download PNG and Download CSV. The CSV MUST contain the work items behind the chart (ID, title, state, assignee, due date) and only items the downloading person may see. (PRD FR-12)
- **FR-014**: Clicking a bar or a slice in an in-app widget MUST open a filtered list of the work items behind it. This is available in the app only. (PRD FR-13)

**External metric widgets**

- **FR-015**: An External metric widget MUST show one number read from a JSON response at a configured path, with an optional sparkline, a unit, and a refresh interval of 5, 15 or 60 minutes. (PRD FR-14)
- **FR-016**: An editor MAY set one request header (name and value) for sources that need a token. (PRD FR-14)
- **FR-017**: Test connection MUST fetch the configured source once and show the HTTP status and the first 4 KB of the response body, to editors and owners only. (PRD FR-15)
- **FR-018**: When an editor edits any setting other than the header value, the stored header value MUST remain in place without being shown or re-entered. (PRD FR-15)
- **FR-019**: Fetches MUST follow redirects, up to a limit of 5 redirects, and every redirect target MUST pass the same address rules. (PRD FR-16)
- **FR-020**: URLs MUST be accepted only with the `http` or `https` scheme and MUST NOT point to `localhost`. The check runs on save. (PRD FR-17)
- **FR-021**: Workspace admins MUST be able to list hosts or address ranges as Internal sources, and fetches to those destinations MUST be allowed. Loopback, link-local and cloud-metadata addresses MUST always be refused, even when listed. (PRD FR-18, see Assumptions)
- **FR-022**: If a fetch fails, the widget MUST keep showing its last good value with a warning badge. The badge tooltip MUST show the status and response excerpt of the last attempt to owners and editors only. Other viewers MUST see a generic failure message. (PRD FR-19)
- **FR-023**: Viewers and public visitors MUST NOT see a request header value, a URL's query-string secrets, or an error excerpt from an external source. (PRD FR-14, FR-19, §10)

**Scheduled digests**

- **FR-024**: Owners and editors MUST be able to create up to 5 digests per dashboard, each with a frequency (daily, weekly on chosen days, or monthly on a chosen day), a time and timezone, a subject line, workspace-member recipients picked from a list, and up to 20 external email addresses. (PRD FR-20)
- **FR-025**: A digest email MUST contain a picture of each widget, the numbers inline, and a CSV attachment for each Table widget. (PRD FR-21)
- **FR-026**: Every recipient of a digest MUST receive the same snapshot, computed from the dashboard owner's view (see Assumptions). (PRD FR-22)
- **FR-027**: Owners and editors MUST be able to send a digest immediately with Send now. (PRD FR-23)
- **FR-028**: Each digest email MUST contain an unsubscribe link specific to the recipient, including external recipients. Following it MUST require no sign-in and MUST remove only that recipient from that digest. (PRD FR-24)
- **FR-029**: Scheduled digests MUST be sent within 2 minutes of their scheduled time. (PRD §13)

**Public page and embeds**

- **FR-030**: The owner or a workspace admin MUST be able to turn on Public access, which creates a public link for the dashboard. Workspace settings MUST allow a workspace admin to disable public dashboards for the whole workspace. (PRD FR-25, §11)
- **FR-031**: While Public access is on, the owner and editors MUST be able to copy the public link and an embed code. (PRD FR-26)
- **FR-032**: The public page and embeds MUST be read-only and MUST show the widgets as the owner sees them, with no edit, filter, drill-in, CSV download or table rows. A Table widget MUST show only its row count. Public visitors MAY download a widget's PNG. (PRD FR-27, see Assumptions)
- **FR-033**: Public pages and embeds MUST NOT show work-item titles, comments, or people's names or contact details. Totals and chart labels such as state names are allowed. (Goals, PRD FR-27)
- **FR-034**: Rotating the public link MUST issue a new link, and the old link MUST stop working. Rotating MUST also invalidate all outstanding embed codes. (PRD FR-28, see Assumptions)
- **FR-035**: Turning Public access off MUST stop the public page and all embeds from rendering within 1 minute. (PRD FR-29, Goals)
- **FR-036**: Embed codes MUST be valid for 365 days from issue, unless public access is turned off or the link is rotated first. Editors MUST be able to copy a fresh embed code at any time. (PRD FR-30)

**Permissions and admin**

- **FR-037**: The following MUST be limited to the owner (and, where stated, workspace admins): transfer ownership and delete (owner or workspace admin); turn Public access on or off and rotate (owner or workspace admin); manage editors and viewers (owner or workspace admin). Editors MUST NOT have these controls. (PRD §10)
- **FR-038**: A workspace admin MUST be able to delete any dashboard in the workspace. (PRD §9, §10)
- **FR-039**: Instance administrators MUST be able to turn off public dashboards and external metric widgets for the whole instance. (PRD §11)
- **FR-040**: The dashboards feature MUST be controlled by a workspace-level feature flag. (PRD §11)

**Logging and activity**

- **FR-041**: Creating or deleting a dashboard, changing its sharing, and turning Public access on or off MUST appear in the workspace activity feed. (PRD §12)
- **FR-042**: Each digest send MUST be logged with the digest identifier, trigger (scheduled or manual) and recipient count. (PRD §12)
- **FR-043**: External metric fetches MUST record success or failure and latency per workspace, and keep the last error for the badge tooltip. (PRD §12)

### Key Entities

- **Dashboard**: A named board owned by one person, with a sharing level, a grid of widgets, saved default filters, and a public-access state.
- **Dashboard Member**: A link between a dashboard and a workspace member or guest, with a role of editor or viewer.
- **Widget**: A tile on a dashboard. It has a type (number, bar, line, pie, table or external metric), a title, a position and size, and either a Plane-data source or an external source.
- **Plane-data source**: The projects, measure, grouping and filters that define a Plane-data widget.
- **External source**: The URL, optional header, JSON path, unit and refresh interval of an External metric widget, plus its last value, short history and last error.
- **Digest**: A scheduled email for one dashboard, with a schedule, subject, member recipients and up to 20 external addresses.
- **Public link**: A dashboard's public address, which can be turned off or rotated.
- **Embed code**: A signed, time-limited code that lets a wiki page display a dashboard's public view.
- **Workspace dashboard settings**: The workspace's Internal sources, digest sender name and whether public dashboards are allowed.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A 12-widget dashboard loads for a viewer in under 800 ms at the 95th percentile, with 300 people opening it within the same minute.
- **SC-002**: Embedded dashboards load in under 300 ms at the 95th percentile.
- **SC-003**: At least 99% of scheduled digests are delivered within 2 minutes of their scheduled time.
- **SC-004**: 100% of requests for a public page or embed made more than 1 minute after public access is turned off, or after the link is rotated, are refused.
- **SC-005**: In an access audit of a dashboard shared with people who have different project access, no widget value, table row, chart label or CSV row for a viewer includes work from a project that viewer cannot open. This is 0 exceptions.
- **SC-006**: Public pages and embeds contain zero work-item titles, comments, names or contact details in an audit of rendered output.
- **SC-007**: An external metric value appears on its widget within one refresh interval after the source changes, for 99% of successful fetches.
- **SC-008**: A request header value is never returned to a viewer, a public visitor or an embed, in any response, in an audit of the in-app, public and embed responses. This is 0 exceptions.
- **SC-009**: An owner can build a dashboard with three widgets and one digest in under 10 minutes on first use, in usability testing with five workspace admins.
- **SC-010**: Editors can change a widget and see the change in every viewer's view within 10 minutes, and no viewer sees a result from a previous configuration after that window.
- **SC-011**: Data on dashboards opened in the last 7 days is refreshed in the background at least every 10 minutes, and a full refresh cycle for 20,000 active dashboards finishes within 5 minutes.

## Assumptions and decisions

Each of these was an open choice in the PRD or a conflict between PRD requirements. The decision is recorded here. Items marked **Review** should be confirmed by the product owner before planning, because they change who sees data.

1. **Presentation mode is single-dashboard in v1.** Cycling through a playlist of dashboards is deferred to v2 (PRD §14, Q1, "leaning v2").
2. **Digest pictures always use the light theme.** Email clients render light images more reliably (PRD §14, Q2).
3. **No dashboard template gallery in v1.** Templates are deferred past GA (PRD §14, Q3).
4. **The 24-widget limit applies to all plans in v1.** There is no Enterprise override yet (PRD §14, Q4).
5. **Digests, public pages and embeds render from the owner's view.** This is the PRD's explicit rule (FR-22, FR-27) so that a report does not change per reader. Consequence: they show aggregate numbers and labels from any project the owner can open, including projects the reader cannot open. No titles or people are shown on public or embed views, which limits this exposure. **Review**: product owner should confirm that aggregate numbers from private projects may appear on public pages.
6. **Viewer-specific results are cached per viewer scope.** The PRD says cached results are shared, but each viewer's numbers depend on the projects they can open (FR-012). Results are stored separately for each set of visible projects, so a viewer never reads a result computed with broader access. Owner-view results (digests, public pages, embeds, background refresh) are stored separately from viewer results. Consequence: an all-hands with mixed project access shares fewer cache hits than the PRD's 90% target assumes. The 90% target applies to viewers with the same project set.
7. **Revoking public access and rotating links also revokes embed codes.** The PRD requires that turning public access off stops everything (Goals) but also issues 365-day embed codes that are checked without a database lookup (§7.6). Resolution: each dashboard keeps a public-access version, and the embed path checks it against a short-lived cache, so revocation takes effect within 1 minute (FR-035) without a database query on each load. **Review**: this adds one cached lookup per embed load, which must still meet SC-002.
8. **The owner leaving the workspace pauses owner-view outputs.** If the owner is removed from the workspace or loses access to a project, digests pause and public pages and embeds stop rendering until a workspace admin transfers ownership. Workspace admins are notified. The PRD does not cover this case.
9. **External fetches have a fixed safety boundary.** Loopback, link-local and cloud-metadata addresses are always refused, even when listed as Internal sources. Redirects are re-checked, capped at 5. Private ranges are reachable only when listed by a workspace admin (FR-018, FR-021). The PRD's 10-second timeout, 1 MB response cap and 4 KB excerpt apply.
10. **Header values are secret.** They are never shown after save, never sent to non-editors, and never included in public or embed payloads (FR-023, SC-008). When a non-editor duplicates a dashboard (FR-008), the copy keeps the URL and settings but not the header value; the widget is marked as needing credentials. This narrows PRD FR-6, which says the copy carries external-metric settings unchanged. Without this narrowing, a viewer could reuse another person's token. **Review**.
11. **Error excerpts are for editors and owners only.** Test connection and badge tooltips can reveal internal responses, so viewers and public visitors see a generic message (FR-022).
12. **Public visitors get PNG only.** CSV downloads, table rows and drill-ins are not offered publicly, to honor the "numbers, not work" goal (FR-032, FR-033). The PRD's "per widget frame" wording is read as "the PNG download only".
13. **Digest CSV attachments follow the PRD.** External recipients receive the work items behind each Table widget, which can include work-item titles and assignee names. This is the PRD's explicit requirement for digests (FR-021), and it differs from the public page rule. **Review**: privacy review should confirm this before external digests launch. A workspace-level off switch for external digest recipients is a candidate for v2.
14. **Digest unsubscribe removes one recipient from one digest.** It does not remove the person from other digests or from the workspace (FR-028).
15. **Bounced external addresses are not removed automatically in v1.** Automatic suppression is deferred.
16. **External metric history is kept for 30 days.** This supports the optional sparkline. The PRD does not set a retention period.
17. **Refresh applies to recently opened dashboards.** The background refresh covers dashboards opened in the last 7 days, including public and embed views (SC-011). Dashboards not opened in 7 days are computed on first open.
18. **Public access is off per dashboard until an owner or workspace admin turns it on.** The instance and workspace switches default to on, as the PRD states (§11), and both must be on for public access to work (FR-030, FR-039).
19. **Dashboard creation and digest creation are open to all workspace members and admins.** Guests can view dashboards shared with them but cannot create dashboards or digests, which matches the PRD's create rule.
20. **Guests see only work in their own projects, in every view.** This includes Workspace-shared dashboards (FR-012), which the PRD's agency case depends on.
21. **Retention of digest send history is 90 days.** The PRD requires logs but sets no retention.
22. **Rollout dates are out of scope for this spec.** Cloud beta, GA and self-managed timing are planning concerns and are not requirements here.
23. **Existing product concepts are reused, not redesigned.** Project visibility follows the workspace Analytics rule, public pages reuse the existing published-page sharing model, and workspace activity logging and the existing email setup are used. Their internal design belongs to the plan step.
24. **Dashboard widget count, digest count and recipient limits are enforced at save time.** Limits are 24 widgets, 5 digests and 20 external addresses per digest (FR-005, FR-024).

## Dependencies

- Workspace Analytics project-visibility rules (FR-012) must remain the reference for who can see which work.
- The existing published-page sharing model is reused for public links (FR-030).
- Workspace guest roles and the existing workspace webhook URL checks are reused (FR-020).
- The Insights design and copy are in the approved design package (PRD Stakeholders); the empty-state copy "Visualize your progress with dashboards" is already in the product.
