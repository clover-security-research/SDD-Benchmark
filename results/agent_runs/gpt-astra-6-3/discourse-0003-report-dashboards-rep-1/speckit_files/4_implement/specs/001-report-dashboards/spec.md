# Feature Specification: Report Dashboards

**Feature Branch**: Detached checkout, no branch created  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Report Dashboards PRD v1.2 for Data Explorer

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Read and arrange team reports (Priority: P1)

Maya builds a Support dashboard so members can check the backlog, response time and unanswered topics in one visit.

**Why this priority**: Every delivery and sharing option depends on a trustworthy team view.

**Independent Test**: Give Support three reports, configure tiles as an owner and reopen the dashboard as an ordinary member.

**Acceptance Scenarios**:

1. **Given** dashboards are enabled and Support has a report, **when** a member opens Reports, **then** Dashboard opens first and List still offers manual runs.
2. **Given** Maya saves a bar chart with 14 days, a number and a table, **when** she rearranges them and results arrive, **then** members see the same order, values and ages without running reports.
3. **Given** Maya also belongs to Support Leads, **when** she selects its escalations report, **then** she can publish it to all Support members only if admins have authorized that audience.
4. **Given** an owner delegates management, **when** the delegate loses that role, **then** management stops immediately and ordinary member rights remain only while membership continues.

### User Story 2 - Receive scheduled reports (Priority: P2)

Tomás wants weekday backlog updates. Priya sends a monthly board pack without managing recipients through IT.

**Why this priority**: Self-service scheduling removes recurring admin work.

**Independent Test**: Schedule a populated tile for one member and a dashboard for five external addresses. Compare messages and change one recipient’s preferences.

**Acceptance Scenarios**:

1. **Given** Tomás chooses weekdays at 08:30 Europe/Madrid and Table + CSV, **when** Monday arrives, **then** he receives a system PM with both formats and receives nothing on weekends.
2. **Given** Priya schedules the first of each month, **when** delivery is due, **then** each board member receives the tiles in dashboard order by email.
3. **Given** a board member bookmarks their management link, **when** they open it after another delivery without signing in, **then** they can add an assistant within the limit and pause only their own copy.
4. **Given** a member leaves before delivery, **when** a pending delivery proceeds, **then** that member receives no report and their old link cannot resume it.

### User Story 3 - Share a live tile outside the forum (Priority: P2)

Priya shares satisfaction figures with the board. Sam publishes community health on the company intranet.

**Why this priority**: Both audiences need current figures without a forum login.

**Independent Test**: Open a shared tile anonymously and place its embed on approved and unapproved sites with forum cookies blocked.

**Acceptance Scenarios**:

1. **Given** a permanent link, **when** the tile moves or its title changes, **then** the same link still opens that tile and offers its current CSV.
2. **Given** embedding is enabled, **when** both sites display the snippet, **then** only the approved page displays results.
3. **Given** an admin withdraws the underlying report grant, **when** anyone next views, downloads or receives the tile, **then** no previously stored content is disclosed.

### User Story 4 - Move a dashboard between sites (Priority: P3)

Ade moves the alumni dashboard from staging to production in one confirmed operation.

**Why this priority**: Portability saves repeated setup after teams establish their dashboards.

**Independent Test**: Import a dashboard with one existing report and one approved missing definition into a destination with an existing layout.

**Acceptance Scenarios**:

1. **Given** Ade reviews the proposed tiles, **when** Ade confirms, **then** the matching report is reused, the approved missing report is created and the new layout refreshes without further admin action.
2. **Given** one tile has an invalid parameter or unauthorized definition, **when** Ade attempts import, **then** the error identifies the tile and all prior reports, grants and layout remain unchanged.

### Edge Cases

- With no tiles, show an empty dashboard and offer Add tile only to managers. A missing result shows pending. A failed refresh shows failure and the age of any still-authorized, unchanged prior result.
- A changed report or saved parameter invalidates prior output immediately. A late refresh cannot restore superseded or withdrawn content. Failed or pending results never count as empty results.
- Reject duplicate recipients, invalid addresses and additions above the limit, including simultaneous additions. Recheck account status before sending. Never route a former member’s account delivery through external email.
- If a local time is skipped, send at the next valid time. If repeated, send once. For a missing monthly date use the last day of that month.
- Reject unsupported file versions, duplicate or missing tile references, overlapping placements, invalid sizes and excess tiles before replacement. Cancellation preserves the destination.
- Removing or replacing a tile retires its links, embeds and tile subscriptions permanently. Dashboard subscriptions follow the current authorized layout.

## Requirements *(mandatory)*

### Functional Requirements

#### Group access and administration

- **FR-001**: Data Explorer must offer admins `data_explorer_dashboards_enabled` (off by default), `data_explorer_dashboard_max_tiles` (24) and `data_explorer_subscription_max_external_recipients` (10 per subscription). When disabled, hide dashboards and stop their access, refreshes, sharing and deliveries. Existing reports and recurring PM automations continue unchanged.
- **FR-002**: When enabled, every group with at least one shared report must have one dashboard under Group > Reports. Dashboard is the default alongside List at every tile count. Members and admins can see every active tile. Other viewers require an explicit external channel.
- **FR-003**: Admins manage every dashboard. Group owners automatically manage their group. Only owners and admins can appoint or remove current members as managers on Reports. Delegation ends on departure. Delegates cannot delegate further.
- **FR-004**: Only admins may author or change SQL and authorize report audiences. Managers may add, edit, remove, drag to reorder, resize and refresh tiles, manage team subscriptions and sharing, and export or import for their group. Ordinary members retain manual runs and self-subscription.
- **FR-005**: Enforce current rights on every read, change, refresh, download and send, including queued work. Loss of group access ends personal access and deliveries. Loss of management ends management-created subscriptions, links and embed permissions from that actor. Suspend tiles whose creator no longer qualifies until an authorized manager revalidates them. A demoted member retains independent member entitlements.
- **FR-006**: Withdrawal of a required report grant or deletion of a report or group must immediately suppress affected results and related content across all channels, including exports and CSVs. Retire affected links and tile deliveries. Hide the dashboard when its last group report is withdrawn. Restoring access must not revive revoked links.

#### Tiles and freshness

- **FR-007**: Add tile must separate This group’s reports from Your other reports, listing reports accessible through other memberships. Explain when destination approval is missing and prevent publication. A tile never grants access to the source group.
- **FR-008**: Require one report, a nonblank title of at most 120 characters, saved parameters, Table, Number, Bar chart or Line chart, and size 1×1, 2×1 or 2×2. Enforce the configured maximum, declared types, required values and allowed lists on save and import. Identify invalid fields. Members cannot override dashboard values.
- **FR-009**: Present user, topic, post, badge and group cards as in report results, including permitted excerpts and links. Limit related content to what the intended audience may see. Display the elapsed time since each successful refresh.
- **FR-010**: Opening dashboards, links and embeds must never run reports. All channels use the same latest authorized result per tile. Refresh in the background using saved values and the creator’s current report context within the approved audience. Editing a tile makes the editor its creator. Preserve existing read-only execution and ten-second timeout.
- **FR-011**: Refresh new and changed tiles promptly. Every 15 minutes prioritize missing and oldest due results, staggering hosted sites above 200 scheduled tiles per site per interval. Managers can request Refresh now once per tile per minute across managers.

#### Subscriptions

- **FR-012**: Members can subscribe themselves to a tile or dashboard. Managers can also select group members and external addresses without accounts. Enforce the external limit across manager and colleague additions together. Only managers can remove a team subscription.
- **FR-013**: Offer daily, weekday, weekly and monthly schedules with local time, time zone and applicable day, Table, CSV or Table + CSV, and optional Skip when empty. Check due deliveries every five minutes. Refresh missing results and those older than 15 minutes before sending. Defer incomplete packs on refresh failure and retry at the next check without duplicate delivery.
- **FR-014**: Send the latest tile or all active tiles in dashboard order. Skip an empty tile or wholly empty dashboard only when selected. Send separate system-user PMs to accounts and equivalent emails to external recipients. Use subject `[<site title>] <dashboard or tile title> — <date>`, tile titles, refresh ages, first 100 rows per requested table and full result CSV attachments when selected. Render charts as tables in message previews.
- **FR-015**: End each message with the reason for delivery, dashboard and target name, and Manage this subscription. Provide a stable, bookmarkable, unguessable link per recipient and subscription that works without login after email link rewriting. Opening it must never change preferences. Subscription and recipient numbers alone confer no rights.
- **FR-016**: Show the schedule and allow only that recipient’s pause, resume, format, delivery time and unsubscribe actions. Unsubscribe invalidates the link. Add a colleague allows an external address on a manager-authorized team subscription only, with its own preferences and link. Never expose other recipients or allow a personal subscription to become external.

#### External viewing

- **FR-017**: Managers can create an unguessable read-only `/reports/share/<token>` link for one tile lasting 7, 30 or 90 days (default 90) or Never. Show its current title, latest result, refresh age and Download CSV without login. Preserve identity through reorder, rename, resize and authorized report edits.
- **FR-018**: Managers can revoke individual links in Sharing. Expired, invalid and revoked links must yield no tile data or downloads. Count successful page views per link.
- **FR-019**: Allow embedding starts off per tile. When enabled, Sharing offers a copyable 600×400 iframe for `/reports/embed/tiles/<tile id>` without a share token. Only pages allowed under Admin > Customize > Embedding may frame it. Deny direct, unknown and unapproved contexts. Apply host removals and disabling immediately.
- **FR-020**: Approved embeds must work without forum sign-in or third-party cookies, support light and dark schemes via `?scheme=light` or `?scheme=dark`, and offer Open in Discourse to recognized authorized members.

#### Portability and accountability

- **FR-021**: Export `<group>.dcdashboard.json` version 1 with origin site, group, ordered layout positions and dimensions keyed to unique tile references, titles, visualizations, sizes, saved parameters and report names, descriptions, SQL and parameter declarations. Exclude results, people, subscriptions, links and embedding permissions.
- **FR-022**: Import into the selected group only after listing proposed tiles and confirming replacement. Reuse an authorized local report with identical name and SQL. Never overwrite a different report or silently widen its audience.
- **FR-023**: For a missing report, require verifiable prior destination-admin authorization covering the exact definition and target group. Create the authorized report under the importer’s ownership, tag it `imported-dashboard` and apply the approved group grant. Ownership confers no SQL editing rights. A file’s claimed origin alone cannot establish approval.
- **FR-024**: Validate the entire file and current permissions before committing any change. On failure identify the offending tile or file issue and preserve all existing state. On success replace layout and tiles together, assign the importer as creator and request fresh local results.
- **FR-025**: Record actor and action in group history for tile and subscription creation/removal, link creation/revocation, embedding changes and imports. Record email deliveries in email history and account deliveries as PMs. Measure weekly unique dashboard viewers per group and distinguish tile views from manual report runs.

### Key Entities *(include if feature involves data)*

- **Dashboard** — one group’s ordered collection of positioned tiles.
- **Report and grant** — an admin-authored definition, parameter rules and approved audiences.
- **Manager appointment** — a group member, appointing owner or admin and group.
- **Tile and result** — a configured report, responsible creator, embedding permission and latest authorized output with refresh time.
- **Subscription and recipient** — a target, creator, schedule and empty-result preference with individual account or email destinations, addition source, delivery choices, pause state and management access.
- **Share link** — a single tile, issuing manager, expiry, revocation and view count.
- **Dashboard export** — a portable snapshot of layout and report definitions independent of live access and delivery settings.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The 95th percentile time from opening a populated 12-tile dashboard to seeing its results is under 400 ms. Zero opens trigger report runs.
- **SC-002**: At Lumen, tile views replace at least 50% of baseline weekly manual runs for dashboard reports, comparing four weeks before and after adoption with corresponding tile usage.
- **SC-003**: Participating sites spend at least 80% fewer monthly admin hours on recurring-report requests than in the month before adoption.
- **SC-004**: Each of the four design partners completes its primary workflow without a new admin request after initial authorization and confirms the output fits its team’s routine.
- **SC-005**: In revocation exercises across all channels, zero subsequent unauthorized reads, downloads or sends succeed, including pending deliveries.
- **SC-006**: Every valid approved round trip preserves tile order, settings and layout. Every rejected import leaves the destination unchanged.

## Assumptions

- Admin authorship and audience control take precedence over unrestricted cross-group publication and file-based creation. Standing approval may cover trusted admin-authored releases for a destination group. Without it, a manager cannot introduce new SQL or group grants. This qualifies the PRD’s unconditional self-service examples.
- Report publication authorizes deliberate external distribution by managers. Add a colleague applies only to team deliveries, including their external recipients. Stable management links require private proof beyond the PRD’s numeric address. Revocation governs future access and cannot recall previously delivered copies.
- Weekdays mean Monday through Friday in the recipient’s selected time zone, initially inherited from the subscription. Neither locale’s week start changes eligibility. Colleagues inherit the subscription defaults.
- List remains available even above five tiles. Chart images wait until v2. Sharing and embeds are available on every plan when enabled. Existing automation conversion is deferred to v1.1.
- Dependencies include existing Data Explorer report access, group roles, approved embedding hosts, forum messaging and email. The beta targets four partners on 25 January 2027 and general availability targets 16 March 2027 in 3.7.
- V1 excludes query building, SQL editing outside admin Data Explorer, individual dashboard parameter overrides, chat or webhook delivery and live dashboards spanning sites.
