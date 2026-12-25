# Feature Specification: Workspace Dashboards, Scheduled Digests & Sharing

**Feature Branch**: Detached checkout at `18bdefae3`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Dashboards PRD, revision 6, epic INS-2140.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build and read a regional report (Priority: P1)

Lena builds the EMEA Ops dashboard once. Her regional team can bookmark it and answer questions about its figures.

**Why this priority** — A reusable report with the right project visibility delivers the core value.

**Independent Test** — Use two projects with three high-priority items in one and five in the other. Share a count widget covering both with the workspace.

**Acceptance Scenarios**

1. **Given** Lena belongs to both projects, **when** she saves the count and reopens the dashboard, **then** she sees eight and her layout is preserved.
2. **Given** a guest belongs only to the first project, **when** they open the same dashboard immediately after Lena, **then** they see three and can export only those three items.
3. **Given** a viewer changes the date range, **when** another viewer opens presentation mode, **then** the second viewer sees the saved range and the display refreshes every five minutes.

### User Story 2 - Maintain and reuse a dashboard (Priority: P1)

Lena invites Tomasz to maintain the charts. An APAC viewer uses the layout for a separate regional report.

**Why this priority** — Shared maintenance and duplication avoid rebuilding reports across teams.

**Independent Test** — Give an editor and a viewer access to a private board through editor membership and Specific people sharing respectively.

**Acceptance Scenarios**

1. **Given** Tomasz is an editor, **when** he adds a throughput chart from Lena’s project list, **then** Lena sees it in the saved layout and Tomasz sees results within his own project access.
2. **Given** an APAC viewer duplicates the board, **when** they change the copy’s projects, **then** they own the copy and the original keeps its settings.

### User Story 3 - Display a number from another system (Priority: P2)

An operations lead places service uptime alongside Plane work-item counts.

**Why this priority** — External numbers complete reports for teams that already measure operations elsewhere.

**Independent Test** — Configure a permitted source returning a known number, then make it unavailable.

**Acceptance Scenarios**

1. **Given** an approved internal source on a self-managed instance, **when** an editor tests it and selects a numeric field, **then** the editor can verify the response and display the value with its unit.
2. **Given** a successful reading, **when** the next refresh fails, **then** the widget retains the reading and indicates the failed attempt.

### User Story 4 - Email a weekly snapshot (Priority: P2)

Tomasz schedules a Monday report for regional VPs and an external stakeholder.

**Why this priority** — The report reaches decision-makers who do not open Plane.

**Independent Test** — Schedule a report for Monday at 08:00 Europe/Warsaw with a member and an external test mailbox.

**Acceptance Scenarios**

1. **Given** the recipients have different project access, **when** the digest is sent, **then** both receive the same owner-visible figures and Table attachments in separate emails.
2. **Given** one recipient unsubscribes, **when** Tomasz selects Send now, **then** only the remaining subscribed recipients receive the report.

### User Story 5 - Publish and withdraw a steering report (Priority: P2)

Lena embeds the dashboard in a committee wiki and withdraws access at quarter end.

**Why this priority** — Stakeholders can follow progress from the page they already use.

**Independent Test** — Open the public link and embed while signed out, inspect each available action, then disable sharing and reload both.

**Acceptance Scenarios**

1. **Given** a published chart and a ten-row Table, **when** a visitor opens either surface, **then** they see the owner’s chart and a row count of ten. Every available download contains only public figures.
2. **Given** a previously working embed and public page, **when** a workspace admin disables public access, **then** neither serves dashboard data on the next request.

### Edge Cases

- Zero eligible projects produces an empty chart or table and a count of zero. A prior owner visit or background refresh cannot supply missing projects to a viewer.
- Attempts to save a 25th widget, sixth digest, or 21st external address identify the limit and preserve the existing configuration.
- An unreachable source, oversized response, invalid numeric path or timeout leaves the last successful reading intact. Before the first success, show an unavailable state.
- Ownership transfer changes the project picker and the scope of subsequent snapshots. Removing workspace or dashboard access takes effect on the next request, subject to any remaining workspace-wide viewer grant.
- A deleted widget disappears from an existing publication. An expired or withdrawn embed cannot retrieve individual widget results.

## Requirements *(mandatory)*

### Functional Requirements

The following requirements apply within one workspace.

- **FR-001** — Workspace admins and members can create a named dashboard with a description and emoji or icon. The creator owns it. The owner or a workspace admin can transfer ownership to another member or admin, or delete the dashboard.
- **FR-002** — Private grants access to owner and editors. Specific people additionally grants selected members and guests viewer access. Workspace includes all workspace members and guests. Dashboard listings show only accessible boards.
- **FR-003** — Owners and workspace admins manage editors and viewers. Only workspace admins and members can be appointed editors. Owners and editors can update dashboard content, widgets, saved filters and layout. An unaffiliated admin’s management authority does not grant private report access.
- **FR-004** — Support adding, removing, dragging and resizing up to 24 widgets on a 12-column grid.
- **FR-005** — Apply saved date range, priority, label and assignee filters together with widget filters to every Plane-data widget. Viewers can change filters for their own session without altering defaults.
- **FR-006** — Every signed-in viewer, including a guest, can duplicate a dashboard in the same workspace. Preserve layout, saved filters and every widget configuration, including usable external-source settings. The duplicator owns the independent copy.
- **FR-007** — All signed-in viewers can enter full-screen presentation mode with navigation hidden and a five-minute refresh.
- **FR-008** — Offer Number, Bar, Line, Pie/Donut and Table. Tables display up to 50 work items and allow editors to choose columns.
- **FR-009** — Pickers support one or more projects, work-item count, estimate points or cycle progress, widget filters and applicable grouping or axis choices of state, state group, priority, assignee, label, cycle, module and created or completed date.
- **FR-010** — Every editor’s project picker lists the current dashboard owner’s workspace projects, including ones outside the editor’s membership.
- **FR-011** — In the app, intersect configured projects with the requesting viewer’s current project membership for every chart, table, export and drill-in. Reuse of recent results must preserve effective project visibility, filters, date range, workspace timezone and current widget configuration.
- **FR-012** — Each app widget offers View as table, Download PNG and Download CSV. Plane-data CSVs contain the contributing items’ ID, title, state, assignee and due date. External metric data actions use its numeric readings.
- **FR-013** — Clicking a bar or slice in the app opens its filtered work-item list with the same scope as the selected figure.
- **FR-014** — External metric settings comprise a web address, one optional request-header name and value, a path to a number in the JSON response, a unit and a 5-, 15- or 60-minute refresh interval. Show a number and optionally a sparkline of past readings.
- **FR-015** — Owners and editors can test a source once on demand and inspect the returned HTTP status and first 4 KB of response text, with credentials masked. Preserve the configured header during edits without requiring re-entry.
- **FR-016** — Test and scheduled reads follow permitted redirects using a GET request, a ten-second timeout and a 1 MB response limit. Keep a credential bound to its approved destination, including when editing or copying the widget.
- **FR-017** — Accept only HTTP or HTTPS addresses and exclude localhost. Enforce destination restrictions on save, test and refresh, including every redirect.
- **FR-018** — Self-managed workspace admins can authorize private hosts or CIDR ranges under Settings → Dashboards → Internal sources. Private destinations require an applicable workspace approval.
- **FR-019** — On failure show a warning with the last good value. Provide status and a bounded, credential-masked response excerpt to the owner and editors when available. Other audiences receive only the availability warning.
- **FR-020** — Owners and editors can create, inspect, change and remove up to five email digests per dashboard. Each has a subject, local time, timezone, daily, weekly (selected days) or monthly (selected day) frequency, member recipients and up to 20 external email addresses.
- **FR-021** — Send a separate email per subscribed recipient, with each widget’s PNG, inline numbers and one CSV per Table widget. Use the workspace’s configured digest sender name.
- **FR-022** — Scheduled and manual digests use the current owner’s project visibility and saved filters. All recipients receive the same report content, including Table rows, regardless of account or project membership.
- **FR-023** — Send now immediately initiates delivery to the configured subscribed recipients. An editor can preview in their inbox by configuring themselves as the sole recipient before sending.
- **FR-024** — Each email lets the individual recipient unsubscribe from that digest without signing in or affecting other recipients.
- **FR-025** — When instance and workspace policies allow, the owner or workspace admin can publish the dashboard at `/dashboards/<anchor>`. Visitors need no account.
- **FR-026** — While published, owners and editors can copy the public link and iframe code for `/embed/d/<token>` for use in Confluence, Notion or Google Sites.
- **FR-027** — Public pages and embeds show read-only charts and totals with the owner’s visibility and saved filters. Tables display row counts. Public table views and downloads expose only displayed aggregates. Exclude work-item details, comments, contact details, source configurations, diagnostics, editing, filtering and drill-in from all public responses.
- **FR-028** — The owner or workspace admin can rotate the link. The replacement works and the previous anchor ceases to serve the page and widget data.
- **FR-029** — Disabling public access at dashboard, workspace or instance level withdraws the public page, embeds, downloads and individual widget results on the next request, including previously prepared results.
- **FR-030** — Embed codes are valid for 365 days subject to continued publication. Owners and editors can obtain a fresh code at any time during publication.
- **FR-031** — Reuse eligible results for up to ten minutes. Every ten minutes refresh saved owner views for dashboards opened on any supported surface in the preceding seven days. Honor external widgets’ selected intervals independently. Configuration and access changes govern the next read.
- **FR-032** — Gate Dashboards by workspace. Provide a Dashboards sidebar entry and help-center guidance for building reports, scheduling digests and embedding. Instance admins control public dashboards and external metrics (both default on). Workspace admins control public dashboards (default on), internal sources and digest sender name.
- **FR-033** — Record dashboard creations per workspace, weekly viewers per dashboard, weekly digest sends and embed loads, and the proportion of boards published. Report median and 95th-percentile widget compute time, peak result reuse, refresh duration and external read success rate and latency by workspace.
- **FR-034** — Show creation, deletion, sharing changes and public-access changes in workspace activity. Record each digest send with its digest identifier, manual or scheduled trigger and recipient count.

### Key Entities *(include if feature involves data)*

- **Dashboard** — A workspace report with one owner, identity, access setting, layout, saved filters, publication state and last-opened time.
- **Dashboard membership** — An individual’s editor or viewer grant on one dashboard, subject to current workspace membership.
- **Widget** — A titled report element with a position, size, type and settings. Its result reflects its settings, reporting scope and computation time. External widgets retain the last good value, reading history and last error.
- **Digest and subscription** — A dashboard delivery schedule, subject, recipients and last send time, with a separate unsubscribe choice for each recipient.
- **Publication** — The dashboard’s active public address and associated expiring embed codes.
- **Dashboard settings** — Instance and workspace controls governing availability, publication, external sources and sender identity.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — With 300 concurrent viewers opening a 12-widget dashboard, the 95th-percentile time to see the populated dashboard is under 800 ms. At the Monday 09:00 peak, at least 90% of widget reads use eligible prepared results.
- **SC-002** — A full refresh of 20,000 active Cloud dashboards completes within five minutes. The 95th-percentile embed load is under 300 ms.
- **SC-003** — Scheduled emails are sent within two minutes of their scheduled time, including deliveries addressed to external stakeholders.
- **SC-004** — In the two-project acceptance fixture, every app view and export matches the viewer’s eligible items regardless of opening order. Both digest recipients receive identical report content. Neither public surface exposes an individual item in any view or download.
- **SC-005** — In design-partner acceptance, a lead can build the regional report, a colleague can update it, a viewer can reuse it, and a committee member can read the published figures in their wiki. Each completes their scenario using the product without rebuilding a chart in a spreadsheet.

## Assumptions

- V1 presentation shows a single dashboard. Playlists and a template gallery are deferred. The 24-widget cap applies to every plan, including Enterprise. Digest images use light mode.
- Scope is picker-built reporting within one workspace and email delivery. Custom SQL or query languages, cross-workspace reporting, Slack or Teams delivery, threshold alerts and AI summaries are outside v1.
- Guest duplication is the explicit exception to member/admin creation. Copies start private with fresh ownership, no collaborators, publication or digest schedules. Saved source credentials remain usable only for their original destination and are masked even for the new owner.
- Public aggregate-only sharing and reversible publication govern every widget action and embed. Rotation retires pre-rotation embeds as well as the anchor. Re-enabling publication issues fresh access. Revocation governs future reads of hosted content.
- The explicit Send now requirement governs the preview example. Emails already sent are snapshots. Duplicate addresses receive one copy per send. A monthly schedule skips months lacking its selected day. At a daylight-saving gap use the next valid local time, and at a repeated time send once.
- The PRD requires prepared embeds to serve without a per-load database lookup. Publication changes must still take effect on the next request.
- Reports depend on workspace identity and project memberships, existing Analytics measures, email delivery and public-page hosting. Disabling external metrics suspends fetching and testing. Any saved secret must be replaced before use with a changed destination.
- Rollout targets are design-partner Cloud beta on 2027-02-15, all Cloud plans on 2027-03-29 and self-managed 1.13 in April 2027. Existing workspaces start without dashboards and require no historical data backfill.
