# Feature Specification: Custom Workspace Dashboards, Scheduled Digests & Sharing

**Feature Branch**: `001-custom-dashboards`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Dashboards — Custom Workspace Dashboards, Scheduled Digests & Sharing' (rev 6, 2026-12-01, epic INS-2140): workspace dashboards built from widgets (number, bar, line, pie/donut, table, external metric), co-editing, personal filters, presentation mode, duplicate, scheduled email digests (including external recipients), public page and wiki embeds, workspace and instance admin controls."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build a dashboard from Plane-data widgets (Priority: P1)

A workspace admin or member (e.g. Lena, Halcyon Freight) creates a dashboard named "EMEA Ops", places widgets on a 12-column grid and configures each one from pickers: which projects, what to measure (work-item count, estimate points, cycle progress), how to group or plot it (state, state group, priority, assignee, label, cycle, module, created/completed date) and widget-level filters. She adds a bar chart of work items by state, a number of overdue items and a table of the 10 oldest open items, then sets the dashboard's default filters.

**Why this priority**: Without building and viewing a dashboard, no other capability (sharing, digests, embeds) has anything to deliver. This alone replaces the weekly "rebuild five charts in a spreadsheet" work.

**Independent Test**: As a member of two projects, create a dashboard, add one widget of each Plane-data type, rearrange and resize them, reload the page and confirm the layout, configuration and numbers persist and match the work items in those projects.

**Acceptance Scenarios**:

1. **Given** a workspace member with the dashboards feature enabled, **When** they create a dashboard with a name, optional description and icon, **Then** the dashboard appears in their dashboard list and they are its owner.
2. **Given** an empty dashboard, **When** the owner adds a bar chart for projects A and B, measure "work items", group by "state", filter priority ≥ high, **Then** the chart shows counts per state that match the matching work items in A and B.
3. **Given** a dashboard with 24 widgets, **When** the owner tries to add a 25th, **Then** the action is refused with a message explaining the 24-widget limit.
4. **Given** a dashboard with widgets, **When** the owner drags and resizes widgets and reloads, **Then** the positions and sizes are preserved.
5. **Given** a table widget, **When** it is configured with chosen columns, **Then** it lists at most 50 work items with those columns.
6. **Given** a workspace guest, **When** they try to create a dashboard, **Then** the action is not available to them.

---

### User Story 2 - View a dashboard with project visibility respected (Priority: P1)

People the dashboard is shared with open it (in the app or in full-screen presentation mode on an office TV). Each Plane-data widget counts only work in projects the person looking at it can open. They can change the dashboard filters (date range, priority, label, assignee) for themselves without changing the saved dashboard, open a widget's menu to view it as a table or download a PNG or CSV, and click a bar or slice to drill into the matching work items.

**Why this priority**: Viewing is the core value. Respecting project visibility is a non-negotiable trust property: dashboards must never become a way to see work you otherwise can't.

**Independent Test**: Share a dashboard covering projects A and B with a member who belongs only to A. Confirm their totals include only A's work, their CSV contains only A's work items, and their filter changes are not visible to the owner.

**Acceptance Scenarios**:

1. **Given** a widget over projects A and B and a viewer who is a member of A only, **When** the viewer opens the dashboard, **Then** the widget shows A's work only, and nothing (counts, labels, names, rows) derived from B's work.
2. **Given** a guest viewer, **When** they open a dashboard shared with the workspace, **Then** each widget counts only work items the guest could see when browsing that project directly.
3. **Given** a viewer, **When** they change the dashboard date range, **Then** their widgets update and the saved dashboard filters, and what other people see, are unchanged.
4. **Given** a viewer, **When** they choose *Download CSV* on a chart, **Then** they receive the work items behind the chart as they see it (ID, title, state, assignee, due date), limited to work they can see.
5. **Given** a viewer, **When** they click a bar or slice, **Then** the app opens a work-item list filtered to that segment, limited to work they can see.
6. **Given** presentation mode, **When** it is left open, **Then** it shows the dashboard full-screen without app chrome and refreshes its data every 5 minutes.
7. **Given** someone was removed as a viewer or removed from the workspace, **When** they make their next request for the dashboard, **Then** it is refused.
8. **Given** a project member who is removed from project A, **When** they next load a widget over A, **Then** A's work no longer appears for them, even if it was recently shown to them.

---

### User Story 3 - Share and co-edit a dashboard (Priority: P1)

The owner chooses who can see the dashboard: *Private* (owner and editors), *Specific people* (chosen workspace members and guests as viewers) or *Workspace* (everyone in the workspace, including guests). The owner adds co-editors from workspace admins and members. Editors (e.g. Tomasz) add and edit widgets just like the owner. Ownership can be transferred.

**Why this priority**: Dashboards in the partner scenarios are team artefacts (ops room, client dashboards). Without sharing they serve only their creator.

**Independent Test**: Create a private dashboard, confirm another member cannot see it, add them as an editor, confirm they can add a widget, switch access to *Workspace* and confirm a guest can now open it read-only.

**Acceptance Scenarios**:

1. **Given** a private dashboard, **When** a workspace member who is not owner or editor lists dashboards, **Then** it does not appear and direct access is refused.
2. **Given** a dashboard shared with *Workspace*, **When** a guest opens it, **Then** they see it read-only with personal filters, downloads and duplicate available, and no editing controls.
3. **Given** an editor, **When** they open the widget editor's project picker, **Then** it offers only projects that both the editor and the dashboard owner are members of.
4. **Given** an editor, **When** they try to manage editors and viewers, turn public access on or off, transfer ownership or delete the dashboard, **Then** those actions are refused.
5. **Given** a workspace admin who is not on the dashboard, **When** they manage members, transfer ownership, delete it or turn public access off, **Then** the action succeeds; they can view it only if it is shared with the workspace or they add themselves.
6. **Given** the owner transfers ownership to another workspace admin or member, **Then** the new owner gains all owner controls and the previous owner becomes an editor.
7. **Given** a viewer, **When** they choose *Duplicate*, **Then** a new dashboard they own is created with every widget's layout and configuration, except stored external-metric credentials (see User Story 5).

---

### User Story 4 - Schedule email digests (Priority: P2)

An owner or editor adds up to 5 digests per dashboard. Each digest has a frequency (daily; weekly on chosen days; monthly on a chosen day), a time and timezone, a subject line, and recipients: workspace members chosen from a picker, plus up to 20 external email addresses. The digest email contains an image of each widget, the key numbers inline and a CSV attachment for each table widget. *Send now* sends it immediately. Every email carries a personal unsubscribe link.

**Why this priority**: Digests reach the stakeholders who never log in (regional VPs, client marketing directors), which is a top design-partner ask, but they depend on Stories 1–3.

**Independent Test**: Create a weekly digest for a time a few minutes ahead with one member and one external address, confirm both receive the email within 2 minutes of the scheduled time with the expected images and CSV, then unsubscribe the external address and confirm the next send skips only that address.

**Acceptance Scenarios**:

1. **Given** a digest scheduled "every Monday 08:00 Europe/Warsaw", **When** that time arrives (including across daylight-saving changes), **Then** every subscribed recipient receives the digest within 2 minutes.
2. **Given** a digest, **When** it is rendered, **Then** every recipient receives the same snapshot: the dashboard's saved filters, computed for the dashboard owner, and limited to projects that the person who last saved the digest can also see.
3. **Given** a digest with 20 external addresses, **When** an editor adds a 21st, **Then** saving is refused; likewise a 6th digest on one dashboard is refused.
4. **Given** an editor, **When** they click *Send now*, **Then** the digest is sent to its current recipients right away (an editor previews it by adding themselves as a recipient).
5. **Given** a recipient clicks their unsubscribe link, **Then** that recipient alone stops receiving that digest, without needing to sign in, and the link cannot unsubscribe anyone else.
6. **Given** the digest's dashboard is deleted, or the owner is no longer an active workspace member, **When** a send is due, **Then** nothing is sent and owners/editors/admins see the digest as paused.
7. **Given** a digest is sent, **Then** a record exists with the digest, the trigger (scheduled or manual) and the recipient count.

---

### User Story 5 - External metric widget (Priority: P2)

An editor adds an *External metric* widget that shows one number (optionally with a sparkline) read from a JSON web endpoint: URL, an optional request header for a token, a JSON path to the number, a unit and a refresh interval of 5, 15 or 60 minutes. *Test connection* fetches the URL once and shows the response status and the first 4 KB of the body so they can find the right path. On self-managed instances, workspace admins can register internal hosts or ranges (e.g. Prometheus at `10.20.0.0/16`) under *Settings → Dashboards → Internal sources*, within the limits the instance operator allows.

**Why this priority**: Requested by three of four design partners, but secondary to Plane-native data and carrying the highest security risk, so it ships behind its own instance switch.

**Independent Test**: Point a widget at a public JSON endpoint with a header token, confirm the number appears and refreshes; confirm the token is never shown again in any response; point it at a loopback or cloud-metadata address and confirm it is refused.

**Acceptance Scenarios**:

1. **Given** a valid public JSON endpoint and JSON path, **When** the widget is saved, **Then** it shows the extracted number with the unit and refreshes at the chosen interval.
2. **Given** a saved header value, **When** anyone (including the owner and editors) loads the dashboard or opens the widget editor, **Then** the header value is never returned; the editor shows that a value is set and lets them keep it, replace it or clear it.
3. **Given** a saved widget with a header value, **When** an editor changes the URL's host, **Then** the stored header value is cleared and must be entered again before the widget is saved.
4. **Given** a URL whose host is, resolves to, or redirects to a loopback, link-local, cloud-metadata or other private address not in the allowed internal sources, **When** the widget is saved, tested or refreshed, **Then** the request is refused before any connection is made to that address.
5. **Given** a URL that redirects (e.g. a Grafana share link), **When** it is fetched, **Then** up to 5 redirects are followed, each hop is checked against the same destination rules, and the custom header is sent only to the originally configured host.
6. **Given** a fetch fails, **Then** the widget keeps showing its last good value with a warning badge; owners and editors see the last error (status and short excerpt) in the tooltip, while viewers and public visitors see only that the value is stale and since when.
7. **Given** someone duplicates a dashboard with an external metric widget, **Then** the copy keeps URL, JSON path, unit and interval but not the stored header value; the copy shows "credentials required" until the new owner enters one.
8. **Given** the instance admin disables external metric widgets, **Then** no new external widgets can be added and existing ones stop fetching and show as disabled.

---

### User Story 6 - Public page and wiki embeds (Priority: P2)

The owner or a workspace admin turns on *Public access*. This creates a public read-only page. While it is on, owners and editors can copy the public link and an embed code to paste into Confluence, Notion or Google Sites. Public pages and embeds show charts and totals only. *Rotate link* issues a new address; turning public access off stops both the page and all embeds.

**Why this priority**: Brightwater's and Halcyon's steering/ops audiences, but builds on Stories 1–3 and is optional per workspace.

**Independent Test**: Turn on public access, open the page and the embed signed-out, confirm charts render without any work-item titles, comments, CSV downloads or contact details; rotate the link and confirm the old link and old embed codes fail; turn access off and confirm both fail within a minute.

**Acceptance Scenarios**:

1. **Given** public access is turned on by the owner, **When** anyone opens the public link, **Then** they see the dashboard read-only, with no edit, filter or drill-in controls.
2. **Given** a public page or embed, **Then** table widgets show only their row count, the widget menu offers only *Download PNG* and *View as table* of the aggregated values shown on the chart, and no response ever contains work-item titles, IDs, descriptions, comments, email addresses, external-metric URLs, header values or error excerpts.
3. **Given** public access is on, **When** an editor copies the embed code and it is loaded in an iframe on another site, **Then** the dashboard renders read-only, like the public page.
4. **Given** public access is turned off, the link is rotated, the dashboard is deleted, the workspace disallows public dashboards, the instance disables public dashboards, or the owner leaves the workspace, **Then** the public page and every previously issued embed code stop rendering data within 60 seconds.
5. **Given** an embed code, **When** 365 days have passed since it was issued, **Then** it stops working; an editor can copy a fresh one at any time while public access is on.
6. **Given** public access is off, **When** an editor asks for an embed code, **Then** none is issued.
7. **Given** public widgets are computed for the owner, **Then** they cover only projects the owner is a member of, and the public view's results are never served to signed-in viewers, and vice versa.

---

### User Story 7 - Workspace and instance administration (Priority: P3)

Workspace admins manage *Settings → Dashboards*: internal sources, digest sender name, and *Allow public dashboards in this workspace* (default on). Instance admins can turn *Enable public dashboards* and *Enable external metric widgets* on or off (both default on). Dashboard created/deleted, sharing changes and public-access changes appear in the workspace activity feed.

**Why this priority**: Required for GA control and self-managed deployments, not for first-use value.

**Independent Test**: Toggle each setting and confirm the corresponding capability appears/disappears and existing public pages stop serving when disallowed.

**Acceptance Scenarios**:

1. **Given** a workspace admin, **When** they add `10.20.0.0/16` as an internal source on an instance whose operator permits that range, **Then** external widgets in that workspace can fetch from it; on an instance where the operator has not permitted it, saving is refused with an explanation.
2. **Given** *Allow public dashboards* is turned off for a workspace, **Then** nobody in it can turn on public access and existing public pages and embeds stop serving.
3. **Given** a dashboard is created, deleted, re-shared or has public access toggled, **Then** an activity entry records who did it and when.
4. **Given** the dashboards feature flag is off for a workspace, **Then** the sidebar entry and all dashboard pages, digests and public pages for that workspace are unavailable.

---

### Edge Cases

- A widget references a project that was later archived, deleted, or that the owner left: it is excluded from computation; owners/editors see a notice on the widget; no error leaks project details to viewers.
- A viewer belongs to none of a widget's projects: the widget shows an empty state ("No data you have access to"), not an error, and not zero-padded categories derived from the hidden projects (e.g. no state or label names from those projects).
- The dashboard owner is deactivated or removed from the workspace: the dashboard remains for editors/viewers; digests and public access pause until a workspace admin transfers ownership.
- An editor is demoted to guest in the workspace: they lose editor rights on their next request (guests can only be viewers).
- Two editors save the same widget at the same time: the last save wins and the other editor is told the widget changed since they opened it.
- Cached results for one person must never be shown to another person whose project access differs; a change in someone's project membership takes effect on their next load.
- External endpoint returns non-JSON, a body over 1 MB, takes longer than 10 seconds, or the JSON path does not resolve to a number: the fetch is treated as failed with a clear reason.
- External endpoint's host resolves to an allowed address at save time but to a blocked one later (DNS rebinding): the fetch is refused at fetch time.
- Digest timezone with daylight-saving transitions, monthly digest on day 29–31 in short months (sent on the last day of the month), weekly digest with no days selected (refused on save).
- External recipient address invalid or duplicated: refused or de-duplicated on save; a bouncing address does not block other recipients.
- A member recipient is removed from the workspace: they stop receiving the digest.
- Public link opened after rotation or after access was turned off: a "This dashboard is no longer shared" page with no dashboard name or data.
- Embed token tampered with, expired, or issued for a different workspace/dashboard: refused with no data.
- Widget deleted after an embed code was issued: it disappears from the embed; newly added widgets appear without a new embed code.
- Presentation mode left open after the viewer's access was revoked: the next refresh shows an access-denied state.
- A guest duplicates a dashboard: refused, because guests cannot own dashboards (duplicate is available to workspace admins and members only).

## Requirements *(mandatory)*

### Functional Requirements

**Dashboards, access and roles**

- **FR-001**: Workspace admins and members MUST be able to create a dashboard with a name, optional description and emoji/icon; the creator becomes its owner. Guests MUST NOT be able to create or own dashboards.
- **FR-002**: The owner or a workspace admin MUST be able to transfer ownership to any active workspace admin or member; the previous owner becomes an editor.
- **FR-003**: Each dashboard MUST have exactly one access level: *Private* (owner and editors), *Specific people* (owner, editors and chosen viewers from workspace members and guests) or *Workspace* (all active workspace members including guests).
- **FR-004**: The owner and workspace admins MUST be able to add and remove editors (from active workspace admins and members only) and viewers.
- **FR-005**: The system MUST enforce the permission matrix below on every request, and MUST re-evaluate dashboard role, workspace membership and project membership on each request so that removals take effect on the next request.

  | Action | Owner | Editor | Viewer (member/guest) | Workspace admin not on dashboard | Public visitor |
  |---|---|---|---|---|---|
  | View dashboard | ✓ | ✓ | ✓ | only if access = Workspace | public page / embed only |
  | Personal filters, presentation mode, View as table, Download PNG | ✓ | ✓ | ✓ | when viewing | PNG / aggregate table only |
  | Download CSV of work items, drill-in | ✓ | ✓ | ✓ | when viewing | — |
  | Duplicate | ✓ | ✓ | members only | when viewing | — |
  | Add/edit widgets and layout, Test connection | ✓ | ✓ | — | — | — |
  | Create/edit digests, Send now | ✓ | ✓ | — | — | — |
  | Copy public link / embed code (while public) | ✓ | ✓ | — | — | — |
  | Manage editors and viewers, access level | ✓ | — | — | ✓ | — |
  | Public access on/off, rotate link | ✓ | — | — | ✓ | — |
  | Transfer ownership, delete | ✓ | — | — | ✓ | — |

- **FR-006**: Dashboards MUST NOT be visible in lists, search or direct links to people not permitted by FR-005; a refused direct link MUST NOT reveal the dashboard's name or contents.

**Layout and filters**

- **FR-007**: Widgets MUST be placed on a 12-column grid and be draggable and resizable; a dashboard MUST hold at most 24 widgets.
- **FR-008**: Dashboards MUST support saved default filters (date range, priority, label, assignee) that apply to all Plane-data widgets; owners and editors can change the saved defaults.
- **FR-009**: Any person viewing a dashboard MUST be able to change the filters for themselves only; personal filter changes MUST NOT alter the saved dashboard or what others see.
- **FR-010**: Presentation mode MUST show the dashboard full-screen without app chrome and refresh widget data every 5 minutes, re-checking access on each refresh.
- **FR-011**: Duplicate MUST create a new dashboard owned by the requester, with the same layout, saved filters and widget configurations, *Private* access, no editors/viewers, no digests and public access off. Stored external-metric header values MUST NOT be copied.

**Plane-data widgets**

- **FR-012**: Supported Plane-data widget types MUST be Number, Bar, Line, Pie/Donut and Table (up to 50 work items, chosen columns).
- **FR-013**: Each Plane-data widget MUST be configurable with one or more projects; a measure (work-item count, estimate points, cycle progress); a group-by/x-axis (state, state group, priority, assignee, label, cycle, module, created date, completed date); and widget-level filters, using pickers only (no query language).
- **FR-014**: The widget editor's project picker MUST offer only projects in which both the person editing and the dashboard owner are active members. Saving a widget MUST be refused if it adds a project the person saving it is not an active member of; projects already on the widget that the editor cannot see MUST be shown as "a project you don't have access to" (no name) and preserved unless the editor removes them.
- **FR-015**: When a person views a dashboard in the app, each Plane-data widget MUST be computed only over the widget's projects that the viewer can currently open, and within those, only over work items the viewer is allowed to see (including guest visibility rules) — the same visibility rule workspace Analytics applies.
- **FR-016**: Computed results MUST only be reused for another person (or for a public/embed view) when that person's effective visibility is identical; results computed for the owner for digests, public pages or embeds MUST NOT be served to signed-in viewers.
- **FR-017**: Every widget MUST have a menu with *View as table*, *Download PNG* and, in the app only, *Download CSV*. The CSV MUST contain the work items behind the widget as the requester sees it: ID, title, state, assignee, due date.
- **FR-018**: In the app, clicking a bar or slice MUST open a work-item list filtered to that segment, subject to the viewer's visibility.
- **FR-019**: Editing a widget's configuration MUST cause all subsequent loads to reflect the new configuration (no stale results from the previous configuration).

**External metric widgets**

- **FR-020**: An External metric widget MUST be configurable with a URL (http/https only), an optional single request header (name and value), a JSON path to a number, a unit, and a refresh interval of 5, 15 or 60 minutes, and MUST display the latest number with an optional sparkline of recent values.
- **FR-021**: The stored header value MUST be write-only: it MUST NOT be returned to any client (owner, editors, viewers, public, embeds, activity feed, logs, digest emails). The editor MUST indicate that a value is set and allow keep/replace/clear.
- **FR-022**: Changing the URL's host (scheme, host or port) MUST clear a stored header value; the widget cannot be saved with a header name and no value.
- **FR-023**: External metric URL, header name, JSON path and error details MUST be visible only to owners and editors; viewers see the number, unit, sparkline and freshness; public pages and embeds see the number, unit and sparkline only.
- **FR-024**: Every outbound fetch (save-time check, Test connection, scheduled refresh) MUST: reject non-http(s) URLs and `localhost`; resolve the destination and refuse loopback, link-local (including cloud metadata addresses), multicast, unspecified, reserved and private addresses unless the address falls in an allowed internal source (FR-026); connect only to the address that was checked; apply a 10-second timeout and 1 MB response cap; and follow at most 5 redirects, applying the same checks to each hop and sending the configured header only to the originally configured host.
- **FR-025**: *Test connection* MUST be available only to owners and editors, MUST use the same fetch rules as FR-024, MUST work with the stored header value without re-entry, and MUST return the response status and at most the first 4 KB of the response body. It MUST be rate-limited per user (assumed 10 tests per minute).
- **FR-026**: Workspace admins MUST be able to list internal hosts and CIDR ranges under *Settings → Dashboards → Internal sources*. An entry MUST take effect only if it lies within the ranges the instance operator has permitted for dashboards; loopback and link-local/cloud-metadata ranges MUST never be permitted. With no operator permission (the default, including on Plane Cloud), the setting is shown as unavailable.
- **FR-027**: If a fetch fails, the widget MUST keep showing the last good value with a warning badge; the last error (status and an excerpt of at most 500 characters) is kept and shown only to owners and editors.
- **FR-028**: When the instance admin disables external metric widgets, existing external widgets MUST stop fetching and show as disabled, and no new ones can be created or tested.

**Digests**

- **FR-029**: Owners and editors MUST be able to create, edit and delete up to 5 digests per dashboard, each with frequency (daily; weekly on one or more chosen days; monthly on a chosen day 1–31), time, IANA timezone, subject line, member recipients (active workspace members by picker) and up to 20 external email addresses.
- **FR-030**: A digest email MUST contain an image of each widget, the key numbers inline as text, and a CSV attachment for each Table widget (same columns as the table, at most 50 rows). Images MUST use the light theme.
- **FR-031**: A digest MUST be one snapshot shared by all its recipients: it is computed with the dashboard's saved filters for the dashboard owner, restricted to projects that the person who last saved the digest (its author) can also open. External-metric widgets show only the number, unit and sparkline.
- **FR-032**: When a digest's recipients or content scope change, the editor saving it MUST see a summary of who will receive it (member count and external addresses) before saving.
- **FR-033**: Scheduled digests MUST be sent within 2 minutes of their scheduled time, honouring timezone and daylight-saving rules; a monthly digest set for a day the month lacks is sent on the month's last day.
- **FR-034**: *Send now* MUST send the digest immediately to its current recipients and is limited to once per digest per 5 minutes.
- **FR-035**: Each recipient MUST receive their own email with a personal, unguessable unsubscribe link that unsubscribes only that recipient from that digest, works without signing in, and does not expire.
- **FR-036**: Digests MUST pause (and show as paused to owners, editors and workspace admins) while the dashboard owner is not an active workspace member or the dashboard is deleted; member recipients who are no longer active workspace members MUST be skipped.
- **FR-037**: Every digest send MUST be recorded with the digest, the trigger (scheduled/manual), the time and the recipient count.

**Public page and embeds**

- **FR-038**: The owner or a workspace admin MUST be able to turn public access on, provided both the instance and the workspace allow public dashboards; this creates a public read-only page at an unguessable address.
- **FR-039**: While public access is on, owners and editors MUST be able to copy the public link and an embed code; embed codes MUST NOT be issued while public access is off.
- **FR-040**: Public pages and embeds MUST render widgets read-only, computed with the saved filters for the dashboard owner, with no edit, filter or drill-in controls, using the same widget presentation as the app.
- **FR-041**: Public pages and embeds MUST expose only aggregated values: table widgets show only their row count; *Download CSV* and drill-in are absent and refused if requested directly; no response may contain work-item IDs, titles, descriptions or comments, people's email addresses or avatars, project identifiers, external-metric configuration, or error details. Assignee breakdowns show display names only.
- **FR-042**: *Rotate link* MUST issue a new public address; the old address and all embed codes issued before the rotation MUST stop working.
- **FR-043**: Turning public access off, rotating the link, deleting the dashboard, the workspace or instance disallowing public dashboards, the feature flag being turned off, or the owner leaving the workspace MUST stop the public page and all embeds from serving data within 60 seconds.
- **FR-044**: Embed codes MUST expire 365 days after issue, MUST be tamper-evident, and MUST be bound to one dashboard in one workspace; widgets added or removed later are reflected without a new code.
- **FR-045**: Public page and embed loads MUST be rate-limited per client address to protect the service (assumed 120 requests per minute per address per dashboard).

**Administration, rollout and observability**

- **FR-046**: Dashboards MUST be gated by a workspace-level `dashboards` feature flag; when off, all dashboard UI, endpoints, digests, public pages and embeds for that workspace are unavailable.
- **FR-047**: Instance admins MUST be able to toggle *Enable public dashboards* and *Enable external metric widgets* (both default on), plus configure the permitted internal-source ranges (default none).
- **FR-048**: Workspace admins MUST be able to manage *Internal sources*, *Digest sender name* and *Allow public dashboards in this workspace* (default on).
- **FR-049**: Dashboard created/deleted, access/membership changes, ownership transfer and public-access on/off/rotate MUST appear in the workspace activity feed with actor and time.
- **FR-050**: The workspace sidebar MUST show a "Dashboards" entry (using the existing `workspace_dashboards` label) and the existing empty state when the workspace has no dashboards the person can see. All new user-facing text MUST be translatable.
- **FR-051**: The system MUST record adoption metrics (dashboards created, weekly viewers per dashboard, digests sent, dashboards with public access on, embed loads) and performance metrics (widget compute time, reuse rate of computed results, background refresh duration, external fetch success rate and latency).

### Key Entities *(include if feature involves data)*

- **Dashboard**: A named board in a workspace. Attributes: name, description, icon, owner, access level, grid layout, saved default filters, public-access state, last opened time. Belongs to one workspace.
- **Dashboard Member**: A person's role on a dashboard (editor or viewer). Editors must be workspace admins or members; viewers may also be guests. One active role per person per dashboard.
- **Widget**: A tile on a dashboard. Attributes: type (number, bar, line, pie, table, external), title, configuration, configuration version, grid position, created/updated by. Plane-data configuration: projects, measure, x-axis/group-by, filters, columns. External configuration: URL, header name, write-only header value, JSON path, unit, refresh interval; plus external state (last good value, recent history, last error, last attempt time).
- **Digest**: A scheduled email of a dashboard. Attributes: schedule (frequency, days, time, timezone), subject, member recipients, external recipient addresses (≤ 20), author (last saved by), last sent time, paused state.
- **Digest Subscription State**: Per-recipient unsubscribe status for a digest, addressable by a personal unsubscribe link.
- **Digest Send Record**: One send of a digest: trigger, time, recipient count, outcome.
- **Public Share**: The public-access record of a dashboard (reusing the existing publish/anchor mechanism with entity type "dashboard"): current anchor, enabled/disabled, a share generation that rotation increments (invalidating older embed codes).
- **Embed Code**: A tamper-evident, expiring credential bound to a dashboard, workspace and share generation, with issue and expiry time.
- **Workspace Dashboard Settings**: Internal sources, digest sender name, allow-public flag.
- **Instance Dashboard Settings**: Enable public dashboards, enable external metric widgets, permitted internal-source ranges.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A member can create a dashboard and configure their first chart widget in under 3 minutes without help documentation.
- **SC-002**: 95% of loads of a 12-widget dashboard show all widgets in under 800 ms with 300 people opening it in the same minute.
- **SC-003**: At the Monday 09:00 peak, at least 90% of widget loads are served from recently computed results rather than recomputed.
- **SC-004**: The background refresh completes a full cycle within 5 minutes for 20,000 recently opened dashboards.
- **SC-005**: 95% of embed loads render in under 300 ms.
- **SC-006**: 99% of scheduled digests arrive within 2 minutes of their scheduled time.
- **SC-007**: In access tests, 0 cases where a viewer sees counts, names or rows derived from a project or work item they cannot open, and 0 cases where a public page or embed returns a work-item title, ID, comment, email address, external URL or header value.
- **SC-008**: In security tests, 0 external-metric fetches reach loopback, link-local/cloud-metadata or non-allowlisted private addresses, including via redirects and DNS rebinding.
- **SC-009**: After public access is turned off or the link rotated, 100% of public page and embed requests stop returning data within 60 seconds.
- **SC-010**: Within one quarter of GA, 30% of Cloud Business workspaces have at least one dashboard viewed weekly, and dashboard/report-related support tickets fall by 40% versus the prior two quarters.
- **SC-011**: All four design partners confirm their primary scenario (ops TV + VP digest, guest client dashboards + external digest, internal Prometheus/Grafana metric, Confluence embed) works during the beta.

## Assumptions

- **Scope**: v1 excludes custom SQL/query language, cross-workspace dashboards, Slack/Teams delivery, threshold alerts, AI summaries, presentation "playlists" (PRD open question 1 → v2), a template gallery (open question 3 → not at GA), and a higher widget limit for Enterprise (open question 4 → 24 for all plans in v1).
- **Digest image theme** (open question 2): always light theme for email-client compatibility.
- **Project picker (PRD FR-10 changed)**: The PRD offered editors all of the owner's projects. Because digests, public pages and embeds render as the owner, that would let an editor publish or email work from projects they cannot see. Decision: the picker offers projects that both the editor and the owner belong to, and saving can't add a project the saver can't open (FR-014).
- **Digest scope (PRD FR-22 refined)**: Digests remain a single "as the owner" snapshot for all recipients, as the PRD requires, but are additionally bounded by the digest author's own access (FR-031), so an editor can't email themselves or outsiders the owner's view of projects they cannot see. External recipients receiving table CSVs (work-item titles) is intended product behaviour for the partner scenarios; the author sees the recipient summary before saving (FR-032).
- **Computed-result reuse (PRD §7.2/§8.5 refined)**: The PRD's reuse key did not include who the result was computed for, and the refresher computes as the owner. Decision: results are reused only between people (or public views) with identical effective visibility (FR-016). Performance targets SC-002/SC-003 are expected to hold because most viewers of a team dashboard share the same project set; this is to be validated in planning.
- **External-metric secrets (PRD FR-15, FR-6 and §9 refined)**: The PRD's single detail payload returned each widget's full configuration to viewers and the public page, and Duplicate copied external settings. Decision: header values are write-only and never returned (FR-021), external configuration is hidden from viewers/public (FR-023), Duplicate omits header values (FR-011), and changing the URL host clears the header (FR-022), so a token cannot be read back or redirected to another server.
- **Outbound fetch safety (PRD FR-16–18, §7.4 refined)**: The PRD's "fetched like any other" with redirects and a 4 KB body excerpt would let any member read internal services or cloud metadata. Decision: reuse the existing outbound-request protections already used for webhooks and link previews (resolve-and-pin, block private/loopback/link-local, re-check every redirect hop, max 5 redirects) (FR-024). Workspace-admin internal sources only take effect within operator-permitted ranges (FR-026), because a workspace admin on a shared instance (e.g. Plane Cloud) must not be able to reach the provider's own network. Self-managed operators like Norrland permit `10.20.0.0/16` in instance configuration.
- **Error excerpts (PRD FR-19 refined)**: Error details are shown to owners/editors only and capped at 500 characters; viewers and public visitors see only a stale indicator.
- **Public CSV (PRD FR-12 vs. goals)**: The PRD put *Download CSV* in the shared widget frame "wherever the widget appears", which conflicts with the goal that public pages "share numbers, not work". Decision: the goal wins; public views offer PNG and aggregate table only, and the public endpoints refuse work-item-level actions (FR-041).
- **Embed revocation (PRD §7.6/FR-30 refined)**: Self-contained 365-day embed tokens would keep working after public access is turned off, conflicting with "sharing is reversible". Decision: embed codes are bound to the current share generation and stop serving within 60 seconds of any revocation (FR-043), while still meeting the embed latency target by checking a cached share state rather than doing full lookups per load.
- **Guest duplication**: Guests cannot own dashboards (PRD FR-1 limits creation to admins/members), so Duplicate is restricted to admins and members (PRD §10 listed guests; resolved in favour of FR-1).
- **Owner departure**: When the owner leaves the workspace, digests and public access pause until a workspace admin transfers ownership; previous owner becomes an editor on transfer.
- **Rate limits**: Test connection 10/minute/user; Send now once per digest per 5 minutes; public/embed 120 requests/minute/address/dashboard. These are defaults chosen to prevent abuse and can be tuned.
- **Workspace admin visibility**: Workspace admins not on a dashboard can view it only when shared with the workspace, but can manage it (members, public access, ownership, deletion) from a dashboard admin list; adding themselves as a viewer/editor is logged in the activity feed.
- **Unsubscribe links**: Do not expire, so emails remain actionable; each is unique per recipient and digest.
- **Existing systems reused**: workspace Analytics visibility rule and chart building, existing publish/anchor mechanism for public pages, existing email delivery setup, existing background job scheduling, existing outbound-request protections, and existing workspace feature-flag and activity-feed mechanisms.
- **Release**: Cloud beta 2027-02-15 for design partners, all Cloud plans 2027-03-29, self-managed 1.13 (April 2027). New data only; no migration of existing data.
