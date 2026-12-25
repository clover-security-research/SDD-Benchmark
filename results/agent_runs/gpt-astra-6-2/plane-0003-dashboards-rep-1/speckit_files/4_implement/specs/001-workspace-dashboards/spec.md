# Feature Specification: Workspace dashboards, scheduled digests and sharing

**Feature Branch**: Detached checkout  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Dashboards PRD, revision 6, INS-2140. Leads need reusable reports for teammates, email subscribers and wiki readers.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build and read a regional report (Priority: P1)

Lena builds EMEA Ops from two projects. Her team uses the same dashboard for individual investigation and the weekly review.

**Why this priority**: A reusable report replaces the lead’s recurring spreadsheet work.

**Independent Test**: Seed two projects with three and five high-priority items respectively. Give Lena membership in both and a guest membership in the first. Share the dashboard with the workspace.

**Acceptance Scenarios**:

1. **Given** those items, **when** Lena saves a filtered count and reopens the dashboard, **then** she sees eight and the saved grid arrangement.
2. **Given** Lena has opened the report, **when** the guest opens it, exports records or drills into a chart, **then** each result covers only the three accessible items.
3. **Given** the guest changes the date range, **when** Lena opens presentation mode, **then** she sees her dashboard defaults full-screen and the display refreshes every five minutes.

### User Story 2 - Maintain and reuse a shared layout (Priority: P1)

An invited editor adjusts the regional report. An APAC viewer duplicates it to build a separate report.

**Why this priority**: Teams can maintain one report together and reuse its configuration across regions.

**Independent Test**: Use an existing private dashboard, one invited editor and one named viewer.

**Acceptance Scenarios**:

1. **Given** an editor lacks membership in one of Lena’s projects, **when** they configure a chart, **then** they can select that project and their preview still reflects their own membership.
2. **Given** a viewer duplicates the report, **when** they change the copy, **then** the original stays intact and the viewer owns the copy.
3. **Given** the owner removes a named viewer from a specific-people dashboard, **when** the viewer next requests data, **then** access is denied.

### User Story 3 - Track an external metric (Priority: P2)

An operations lead places a private monitoring service’s uptime figure beside Plane counts.

**Why this priority**: The lead can review service health alongside delivery without opening another report.

**Independent Test**: Use an approved internal source returning a known number, followed by a failed refresh.

**Acceptance Scenarios**:

1. **Given** a configured source, **when** an editor tests it and selects the number, **then** the editor sees the status and response preview, and the saved widget displays the number in its chosen unit.
2. **Given** a successful reading, **when** the next reading fails, **then** the number remains visible with a warning identifying the failed attempt.

### User Story 4 - Deliver the Monday digest (Priority: P2)

Tomasz schedules the owner’s weekly status report for regional VPs, including an external stakeholder.

**Why this priority**: Recipients can read the same report without signing into Plane.

**Independent Test**: Schedule a report containing a number and a table for a member and an external mailbox at 08:00 Europe/Warsaw.

**Acceptance Scenarios**:

1. **Given** both recipients are subscribed, **when** the scheduled time arrives, **then** each receives the same owner-scoped figures, widget images and table attachment in a separate message.
2. **Given** the external recipient unsubscribes, **when** the editor chooses Send now, **then** only the remaining subscriber receives the report.

### User Story 5 - Publish a reversible wiki report (Priority: P2)

An owner publishes a dashboard for a steering committee and embeds it in the committee wiki.

**Why this priority**: Stakeholders can bookmark a live report while the owner retains control of publication.

**Independent Test**: Open the link and embed as a signed-out visitor before and after disabling publication.

**Acceptance Scenarios**:

1. **Given** a published chart and a ten-row table, **when** a visitor opens either surface, **then** they see the owner’s chart and a count of ten. No action reveals individual rows.
2. **Given** the wiki has already displayed the report, **when** the owner disables publication, **then** the next load of both surfaces denies access, including requests for individual widgets.

### Edge Cases

- No matching accessible work produces a zero count, empty series or empty table as appropriate. Hidden projects contribute neither rows nor labels.
- Reject the 25th widget, sixth digest or 21st external address without losing existing content.
- A failed first external reading displays an unavailable state. A missing or nonnumeric selection counts as a failed reading.
- An expired embed requires fresh code. A link to a deleted dashboard cannot retrieve its charts.
- On ownership transfer, subsequent owner-scoped snapshots and project choices use the new owner’s current memberships. Prior viewers’ results cannot supply that snapshot.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
| --- | --- |
| FR-001 | Workspace admins and members can create a named dashboard with description and icon or emoji. The creator owns it. The owner or a workspace admin can transfer it to an eligible admin or member, or delete it. |
| FR-002 | Private grants entry to the owner and editors. Specific people adds selected workspace viewers, including guests. Workspace grants entry to all current workspace members, including guests. The sidebar lists dashboards the person can open. |
| FR-003 | Owners and workspace admins manage editors and viewers. Editors must be workspace admins or members. Owners and editors can update dashboard details, defaults, widgets and layout. Administrative management rights alone do not grant content access. Re-evaluate effective access on the next request after role or membership changes. |
| FR-004 | Support dragging and resizing up to 24 widgets on a saved 12-column grid. |
| FR-005 | Intersect dashboard date range, priority, label and assignee filters with widget filters across all Plane-data widgets. Personal changes leave saved defaults and other viewers’ sessions intact. |
| FR-006 | Any in-app viewer, including a guest, can duplicate the dashboard within the workspace. Preserve layout, defaults and every widget configuration, including functioning external connections. The duplicator owns the independent copy. |
| FR-007 | Any in-app viewer can present the dashboard full-screen with navigation and editing controls hidden and refreshes every five minutes. |
| FR-008 | Offer Number, Bar, Line, Pie/Donut and Table widgets. Tables show up to 50 matching items with selected columns and support selecting the oldest open items first. |
| FR-009 | Use pickers for one or more projects, work-item count, estimate points or cycle progress, and applicable grouping or date axes by state, state group, priority, assignee, label, cycle, module or created/completed date. Allow widget-specific filters. |
| FR-010 | Every editor selects from the current owner’s projects. |
| FR-011 | Narrow every in-app Plane result, preview, download and drill-in to the requesting viewer’s current project memberships within the selection, as in workspace Analytics. Enforce this even for precomputed results and recently changed permissions. |
| FR-012 | The widget menu offers View as table, Download PNG and Download CSV. In-app Plane CSVs contain the underlying accessible items’ ID, title, state, assignee and due date. Public actions follow FR-027. |
| FR-013 | Selecting an in-app bar or slice opens the matching filtered list of accessible work items. |
| FR-014 | External metric widgets display a number, unit and optional history sparkline. Configure the source URL, optional request header name and value, JSON path, unit and a 5-, 15- or 60-minute refresh interval. |
| FR-015 | Owners and editors can test once before saving and inspect the HTTP status and first 4 KB of the response, with credentials redacted. Keep the saved header configured when editing. |
| FR-016 | Tests and scheduled reads follow eligible redirects, apply a ten-second timeout and cap the response at 1 MB. Credentials are scoped to the approved source. |
| FR-017 | Accept HTTP or HTTPS sources only. Reject localhost. Check destination eligibility when saving and on each connection, including redirects and tests. |
| FR-018 | Workspace admins can authorize internal hosts or address ranges under Dashboards settings for self-managed sources. Private destinations require an applicable workspace authorization. |
| FR-019 | Retain the last good reading and history on failure. Show a warning with the last status when available and a redacted response excerpt to authorized editors. |
| FR-020 | Owners and editors can manage up to five digests per dashboard. Each has a subject, time, timezone, daily, weekly (chosen weekdays) or monthly (chosen day) schedule, selected workspace members and up to 20 external addresses. |
| FR-021 | Include each widget as a PNG, numbers inline and one CSV per Table widget containing its reported rows. Use the configured workspace digest sender name. |
| FR-022 | Render one snapshot using saved defaults and the current owner’s project access. Every subscribed recipient gets that complete snapshot regardless of their own Plane access. |
| FR-023 | Send now immediately initiates delivery to all subscribed recipients. An editor who wants a personal preview uses a digest addressed only to themselves. |
| FR-024 | Send separately to each recipient with an unsubscribe link specific to that recipient and digest. Honor it for scheduled and manual sends. |
| FR-025 | Only the owner or a workspace admin can publish, subject to both instance and workspace settings. Publishing creates a signed-out page at `/dashboards/<anchor>`. |
| FR-026 | While published, owners and editors can copy the page link and iframe embed code for `/embed/d/<token>` for Confluence, Notion or Google Sites. |
| FR-027 | Public pages and embeds show read-only owner-scoped charts, totals and table row counts. Omit edit, filter and drill-in controls. All public responses, tabular views and downloads expose aggregate data only. Exclude item identifiers, titles, comments, contact details, source settings and diagnostics. |
| FR-028 | The owner or workspace admin can rotate a public link. Its predecessor immediately stops serving the dashboard or widgets. |
| FR-029 | Disabling publication or either public-sharing setting prevents further public page, embed and widget reads, including previously issued codes and warm results. |
| FR-030 | Each embed code lasts at most 365 days, subject to earlier revocation. An editor or owner can copy fresh code while published. |
| FR-031 | Reuse equivalent widget results for up to ten minutes. A configuration edit or change in effective access rules out stale results on the next read. Every ten minutes refresh owner-scoped saved views for dashboards opened on any surface in the past seven days. Honor external reading intervals independently. |
| FR-032 | Gate availability per workspace. Instance admins control public dashboards and external metrics, both enabled by default. Workspace admins control local publication (default enabled), internal sources and digest sender name. Disabling external metrics prevents tests and scheduled reads. |
| FR-033 | Record creation, deletion, sharing changes and publication toggles in workspace activity. Record each digest send with its identifier, manual or scheduled trigger and recipient count. |
| FR-034 | Measure creations per workspace, weekly viewers per dashboard, weekly sends and embed loads, fraction published, median and p95 compute times, result reuse, refresh duration and per-workspace external fetch success and latency. |
| FR-035 | Provide a Dashboards sidebar entry and help articles covering building, digests and embedding. Roll out to Cloud design partners on 2027-02-15, all Cloud plans on 2027-03-29 and self-managed in 1.13 (April 2027). Existing workspaces start without prepopulated dashboards. |

### Key Entities

- **Dashboard** belongs to one workspace and has an owner, identity, description, icon, sharing audience, saved filters, grid and last-opened time.
- **Dashboard membership** assigns editor or viewer access to a workspace participant on one dashboard.
- **Widget** belongs to a dashboard and carries its type, title, position, source selections and configuration revision. An external widget also has a protected connection, numeric history, last good value and last attempt status.
- **Digest and subscription** associate a dashboard, local schedule, subject and last send with individual member or external recipients and their subscription state.
- **Publication** binds the dashboard to its active public address and the scope, expiry and validity of its embed codes.
- **Workspace dashboard settings** hold internal source permissions, sender identity and the local publication policy.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With 300 concurrent viewers opening a 12-widget dashboard, p95 load time is under 800 ms. At the Monday 09:00 peak at least 90% of widget reads reuse an eligible computed result.
- **SC-002**: One refresh cycle covers 20,000 active Cloud dashboards within five minutes.
- **SC-003**: Embed p95 load time is under 300 ms for warmed reports. A repeat load requires no fresh lookup of the stored dashboard definition.
- **SC-004**: Scheduled digests are sent within two minutes of their scheduled local time.
- **SC-005**: In the regional-report acceptance test, both viewers obtain their expected counts across all in-app surfaces regardless of opening order. Both recipient mailboxes receive matching report content. Neither public surface exposes a work-item row.
- **SC-006**: A design-partner lead can complete the regional review using a saved dashboard, deliver its Monday report and publish its wiki view without rebuilding a chart in a spreadsheet.

## Assumptions

- Presentation playlists and a template gallery are deferred beyond v1. Digest images use light mode. The 24-widget limit applies to every plan, including Enterprise.
- V1 covers single-workspace picker-based reports and email delivery. Custom queries, Slack/Teams delivery, threshold alerts and AI summaries are outside scope.
- A new dashboard or duplicate starts private. A duplicate copies neither co-editors, viewers, digests, recipients nor publication. Guest duplication is the explicit exception to ordinary creation eligibility.
- Saved credentials remain usable without revealing the value to editors, viewers or duplicators. Changing a credentialed destination requires credentials appropriate to that destination. External table/CSV views contain numeric readings. Raw error excerpts are confined to authorized editors.
- Aggregate-only publication governs every public widget action, including downloads. Rotation revokes existing embed codes along with the old page address. Re-enabling publication issues fresh access.
- Send now follows the explicit recipient rule in the PRD. Monthly schedules skip months missing the chosen day. For daylight-saving changes, send once at the first occurrence of a repeated time or the first valid instant after a skipped time.
- Delivery depends on workspace identity and project membership, existing Analytics measures, workspace email delivery and public-page hosting. The ten-minute active-dashboard refresh cannot delay a five-minute external reading.
