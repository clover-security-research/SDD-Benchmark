# Feature Specification: Report Dashboards

**Feature Branch**: Detached checkout, no branch created  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Report Dashboards PRD v1.2 for bundled Data Explorer. Design-partner beta is targeted for 25 January 2027 and general availability for 16 March 2027 with Discourse 3.7.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build and read a team dashboard (Priority: P1)

Maya wants Support to see backlog, response time and unanswered topics together each morning without running reports individually.

**Why this priority**: The shared view delivers immediate value and supplies every distribution channel.

**Independent Test**: Enable dashboards for Support, appoint Maya, arrange three tiles and compare the view from an ordinary member account with the original report list.

**Acceptance Scenarios**:

1. **Given** a group with a shared report, **When** its owner appoints Maya on Reports, **Then** she can manage that dashboard but cannot appoint another manager or edit report SQL.
2. **Given** Maya also belongs to Support Leads, **When** she saves a backlog bar chart with 14 days and adds a Leads escalation tile, **Then** every Support member sees both results after refresh while only Leads retain their existing direct access to the escalation report.
3. **Given** a populated dashboard, **When** Maya drags and resizes tiles, **Then** members see the saved layout and refresh ages on reopening, cannot alter parameters and can still run eligible reports from List.
4. **Given** a pending refresh, **When** a second manager requests the same tile within a minute, **Then** the second manual request is declined and opening the dashboard starts no report.

### User Story 2 - Withdraw access everywhere (Priority: P1)

An admin needs removing a report share or team privilege to stop further distribution immediately.

**Why this priority**: Stored results and scheduled sends must respect current permissions.

**Independent Test**: Prepare a refreshed tile with an active subscription, link and embed. Withdraw its source group share before the next send and revisit each surface.

**Acceptance Scenarios**:

1. **Given** a withdrawn source share, **When** someone requests a saved result or CSV or a delivery becomes due, **Then** no affected data reaches them, even if a refresh was already underway.
2. **Given** a departing member, **When** membership ends, **Then** dashboard access and account deliveries for that group stop and bookmarked controls cannot resume them.
3. **Given** a manager who remains a member, **When** their last management role ends, **Then** their links, embeds and managed distributions stop, management actions fail and ordinary member rights remain.

### User Story 3 - Receive and manage scheduled reports (Priority: P2)

Tomás wants a weekday PM. Priya wants her board to receive a monthly pack and add assistants without asking IT.

**Why this priority**: Self-service replaces recurring administrator requests.

**Independent Test**: Schedule a tile for a member and an ordered dashboard for five outside addresses. Compare deliveries and change one recipient's preferences.

**Acceptance Scenarios**:

1. **Given** a weekday schedule at 08:30 Europe/Madrid with Table + CSV, **When** Monday's delivery falls due, **Then** Tomás receives one system PM with both formats and receives none on the weekend.
2. **Given** a monthly board subscription, **When** the first day arrives, **Then** each board member receives an individual email with tiles in dashboard order and charts presented as tables.
3. **Given** a bookmarked management link from an earlier email, **When** a recipient follows it through a mail redirect, changes time and format, pauses and resumes, **Then** only that recipient's delivery changes. Unsubscribing ends their deliveries and invalidates the link.
4. **Given** nine external recipients under default limits, **When** one adds an assistant and another tries to add an eleventh address, **Then** only the first addition succeeds.

### User Story 4 - Publish a tile outside the forum (Priority: P2)

Priya shares satisfaction figures through a board portal. Sam embeds community health on an approved intranet.

**Why this priority**: Both audiences need current results without forum accounts.

**Independent Test**: Open a shared tile signed out, then compare the same embed on approved and unapproved pages with forum cookies blocked.

**Acceptance Scenarios**:

1. **Given** a live link, **When** the tile moves, changes name or size, or the admin updates the report, **Then** the same link follows that tile and offers its current CSV. Expiry or revocation blocks both views and downloads.
2. **Given** an enabled dark embed, **When** an employee visits the approved intranet, **Then** the tile appears without login. Copying the snippet elsewhere or removing the host approval yields no result.

### User Story 5 - Move a dashboard between sites (Priority: P3)

Ade wants to publish a tested staging dashboard in production without waiting for IT.

**Why this priority**: Portability saves repeat setup for teams operating multiple sites.

**Independent Test**: Import a staging export into a group with one matching report and one missing report, then repeat with an invalid tile.

**Acceptance Scenarios**:

1. **Given** an authorized export, **When** Ade previews and confirms replacement, **Then** production reuses the exact match, creates the missing approved definition once and refreshes the reconstructed layout.
2. **Given** invalid parameters or an unapproved new definition, **When** Ade imports, **Then** the error identifies the tile and no reports, shares or layout changes remain. Cancelling the preview also leaves production unchanged.

### Edge Cases

- Before first refresh show a pending state. On failure show unavailable and the last successful refresh time if known. Never present a failure as an empty result or distribute obsolete data after an edit.
- Removing a tile ends its subscriptions, links and embeds. A replacement with the same title inherits none of them. Whole-dashboard subscriptions follow the current layout.
- If the last group report disappears, suspend the dashboard and its distribution. Turning the feature off also suspends refresh and public access without deleting configuration.
- Reject duplicate recipients, including equivalent email addresses, and count paused external recipients toward the limit. An address belonging to an account must follow member eligibility and PM rules.
- If limits are lowered, preserve existing tiles and recipients but block additions beyond the new limits. Reject oversized replacements.

## Requirements *(mandatory)*

### Functional Requirements

#### Team access and authoring

- **FR-01** Admins can enable dashboards site-wide with `data_explorer_dashboards_enabled` (default off). While enabled, every group with at least one shared report gets one default Dashboard tab beside List under Group > Reports. Preserve existing list access and recurring PM automations in either state.
- **FR-02** Admins can view and manage every dashboard. Group owners automatically manage their group. Only owners and admins may designate or remove additional managers from current members on Reports. Ordinary members can view all group tiles and subscribe themselves. Deny other dashboard access.
- **FR-03** Managers can add, edit, remove, drag and resize tiles up to `data_explorer_dashboard_max_tiles` (default 24). Require a report, title of 1–120 characters, saved parameters, Table, Number, Bar chart or Line chart, and size 1×1, 2×1 or 2×2.
- **FR-04** Separate “This group's reports” from “Your other reports” available through the manager's other groups. Identify the source group and destination audience before saving. Publishing a tile grants no direct report access. Only admins author or modify SQL and decide report group grants.
- **FR-05** Reject missing required values, unknown parameters, wrong types and disallowed list choices on save or import. Explain the affected field. Members can vary inputs only when independently entitled to run the original report.

#### Freshness and access changes

- **FR-06** Refresh new or changed tiles in the background using saved inputs and the creator's current report access. Editing makes the editor the creator. Preserve existing read-only report restrictions and ten-second execution limit. Show the latest successful result, relative refresh age and standard user, topic, post, badge and group cards wherever the viewer may see them.
- **FR-07** Every 15 minutes prioritize unrefreshed and oldest results over 15 minutes old, staggering excess work beyond 200 scheduled tiles per site per interval. Allow managers one Refresh now request per tile per minute. Dashboard, link and embed views use stored results exclusively.
- **FR-08** Check current feature, group, source grant, creator authority and recipient or publication eligibility before refresh, display, download and dispatch, including previously queued work. Immediately suppress affected results on withdrawal. A different group grant must not silently replace a withdrawn source. A current manager may reauthorize a tile by editing it with eligible access.
- **FR-09** On loss of management authority invalidate that actor's publications and stop their team subscriptions, including colleague additions. Losing membership also ends personal delivery and delegated status. Do not expose restricted related content through stored cards, files or public views.

#### Subscriptions

- **FR-10** Members can subscribe themselves to one tile or the whole dashboard. Managers can subscribe group members and up to `data_explorer_subscription_max_external_recipients` email-only recipients per subscription (default 10), including colleague additions.
- **FR-11** Support daily, Monday–Friday, weekly and monthly delivery with local time, time zone, Table, CSV or Table + CSV and Skip when empty. Check due deliveries every five minutes. Refresh results older than 15 minutes before sending. Skip only when all selected results have zero rows and skipping is selected.
- **FR-12** Send each account holder a system-user PM and each email-only recipient an equivalent email. Use subject `[<site title>] <dashboard or tile title> — <date>`. Include the selected tile or all tiles in current order, titles, refresh ages, first 100 rows per requested table and full CSV attachments when chosen. Represent charts as tabular data.
- **FR-13** End each message with the subscription reason, dashboard name and a stable, private “Manage this subscription” link unique to that recipient and subscription. It must work signed out through mail redirects. Opening it alone changes nothing. Knowing record numbers alone cannot authorize changes.
- **FR-14** Show the schedule and let recipients pause, resume, change their own time and format, unsubscribe or add an email-only colleague to the same subscription within the shared limit. Never expose other recipients' details or controls. Managers can remove team subscriptions they manage.

#### Sharing and embedding

- **FR-15** Managers can create private, unguessable tile links at `/reports/share/<token>` for 7, 30 or 90 days (default 90) or Never, and revoke individual links in Sharing. Signed-out visitors see only that tile's title, latest result, refresh age and Download CSV. Keep the link stable across layout, title, size and report edits.
- **FR-16** Managers can toggle Allow embedding in Sharing and copy a 600×400 iframe pointing to `/reports/embed/tiles/<tile id>` without a share secret. Support light and dark schemes and show Open in Discourse to recognized eligible members.
- **FR-17** Only allow enabled embeds within pages approved under Admin > Customize > Embedding, regardless of forum cookies. Deny direct, unknown or unapproved contexts and stop serving immediately when disabled. Embed access alone confers no dashboard or share-link rights.

#### Portability and accountability

- **FR-18** Managers can export `<group>.dcdashboard.json` version 1 with originating site, group, layout positions and dimensions keyed by tile reference, and every tile's reference, title, visualization, size, values and report name, description, SQL and parameter declarations. Exclude results, recipients, links and embedding permissions.
- **FR-19** Managers can import into their own group and admins into any group. List proposed tiles and destination before confirmation. Replace tiles and layout together only after validating version, unique references, layout, limits, report authority and every tile. Identify failures without partial changes.
- **FR-20** Reuse eligible local reports with identical name and SQL. For missing reports, accept only unchanged admin-authorized definitions approved for that destination. Create them under the importer, label them `imported-dashboard` and share with the destination group under that approval. Never overwrite local SQL or grant editing rights through ownership. Make the importer tile creator and schedule refresh after success.
- **FR-21** Record actor and action in group history for tile and subscription creation/removal, link creation/revocation, embedding changes and imports. Count successful views per link, retain email delivery records and sent PMs, and measure weekly unique dashboard viewers by group, tile views, manual report runs and load times.

### Key Entities

- **Dashboard and tile** — One ordered layout per eligible group. Each tile connects a source report and grant to a creator, display choices, saved values and latest dated result.
- **Manager designation** — A group member's delegated authority and who granted it, distinct from group ownership.
- **Subscription and recipient** — A dashboard or tile schedule with a creator and individual account or email deliveries, addition source, preferences, pause state and private controls.
- **Publication** — A tile's individually revocable links with creator, expiry and views, or its separately authorized embedding permission.
- **Dashboard export** — A portable versioned layout and report definitions carrying no active distribution rights.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** The 95th percentile time from opening a populated 12-tile dashboard to seeing its results is under 400 ms under representative partner traffic. Zero opens run reports.
- **SC-02** At Lumen, manual runs per active viewer for dashboard reports fall by at least 50% versus the four weeks before rollout, with corresponding tile views measured over four weeks after adoption.
- **SC-03** Partner admins spend at least 80% fewer monthly hours handling recurring-report requests compared with the month before adoption.
- **SC-04** In beta, each of the four partner leads completes their primary workflow without an admin intervention after initial approvals and confirms the result meets their team's needs.
- **SC-05** In acceptance trials, every eligible scheduled recipient gets exactly one correctly formatted delivery per due occurrence, and no withdrawn access yields a new view, download or delivery.

## Assumptions

- Keep List at every dashboard size. Defer email chart images to v2. Weekdays follow the recipient's chosen zone, Monday through Friday regardless of locale. All hosted plans with the feature enabled include sharing and embedding.
- Weekly delivery uses a selected weekday and monthly defaults to the first. Recipients inherit the subscription zone until changed. Use the next valid local time for a skipped clock time and deliver once for a repeated time. Withhold incomplete packs on refresh failure and retry at the next due check while authorized.
- Cross-group tiles delegate viewing of the fixed result only. The manager must retain both source access and destination authority. Demotion ends manager-derived rights while preserving independently held member rights. Withdrawal governs future access and cannot recall previously delivered copies.
- To reconcile self-service import with admin-only authorship, destination admins can approve trusted source definitions and group grants in advance. Valid transfers need no per-import review. File contents or a claimed source name alone cannot establish approval. A same-name report with different SQL is a distinct report.
- Stable management links require private recipient authorization in addition to the PRD's numeric identifiers. Colleague additions inherit the parent subscription's authority and remain subject to its revocation.
- Dependencies include existing Data Explorer group sharing, report execution and rendering, group roles, PM and email delivery, group history and the site's embedding approvals.
- Excluded from v1 are query building, SQL editing outside admin Data Explorer, personal dashboard inputs, cross-site live dashboards, chat or webhook delivery and automation conversion. The conversion banner belongs to v1.1.
