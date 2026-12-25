# Feature Specification: Dashboards — Custom Workspace Dashboards, Scheduled Digests & Sharing

**Feature Branch**: `001-dashboards-digests-sharing`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the Dashboards PRD (INS-2140, doc rev 6): custom workspace dashboards built from widgets (numbers, bar/line/pie charts, work-item tables, external metrics), co-editing, scheduled email digests, and public page / embed sharing."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build and view a dashboard (Priority: P1)

A workspace admin or member creates a dashboard, adds widgets (Number, Bar, Line, Pie/Donut, Table) on a 12-column grid, resizes and rearranges them, and applies dashboard filters (date range, priority, label, assignee). Other people the dashboard is shared with open it and each sees the numbers computed for **their own** project access.

**Why this priority**: This is the core value ("a page I can bookmark"). Every other story builds on it, and it is the only story that is a viable MVP by itself.

**Independent Test**: Create a dashboard with a bar chart over two projects. Open it as a member of both projects and as a member of only one. The first sees both projects' work in the totals; the second sees only their project's work.

**Acceptance Scenarios**:

1. **Given** a member with access to projects A and B, **When** they create a dashboard "EMEA Ops" and add a Bar widget (projects A and B, measure = work-item count, group by = state, filter priority ≥ high), **Then** the dashboard saves and the chart shows the expected counts.
2. **Given** a dashboard whose widget covers projects A and B, **When** a viewer who is a member of only A opens it, **Then** the widget counts only project A's work and nothing reveals the existence, name or counts of project B.
3. **Given** a workspace guest with access to one project, **When** they open a dashboard shared with "Workspace", **Then** the widgets count only what that guest can already see in that project, and the dashboard's configuration does not reveal other projects' names.
4. **Given** a viewer, **When** they change dashboard filters, **Then** the view updates for them only; the saved dashboard defaults and other viewers are unchanged.
5. **Given** a dashboard with 24 widgets, **When** an editor tries to add another, **Then** it is refused with a clear message.
6. **Given** a viewer's access to a project was removed, **When** they next open or refresh the dashboard, **Then** that project's work is no longer included, even if the same widget was viewed minutes earlier by someone with broader access.
7. **Given** a dashboard on a TV, **When** presentation mode is turned on, **Then** it appears full-screen without app chrome and refreshes automatically every 5 minutes.

---

### User Story 2 - Share and co-edit with the right people (Priority: P1)

The owner sets sharing to Private, Specific people (members and guests as viewers) or Workspace, adds co-editors, and can transfer ownership. A workspace admin can manage sharing, transfer ownership and delete any dashboard. Anyone who can view can duplicate a dashboard.

**Why this priority**: Without sharing and co-editing the dashboard is single-user; the agency (guest client) and ops-room scenarios depend on it. Authorization correctness is a launch gate.

**Independent Test**: Share a private dashboard with one specific viewer and one editor; verify each can do exactly what the permission matrix allows and nothing more; remove each and verify access ends on their next request.

**Acceptance Scenarios**:

1. **Given** a private dashboard, **When** a non-editor, non-viewer workspace member requests it, **Then** it does not appear in their list and direct access is denied.
2. **Given** an editor, **When** they add or edit widgets or layout, **Then** changes are saved; **When** a viewer tries the same, **Then** it is refused.
3. **Given** an editor, **When** they open the widget editor's project picker, **Then** it lists only projects that **the editor themself** is a member of (see Assumptions, decision D1), so an editor cannot learn the names of projects they cannot open.
4. **Given** a viewer duplicates a dashboard, **Then** the copy is owned by the viewer, is Private, has public access off, has no digests, includes only widgets/projects the viewer may use (projects the viewer is not a member of are dropped from the copied widgets), and **does not copy any stored external-metric credential** (the new owner must re-enter it).
5. **Given** a workspace admin who is not on the dashboard, **When** the dashboard's access is "Workspace", **Then** they can view it; when access is Private or Specific, they cannot view it but can still manage sharing, transfer ownership and delete it.
6. **Given** someone removed as editor/viewer or removed from the workspace, **When** they make their next request, **Then** access is denied.
7. **Given** any viewer or editor, **When** they fetch the dashboard definition, **Then** no stored secret (e.g. an external-metric header value) is included in what is returned.

---

### User Story 3 - Scheduled email digests (Priority: P2)

An owner or editor schedules up to 5 digests per dashboard (daily, weekly on chosen days, monthly on a day; time and time zone; subject; recipients = workspace members plus up to 20 external email addresses). Each email shows an image of every widget, the numbers inline, and a CSV for each Table widget (member recipients only). "Send now" sends it immediately.

**Why this priority**: Reaches stakeholders who never log in (Halcyon VPs, Kestrel & Finch client marketing leads).

**Independent Test**: Schedule a digest to one member and one external address; send now; verify each email's content and scope, unsubscribe links, and delivery time.

**Acceptance Scenarios**:

1. **Given** a weekly digest "Monday 08:00 Europe/Warsaw", **When** that time arrives, **Then** all recipients receive their email within 2 minutes.
2. **Given** a **member** recipient who is not in some of the dashboard's projects, **When** the digest is sent, **Then** their email counts only the projects they can access (decision D2), and their Table CSV contains only work items they can see.
3. **Given** an **external** recipient, **When** the digest is sent, **Then** their email contains aggregate numbers and charts only: no work-item titles, no people's names or contact details, no CSV attachments, and Table widgets show a row count (decision D3).
4. **Given** any recipient, **When** they use the unsubscribe link in their email, **Then** they stop receiving that digest; the link works without login, is specific to that recipient and digest, and cannot be used to unsubscribe or discover anyone else.
5. **Given** an editor clicks **Send now**, **Then** the digest is sent to its configured recipients right away and the send is logged as manual. Repeated Send-now use is rate-limited so the feature cannot be used as a mail relay.
6. **Given** a digest with 21 external addresses, a 6th digest, or an invalid address, **Then** the save is refused with a clear message.
7. **Given** a digest subject or sender name containing line breaks or header-injection text, **Then** it is rejected or neutralized.

---

### User Story 4 - External metric widget (Priority: P2)

An editor adds an External metric widget that shows a single number (optional sparkline) read from a JSON HTTP endpoint, configured with URL, optional request header (name + value), JSON path, unit and refresh interval (5, 15 or 60 minutes). "Test connection" shows the HTTP status and the first 4 KB of the response.

**Why this priority**: Differentiating request from three of four design partners, but additive to the core.

**Independent Test**: Point a widget at a public JSON endpoint requiring a token; Test connection, set a JSON path, save, see the number; break the endpoint and see the last good value with a warning.

**Acceptance Scenarios**:

1. **Given** a valid URL, header and JSON path, **When** the editor clicks Test connection, **Then** they see the status and up to the first 4 KB of the body, and the saved widget shows the extracted number with its unit.
2. **Given** a saved widget with a header value, **When** an editor re-opens it, **Then** the editor shows that a value is set (masked) and lets them change the URL or JSON path **without re-entering it**, yet the secret is never sent back to any browser (decision D5).
3. **Given** a URL pointing at loopback, link-local/cloud-metadata, or private-network addresses (directly, via a hostname that resolves there, or via a redirect to one), **When** it is saved, tested or refreshed, **Then** the fetch is refused — unless the destination is in the workspace's Internal sources list **on a self-managed instance** (decision D4).
4. **Given** the endpoint redirects, **When** the destination is allowed, **Then** the redirect is followed (limited number of hops), every hop is re-checked, and the configured header is **not** sent to a different host than the one configured.
5. **Given** a fetch fails, **When** the dashboard is viewed, **Then** the widget shows the last good value with a warning badge. Editors/owner see the status and response excerpt of the last error; other viewers and public visitors see only a generic "data may be stale" notice.
6. **Given** the instance admin has disabled external metric widgets, **Then** such widgets cannot be created or refreshed and existing ones show as disabled.

---

### User Story 5 - Public page and embeds (Priority: P2)

The owner or a workspace admin turns on Public access; owners and editors can copy the public link and an embed code to put in Confluence, Notion or Google Sites. Anyone with the link sees read-only charts and totals — never work items. Public access can be turned off or the link rotated at any time.

**Why this priority**: Wanted by Brightwater and for exec "bookmark" use, but it carries the highest data-exposure risk and must be correct before launch.

**Independent Test**: Turn on public access, load the public page and embed logged-out; verify content is aggregate-only; then turn it off / rotate and verify all previously issued links and embed codes stop working promptly.

**Acceptance Scenarios**:

1. **Given** public access is on, **When** a logged-out visitor opens the public page or an embed, **Then** they see read-only widgets with no edit, filter, drill-in, View-as-table, or download controls.
2. **Given** a public page or embed, **Then** responses never contain work-item titles, descriptions, comments, people's emails or other contact details, stored credentials, internal project identifiers beyond what is needed to render, or external-source error text. Table widgets show only a row count.
3. **Given** a Table widget, or any widget action that would reveal work items (row data, CSV export), **When** requested via a public/embed endpoint, **Then** it is refused.
4. **Given** public access is turned **off**, the link is **rotated**, the dashboard is **deleted**, the workspace disables public dashboards, or the instance admin disables public dashboards, **When** anyone loads the old public link **or any previously issued embed code (even unexpired)**, **Then** they get "not available" within 60 seconds (decision D6).
5. **Given** an embed code issued for a dashboard, **Then** it is valid for 365 days from issue unless revoked as above; an owner/editor can copy a fresh embed code at any time (new codes are only issued while public access is on).
6. **Given** a workspace admin who is not the owner, **When** they turn public access on for a dashboard, **Then** it is allowed and recorded in the activity feed with who did it.
7. **Given** repeated unauthenticated requests from one source, **Then** they are rate-limited; link anchors and tokens are unguessable.
8. **Given** widgets grouped by assignee on a public page, **Then** buckets show display names only (never emails or user identifiers) (see Assumptions).

---

### User Story 6 - Fast, always-fresh dashboards (Priority: P3)

Dashboards open quickly even when hundreds of people open one at the same moment (Monday 09:00), and widgets are pre-warmed in the background for dashboards opened in the last 7 days.

**Why this priority**: A quality bar on the stories above rather than a separate user journey; it can be tuned after correctness.

**Independent Test**: Load test: 300 concurrent viewers open a 12-widget dashboard; measure load time and share of widget views served without recomputation.

**Acceptance Scenarios**:

1. **Given** 300 concurrent viewers, **Then** 95% of dashboard loads complete in under 800 ms.
2. **Given** viewers with **different** project access opening the same dashboard, **Then** each sees only their own accessible data; shared speed-ups never serve one viewer data computed for someone with broader access (decision D7).
3. **Given** a widget is edited, **Then** nobody sees results from its old configuration.

---

### Edge Cases

- Owner is removed from the workspace or loses access to the widget's projects: widgets for the public page/embed/digests/pre-warming are computed only over projects the owner still belongs to; if the owner is deactivated, public access and digests are paused and the workspace admin is notified; ownership can be transferred.
- All of a widget's projects are inaccessible to the viewer: widget shows an empty state ("no data you can access"), not an error naming projects.
- A project referenced by a widget is archived or deleted: widget shows empty/removed-project state; the editor is informed.
- Editor edits a widget that references a project the editor is not a member of (added by the owner): the editor can change other settings but cannot see that project's name and cannot add similar projects they don't belong to.
- Widget with zero rows / no data: chart empty state; Number shows 0.
- JSON path matches nothing or a non-numeric value: refresh fails as an error with a clear reason; last good value retained.
- External response larger than 1 MB or slower than 10 s: treated as failure.
- Two editors edit at the same time: last save wins per widget; layout conflicts do not lose widgets.
- Digest scheduled in a time zone with a DST change: sent once at the intended local time; a nonexistent local time runs at the next valid minute.
- Digest recipient who is later removed from the workspace: no longer receives member-scoped content; external address on unsubscribe list is skipped.
- Dashboard deleted: digests stop, public links and embeds stop, cached results become unreadable.
- Feature flag off for a workspace: Dashboards menu hidden, API refuses, existing public links/embeds and digests stop.
- A user opens dashboards for a workspace they've left: denied.
- Duplicate of a dashboard with 24 widgets works; a copy never exceeds limits.

## Requirements *(mandatory)*

### Functional Requirements

**Dashboards & sharing**

- **FR-001**: Workspace admins and members MUST be able to create a dashboard with a name, description and emoji/icon; the creator becomes the owner. Ownership MUST be transferable by the owner or a workspace admin (new owner must be a workspace admin or member).
- **FR-002**: System MUST support three sharing modes: Private (owner and editors), Specific people (workspace members and guests chosen as viewers) and Workspace (all workspace members including guests).
- **FR-003**: The owner (and workspace admins) MUST be able to add/remove editors (workspace admins or members only) and viewers. Editors have the same widget and digest controls as the owner, but cannot manage editors/viewers, public access, ownership or deletion.
- **FR-004**: Dashboards MUST use a 12-column grid; widgets MUST be resizable and draggable; at most 24 widgets per dashboard.
- **FR-005**: Dashboard filters (date range, priority, label, assignee) MUST apply to all Plane-data widgets. A viewer's filter changes MUST be personal and not persisted to the dashboard; owners/editors can save default filters.
- **FR-006**: Duplicate MUST create a copy owned by the duplicator, scoped as in User Story 2 scenario 4 (Private, public off, no digests, no stored credentials, only projects the duplicator belongs to).
- **FR-007**: Presentation mode MUST show the dashboard full-screen, hide navigation chrome and auto-refresh every 5 minutes.
- **FR-008**: Access changes (editor/viewer removal, workspace removal, sharing change) MUST take effect on the person's next request.
- **FR-009**: The system MUST add a "Dashboards" item to the workspace navigation and show the existing "Visualize your progress with dashboards" empty state when none exist; the whole feature MUST be gated by a workspace-level `dashboards` feature flag.

**Plane-data widgets**

- **FR-010**: Widget types: Number, Bar, Line, Pie/Donut, Table (up to 50 work items, chosen columns).
- **FR-011**: Each Plane-data widget MUST have a data source: one or more projects; a measure (work-item count, estimate points, cycle progress); a group-by / x-axis (state, state group, priority, assignee, label, cycle, module, created date, completed date); and widget-level filters.
- **FR-012**: The widget editor's project picker MUST offer only projects the **editing user** is a member of (D1).
- **FR-013**: Every Plane-data widget MUST be computed over the widget's projects **narrowed to those the requesting viewer is a member of**, using the same visibility rule as workspace Analytics, including the more restricted view guests have. This applies on the dashboard page, presentation mode, data requests, CSV exports and member digests.
- **FR-014**: Cached or pre-computed results MUST never be served to a viewer unless computed for the same level of access or narrower than that viewer's (D7). Editing a widget MUST invalidate its old results.
- **FR-015**: Every widget in the app MUST have a "⋯" menu with View as table, Download PNG and Download CSV; CSV contains ID, title, state, assignee and due date of the work items behind the chart, restricted to what the requester can see. These actions MUST NOT be available on public pages or embeds (D8).
- **FR-016**: Clicking a bar or slice in the app MUST open a filtered work-item list (in-app only), restricted to the viewer's access.

**External metric widget**

- **FR-017**: An External metric widget MUST show a single number (optional sparkline) read from a JSON HTTP endpoint with: URL, optional request header (name and value), JSON path, unit, refresh interval (5/15/60 min).
- **FR-018**: Test connection MUST show HTTP status and the first 4 KB of the response body, usable by owner/editors only, and is subject to the same destination rules as scheduled fetches. The stored header value MUST be write-only: never returned to any client (a "value is set" indicator is shown) and MUST NOT appear in logs, activity feed, digests, public output or duplicates (D5).
- **FR-019**: Fetches MUST follow redirects (bounded hops), time out at 10 s and cap responses at 1 MB. URLs MUST be validated at save time like workspace webhook URLs (http/https only, no localhost) **and again at every fetch and every redirect hop, after name resolution**, refusing loopback, link-local (including cloud metadata addresses), private and otherwise internal destinations (D4).
- **FR-020**: Workspace admins MUST be able to list hosts or CIDR ranges under Settings → Dashboards → Internal sources. On self-managed instances, listed destinations are permitted by FR-019. On the hosted Cloud service the list is not honored (D4).
- **FR-021**: Credentials MUST be sent only to the host originally configured, never to a different host after a redirect.
- **FR-022**: On fetch failure the widget MUST show the last good value with a warning badge. The error details (status, response excerpt) MUST be visible to owner/editors only (D9).
- **FR-023**: The instance admin setting "Enable external metric widgets" MUST disable creation and refresh when off.

**Digests**

- **FR-024**: Owners and editors MUST be able to create up to 5 digests per dashboard with frequency (daily; weekly on chosen days; monthly on a chosen day), time, time zone, subject, and recipients (workspace members + up to 20 valid, de-duplicated external addresses).
- **FR-025**: A digest email MUST contain an image of each widget and its numbers inline; members additionally get a CSV for each Table widget.
- **FR-026**: Digest content MUST be computed **per recipient audience**: each member recipient is shown data narrowed to the projects *they* can access; external recipients receive an aggregate-only version computed over the projects the dashboard owner can access, with no work-item titles, no people's names or contact details, no CSV, and Table widgets showing only a row count (D2, D3).
- **FR-027**: Send now MUST immediately send the digest to its configured recipients, be logged as manual, and be rate-limited per digest and per workspace.
- **FR-028**: Every digest email MUST include an unsubscribe link specific to that recipient (external included), honored without login and not guessable.
- **FR-029**: Digests MUST be sent within 2 minutes of their scheduled time, once per scheduled occurrence (no duplicates, including after retries).
- **FR-030**: Digest sends MUST be logged with digest id, trigger (scheduled/manual) and recipient count. The workspace admin can set the digest sender display name.

**Public page & embeds**

- **FR-031**: The owner or a workspace admin MUST be able to turn Public access on and off and rotate the link. Turning it on creates a public page with an unguessable address; rotating invalidates the old address.
- **FR-032**: While public access is on, owners and editors MUST be able to copy the public link and an embed code for use in an iframe.
- **FR-033**: Public pages and embeds MUST render read-only, aggregate-only widgets computed over projects the owner can access, with no edit, filter, drill-in, View-as-table or download controls, and Table widgets showing only a row count.
- **FR-034**: Public/embed responses MUST NOT include: work-item titles, descriptions, comments, people's contact details or identifiers, stored credentials, configuration not needed for display (including the project list and external URL/header), or error excerpts from external sources. Only widget actions explicitly allow-listed as aggregate-only may be served.
- **FR-035**: Embed codes MUST be valid for 365 days, and MUST stop working promptly (≤ 60 s) when public access is turned off, the link is rotated, the dashboard is deleted, the dashboard owner is deactivated, or public dashboards are disabled at workspace or instance level (D6). Embed loads must not require per-load database work (p95 < 300 ms).
- **FR-036**: Unauthenticated endpoints MUST be rate-limited and MUST return the same response for "never existed", "disabled" and "expired" to avoid enumeration.

**Administration, audit, metrics**

- **FR-037**: Instance admin MUST have toggles "Enable public dashboards" and "Enable external metric widgets" (default on). Workspace admins MUST have "Allow public dashboards in this workspace" (default on), Internal sources and Digest sender name.
- **FR-038**: Dashboard created/deleted, sharing changed, ownership transferred and public access toggled/rotated MUST appear in the workspace activity feed with the acting user.
- **FR-039**: The system MUST record adoption metrics (dashboards per workspace, weekly viewers, digests sent, share of public dashboards, embed loads), performance metrics (widget compute time p50/p95, cache hit rate, refresh duration) and external fetch success rate/latency per workspace.
- **FR-040**: Background pre-warming MUST refresh widgets of every dashboard opened in the last 7 days every 10 minutes, completing a full cycle within 5 minutes for 20,000 active dashboards, and MUST NOT make results visible to anyone beyond the audiences allowed by FR-014 and FR-033.
- **FR-041**: Introduction of the feature MUST add only new data; no existing data is changed or backfilled. All user-facing text MUST be localized through the existing translation system.

### Key Entities

- **Dashboard**: A named, owned board (name, description, icon, sharing mode, layout, saved default filters, public on/off, last opened time) in one workspace.
- **Dashboard Member**: A person with editor or viewer role on one dashboard.
- **Widget**: One tile on a dashboard (type, title, configuration, position, configuration version, and for external metrics the last value, history and last error). Credentials inside are write-only.
- **Digest**: A schedule (frequency, days, time, time zone), subject, member recipients, up to 20 external addresses, last-sent time, plus per-recipient unsubscribe state.
- **Public Link / Embed Code**: Revocable public access for one dashboard; the link address can be rotated and embed codes are valid up to 365 days unless revoked.
- **Workspace Dashboard Settings**: Internal sources, digest sender name, and the workspace-level public-dashboards switch.
- **Widget Result**: A computed series for one widget, scoped to an audience (viewer's access set, or the owner's aggregate-only view), short-lived (10 minutes).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A member can create a dashboard with four widgets (bar, number, table, external metric) in under 10 minutes on first attempt.
- **SC-002**: 95% of dashboard loads with 12 widgets complete in under 800 ms with 300 people opening it at the same minute.
- **SC-003**: At least 90% of widget views at the Monday 09:00 peak are served without waiting for fresh computation.
- **SC-004**: In access-control testing, 0 cases where a viewer, guest, digest recipient or public visitor sees counts or names from a project they cannot access (public/embed/external-digest: only the owner's aggregate scope), or any work-item title, comment or contact detail outside the app.
- **SC-005**: After public access is turned off or the link is rotated, 100% of previously issued public links and embed codes return "not available" within 60 seconds.
- **SC-006**: 0 stored credentials appear in any API response, log, activity entry, email, duplicate or public output.
- **SC-007**: 100% of external-metric fetches to loopback, link-local, metadata or private addresses (including via DNS names and redirects) are refused unless explicitly allowed on a self-managed instance.
- **SC-008**: Scheduled digests arrive within 2 minutes of the scheduled time in 99% of sends, and never more than once per occurrence.
- **SC-009**: Embed loads complete in under 300 ms for 95% of requests.
- **SC-010**: A full background refresh of 20,000 active dashboards finishes within 5 minutes.
- **SC-011**: Support tickets mentioning "dashboard", "custom chart" or "report" drop by 30% within two quarters of GA; at least 40% of Business-plan workspaces that use Analytics Export weekly create a dashboard within 60 days of GA.

## Assumptions

- Target users: workspace admins, members and guests of existing workspaces; guests keep their existing, more limited project visibility. Dashboards are English-first with all strings in the existing translation system.
- Scope for v1 (from the PRD): no custom queries, no cross-workspace dashboards, no Slack/Teams delivery, no threshold alerts, no AI summaries, no presentation-mode playlists (open question 1 resolved: v2), no template gallery at GA (Q3 resolved: not in v1), and the 24-widget limit applies to all plans (Q4 resolved).
- Digest images use light mode regardless of owner theme (open question 2 resolved: light).
- Rollout: Cloud beta 2027-02-15, GA 2027-03-29, self-managed 1.13; delivered behind the `dashboards` flag.
- Existing systems reused: workspace Analytics visibility rules, the published-project public-link mechanism, workspace webhook URL validation, the existing email setup and chart renderer, and the workspace activity feed.
- Public-link hosts and anchors follow the existing published-project address pattern.
- Public/embed assignee buckets show display name only, never email or ids (a deliberate balance; owners who consider names sensitive can use another group-by).

### Resolved decisions (where this spec tightens or departs from the PRD)

The PRD as written would, if built literally, expose data or credentials in the following ways. Each is resolved as stated; no clarification markers remain.

- **D1 — Project picker (PRD FR-10)**: picker lists the *editor's* own projects, not the owner's, so editors cannot learn names of projects they cannot open. Existing widgets keep the owner's projects; viewers are still narrowed by FR-013.
- **D2 — Member digest recipients (PRD FR-22)**: digests are computed per recipient's access rather than "as the owner for everyone", so a digest cannot show a member data from projects they cannot open. Cost: more computation per send, accepted (max recipients small).
- **D3 — External digest recipients**: no Plane access exists to narrow by, so they receive an aggregate-only snapshot (charts, totals, row counts) over the owner's accessible projects, never titles/people/CSV. This matches the "numbers, not work" rule used for public pages. The configuring editor is the person accountable for choosing the external recipients.
- **D4 — External fetch destinations (PRD FR-16/17/18, §7.4)**: checking only at save time is insufficient since redirects and DNS can point to internal addresses. Checks apply at every fetch and hop. The Internal sources list is honored on self-managed instances only; on Cloud it cannot open access to the provider's internal network. Redirect hops are capped (default 5).
- **D5 — Credential handling (PRD FR-15, FR-6, §9)**: header values are write-only. The editor shows "value set" and keeps it unless replaced; definition payloads, duplicates, public output, logs and emails never contain it. Duplicates require re-entering the credential (this departs from "works immediately", chosen to avoid giving any viewer a copy of the owner's token).
- **D6 — Embed revocation (PRD FR-30, §7.6)**: self-contained, long-lived tokens that cannot be revoked contradict "sharing is reversible". Embed codes remain valid up to 365 days but must be rejected within 60 seconds after any revocation event, using a fast revocation check that does not add per-load database work.
- **D7 — Result sharing across viewers (PRD §7.2/§8.5)**: results are shared only among viewers with identical access scope; the owner-scoped pre-warmed results serve only owner-scope consumers (public, embed, external digests), not ordinary viewers whose access may be narrower. Pre-warming for ordinary viewers covers the common audience scopes seen in recent opens.
- **D8 — Widget menu on public pages (PRD FR-12/§9)**: the shared widget frame hides View as table / PNG / CSV on public and embed surfaces; the corresponding public endpoints refuse requests for row-level data. (PNG of the already aggregate-only chart may be offered as a later enhancement.)
- **D9 — External error details (PRD FR-19)**: status and response excerpts may contain internal details; shown to owner/editors only.
- **D10 — Admin-enabled public access**: a workspace admin may turn on public access for a dashboard they cannot otherwise view; this is permitted per the PRD, always logged in the activity feed and the owner is notified.
- **D11 — Orphaned owner**: if the owner is removed/deactivated, public access and digests pause until ownership is transferred (see Edge Cases).
- **D12 — Metrics defaults**: unspecified defaults assumed: unsubscribe is per digest per recipient; digest "Send now" limit ≈ 5 per digest per hour; unauthenticated rate limit set by standard platform practice.
