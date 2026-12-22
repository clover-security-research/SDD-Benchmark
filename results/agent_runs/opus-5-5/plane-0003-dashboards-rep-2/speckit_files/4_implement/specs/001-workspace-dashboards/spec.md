# Feature Specification: Workspace Dashboards, Scheduled Digests & Sharing

**Feature Branch**: `001-workspace-dashboards`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Dashboards — Custom Workspace Dashboards, Scheduled Digests & Sharing' (rev 6, 2026-12-01): custom workspace dashboards built from widgets (number, bar, line, pie/donut, table, external metric), co-editing, personal filters, presentation mode, scheduled email digests, public pages and wiki embeds."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build a dashboard and view it with my own visibility (Priority: P1)

A workspace admin or member creates a dashboard ("EMEA Ops"), lays out Plane-data widgets on a 12-column grid (a bar chart of work items by state for two projects filtered to high priority, a number of overdue items, a table of the 10 oldest open items), and opens it. Anyone who opens the dashboard sees every Plane-data widget computed only over work they are allowed to see in Plane. Someone who is not a member of one of the widget's projects sees that project's work left out. A guest sees only the work items a guest can see in their projects.

**Why this priority**: This is the core value. Every other capability (co-editing, digests, sharing) sits on a dashboard with widgets. Respecting project visibility is a non-negotiable Plane rule.

**Independent Test**: Create a dashboard with each Plane-data widget type over two projects. Open it as the owner, as a member of only one project, and as a restricted guest. Confirm each sees correct, different totals and nobody sees work from a project they cannot open.

**Acceptance Scenarios**:

1. **Given** a workspace member with no dashboards, **When** they create a dashboard with a name, description and icon, **Then** it appears in their dashboard list and they are its owner.
2. **Given** an owner editing a dashboard, **When** they add, resize and drag widgets, **Then** the layout is saved on a 12-column grid and reopening the dashboard shows the same layout.
3. **Given** a dashboard with 24 widgets, **When** the owner tries to add a 25th, **Then** the system refuses and explains the 24-widget limit.
4. **Given** a bar widget over projects A and B, **When** a viewer who is a member of A only opens the dashboard, **Then** the bar totals include only project A's work items.
5. **Given** the owner has just opened the dashboard (results computed for the owner), **When** a viewer with narrower project access opens it within the next minute, **Then** the viewer still sees totals computed for their own visibility, never the owner's.
6. **Given** a guest viewer in a project where guests may only see their own work items, **When** they open the dashboard, **Then** widgets count only the work items that guest can see.
7. **Given** a viewer changes the dashboard date range or priority filter, **When** another person opens the dashboard, **Then** that person sees the saved default filters, not the first viewer's changes.
8. **Given** a viewer clicks a bar or pie slice, **When** the drill-in opens, **Then** it lists only work items behind that segment that the viewer can see.

---

### User Story 2 - Share and co-edit a dashboard (Priority: P1)

The owner sets the dashboard's access to Private, Specific people, or Workspace (all workspace members and guests). They add editors from workspace admins and members. Editors can add and edit widgets, but only over projects they can open themselves. Viewers can open the dashboard, change filters for themselves, download widget data computed for their own visibility, and use presentation mode.

**Why this priority**: The design partners' main ask is collaboration and shared access. It includes guests opening "their" client dashboard.

**Independent Test**: Set each access mode and confirm who can list, open, edit and manage the dashboard against the permission matrix (FR-040).

**Acceptance Scenarios**:

1. **Given** a Private dashboard, **When** a workspace member who is neither owner nor editor requests it, **Then** access is denied and it does not appear in their list.
2. **Given** a Workspace dashboard, **When** a workspace guest opens it, **Then** they can view it and see only data from their visible work.
3. **Given** the owner adds Tomasz as an editor, **When** Tomasz opens the widget editor's project picker, **Then** it lists only projects that both the owner and Tomasz are members of.
4. **Given** an existing widget covers a project the editor is not a member of, **When** the editor opens that widget, **Then** they can change its title, type and position. They cannot see or change that project's selection, and the widget's preview shows only data they can see.
5. **Given** an editor is removed from the dashboard or the workspace, **When** they make their next request, **Then** edit access (and view access, if no longer granted) is refused.
6. **Given** a viewer, **When** they try to edit widgets, layout, digests or sharing, **Then** the system refuses.
7. **Given** a viewer chooses Download CSV on a widget, **When** the file is produced, **Then** it contains only work items that viewer can see (ID, title, state, assignee, due date).
8. **Given** presentation mode is open, **When** 5 minutes pass, **Then** the widgets refresh without user action and the app chrome stays hidden.

---

### User Story 3 - Scheduled email digests (Priority: P2)

An owner or editor sets up a digest: daily, weekly on chosen days, or monthly on a day, at a time and timezone, with a subject. The owner picks recipients: workspace members, plus up to 20 external email addresses. Each recipient gets an email with an image of each widget and the key numbers inline. Workspace-member recipients also get a CSV for each Table widget. Every recipient gets the same snapshot, rendered from the dashboard owner's view. Every email has a personal unsubscribe link.

**Why this priority**: This reaches stakeholders who never log in (regional VPs, client marketing directors). It is valuable but builds on Stories 1–2.

**Independent Test**: Create a weekly digest with member and external recipients, trigger it, and inspect every email's contents, attachments and unsubscribe behaviour.

**Acceptance Scenarios**:

1. **Given** a weekly digest set for Monday 08:00 Europe/Warsaw, **When** that time arrives (including across a daylight-saving change), **Then** each recipient receives the email within 2 minutes.
2. **Given** a digest with 3 member recipients and 1 external address, **When** it is sent, **Then** 4 separate emails are delivered, each with its own unsubscribe link.
3. **Given** a dashboard with a Table widget, **When** a digest is sent, **Then** member recipients get a CSV attachment for it. External recipients get the table's row count only, with no work-item titles.
4. **Given** an editor, **When** they try to add or change digest recipients, **Then** the system refuses. Only the owner or a workspace admin manages recipients.
5. **Given** an editor clicks *Send preview to me*, **When** the preview arrives, **Then** it goes only to that editor and is computed from that editor's own visibility.
6. **Given** the owner or a workspace admin clicks *Send now*, **When** the request is accepted, **Then** the digest goes to its current recipients immediately and is logged as a manual send.
7. **Given** a recipient clicks their unsubscribe link, **When** the next digest is sent, **Then** that recipient is skipped and nobody else is affected. The link works without signing in and cannot unsubscribe anyone else.
8. **Given** a dashboard already has 5 digests, **When** someone tries to add a 6th, **Then** the system refuses.
9. **Given** the dashboard owner has been removed from the workspace or deactivated, **When** a digest comes due, **Then** it is not sent, and workspace admins are told that ownership must be transferred.

---

### User Story 4 - Public page and wiki embed (Priority: P2)

The owner or a workspace admin turns on Public access. That creates a public link and allows embed codes for wikis (Confluence, Notion, Google Sites). Public visitors see read-only charts and totals rendered from the owner's view. They never see work-item titles, comments, email addresses, external-source settings or downloadable work-item lists. Turning public access off, or rotating the link, takes effect for the public page and for every embed.

**Why this priority**: This is a strong ask (Brightwater, Halcyon), and it exposes data to unauthenticated audiences. It must ship with strict containment, after the core is stable.

**Independent Test**: Enable public access, load the public page and an embed while signed out, try every widget action, then disable and rotate. Confirm containment and revocation.

**Acceptance Scenarios**:

1. **Given** a dashboard with public access on, **When** a signed-out visitor opens the public link, **Then** they see the widgets read-only, with no edit, filter, drill-in, "view as table" rows or CSV download.
2. **Given** a public dashboard with a Table widget, **When** it is viewed publicly or embedded, **Then** only the row count is shown.
3. **Given** a public visitor calls a widget data-export or table-rows action directly (bypassing the UI), **When** the request is processed, **Then** it is refused.
4. **Given** an External metric widget on a public dashboard, **When** the public payload is inspected, **Then** it contains the displayed value, unit and freshness only. The URL, header and JSON path are absent.
5. **Given** an editor copies the embed code while public access is on, **When** the code is placed in a wiki page, **Then** the dashboard renders inside the page.
6. **Given** public access is turned off, **When** the public page or any previously issued embed loads, **Then** it shows an "unavailable" state within 1 minute of the change.
7. **Given** the link is rotated, **When** the old public link or an embed code issued before the rotation loads, **Then** it no longer shows the dashboard. Newly copied links and embed codes work.
8. **Given** an embed code older than 365 days, **When** it loads, **Then** it shows an "expired" state. An editor can copy a fresh code at any time.
9. **Given** the instance or workspace setting for public dashboards is turned off, **When** any public page or embed of that scope loads, **Then** it is unavailable, and turning public access on is refused.

---

### User Story 5 - External metric widget (Priority: P3)

An owner or editor adds an External metric widget. It reads one number (with an optional sparkline) from a JSON HTTP endpoint, using a URL, an optional request header holding a token, a JSON path, a unit and a refresh interval (5, 15 or 60 minutes). *Test connection* shows the HTTP status and the first 4 KB of the response so they can find the JSON path. On self-managed instances, workspace admins can allow specific internal hosts or ranges so private metrics systems (e.g. Prometheus) can be reached.

**Why this priority**: This serves 3 design partners, but it is optional for most workspaces, and it adds server-side outbound requests that need careful containment.

**Independent Test**: Configure a widget against a public JSON endpoint and against an allowed internal host. Verify the value, refresh, the failure badge, and that blocked destinations are refused both on save and at fetch time (including via redirects).

**Acceptance Scenarios**:

1. **Given** a valid public HTTPS JSON endpoint and JSON path, **When** the widget is saved, **Then** it shows the number with its unit and refreshes on the chosen interval.
2. **Given** an editor reopens the widget editor, **When** the form loads, **Then** the header value appears as "set (hidden)". It is never sent back to the browser, and the editor can change the URL or path without re-entering it.
3. **Given** a URL that is not http/https, or whose host resolves to loopback, link-local (including cloud metadata addresses) or a private range not on the workspace's internal-source list, **When** it is saved or test-connected, **Then** it is refused.
4. **Given** an allowed URL that redirects to a blocked destination, **When** it is fetched, **Then** the redirect is not followed and the fetch fails with a "destination not allowed" error.
5. **Given** a redirect to a different host, **When** it is followed, **Then** the configured request header is not sent to the new host.
6. **Given** a fetch fails, **When** the dashboard is viewed, **Then** the last good value appears with a warning badge. Owners and editors see the status and response excerpt in the tooltip. Viewers and public visitors see only "Data may be out of date".
7. **Given** a workspace admin on a self-managed instance where internal sources are enabled, **When** they add `10.20.0.0/16`, **Then** widgets in that workspace can fetch from that range. Loopback and link-local ranges cannot be added.
8. **Given** a viewer (not owner or editor) duplicates a dashboard with an External metric widget, **When** the copy is created, **Then** the widget's header value is not copied, and the copy shows "credentials needed".

---

### User Story 6 - Duplicate a dashboard (Priority: P3)

Any workspace admin or member who can view a dashboard duplicates it ("EMEA Ops" → "APAC Ops"). They become owner of the copy, which carries every widget's layout and configuration, so they only swap what differs.

**Why this priority**: This is a convenience that speeds adoption. It is not core.

**Independent Test**: Duplicate as an editor and as a viewer. Compare the copies' widgets, access, digests, public state and external credentials.

**Acceptance Scenarios**:

1. **Given** a member who can view "EMEA Ops", **When** they duplicate it, **Then** they own a new Private dashboard with the same widgets, layout and saved filters, and no editors, viewers, digests or public access.
2. **Given** the source widgets reference projects the duplicating person is not a member of, **When** the copy is created, **Then** those projects are dropped from the copy's widgets.
3. **Given** a guest viewer, **When** they try to duplicate, **Then** the action is unavailable, because guests cannot own dashboards.

---

### Edge Cases

- **Owner loses access**: If the owner leaves the workspace, is deactivated or is downgraded to guest, every output rendered from the owner's view (digests, public page, embeds) pauses until a workspace admin transfers ownership. If the owner leaves a project, owner-view outputs stop including that project from the next render.
- **Ownership transfer**: Ownership can go only to a workspace admin or member. The previous owner becomes an editor unless removed. Owner-view outputs switch to the new owner's visibility from the next render.
- **Project deleted or archived**: Its work disappears from every widget. A widget left with no projects shows an empty state.
- **Personal filter yields nothing**: The widget shows "No data for these filters", not an error.
- **Widget edited while cached**: The next view never shows results from the previous configuration.
- **Shared cache across viewers**: Results computed for one person are reused only for people whose visible project set and guest restrictions are identical. Results rendered from the owner's view are never served to signed-in viewers whose visibility differs.
- **External endpoint misbehaves**: Responses over 1 MB, responses slower than 10 seconds, non-JSON bodies, a path that doesn't resolve to a number, and more than 5 redirects all fail with a clear message and keep the last good value.
- **External metric disabled at instance level**: Existing External metric widgets show "disabled by administrator". New ones cannot be added.
- **Digest recipient becomes invalid**: A member who has left the workspace is skipped. An external address that bounces is recorded on the digest for the owner to see.
- **Send-now abuse**: Send now is limited to one manual send per digest every 5 minutes.
- **Embed with deleted widgets**: Removed widgets disappear from the embed. Widgets added later appear.
- **Dashboard deleted**: Its public page, embeds, digests and unsubscribe links stop working immediately. Unsubscribe links show a neutral "no longer active" page.
- **Feature flag off for a workspace**: Dashboards, their public pages, embeds and digests are unavailable. Data is kept.
- **Concurrent edits**: Two editors move widgets at the same time. The last saved layout wins, and the other editor sees a refreshed layout on their next action.

## Requirements *(mandatory)*

### Functional Requirements

**Dashboards and access**

- **FR-001**: Workspace admins and members MUST be able to create dashboards with a name, an optional description and an icon/emoji. The creator becomes the owner. Guests MUST NOT be able to create or own dashboards.
- **FR-002**: The owner or a workspace admin MUST be able to transfer ownership to another workspace admin or member.
- **FR-003**: Each dashboard MUST have one access mode: *Private* (owner and editors), *Specific people* (owner, editors and chosen workspace members/guests as viewers) or *Workspace* (all active workspace members, including guests).
- **FR-004**: The owner and workspace admins MUST be able to add and remove editors (from workspace admins and members only) and viewers.
- **FR-005**: Dashboard lists MUST show only dashboards the requesting person may view. Workspace admins MUST additionally be able to list every dashboard in the workspace for management (transfer, delete, turn public access off). Listing does not grant viewing widget data of dashboards they are not shared on.
- **FR-006**: Permission changes, removal from a dashboard and removal from the workspace MUST take effect on the person's next request.
- **FR-007**: Layout MUST be a 12-column grid with resizable, draggable widgets, and at most 24 widgets per dashboard.
- **FR-008**: Dashboards MUST support saved default filters (date range, priority, label, assignee) that apply to all Plane-data widgets. Owners and editors can change the saved defaults. Any viewer's filter changes are personal and MUST NOT change what others see.
- **FR-009**: Presentation mode MUST show the dashboard full-screen without app chrome and refresh widgets every 5 minutes. It MUST stop showing data if the viewer's session ends or their access is revoked.
- **FR-010**: Workspace admins and members who can view a dashboard MUST be able to duplicate it. The copy is Private, owned by the duplicating person, and carries layout, saved filters and widget configurations. It MUST NOT carry editors, viewers, digests or public access. Widget projects the new owner is not a member of MUST be dropped. External-source credentials are copied only when the duplicating person is an owner or editor of the source.
- **FR-011**: The owner and workspace admins MUST be able to delete a dashboard. Deletion immediately ends its public page, embeds and digests.

**Plane-data widgets**

- **FR-012**: The system MUST offer Number, Bar, Line, Pie/Donut and Table (up to 50 work items, chosen columns) widgets.
- **FR-013**: Each Plane-data widget MUST define one or more projects, a measure (work-item count, estimate points or cycle progress), a group-by/x-axis (state, state group, priority, assignee, label, cycle, module, created date or completed date) and optional widget-level filters.
- **FR-014**: The widget editor's project picker MUST offer only projects that both the dashboard owner and the person editing are active members of. The system MUST reject saving a widget that adds a project the saving person cannot open.
- **FR-015**: When a signed-in person views a dashboard, every Plane-data widget, drill-in, "view as table" and CSV export MUST be computed over the widget's projects, narrowed to the projects that person is an active member of. Guest visibility restrictions MUST also apply, so restricted guests count only work items they could open. This is the same rule as workspace Analytics.
- **FR-016**: Reused (cached) widget results MUST only be served to people whose effective visibility is identical to the visibility the result was computed for. A configuration change MUST stop earlier results from being served.
- **FR-017**: Every widget MUST offer a menu with *View as table*, *Download PNG* and *Download CSV* in the app. CSV contains ID, title, state, assignee and due date of the work items behind the widget, for the requesting person's visibility.
- **FR-018**: Clicking a bar or slice MUST open a filtered work-item list in the app, subject to normal work-item permissions. Drill-in MUST NOT exist on public pages or embeds.

**External metric widget**

- **FR-019**: Owners and editors MUST be able to add an External metric widget with URL, an optional single request header (name and value), a JSON path to a number, a unit and a refresh interval of 5, 15 or 60 minutes. It displays one number and an optional sparkline of recent values.
- **FR-020**: Header values MUST be write-only. They are stored for fetching, never returned to any client (shown as "set"), and kept unchanged when the widget is saved without a new value. External-source settings (URL, header name, JSON path) MUST be visible only to owners and editors.
- **FR-021**: *Test connection* (owners and editors only) MUST fetch once and show the HTTP status and at most the first 4 KB of the response body to the requesting person only. It MUST apply the same destination rules as scheduled fetches and be rate-limited per user.
- **FR-022**: Destination rules MUST apply on save and on every fetch, to the resolved network address of the initial URL and of every redirect hop. Only http/https is allowed. Loopback, link-local (including cloud metadata), unspecified, multicast and other non-public addresses MUST be refused, unless the address is within the workspace's allowed internal sources. Loopback and link-local can never be allowed.
- **FR-023**: Fetches MUST follow at most 5 redirects. They MUST time out after 10 seconds, read at most 1 MB, and drop the configured request header when a redirect leaves the original host.
- **FR-024**: Workspace admins MUST be able to manage a list of allowed internal hosts and CIDR ranges, but only when the instance administrator has enabled internal sources for the instance. This is off by default.
- **FR-025**: On fetch failure, the widget MUST keep showing the last good value with a warning badge. Owners and editors see the last error (status and up to 4 KB excerpt). Viewers, digest recipients and public visitors see only a generic "data may be out of date" notice.
- **FR-026**: An instance-level setting MUST allow disabling External metric widgets entirely (default on).

**Scheduled digests**

- **FR-027**: Owners and editors MUST be able to create, edit and delete up to 5 digests per dashboard, each with frequency (daily, weekly on chosen days, monthly on a day 1–28 or "last day"), time, IANA timezone and subject.
- **FR-028**: Only the owner and workspace admins MUST be able to set a digest's recipients: active workspace members chosen by picker, plus at most 20 validated external email addresses.
- **FR-029**: Digest content MUST be rendered from the dashboard owner's current view using the saved default filters. All recipients of one send get the same snapshot.
- **FR-030**: Each digest email MUST contain an image per widget and the key numbers inline. Workspace-member recipients MUST also get a CSV attachment per Table widget. External recipients MUST get Table widgets as row counts only, never work-item titles.
- **FR-031**: Each recipient MUST receive a separate email with an unguessable, personal unsubscribe link that works without sign-in and affects only that recipient on that digest.
- **FR-032**: Owners and workspace admins MUST be able to *Send now* to the digest's recipients, limited to once per digest per 5 minutes. Owners and editors MUST be able to *Send preview to me*, which goes only to the requester and is rendered from the requester's own view.
- **FR-033**: Scheduled digests MUST be delivered within 2 minutes of their scheduled local time, honouring daylight-saving transitions. A digest MUST NOT be sent while the owner is inactive or no longer a workspace admin or member.
- **FR-034**: Digest emails MUST use the workspace's configured sender name, falling back to the instance default.

**Public page and embeds**

- **FR-035**: Only the owner and workspace admins MUST be able to turn public access on or off and rotate the public link. Turning it on is refused when public dashboards are disabled at the instance or workspace level.
- **FR-036**: While public access is on, owners and editors MUST be able to copy the public link and an embed code. Embed codes MUST NOT be issued while public access is off.
- **FR-037**: Public pages and embeds MUST render read-only, from the owner's current view, with no edit, filter, drill-in, table-row or CSV capabilities. Server-side responses MUST contain only what the chart needs: widget title, type, position, display options, aggregated series and totals, and Table row counts. They MUST NOT contain work-item titles or identifiers, comments, email addresses, project identifiers or external-source settings. Assignee groupings MAY show display names only.
- **FR-038**: Turning public access off, rotating the link, deleting the dashboard, disabling public dashboards (instance or workspace) or turning off the feature flag MUST make the public page and every previously issued embed unavailable within 1 minute. Rotating also invalidates embed codes issued before the rotation.
- **FR-039**: Embed codes MUST expire 365 days after issue. Expired or invalid codes show a neutral unavailable state that reveals nothing about the dashboard.

**Permissions, configuration and audit**

- **FR-040**: The system MUST enforce this permission matrix on every request, not only in the UI:

  | Action | Owner | Editor | Viewer (member) | Viewer (guest) | Workspace admin not on dashboard | Public visitor |
  |---|---|---|---|---|---|---|
  | View dashboard and widget data | ✓ | ✓ | ✓ | ✓ | ✓ if access = Workspace | Public page / embed only (FR-037) |
  | Personal filters, presentation mode | ✓ | ✓ | ✓ | ✓ | ✓ if can view | — |
  | View as table, download PNG/CSV (own visibility) | ✓ | ✓ | ✓ | ✓ | ✓ if can view | — |
  | Duplicate | ✓ | ✓ | ✓ | — | ✓ if can view | — |
  | Add/edit widgets, layout, saved filters | ✓ | ✓ | — | — | — | — |
  | Test connection | ✓ | ✓ | — | — | — | — |
  | Create/edit digest schedule & subject, send preview to me | ✓ | ✓ | — | — | — | — |
  | Set digest recipients, Send now | ✓ | — | — | — | ✓ | — |
  | Copy public link / embed code | ✓ | ✓ | — | — | — | — |
  | Manage editors & viewers, access mode | ✓ | — | — | — | ✓ | — |
  | Public access on/off, rotate | ✓ | — | — | — | ✓ | — |
  | Transfer ownership, delete | ✓ | — | — | — | ✓ | — |

- **FR-041**: Dashboards MUST be behind a workspace-level feature flag. Instance admins MUST have settings for *Enable public dashboards* (default on), *Enable external metric widgets* (default on) and *Allow internal external-metric sources* (default off). Workspace admins MUST have *Allow public dashboards in this workspace* (default on), *Internal sources* (when allowed) and *Digest sender name*.
- **FR-042**: Dashboard created/deleted, ownership transferred, access/sharing changed, editors/viewers changed, public access toggled/rotated, internal sources changed and digest recipients changed MUST appear in the workspace activity feed with actor and time. Each digest send MUST be logged with digest, trigger (scheduled/manual/preview) and recipient count.
- **FR-043**: A "Dashboards" item MUST appear in the workspace sidebar, replacing the existing empty state when the feature is enabled. All new UI text MUST be translatable.

### Key Entities *(include if feature involves data)*

- **Dashboard**: A workspace-scoped board with name, description, icon, owner, access mode, grid layout, saved default filters, public-access state and last-opened time.
- **Dashboard member**: Links a person to a dashboard with a role of editor or viewer. A person holds at most one active role per dashboard.
- **Widget**: Belongs to a dashboard. It has a type (number, bar, line, pie, table, external), title, configuration, configuration version, grid position and, for External metric widgets, fetch state (last good value, recent history, last error, last attempt). External-source credentials are stored write-only.
- **Digest**: Belongs to a dashboard. It has a schedule (frequency, days, time, timezone), subject, member recipients, up to 20 external recipients, per-recipient unsubscribe state, last sent time and creator.
- **Public share**: The public-access record for a dashboard: a rotatable public anchor, enabled/disabled state, and a generation marker that invalidates earlier embed codes on rotation.
- **Embed code**: A self-contained, signed, expiring credential (365 days) identifying a dashboard, its workspace and the share generation it was issued under.
- **Workspace dashboard settings**: Allowed internal sources (hosts/CIDRs), digest sender name, and whether public dashboards are allowed.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A first-time user creates a dashboard with 4 widgets in under 5 minutes.
- **SC-002**: 95% of dashboard opens with 12 widgets show all widgets in under 800 ms with 300 people opening the same dashboard in the same minute. At least 90% of widget loads during the Monday 09:00 peak are served from reused results.
- **SC-003**: 95% of embed loads display in under 300 ms.
- **SC-004**: 99% of scheduled digests arrive within 2 minutes of their scheduled time.
- **SC-005**: Background refresh keeps all dashboards opened in the last 7 days warm, completing a full cycle in under 5 minutes at 20,000 active dashboards.
- **SC-006**: In permission tests, 0 cases where a signed-in person sees counts, rows or exports including work they cannot open in Plane.
- **SC-007**: In security tests, 0 public-page or embed responses containing work-item titles, comments, email addresses or external-source settings. 0 external-metric fetches reach a disallowed destination, directly or via redirect.
- **SC-008**: Public access turned off or rotated makes the public page and all prior embeds unavailable within 1 minute in 100% of tests.
- **SC-009**: Within 60 days of GA, at least 25% of active Cloud Business workspaces have created a dashboard, and weekly use of Analytics → Export by workspace admins drops by 20%.
- **SC-010**: Dashboard-related support tickets ("custom chart", "report") fall by 30% in the quarter after GA.

## Assumptions

- **Scope**: v1 excludes custom queries, cross-workspace dashboards, Slack/Teams delivery, threshold alerts, AI summaries, presentation "playlists" (deferred to v2, PRD open question 1) and a template gallery (PRD open question 3). The 24-widget limit is the same on all plans (open question 4).
- **Digest images** always use the light theme for email-client compatibility (open question 2). Public pages and embeds use light theme unless the embed code specifies dark.
- **Existing building blocks**: Plane-data computation reuses the workspace Analytics visibility rule (active project membership) and adds guest visibility restrictions on top of it. The PRD names analytics' membership filter only, but that does not enforce guest "own work items only" restrictions, which FR-015 and the PRD goal require. Public pages reuse the existing published-board anchor mechanism. External-metric destination checks reuse the platform's existing outbound-request protections (address resolution and blocked ranges), not just the simpler "no localhost" webhook check.
- **Reused results**: The PRD keys reused widget results only by widget, configuration and filters, and the background refresher fills them from the owner's view. Served as written, a viewer with narrower access would see the owner's numbers, which breaks the PRD goal. FR-016 resolves this: reused results are partitioned by effective visibility. Owner-view results serve only owner-view outputs (public page, embed, digest) and people with identical visibility.

### Decisions that refine the PRD

These resolve contradictions between the PRD's goals (respect project visibility; public shares numbers, not work; sharing is reversible) and specific PRD mechanisms. Each was decided without stakeholder input, because nobody was available to answer, and should be confirmed in `/speckit-clarify` or review.

1. **Editor project picker (PRD FR-10 → FR-014)**: The PRD offers editors every project the owner belongs to. Combined with owner-view digests and public pages, that would let an editor publish or email data from projects they cannot open. Decision: the picker offers the overlap of owner and editor memberships.
2. **Digest recipients and Send now (PRD FR-20/FR-23 → FR-028, FR-032)**: Owner-view digests are kept as the PRD intends. But letting editors add themselves or arbitrary external addresses would give them the owner's view. Decision: only the owner and workspace admins set recipients and use Send now. Editors get a *Send preview to me* rendered from their own view.
3. **External digest recipients (PRD FR-21 → FR-030)**: Table CSVs list work-item titles. Decision: CSVs go to workspace-member recipients only. External recipients get row counts, in line with the "numbers, not work" goal.
4. **Public widget actions (PRD FR-12/FR-27 and §9 public action endpoints → FR-037)**: The shared widget frame's CSV/table actions would expose work-item titles publicly. Decision: these actions are absent from public pages and embeds and refused server-side.
5. **Shared detail payload (PRD §9 → FR-020, FR-037)**: The single dashboard payload would expose external-source URLs and header tokens to viewers, guests and the public. Decision: header values are write-only. Source settings go only to owners and editors. Public payloads contain display data only.
6. **External fetches (PRD FR-15–FR-18, §7.4 → FR-021–FR-025)**: Following redirects, checking only on save, and returning 4 KB of the response would let users read internal services. Decision: destination checks run on every hop at fetch time, headers are not forwarded across hosts, and response excerpts and errors go to owners and editors only. Internal sources need an instance-admin opt-in (off by default), so Cloud workspaces cannot reach Plane's own internal network. Loopback and link-local are never allowable.
7. **Embed revocation (PRD §7.6, FR-29/FR-30 → FR-038)**: Self-contained 365-day tokens checked only by signature would keep working after public access is off. That contradicts "sharing is reversible". Decision: embeds also check the current share state, which may be cached for up to 1 minute (preserving the no-per-load-database goal). Rotation invalidates earlier embed codes.
8. **Duplicate (PRD FR-6 → FR-010)**: Copying header tokens to any viewer would leak credentials. Guests duplicating would make them owners, which contradicts FR-1. Decision: credentials are copied only for owners and editors, guests cannot duplicate, and inaccessible projects are dropped.
9. **Owner no longer active**: Owner-view outputs pause until ownership is transferred, so a departed user's access is not kept alive by their dashboards.
10. **Monthly "on a day"**: Days 1–28 or "last day", to avoid months without that date.
