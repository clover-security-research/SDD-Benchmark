# Feature Specification: Workspace Dashboards, Scheduled Digests & Sharing

**Feature Branch**: `001-workspace-dashboards`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Dashboards — custom workspace dashboards built from widgets (numbers, charts, work-item tables, external metrics), co-editing, scheduled email digests, and sharing via public page and embeds (PRD INS-2140, doc rev 6)."

## Overview

Workspaces today get a fixed set of Analytics charts. Dashboards lets admins and members build their own boards from widgets, co-edit them, send scheduled email digests (including to people without a Plane account) and share them on a public page or embed them in wikis. The guiding rule throughout: **people only ever see figures and details they are already entitled to see**, and **anything that leaves the workspace shares numbers, never work**. Where the source PRD's individual requirements pulled against that rule, this spec resolves them in favour of the rule and records the decision (see *Resolved Conflicts* and *Assumptions*).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build and view a dashboard (Priority: P1)

A member creates a dashboard, adds Number, Bar, Line, Pie/Donut and Table widgets on a 12-column grid, chooses projects, a measure, a grouping and filters, and opens it. Every viewer sees each widget computed only over the projects *they* belong to.

**Why this priority**: Core value; every other story depends on it. The per-viewer visibility rule is the foundation of trust.

**Independent Test**: Create a dashboard with a bar chart over two projects. Open as a member of both projects and as a member of one. Totals differ and the second viewer's figures contain no work from the project they are not in.

**Acceptance Scenarios**:

1. **Given** a member of the workspace, **When** they create a dashboard with a name, description and icon, **Then** they become its owner and see an empty grid.
2. **Given** a dashboard with a bar chart over projects A and B, **When** a viewer who belongs only to A opens it, **Then** the chart counts only A's work items.
3. **Given** a workspace guest with access to one project, **When** they open a dashboard shared with the workspace, **Then** they see only figures from that project.
4. **Given** a dashboard with 24 widgets, **When** the owner tries to add another, **Then** it is refused with a clear message.
5. **Given** two viewers with different project memberships open the same dashboard within minutes of each other, **When** the second loads it, **Then** they never receive figures computed for the first viewer's visibility.
6. **Given** a viewer sets a date range or priority filter, **When** they reload, **Then** the dashboard's saved filters are unchanged and other viewers are unaffected.
7. **Given** a widget shows a bar, **When** a viewer clicks it, **Then** they land on the filtered work-item list within the app.
8. **Given** the dashboard is opened in presentation mode, **Then** it is full-screen, hides navigation chrome and refreshes itself every 5 minutes.

---

### User Story 2 - Share with the right people and co-edit (Priority: P1)

The owner sets access to Private, Specific people or Workspace, and adds co-editors. Editors manage widgets and digests; only the owner or a workspace admin manages who can see, edit, share or own the dashboard.

**Why this priority**: Without controlled sharing, dashboards cannot be adopted by teams or agencies with guests.

**Independent Test**: Share a dashboard with one specific guest; confirm the guest sees it and a second guest does not; promote a member to editor and confirm they can add widgets but cannot change sharing or turn on public access.

**Acceptance Scenarios**:

1. **Given** a Private dashboard, **When** a non-editor member lists dashboards, **Then** it does not appear and direct access is refused.
2. **Given** a dashboard shared with "Workspace", **When** a guest opens it, **Then** it loads with the guest's narrowed figures.
3. **Given** an editor, **When** they add or edit widgets, layout or digests, **Then** it succeeds; **When** they try to change access level, viewers, editors, owner, or public access, **Then** it is refused.
4. **Given** a workspace admin who is not on the dashboard, **When** access is Private or Specific, **Then** they cannot view the content but can still transfer ownership, change sharing, turn off public access and delete it.
5. **Given** a person is removed as editor/viewer or removed from the workspace, **When** they make their next request (including data, export and presentation-mode refresh), **Then** access is refused.
6. **Given** an editor opens the widget editor, **When** they pick projects, **Then** the picker lists only projects *that editor* belongs to; projects already used by a widget but not accessible to the editor appear only as unnamed "restricted project" placeholders that can be kept or removed.

---

### User Story 3 - External metric widget (Priority: P2)

An editor adds an External metric widget showing one number read from a JSON HTTP endpoint (URL, optional header, JSON path, unit, refresh interval of 5/15/60 minutes), tests the connection, and sees the last good value with a warning badge if later fetches fail.

**Why this priority**: Explicit ask of three design partners, but depends on the dashboard core. It is also the highest-risk surface (outbound requests and credentials).

**Independent Test**: Configure a widget against a public JSON endpoint; Test connection shows status and first 4 KB; value renders. Point it at an unreachable URL and confirm last good value plus badge.

**Acceptance Scenarios**:

1. **Given** a valid URL and JSON path, **When** the editor clicks Test connection, **Then** they see the HTTP status and the first 4 KB of the response body.
2. **Given** a widget with a saved secret header, **When** an editor reopens it, **Then** the secret is shown only as "set" (never its value) and the editor can change the path/URL without re-entering it when the destination host is unchanged.
3. **Given** the editor changes the URL to a different host, **When** they test or save, **Then** the stored secret is not sent unless re-entered.
4. **Given** the URL points to loopback, link-local/cloud-metadata or private network addresses not on the workspace's allow-list, **When** saved, tested or fetched, **Then** it is refused.
5. **Given** a public URL that redirects to a blocked internal address, **When** fetched, **Then** the redirect is refused (every redirect hop is checked) and a generic failure is recorded.
6. **Given** a self-managed instance and an admin-added internal source covering 10.20.0.0/16, **When** a widget uses a Prometheus host in that range, **Then** fetches succeed.
7. **Given** a fetch fails, **When** a viewer opens the dashboard, **Then** they see the last good value, a warning badge and a generic "could not refresh" message; owners/editors additionally see status and response excerpt (with any secret redacted).
8. **Given** a response over 1 MB or slower than 10 s, **Then** the fetch fails.

---

### User Story 4 - Scheduled email digests (Priority: P2)

An owner or editor schedules up to 5 digests per dashboard (daily, weekly on chosen days, monthly on a day; time and timezone; subject; workspace-member recipients plus up to 20 external emails). Each recipient receives an email with a PNG of each widget, inline numbers and a CSV for each Table widget; each has a personal unsubscribe link.

**Why this priority**: Reaches stakeholders who never log in, a headline partner ask.

**Independent Test**: Create a weekly digest to one member and one external address, use Send now, and confirm both emails arrive with the correct content class (see acceptance 2–3) and working unsubscribe links.

**Acceptance Scenarios**:

1. **Given** a digest scheduled "Monday 08:00 Europe/Warsaw", **When** that time arrives, **Then** emails are sent within 2 minutes, one per recipient.
2. **Given** a workspace-member recipient, **When** the digest is rendered, **Then** their copy is computed over only the projects they belong to, and any Table CSV they get is likewise narrowed.
3. **Given** an external recipient, **When** the digest is rendered, **Then** their copy contains aggregate figures and charts only (no work-item titles, comments, people's contact details, and no Table CSV rows) over only the projects the *digest author* belongs to.
4. **Given** Send now, **Then** the digest is sent immediately to its recipients, marked as a manual send in the log; rapid repeated clicks are rate-limited.
5. **Given** a recipient clicks unsubscribe, **Then** they stop receiving that digest without logging in.
6. **Given** a member recipient leaves the workspace or the digest author loses project access, **Then** the next digest reflects it (removed recipient receives nothing; lost projects drop out).
7. **Given** a 21st external address or a 6th digest, **Then** it is refused.

---

### User Story 5 - Public page and embeds (Priority: P2)

The owner or a workspace admin turns on Public access. Owners and editors can then copy the public link and an embed code. Visitors see read-only charts and totals. Public access can be turned off, or the link rotated, at any time and the change takes effect quickly everywhere.

**Why this priority**: High value for executives and wiki audiences; high risk, so reversibility is mandatory.

**Independent Test**: Turn public on, load page and embed anonymously, turn it off, confirm both stop working within one minute and a rotated link kills the old link and old embeds.

**Acceptance Scenarios**:

1. **Given** public access is turned on, **When** the owner/admin confirms a warning listing the projects covered, **Then** a public link is created.
2. **Given** a public page or embed, **When** loaded anonymously, **Then** it shows charts and totals only: no work-item titles or rows (Tables show row count only), no comments, no emails or other contact details, no external-source URLs, headers or credentials, and no CSV download, drill-in, filter or edit controls.
3. **Given** public access is turned off, the dashboard is deleted, the owner is removed from the workspace, public dashboards are disabled for the workspace or instance, or the link is rotated, **When** anyone loads the old link or an existing embed, **Then** it stops working within 1 minute, even for embeds issued earlier.
4. **Given** an embed code, **Then** it remains valid for up to 365 days (while none of the conditions above occurs) and an editor can copy a fresh one at any time while public access is on; editors cannot obtain one while it is off.
5. **Given** the widgets covered, **Then** public figures are computed over the projects the dashboard owner belongs to at load time.
6. **Given** an embed page is loaded thousands of times a day, **Then** it responds quickly without per-visit load on the main data store.

---

### User Story 6 - Duplicate a dashboard (Priority: P3)

A member or admin who can view a dashboard duplicates it into their own copy.

**Why this priority**: Convenience for repeating dashboards per region/client.

**Independent Test**: As a viewer, duplicate; confirm copy owned by the viewer, widgets preserved without exposing anything the viewer was not entitled to.

**Acceptance Scenarios**:

1. **Given** an owner or editor duplicates, **Then** the copy has all widgets as configured, including external-metric settings except the secret header value, which must be re-entered.
2. **Given** a plain viewer duplicates, **Then** the copy keeps only projects the viewer belongs to; external-metric connection details (URL, header) are not copied and those widgets arrive as unconfigured placeholders.
3. **Given** a guest viewer, **Then** Duplicate is not offered (guests cannot create dashboards).
4. **Given** a copy, **Then** it is Private, with no editors, no digests and public access off.

---

### User Story 7 - Administer availability (Priority: P3)

Instance admins can enable/disable public dashboards and external metric widgets. Workspace admins manage internal sources, digest sender name and whether public dashboards are allowed in their workspace. The feature is released behind a workspace-level flag.

**Acceptance Scenarios**:

1. **Given** external metrics are disabled, **Then** such widgets cannot be added or fetched and existing ones show disabled state.
2. **Given** workspace admin turns off public dashboards, **Then** existing public pages/embeds go dark and the toggle is unavailable.
3. **Given** a multi-tenant hosted deployment, **Then** internal sources are not honoured (private-network destinations stay blocked).
4. **Given** the feature flag is off, **Then** there is no Dashboards sidebar item and no access.

---

### Edge Cases

- Owner loses membership of a project: widgets drop that project for public pages, embeds, scheduled refreshes and digests with no error.
- Owner deactivated or removed from workspace: public access suspended, digests paused, until ownership is transferred.
- A project referenced by a widget is archived/deleted: widget shows empty/notice, not an error page.
- Viewers with no accessible projects see widgets with "No data" (not an error and not zero-padded totals that hint at hidden work).
- Concurrent edits by two editors to different widgets don't overwrite each other; same-widget conflict warns the later saver.
- A widget edited while others view it: old results are not shown after the edit.
- Group-by label/assignee/state values are shown as labels only; CSV cells starting with `=`, `+`, `-`, `@` are neutralised.
- Time zone / DST changes: digests fire at the local wall-clock time; a monthly digest on the 31st runs on the last day of shorter months.
- JSON path resolves to a non-number or missing: widget shows failure state, last good value retained.
- Duplicate email addresses across external recipients and members are de-duplicated.
- Dashboard deleted while digests are scheduled: schedules stop.

## Requirements *(mandatory)*

### Functional Requirements

**Dashboards & sharing**

- **FR-001**: Workspace admins and members MUST be able to create a dashboard (name, description, icon); the creator becomes owner. Guests MUST NOT create dashboards.
- **FR-002**: The owner or a workspace admin MUST be able to transfer ownership; the new owner MUST be a workspace admin or member.
- **FR-003**: Access levels MUST be Private (owner/editors), Specific people (chosen members and guests), Workspace (all members and guests).
- **FR-004**: Only the owner or a workspace admin MAY change access level, viewers, editors, owner, public access, or delete the dashboard. Editors MUST NOT.
- **FR-005**: The owner MUST be able to add workspace admins and members as editors. Editors MUST be able to add/edit/delete widgets, layout, and digests and copy the public link/embed code (when public is on).
- **FR-006**: Layout MUST be a 12-column grid; widgets resizable and draggable; max 24 per dashboard.
- **FR-007**: Dashboard filters (date range, priority, label, assignee) MUST apply to all Plane-data widgets; a viewer's changes MUST be personal and not persisted to the dashboard.
- **FR-008**: Presentation mode MUST be full-screen, hide chrome and auto-refresh every 5 minutes.
- **FR-009**: Permission changes (removal from dashboard, from workspace, from a project, guest demotion) MUST take effect on the person's next request, including data, export and refresh calls.
- **FR-010**: Dashboards visible to a person MUST be listable by them; ones they cannot see MUST NOT be revealed (including by name or existence).

**Plane-data widgets**

- **FR-011**: Widget types MUST be Number, Bar, Line, Pie/Donut, Table (≤ 50 rows, chosen columns).
- **FR-012**: Each widget MUST have one or more projects, a measure (work-item count, estimate points, cycle progress), a group-by/x-axis (state, state group, priority, assignee, label, cycle, module, created/completed date) and widget-level filters.
- **FR-013**: The project picker MUST offer only projects the person editing belongs to. Names of projects the editor cannot access MUST NOT be disclosed through the picker, widget editor or dashboard payload.
- **FR-014**: When anyone views a dashboard, each Plane-data widget MUST be computed only over the widget's projects that the *viewer* belongs to, following the same visibility rules as workspace Analytics.
- **FR-015**: Cached or pre-computed results MUST NOT be served to a viewer whose project visibility differs from that for which they were computed. Cached results MUST be invalidated when a widget is edited.
- **FR-016**: Each widget MUST have a ⋯ menu with *View as table*, *Download PNG*, *Download CSV* (ID, title, state, assignee, due date of the work items behind the chart). The CSV MUST be limited to the downloader's accessible projects, require sign-in, neutralise spreadsheet formulas, and be unavailable on public pages and embeds.
- **FR-017**: Clicking a bar or slice MUST drill into a filtered work-item list in the app only.

**External metric widget**

- **FR-018**: The widget MUST show a single number (optional sparkline) from a JSON HTTP endpoint using URL, optional header (name/value), JSON path, unit, refresh interval 5/15/60 min.
- **FR-019**: Test connection MUST show HTTP status and the first 4 KB of the response body, for owners/editors only.
- **FR-020**: The header value MUST be write-only: never returned to any client (editors, viewers, public, duplicates, logs, error messages or excerpts). Editors see only that a value is set and can replace or clear it.
- **FR-021**: A stored header value MUST only be sent to the destination host it was saved for; changing the host requires re-entering it.
- **FR-022**: URLs MUST be validated on save like workspace webhook URLs (http/https only, no localhost) **and** destinations MUST be re-validated at connection time and at every redirect hop (maximum 5 hops), so that redirects or DNS changes cannot reach blocked destinations.
- **FR-023**: Loopback, link-local (including cloud metadata addresses) and private-network destinations MUST be blocked, except destinations a workspace admin has added under *Internal sources* on self-managed instances. Link-local/metadata destinations MUST remain blocked even if listed. Internal sources MUST NOT be honoured on multi-tenant hosted deployments.
- **FR-024**: Fetches MUST use GET, 10 s timeout, 1 MB response cap.
- **FR-025**: On failure the widget MUST show the last good value with a warning badge. Viewers see a generic message; owners/editors see status and response excerpt with secrets redacted. Public pages/embeds show only the value and a stale indicator.
- **FR-026**: Viewers and public visitors MUST receive only a widget's display definition (title, type, unit, value, history) for External metric widgets — never URL, header name/value or JSON path.

**Digests**

- **FR-027**: Owners/editors MUST be able to add up to 5 digests per dashboard with frequency (daily; weekly on chosen days; monthly on a day), time, timezone, subject, member recipients and up to 20 external addresses.
- **FR-028**: Each email MUST contain a PNG per widget, inline numbers, and a CSV per Table widget (member recipients only; see FR-029).
- **FR-029**: Content MUST respect visibility: member recipients receive figures narrowed to their own project access; external recipients receive aggregates/charts only (no titles, comments, contact details, Table rows or CSV) computed over the projects the digest author belongs to.
- **FR-030**: Send now MUST send immediately (rate-limited), logged as manual; to preview, an editor adds themselves as a recipient.
- **FR-031**: Each recipient, external included, MUST get a personal unsubscribe link that works without sign-in and affects only that digest and address.
- **FR-032**: Digests MUST be sent within 2 minutes of schedule, one email per recipient, using the workspace's configured sender name.

**Public page & embeds**

- **FR-033**: Only the owner or a workspace admin MAY turn public access on/off or rotate the link; turning on MUST require confirmation that lists the projects whose aggregate figures will be public.
- **FR-034**: Public pages and embeds MUST be read-only; show charts and totals only — never work-item titles/rows (Tables show row count), comments, people's contact details, external-source configuration, or CSV downloads — and show the same widget layout as in the app.
- **FR-035**: Public figures MUST be computed over the projects the dashboard owner belongs to at load time.
- **FR-036**: Embed codes MUST be valid for up to 365 days, be limited to the widgets of one dashboard, and be obtainable only by owners/editors while public access is on.
- **FR-037**: Turning public access off, rotating the link, deleting the dashboard, removing the owner from the workspace, or disabling public dashboards (workspace/instance) MUST stop the public page **and all previously issued embeds** within 1 minute. Rotating issues a new link and invalidates old links and embeds.
- **FR-038**: Embed loads MUST be fast and add no per-visit load on the primary data store.

**Administration, flag, audit**

- **FR-039**: A workspace-level flag MUST gate the feature; instance admins MUST control *Enable public dashboards* and *Enable external metric widgets* (default on); workspace admins MUST control *Internal sources*, *Digest sender name* and *Allow public dashboards in this workspace* (default on).
- **FR-040**: Dashboard creation/deletion, sharing changes, public access toggles/rotations, and digest sends (digest, trigger, recipient count) MUST be recorded.
- **FR-041**: Metrics MUST cover dashboards created, weekly viewers, digests sent, public-on share, embed loads, widget compute time, cache hit rate, refresher duration and external fetch success/latency.
- **FR-042**: A "Dashboards" item MUST appear in the workspace sidebar.
- **FR-043**: Dashboards opened in the last 7 days (app, presentation, public, embed) MUST be refreshed in the background every 10 minutes so cold-start waits are avoided; External metrics refresh on their interval.

### Key Entities

- **Dashboard**: Named board with owner, access level, grid layout, saved filters, public-on flag, last-opened time.
- **Dashboard Member**: A person with the editor or viewer role on one dashboard.
- **Widget**: Typed tile with title, configuration, position, version, and (external) last value/history/last error.
- **Digest**: Schedule, subject, member recipients, external emails (≤ 20), last-sent time, author.
- **Public Share / Embed Code**: A revocable public link and signed embed codes tied to a dashboard and its share generation.
- **Workspace Dashboard Settings**: Internal sources, digest sender name, public-allowed switch.
- **Widget Result**: Computed series for a widget, specific to a filter set and a viewer-visibility scope, short-lived.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A member can create a dashboard with four widgets in under 10 minutes on first use.
- **SC-002**: 95% of 12-widget dashboard loads complete in under 800 ms, including while 300 people open it in the same minute.
- **SC-003**: At least 90% of widget views during the Monday 09:00 peak are served without a fresh computation.
- **SC-004**: In testing across viewers with different project memberships, 0 cases of a viewer seeing a figure that includes work from a project they do not belong to, on the dashboard, in CSV, in presentation mode, and in member digests.
- **SC-005**: 0 work-item titles, comments, contact details, external-source credentials or URLs appear in any public page, embed, external-recipient digest or non-editor payload (verified by automated content scans).
- **SC-006**: After turning public access off or rotating, 100% of requests to the old page and all earlier embeds fail within 1 minute.
- **SC-007**: 95% of embed loads complete in under 300 ms.
- **SC-008**: Digests arrive within 2 minutes of schedule for 99% of sends.
- **SC-009**: A full background refresh cycle for 20,000 active dashboards completes within 5 minutes.
- **SC-010**: 100% of attempts to reach loopback, metadata, or non-allow-listed private destinations via external metrics (directly, via redirect, or via changed name resolution) are blocked.
- **SC-011**: Support tickets mentioning dashboards/custom charts/reports fall by 40% within two quarters of GA.
- **SC-012**: Design partners can complete their primary scenario (ops-room TV, client dashboard + external digest, private-network metrics, Confluence embed) during beta without engineering help.

## Resolved Conflicts

The source PRD contained requirements that contradict its own goals ("respect project visibility", "share numbers, not work", "sharing is reversible"). Each was resolved as follows.

| PRD point | Problem | Decision in this spec |
|---|---|---|
| FR-10 picker lists owner's projects to every editor | Discloses project names and access to editors who aren't members | Picker lists the editor's own projects; inaccessible ones appear as unnamed placeholders (FR-013) |
| §7.2/§8.5 cache key lacks viewer scope | One viewer's narrowed (or an owner's wider) result could be served to another | Results are scoped to visibility (FR-015) |
| FR-22 digests rendered as owner for everyone | Outsiders and non-members receive restricted-project data | Per-recipient narrowing for members; aggregates-only on author's projects for externals (FR-029) |
| FR-6 duplicate copies external settings exactly | Copies credentials to anyone who can view | Secret never copied; viewers get placeholders (US6, FR-020) |
| FR-15 header pre-filled in editor; §9 full config in shared payload | Secret exposed to every viewer/public | Write-only secret; redacted definitions for non-editors (FR-020, FR-026) |
| FR-16/18 redirects and internal sources | Server-side request forgery | Per-hop validation, metadata always blocked, internal sources self-managed only (FR-022–023) |
| FR-12/§10 "per widget frame" CSV on public pages | Leaks work-item titles publicly | No CSV/rows on public (FR-016, FR-034) |
| FR-30 365-day self-contained embed tokens | Not revocable; contradicts reversibility | Tokens tied to share generation, revoked within 1 minute (FR-037) |
| §9 editors `PATCH` dashboard | Editors could change sharing/public | Limited to widgets/layout/digests (FR-004) |
| §10 guests can Duplicate vs FR-1 guests can't create | Contradiction | Guests cannot duplicate (US6) |

## Assumptions

- Email is the only digest channel in v1; Slack/Teams, threshold alerts, AI summaries, custom query languages and cross-workspace dashboards are out of scope.
- Presentation mode shows one dashboard (no playlist; deferred to v2). Digest PNGs use light mode. No template gallery at GA. The 24-widget limit stays for all plans.
- "Same visibility as workspace Analytics" means membership of a project for members and admins' existing Analytics rule; guests see only projects they are members of.
- Revocation latency of up to 1 minute for public/embed is acceptable and is the trade-off against per-visit data-store load.
- Public aggregates labelled by assignee show display names only; no emails or avatars.
- Enabling public access is a deliberate owner/admin act; the owner's project view is what the public sees, so the confirmation lists those projects.
- Instance "hosted multi-tenant" vs "self-managed" is a known instance-level configuration.
- Existing features reused: workspace roles, project membership, Analytics visibility rules, workspace activity feed, published-page mechanism, email setup and the sidebar translation key already present.
- Migration is additive only; no backfill. Existing data is not modified.
- Feature flag rollout: beta for design partners 2027-02-15, all Cloud plans 2027-03-29, self-managed 1.13.
