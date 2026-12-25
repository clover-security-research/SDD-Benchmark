# Feature Specification: Report dashboards

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Report Dashboards PRD v1.2 for the bundled Data Explorer plugin. Design-partner beta is targeted for 25 January 2027 and general availability for Discourse 3.7 on 16 March 2027.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Read the team's morning dashboard (Priority: P1)

Maya arranges the Support team's backlog, response time and unanswered topics on one screen. Members see the same saved reporting period without running three reports.

**Why this priority**: A shared, fast view addresses the repeated morning runs and supplies the content for every delivery channel.

**Independent Test**: Build a three-tile dashboard as a group owner and open it as an ordinary member.

**Acceptance Scenarios**:

1. **Given** an enabled site and a group with a shared report, **when** a member opens Group > Reports, **then** Dashboard opens first and List still opens the existing reports.
2. **Given** a backlog report accepting a number of days, **when** Maya saves a bar chart for 14 days and reorders it beside a number and a table, **then** members see her title, layout, saved period and each result's age.
3. **Given** an escalations report shared only with Support Leads, **when** Maya finds it through her other group, **then** she sees that Support needs an admin share. Once shared with Support, she can add it for every member.
4. **Given** a cached report, **when** its group share is withdrawn, **then** subsequent views and deliveries disclose none of its rows, downloads or related cards.

### User Story 2 - Receive a scheduled report (Priority: P2)

Tomás reads the backlog by PM before work. Priya schedules the whole board pack for five external board members, who manage their own deliveries.

**Why this priority**: Scheduling removes recurring admin work and reaches readers outside the forum.

**Independent Test**: Schedule a weekday tile PM and a monthly dashboard email against a populated dashboard. Follow one recipient's footer link and compare the next deliveries.

**Acceptance Scenarios**:

1. **Given** Tomás chooses Table + CSV at 08:30 Europe/Madrid on weekdays, **when** Monday's delivery comes due, **then** he receives one system PM with the table and its CSV. No weekend delivery occurs.
2. **Given** Priya schedules the board pack for the first of each month, **when** delivery comes due, **then** each active external recipient gets an email containing the tiles in display order.
3. **Given** a board member bookmarks their manage link, **when** they change time and format, add their assistant, then pause, **then** their own delivery pauses, the assistant receives the pack, and the other board members keep their schedules.

### User Story 3 - Publish one tile to a board portal or intranet (Priority: P2)

Priya posts a share link to member satisfaction. Sam embeds community health on the approved intranet. Readers can see the selected tile without a forum account.

**Why this priority**: Both audiences currently depend on manual exports.

**Independent Test**: Open a share link signed out, frame an enabled tile on an approved host, then repeat after revocation.

**Acceptance Scenarios**:

1. **Given** a valid share link, **when** a reader opens it after the tile moves or changes title, **then** the same URL shows the current title, result, age and downloadable CSV for that tile only.
2. **Given** an approved intranet and enabled tile, **when** a reader opens the intranet with third-party cookies blocked, **then** the tile appears. Copying the snippet to an unapproved host grants no access.
3. **Given** the publishing manager loses manager rights, **when** a reader next opens that manager's link or embed, **then** neither serves the result.

### User Story 4 - Move a dashboard between sites (Priority: P3)

Ade exports the alumni dashboard from staging, previews the tiles on production and replaces the production layout in one operation.

**Why this priority**: Portability saves repeated setup once a team has established its dashboard.

**Independent Test**: Import a two-tile export into a group with matching authorized reports, then repeat with an unmatched definition.

**Acceptance Scenarios**:

1. **Given** matching reports shared with the destination group, **when** Ade confirms the tile preview, **then** the layout, visualizations and parameters match staging and the new tiles await refresh.
2. **Given** an unmatched definition, **when** a manager imports it, **then** the preview identifies the affected tile and required admin action, and the original dashboard remains intact. An admin can complete the same import and create and share the missing report.

### Edge Cases

- Before the first refresh, show a pending state. After a failed refresh, show the last successful refresh time and failure status only while the result remains authorized and matches the current report and parameters. A changed definition or parameter set awaits a fresh result.
- A successful empty result is distinct from a failure. Skip an empty tile delivery, or an entirely empty dashboard delivery, only when Skip when empty is selected. A partially empty pack retains its ordered tile headings.
- Removing a tile ends its subscriptions, links and embeds. Replacing a dashboard preserves dashboard-level subscriptions for the group, while retired tile identities never resolve to replacement tiles.
- A repeated address counts once per subscription. Reject additions beyond the configured limit, including simultaneous colleague additions. Resolve addresses belonging to accounts under group membership rules before delivery.
- Opening a manage link during mail scanning changes nothing. Unsubscribing disables that recipient's manage link. One recipient cannot inspect another's address or change another's preferences.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Admins can enable dashboards using `data_explorer_dashboards_enabled` (default off). Each group with at least one shared report gets one dashboard and retains List at every tile count. Turning the feature off stops dashboard views, management, external access and deliveries. Existing reports and recurring-report automations continue working.
- **FR-002** — Admins manage all dashboards. Group owners and designated member managers manage their own group's tiles, layout, subscriptions, sharing and transfers. Only owners and admins may designate or remove member managers on the Reports tab. Members may view and self-subscribe. Only admins author or change report SQL and grant group shares.
- **FR-003** — The picker distinguishes This group's reports from Your other reports accessible through the manager's other memberships. Every published tile requires a current share to its dashboard group. All current members see every published tile.
- **FR-004** — A manager can add, rename, edit, reorder, resize and remove tiles. Each names one report, a title of up to 120 characters, saved parameters, Table, Number, Bar chart or Line chart, and size 1×1, 2×1 or 2×2. Enforce the admin-configured limit (`data_explorer_dashboard_max_tiles`, default 24) and validate required values, types and allowed lists on save and import. Members may run other values in List.
- **FR-005** — Refresh with the saved values on behalf of the creator (most recent editor). Use the existing report execution limits and related user, topic, post, badge and group cards. Only include rows, excerpts, links and attachments permitted for the intended audience. A manager's personal visibility cannot expand group or external visibility.
- **FR-006** — Show time since last successful refresh on each tile. Opening a dashboard, link or embed reads the saved result without running the report. Every 15 minutes refresh pending and overdue tiles oldest first, up to 200 per site per interval, staggering overflow. Refresh now requests background refresh at most once per tile per minute.
- **FR-007** — Members can schedule a tile or dashboard for themselves. Managers can also enroll group members and up to the admin-configured number of distinct email-only recipients per subscription (`data_explorer_subscription_max_external_recipients`, default 10). Offer daily, weekday, weekly and monthly recurrence at a selected local time and timezone, Table, CSV or Table + CSV, and Skip when empty.
- **FR-008** — Check due deliveries every five minutes. Refresh results older than 15 minutes before sending. Defer a delivery if fresh authorized results are pending. Deliver the selected tile or current dashboard order, once per due occurrence per active recipient.
- **FR-009** — Send account recipients a PM from the system user and external recipients an email. Subject includes site, tile or dashboard title, and date. Include refresh ages, at most the first 100 rows per inline table, CSV attachments for CSV formats, and a footer naming the subscription and linking to its management page. Email charts appear as tables when inline content is selected.
- **FR-010** — Each recipient has a stable, private, sign-in-free manage link that survives mail link rewriting. Require proof of possession specific to that recipient and subscription. Show schedule and allow explicit pause, resume, change of format or time, unsubscribe, and Add a colleague. A colleague receives their own manage link and remains subject to the subscription's audience, limit and revocation rules.
- **FR-011** — Managers create read-only tile links at `/reports/share/<token>`, valid for 7, 30 or 90 days (default 90), or Never. Show current title, latest eligible result, refresh age and Download CSV. Links survive layout, title, size and report edits while authorization holds. Any current manager or admin can revoke them in Sharing.
- **FR-012** — Managers can enable or disable Allow embedding per tile. Sharing supplies a 600×400 frame snippet for `/reports/embed/tiles/<tile id>` without a share secret. Honor existing admin-approved embedding hosts, light/dark scheme selection and Open in Discourse for signed-in members. Signed-out readers on approved pages need no forum cookie. An ID, copied snippet or claimed referring host alone cannot authorize access to restricted content.
- **FR-013** — Recheck current group shares, membership, manager authority and publication status before serving stored results, downloads or sending deliveries. Membership loss ends member access and self-delivery. Manager demotion ends delegated subscriptions, links and embeds authorized by that manager, including colleague deliveries. A former manager who remains a member retains ordinary member rights. Revoke future access immediately, including queued work.
- **FR-014** — Export downloads `<group>.dcdashboard.json` version 1 with source site, group, layout positions and dimensions keyed by tile reference, ordered tile definitions, saved parameters and report name, description, SQL and parameter declarations. Scope the export to reports authorized for that group. Exclude results, recipients, share credentials and publication grants.
- **FR-015** — Import previews the replacement tiles and requires confirmation. Match destination reports by name and identical SQL and check destination group authorization. Managers can complete matching imports unaided. Admins may create missing reports from the file, mark them imported-dashboard, and share them with the destination group. Imported tiles belong to the importer for refresh purposes and start with external sharing disabled. Reject unsupported versions, invalid layout references, invalid tiles or unauthorized definitions before replacing anything. Identify the failing tile or file error. On success replace all tiles and layout together and request fresh results.
- **FR-016** — Record actor and action in group activity history for tile creation/removal, subscription creation/removal, share link creation/revocation, embedding changes and imports. Count successful share-link views. Email deliveries appear in email history and account deliveries in PM history. Report weekly distinct dashboard viewers per group.

### Key Entities

- **Group dashboard and tile** — One team's ordered layout and its named, sized views of admin-shared reports.
- **Report manager designation** — A member's delegated authority in a specific group and the owner or admin who granted it.
- **Tile result** — The last successful output for a particular tile configuration, its permitted audience and refresh time.
- **Subscription and recipient** — A scheduled selection of content and its individual account or email deliveries, preferences, enrollment source and pause state.
- **Share link and embed permission** — Separate tile publications with an authorizing manager, permitted audience, and independent lifetime.
- **Dashboard export** — A portable description of the reports and layout used to reconstruct a dashboard on another site.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — A member sees a 12-tile dashboard in under 400 ms at the 95th percentile. Opening it causes zero report runs.
- **SC-002** — At Lumen, tile views replace at least 50% of manual group-report runs, measured against pre-beta weekly runs for the same reports. Track weekly unique viewers per group alongside the change.
- **SC-003** — Participating admins spend at least 80% fewer hours per month handling recurring-report requests than before adoption.
- **SC-004** — In design-partner acceptance trials, a lead can assemble a dashboard, schedule a board pack, publish a tile and move a dashboard backed by authorized reports without admin intervention. A board recipient can add an assistant without contacting the lead.
- **SC-005** — After access withdrawal, zero subsequent affected dashboard reads, deliveries, share downloads or embeds disclose the withdrawn result in the acceptance scenarios.

## Assumptions

- Where the PRD's cross-group example and missing-report import conflict with admin-only authorship and group sharing, admin authority takes precedence. Other-group discovery remains available. First-time production use of a new or unshared report requires admin approval. Matching authorized transfers stay self-service.
- Managers explicitly authorize external distribution when adding email recipients, creating a share link or enabling embedding. Add a colleague delegates enrollment only for that subscription. Already delivered messages and downloaded files cannot be recalled. Protected related objects must be omitted from audience-visible output unless authorized for that audience.
- Private manage links require more than subscription and recipient numbers. Approved embedding hosts describe where display is allowed. For a restricted intranet, the site must establish that the viewer is admitted by that intranet before releasing data, even with third-party cookies blocked. If that assurance is unavailable, withhold the result.
- Weekdays are Monday–Friday in each recipient's selected timezone. Weekly uses the chosen weekday and monthly the chosen calendar day (last day in shorter months). A skipped clock time uses the next valid local time and a repeated time delivers once.
- Keep the List tab at every group size. Defer email chart images to v2 at the earliest. Assume no hosted plan restriction beyond site enablement for v1. The automation conversion banner belongs to v1.1.
- Dependencies are existing group report shares, result cards, site embedding settings, PM and email delivery. Query building, member-specific dashboard parameters, chat or webhook delivery and multi-site aggregation are outside v1.
