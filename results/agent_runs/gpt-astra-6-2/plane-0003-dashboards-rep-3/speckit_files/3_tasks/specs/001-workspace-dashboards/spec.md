# Feature Specification: Workspace Dashboards, Scheduled Digests & Sharing

**Feature Branch**: Detached checkout at `18bdefae3`

**Created**: 2026-12-26

**Status**: Draft

**Input**: Approved Dashboards PRD, revision 6, INS-2140. Regional leads need a recurring report they can maintain in Plane, show on a team screen, email to stakeholders and publish in a wiki.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build a regional report together (Priority: P1)

Lena creates EMEA Ops, places an overdue count next to a breakdown by state, and invites Tomasz to add a throughput chart.

**Why this priority**: The team can maintain its own reporting page as its projects change.

**Independent Test**: Give Lena two projects and Tomasz one. Create, share, edit and reopen the board under both accounts.

**Acceptance Scenarios**:

1. **Given** a new private board, **when** Lena adds a high-priority work-item chart and resizes it, **then** reopening restores its project selection, filter and grid position.
2. **Given** Tomasz is an editor, **when** he adds a chart for either of Lena’s projects, **then** both see the saved chart and each sees figures for their own project memberships.
3. **Given** a viewer loses their only grant of access, **when** they next request the board or an export, **then** access is denied.

### User Story 2 - Read, present and reuse a dashboard (Priority: P1)

An agency guest checks their client’s work. A regional lead reuses the layout for APAC.

**Why this priority**: A shared board must remain accurate for people with different project access.

**Independent Test**: Seed two projects with three and seven overdue items. Open their combined board as the owner, then as a guest with access only to the first project.

**Acceptance Scenarios**:

1. **Given** the owner has opened the count of ten, **when** the guest opens the board, inspects its rows and downloads its CSV, **then** the count is three and all three rows belong to the first project.
2. **Given** two simultaneous viewers, **when** one filters by assignee and enters presentation mode, **then** only that viewer’s screen changes and refreshes after five minutes.
3. **Given** a viewer duplicates the board, **when** they change its layout or projects, **then** their private copy reflects the edits and the source retains its saved configuration.

### User Story 3 - Show an external operating metric (Priority: P2)

A self-managed operations team puts a private uptime figure next to its Plane counts.

**Why this priority**: The team can review the two figures together during an incident meeting.

**Independent Test**: Approve the team’s internal metrics host, configure a known numeric result, then make the source temporarily unavailable.

**Acceptance Scenarios**:

1. **Given** an approved source, **when** an editor tests the connection and selects the numeric field, **then** the editor sees the response preview and the widget displays the expected value and unit.
2. **Given** a prior successful reading, **when** the next refresh fails, **then** the board retains the reading and flags it as stale. An editor can inspect the failed attempt.

### User Story 4 - Send the Monday report (Priority: P2)

Tomasz schedules the same regional snapshot for member VPs and an external stakeholder.

**Why this priority**: Recipients can read the report without opening Plane or rebuilding it in a spreadsheet.

**Independent Test**: Schedule a Warsaw Monday 08:00 digest containing a chart and a table for two test inboxes, one external.

**Acceptance Scenarios**:

1. **Given** different recipient memberships, **when** the digest runs, **then** each inbox receives the same owner-visible figures, widget images and table rows with its own unsubscribe link.
2. **Given** one recipient unsubscribes, **when** the editor selects Send now, **then** only the remaining subscribed recipients receive the report.

### User Story 5 - Publish a reversible summary (Priority: P2)

A program owner embeds a steering dashboard in Confluence and withdraws access at quarter end.

**Why this priority**: Stakeholders can bookmark or embed the figures without gaining access to individual work items.

**Independent Test**: Publish a chart and table, inspect the page and embed without signing in, then disable sharing and reload both.

**Acceptance Scenarios**:

1. **Given** an active publication, **when** an anonymous reader inspects a table or downloads a chart, **then** the table exposes only a count and the chart exposes only its public series.
2. **Given** a previously working public page and embed, **when** the owner disables publication, **then** subsequent requests for either surface and its widget data fail, including repeat visits.

### Edge Cases

- An empty project intersection produces zero counts, empty series or empty tables as appropriate. The same rule applies after membership changes and ownership transfer.
- A 25th widget, 51st table row setting, sixth digest or 21st external address is rejected without losing the existing configuration.
- A failed initial external reading shows “unavailable.” A missing or nonnumeric field counts as a failed reading.
- A removed widget disappears from published views. An expired embed requires fresh code. Publishing again never restores retired links.
- For monthly schedules skip months missing the selected day. During a clock change, send once in a repeated local minute and use the first valid minute after a skipped time.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
| --- | --- |
| FR-001 | Workspace admins and members can create a named board with a description and emoji or icon. Its creator owns it. The owner or a workspace admin may transfer ownership to an eligible admin or member in the same workspace, or delete the board. |
| FR-002 | Private admits the owner and editors. Specific people also admits selected member and guest viewers. Workspace admits everyone in the workspace, including guests. Listings and direct access follow the same rules. |
| FR-003 | The owner or a workspace admin can manage viewers and grant editor status to workspace admins or members. Owners and editors can update the board, widgets, layout, saved filters and digests. Administrative sharing powers alone do not grant private board reading or editing. Role and membership changes apply on the next request. |
| FR-004 | Users with editing rights can drag and resize up to 24 widgets on a 12-column grid. |
| FR-005 | Saved date range, priority, label and assignee filters intersect with each Plane widget’s own filters. All authenticated viewers can override the dashboard filters for their own session. |
| FR-006 | Any authenticated viewer, including a guest, can duplicate the board within its workspace. The duplicator owns an independent copy with the saved filters, layout and every widget’s working configuration, including external metrics. |
| FR-007 | Every authenticated viewer can present a full-screen dashboard with navigation hidden and automatic refresh every five minutes. |
| FR-008 | Offer Number, Bar, Line, Pie/Donut and Table. Tables support chosen columns and at most 50 work items, including a selection such as the ten oldest open items. |
| FR-009 | Plane widget pickers support one or more projects, work-item count, estimate points or cycle progress, and applicable grouping or axes by state, state group, priority, assignee, label, cycle, module or created/completed date. Each supports widget-level filters. |
| FR-010 | All editors choose from the current owner’s workspace projects, including projects an editor does not belong to. Selection alone grants no access to work-item data. |
| FR-011 | Every in-app result, detail action and download intersects configured projects with the requesting person’s current project memberships and visibility under workspace Analytics. Reused results must match effective access, filters, date range, workspace timezone and current widget configuration. |
| FR-012 | Each widget offers View as table, Download PNG and Download CSV. In the app, a Plane widget CSV contains the contributing authorized work items’ ID, title, state, assignee and due date. External metric actions represent its numeric readings. Public actions follow FR-027. |
| FR-013 | Selecting a bar or slice in the app opens a work-item list narrowed to the selected group, effective filters and viewer’s access. |
| FR-014 | External metrics display a single numeric reading with unit and optional history sparkline. Editors configure a JSON source URL, optional request header name and value, numeric JSON path, unit and interval of 5, 15 or 60 minutes. |
| FR-015 | Test connection makes one immediate fetch under the same limits as scheduled fetches and shows status and up to the first 4 KB of the response to an editor. Editors can retain or replace the saved header while changing other settings. Previews and errors redact credentials. |
| FR-016 | Fetches use GET, follow permitted redirects, time out after ten seconds and limit responses to 1 MB. Check the actual destination at each hop and send credentials only to their approved origin. Changing origin requires a new header credential to authenticate there. |
| FR-017 | Validate URLs on save and enforce destination policy for tests and refreshes. Accept HTTP and HTTPS only. Reject localhost, loopback, link-local and instance infrastructure destinations. |
| FR-018 | Self-managed workspace admins may allow specific internal hosts or CIDR ranges through Settings → Dashboards → Internal sources. Other private destinations are denied. Changes apply to the next fetch, including redirects. |
| FR-019 | On failure retain the last good value and show a warning badge. Editors see the last status, when available, and a redacted response excerpt in its tooltip. Other audiences see only the availability warning. |
| FR-020 | Owners and editors manage up to five digests per board, each with a subject, local time, timezone, daily/weekly/monthly frequency, selected weekdays or day of month, member recipients and up to 20 external addresses. |
| FR-021 | Each recipient receives a separate email with a PNG for every widget, inline numbers and one CSV per Table containing the displayed table columns and rows. |
| FR-022 | Render the same complete snapshot using the current owner’s project visibility and board’s saved filters for every recipient, including external recipients. The recipient list is the distribution audience for that snapshot. |
| FR-023 | Send now immediately requests delivery to all subscribed recipients of that digest. An editor can preview in their own inbox by configuring a digest addressed only to themselves. |
| FR-024 | Every email includes an individual unsubscribe link which stops subsequent scheduled and manual delivery of that digest to that address. |
| FR-025 | The owner or a workspace admin may enable public access when instance and workspace settings permit. A visitor can then open the bookmarkable page at `/dashboards/<anchor>` without signing in. |
| FR-026 | While published, owners and editors can copy the public link and iframe embed code for `/embed/d/<token>`, usable in Confluence, Notion and Google Sites. |
| FR-027 | Both public surfaces show read-only owner-scoped aggregates with saved filters. Tables show row count only. Public chart/table representations and downloads contain only published figures and safe labels. All public responses exclude individual work items, titles, comments, contact details, source configuration, credentials and diagnostic excerpts. Editing, personal filters and drill-in are unavailable. |
| FR-028 | The owner or workspace admin can rotate publication links. The new page works and the old page and previously issued embed codes cease serving content. |
| FR-029 | Turning publication off disables the public page, embeds and associated widget actions on their next request. Deletion or an applicable administrator disabling public dashboards has the same effect. |
| FR-030 | Each embed code expires 365 days after issue unless access ends earlier. Owners and editors can copy fresh code while publication is active. |
| FR-031 | Results may be reused for ten minutes within FR-011 and FR-027. Editing a widget invalidates its previous results. Every ten minutes refresh saved-filter owner results for dashboards opened on any surface within seven days. Refresh active external sources at their selected intervals. |
| FR-032 | Gate Dashboards per workspace. Instance admins can enable public dashboards and external widgets independently, both on by default. Workspace admins can allow public dashboards (default on), set the digest sender name and manage eligible internal sources. Disabling external widgets stops tests and refreshes and hides their readings. |
| FR-033 | Provide a Dashboards sidebar entry and help articles for building boards, digests and embeds. Target Cloud design partners on 2027-02-15, all Cloud plans on 2027-03-29 and self-managed 1.13 in April 2027. Existing workspaces start without dashboards or a historical data backfill. |
| FR-034 | Measure creations per workspace, weekly viewers per board, weekly digest sends, proportion published and weekly embed loads. Track median and p95 widget computation times, result reuse rate, refresh duration and per-workspace external fetch success and latency. Record creation, deletion, sharing changes and publication toggles in workspace activity. Record digest ID, scheduled/manual trigger and recipient count per send. |

### Key Entities *(include if feature involves data)*

- **Dashboard** belongs to one workspace and one owner. It holds its identity, description, icon, access audience, layout, saved filters, publication state and last-opened time.
- **Dashboard membership** assigns one active editor or viewer role to a person on a board. Project membership independently determines the work they can inspect.
- **Widget** belongs to one board and has a title, type, position, configuration revision and edit attribution. An external widget also retains its protected source settings, last good reading, history and latest diagnostic.
- **Digest and subscription** relate a board, schedule, subject, creator, recipients, individual unsubscribe decisions and last send.
- **Publication** associates a board with its public address and time-limited embeds. All depend on current publication permission.
- **Dashboard settings** govern instance capabilities and workspace-specific internal destinations, sender name and publication permission.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** With 300 simultaneous viewers, a 12-widget dashboard loads in under 800 ms at p95. At the Monday 09:00 peak, at least 90% of widget reads reuse valid results.
- **SC-002** A full refresh cycle for 20,000 active Cloud dashboards finishes within five minutes.
- **SC-003** Embed load time is under 300 ms at p95. Repeated warm loads serve the current published figures without an individual persistent-record lookup per visit.
- **SC-004** Scheduled emails are sent within two minutes of the scheduled local time.
- **SC-005** In the two-project guest scenario, totals and exports exactly match the three authorized rows across cold loads, warmed loads and presentation refreshes. After publication is withdrawn, zero tested page, embed or download requests return published data.
- **SC-006** In acceptance testing a regional lead can reproduce the EMEA report, a co-editor can send it to both test inboxes, and a steering committee reader can see its published counts in a wiki without signing in. Both inboxes match the owner’s report.

## Assumptions

- New boards and duplicates start private. Duplicating carries working widget settings, including protected same-origin use of a saved credential, but excludes grants, publications, digests, subscriptions and reading history. A guest may own their duplicate. Membership limits continue to apply.
- A pre-filled credential appears as a masked saved value to editors, including the owner of a duplicate. Access to the credential means use for the configured origin, never disclosure in a board definition or download.
- The public numbers-only goal governs every representation, including direct downloads. Public CSVs contain aggregate chart series or a table count. Signed-in CSVs and owner-authorized digest attachments have their separately specified audiences.
- Publication rotation retires both page and embed access. An embed’s stated lifetime is its maximum lifetime. Fresh code by itself leaves other current codes usable.
- Owner-based background refresh can warm only equivalent views. Project access changes take precedence over the ten-minute reuse window. Five-minute external sources keep their own refresh cadence.
- Send now uses the configured distribution list, including for previews. Deduplicate repeated recipient addresses within a send. The scheduling edge cases above preserve local-time intent.
- V1 presents one dashboard at a time, uses light-mode email images, defers the template gallery beyond GA and retains 24 widgets for every plan. Playlists, custom queries or SQL, cross-workspace dashboards, Slack/Teams delivery, threshold alerts and AI summaries are outside v1.
- Dependencies are workspace identity and project visibility, existing Analytics measures, email delivery, workspace activity, public-page hosting and iframe support in the host wiki.
