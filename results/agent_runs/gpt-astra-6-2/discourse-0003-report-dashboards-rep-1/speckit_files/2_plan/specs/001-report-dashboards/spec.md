# Feature Specification: Report Dashboards

**Feature Branch**: Existing checkout (detached HEAD)  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Report Dashboards PRD v1.2 for the bundled Data Explorer plugin. Design-partner beta is targeted for 25 January 2027 and Discourse 3.7 general availability for 16 March 2027.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Read and arrange a team dashboard (Priority: P1)

Maya puts a fortnight of Support backlog beside median response time and unanswered topics. A teammate opens Group > Reports each morning and reads all three without running them.

**Why this priority**: A shared, current view addresses repeated manual runs and supplies the content for every delivery channel.

**Independent Test**: Give Support three reports, configure the tiles as Maya, then open the dashboard as an ordinary member and compare its contents and order with Maya's arrangement.

**Acceptance Scenarios**:

1. **Given** Support has a shared report, **when** an admin enables dashboards, **then** members land on Dashboard and can switch to the existing List.
2. **Given** Maya saves a bar chart with a 14-day parameter and rearranges it alongside a number and a table, **when** a member returns after refresh, **then** the saved titles, views, sizes, order and ages appear without running any reports.
3. **Given** Maya also belongs to Support Leads, **when** she finds an escalations report under Your other reports, **then** she can publish it to Support once an admin has authorized that group's access. Before then it is identified as requiring a group share.
4. **Given** an owner designates a member as manager, **when** the member opens Reports, **then** they can edit tiles. Removing the designation ends that authority immediately unless they also own the group.

### User Story 2 - Receive and manage scheduled results (Priority: P2)

Tomás wants a weekday backlog PM. Priya wants a monthly email pack for five board members, one of whom delegates a copy to an assistant.

**Why this priority**: Members and team leads can handle recurring requests themselves.

**Independent Test**: Use a populated dashboard and advance through scheduled deliveries as a member and as an email-only board recipient.

**Acceptance Scenarios**:

1. **Given** Tomás chooses weekdays at 08:30 Europe/Madrid and Table + CSV, **when** Monday's delivery is due, **then** he receives one system PM with the table, attachment and his management link. Saturday produces no delivery.
2. **Given** Priya schedules the dashboard for the first of the month, **when** the board receives it, **then** each board member sees the tiles in dashboard order and a personal management link.
3. **Given** a board member opens their bookmarked link via an email link rewriter, **when** they add an assistant and pause their own delivery, **then** the assistant receives future packs within the address limit and the other recipients keep their schedules.
4. **Given** Tomás leaves Support before the next delivery, **when** that delivery is due, **then** no PM or attachment is sent to him.

### User Story 3 - Share one tile with the board (Priority: P2)

Priya places a tile link in the board portal for people without forum accounts.

**Why this priority**: A single bookmark replaces repeated manual exports.

**Independent Test**: Visit the same link signed out before and after a rename, refresh and revocation.

**Acceptance Scenarios**:

1. **Given** an active link, **when** a viewer follows it after a tile rename and refresh, **then** the page shows the new title, latest permitted result, refresh age and matching downloadable CSV.
2. **Given** the link expires, Priya loses management authority or a manager revokes it, **when** a viewer requests the page or CSV again, **then** neither returns report content.

### User Story 4 - Display a tile on the intranet (Priority: P2)

Sam copies a tile snippet into the intranet CMS. Employees can read the tile with third-party cookies blocked.

**Why this priority**: This reaches employees who never open the forum.

**Independent Test**: Place the snippet on an approved intranet page and on an unlisted host, then disable embedding.

**Acceptance Scenarios**:

1. **Given** an approved intranet page and an enabled tile, **when** an employee opens the page signed out, **then** the tile appears in the requested light or dark scheme.
2. **Given** the snippet is copied elsewhere or the intranet host is removed, **when** the page loads, **then** the tile content is unavailable.

### User Story 5 - Move a dashboard from staging (Priority: P3)

Ade previews a staging export on production and replaces the alumni dashboard in one operation.

**Why this priority**: This saves teams from recreating tested layouts and parameter choices by hand.

**Independent Test**: Import a two-tile export containing an existing report and an approved missing report, then repeat with an invalid second tile.

**Acceptance Scenarios**:

1. **Given** the destination authorizes both definitions for Alumni, **when** Ade confirms the tile list, **then** the first report is reused, the second is created, and both tiles appear in the exported layout and are queued for refresh without an admin handling the import.
2. **Given** the second tile has invalid parameters or an unauthorized definition, **when** Ade imports, **then** the error identifies the tile and the original dashboard and report catalog remain intact.

### Edge Cases

- A first refresh in progress shows a pending state. A failed refresh shows its status and the actual age of any still-authorized result. A changed report or changed parameters invalidate the old result before it can be displayed or delivered.
- If a dashboard loses its last shared report, its dashboard and all outbound results become unavailable. Removing one report from a multi-report dashboard leaves other eligible tiles usable.
- A dashboard subscription with Skip when empty skips only when every eligible tile has zero rows. A numeric zero is a result. A delivery with no authorized tiles is always suppressed.
- Concurrent colleague additions at the external-address limit must keep the total within the limit. Repeated additions of the same address and repeated processing of a scheduled occurrence produce one delivery per recipient.
- Import cancellation, unsupported versions, invalid layout references, excess tiles and ambiguous report matches leave the destination unchanged. Replacing tiles retires their old links, embeds and tile subscriptions. Whole-dashboard subscriptions follow the new order.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** The admin setting `data_explorer_dashboards_enabled` defaults to off. Enabling it gives each group with at least one shared report one dashboard. Disabling it stops dashboard access, refresh, delivery, share downloads and embeds. The existing Reports list, manual runs and recurring-report automations continue working.
- **FR-002** Members can read their group's dashboard. Group owners and member managers designated on Reports can manage it. Only owners and admins can designate or remove managers. Admins can manage every dashboard. Ordinary members can change parameters only when manually running a report outside the dashboard.
- **FR-003** Managers can add, edit, remove, resize and reorder tiles. Each tile has one report, a title of up to 120 characters, saved parameters, a Table, Number, Bar chart or Line chart view and a 1×1, 2×1 or 2×2 size. Reject a save exceeding the admin's `data_explorer_dashboard_max_tiles` limit (default 24), or violating a declared parameter type, required value or allowed list.
- **FR-004** The picker groups reports by This group's reports and Your other reports. The latter includes reports available through the manager's other memberships. Each published tile must be authorized for every member of the destination group. Only admins write or change report SQL and authorize report-to-group shares.
- **FR-005** Opening a dashboard, link or embed reads the latest eligible stored result. Each tile shows its last successful refresh age. User, topic, post, badge and group references use the familiar result cards wherever the audience may see those objects. Restricted excerpts, names and links must also be withheld from downloads and deliveries to ineligible audiences.
- **FR-006** Refresh in the background on a 15-minute cycle, oldest eligible results first, up to 200 tiles per site per cycle, staggering excess work. Use the creator's saved report context within audience permissions. Editing assigns this responsibility to the editor. Managers can request an asynchronous refresh at most once per minute per tile.
- **FR-007** Members can subscribe themselves to one tile or their whole dashboard. Managers can subscribe group members and email-only outsiders. Support daily, Monday–Friday, weekly and monthly occurrences at a selected local time and timezone, Table, CSV or both, and Skip when empty. The admin setting `data_explorer_subscription_max_external_recipients` defaults to 10 unique external addresses per subscription, including colleagues.
- **FR-008** Check due deliveries every five minutes. Refresh results older than 15 minutes before sending. Defer delivery if a required refresh fails. Account recipients must be current group members and receive system-user PMs. Email-only recipients receive equivalent email. Apply account eligibility even when an account address is entered as a colleague.
- **FR-009** The subject is “[site title] dashboard or tile title — date”. Include the selected tile or all eligible tiles in dashboard order, each with its refresh age. Table format includes the first 100 rows per tile, with charts represented as tables. CSV includes an attachment for each included tile with its full available result. Table + CSV includes both. Identify the subscription and group in the footer.
- **FR-010** Every message ends with a stable, recipient-specific Manage this subscription link usable signed out and after mail gateway rewriting. It shows the schedule and allows pause, resume, changes to personal format or time, unsubscribe, and Add a colleague on the same subscription. Opening or previewing the link performs no action. Knowledge of recipient and subscription numbers alone grants no control. Unsubscribing ends that recipient's link authority.
- **FR-011** Managers can create and revoke tile links from Sharing. A signed-out viewer at `/reports/share/<token>` can see only the linked tile, title, latest authorized result, refresh age and Download CSV. Count successful page views. Offer expiry after 7, 30 or 90 days (default 90), or Never. Reordering, resizing, renaming and admin report edits preserve the link's tile identity.
- **FR-012** Managers can enable or disable embedding per tile. Sharing provides a 600×400 iframe pointing to `/reports/embed/tiles/<tile id>` without a share token. Honor the site's current approved embedding hosts and page restrictions, the requested light/dark scheme, and show Open in Discourse to signed-in members. A copied snippet outside an approved page or an unverified embedding context must yield no result. An approved intranet controls access to its own page.
- **FR-013** Recheck current group, report and creator authority before refresh, read, download or send, including queued work. Loss of report sharing invalidates every affected channel immediately. Loss of a manager's authority ends links, embeddings and team distributions they authorized, including colleague deliveries. Their tiles require adoption by a current manager and a fresh result before reuse. A former manager who remains a member retains ordinary member rights.
- **FR-014** Export downloads `<group>.dcdashboard.json` version 1 with source site, group, layout coordinates and dimensions keyed by tile reference, and each tile's title, visualization, size, saved values and report definition (name, description, SQL and parameter declarations). Exclude results, recipients and sharing credentials.
- **FR-015** Managers can import on their group's dashboard and admins on any dashboard. List the proposed tiles before confirming replacement. Reuse a destination-authorized report with matching name and identical SQL. Create an authorized missing report from its definition, record the importer and the imported-dashboard tag, and apply the approved destination share. File edits alone cannot authorize new SQL, a changed definition or a new audience. Validate every tile before committing the replacement, name the failing tile where applicable, assign imported tiles to the importer and schedule refresh after success.
- **FR-016** Record acting user and event in group activity for tile creation/removal, subscription creation/removal, link creation/revocation, embedding changes and dashboard import. Email deliveries appear in email logs and account deliveries as PMs. Measure weekly distinct dashboard viewers per group, tile views replacing manual runs, recurring-request admin hours and dashboard load percentiles.

### Key Entities

| Entity | Meaning |
| --- | --- |
| Group dashboard | One team's ordered arrangement of sized tiles. |
| Report and group share | Admin-authored definition and the admin's grant to a group. |
| Report manager designation | A group member's delegated authority, with the granting owner or admin recorded. |
| Tile and latest result | A named view with saved inputs, responsible manager, display settings, refresh status and time. |
| Subscription and recipient | Scheduled tile or dashboard distribution with individual destinations, preferences, pause state and origin (self, manager or colleague). |
| Share link and embed permission | Separate ways to publish a tile, each tied to its authorizing manager. Links have an expiry choice, revocation state and view count. |
| Dashboard export | Portable versioned layout, tile choices and report definitions for a single group. |

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** A 12-tile dashboard loads in under 400 ms at the 95th percentile. Opening it triggers zero report runs.
- **SC-002** At Lumen, dashboard views replace at least 50% of baseline manual group-report runs for the same reports. Compare equal four-week windows before and after adoption, tracking weekly distinct viewers per group alongside runs.
- **SC-003** Participating admins spend at least 80% fewer hours handling recurring-report requests across comparable four-week periods.
- **SC-004** In partner acceptance trials, team leads complete the dashboard arrangement, board distribution, intranet publication and authorized staging transfer scenarios without an admin performing the workflow for them.
- **SC-005** In revocation trials, zero subsequent reads, downloads or scheduled deliveries disclose the withdrawn result across the tested channels.

## Assumptions

- The List tab remains available at every tile count. Email charts remain tables through v1.1, with image delivery deferred to v2 consideration. Weekdays mean Monday–Friday in the recipient's selected timezone. Share links and embeds are available on every hosted plan where the feature is enabled.
- Admin control over audience and SQL governs two conflicting PRD examples. Discovering another group's report does not grant permission to publish it. For self-serve transfers of missing reports, destination admins may authorize a staging source and destination group in advance. The destination must establish that the exact definition and group grant came from an authorized admin independently of editable file claims. Without that authorization, import identifies the report needing approval. This preserves routine transfers without per-import IT requests.
- A manager explicitly publishing a tile or sending to outsiders authorizes its report values for that audience. Related-object enrichment respects the viewer's own access, using signed-out visibility for external audiences. An embed host allowlist governs placement. Confidential intranet-only access requires verifiable evidence of the approved intranet context independent of a caller-supplied referring address.
- A bookmarkable manage link is a private credential scoped to one recipient. A colleague added through it inherits the subscription subject and schedule and receives a separate management link. Losing the originating distribution authority stops downstream delivery. Revocation governs future access and sending; copies already delivered to inboxes or downloaded are outside the site's control.
- Weekly schedules select a weekday and monthly schedules select a day of month, defaulting to the first. Short months use the last day. A skipped local time runs at the first valid time afterward and a repeated local time runs once.
- Dependencies are existing Data Explorer group shares, read-only report execution with its existing timeout, result formatting, forum PM/email delivery and admin embedding settings. Existing automations remain available. The conversion banner belongs to v1.1. Cross-site live dashboards, SQL editing outside admin Data Explorer, query building, personal dashboard parameters and chat or webhook delivery are outside v1.
