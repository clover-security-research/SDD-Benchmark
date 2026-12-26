# Feature Specification: Report dashboards

**Feature Branch**: Detached checkout, no feature branch configured  
**Created**: 2026-12-25  
**Status**: Draft for planning  
**Input**: Approved Report Dashboards PRD v1.2 for the bundled Discourse Data Explorer plugin. Design-partner beta targets 25 January 2027 and general availability targets Discourse 3.7 on 16 March 2027.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Read and arrange a team dashboard (Priority: P1)

Maya arranges Support's backlog, response time and unanswered topics so the morning shift can read all three before opening a report.

**Why this priority**: The dashboard replaces repeated manual runs and supplies the results used by every delivery channel.

**Independent Test**: Give Support one owner, one ordinary member and three shared reports. Have the owner configure the dashboard and the member read it after refresh.

**Acceptance Scenarios**:

1. **Given** dashboards are enabled and Support has reports, **when** Maya opens Group > Reports, **then** Dashboard opens first and List still offers the existing reports.
2. **Given** a backlog report with a days parameter, **when** Maya saves a bar tile with 14 days, adds number and table tiles and reorders them, **then** members see her titles, values, sizes, order and last refresh times. Opening the page causes zero report runs.
3. **Given** an escalations report shared only with Support Leads, **when** Maya finds it under Your other reports, **then** she can see which group supplies it and that Support needs an admin share. Once shared with Support, she can publish it for the whole team.
4. **Given** an owner delegates management to a member, **when** that member edits a tile, **then** the edit succeeds and subsequent refreshes use the editor's current authority. An ordinary member can only read the dashboard and manage their own subscription.

### User Story 2 - Receive the morning report (Priority: P2)

Tomás subscribes to the backlog tile on weekdays at 08:30 in Madrid. Priya schedules a monthly board pack for five email recipients.

**Why this priority**: Self-service delivery removes recurring requests to site admins.

**Independent Test**: With a populated dashboard, schedule both deliveries and check a weekday, a weekend and the first of the month.

**Acceptance Scenarios**:

1. **Given** Tomás selected Table + CSV, **when** his weekday delivery is due, **then** he receives one system-user PM with a table and attached CSV. Weekend mornings produce no delivery.
2. **Given** a board subscription to the dashboard, **when** its monthly delivery is due, **then** each board member receives the tiles in dashboard order by email.
3. **Given** a recipient bookmarks the manage link through their email security service, **when** they open it after another delivery, **then** they can change their own delivery and add an assistant within the external-recipient limit. Opening the link alone changes nothing.
4. **Given** Tomás leaves Support before a scheduled delivery, **when** the delivery is due, **then** he receives nothing and his old manage link cannot resume delivery.

### User Story 3 - Share a tile with the board (Priority: P2)

Priya puts a share link in the board portal so board members can read the latest satisfaction figures without an account.

**Why this priority**: One stable link replaces repeated manual CSV exports.

**Independent Test**: Open a tile link signed out, download its CSV, then revoke it and revisit both resources.

**Acceptance Scenarios**:

1. **Given** a live link, **when** Priya renames or moves its tile, **then** the same URL shows the current title, latest authorized result, refresh age and CSV.
2. **Given** an expired or revoked link, or a creator who lost manager authority, **when** someone opens the page or CSV, **then** neither discloses the result.

### User Story 4 - Read a tile on the intranet (Priority: P2)

Sam copies a tile from the Sharing panel into Lumen's intranet. Employees read it in place.

**Why this priority**: The intranet reaches employees who rarely visit the forum.

**Independent Test**: Place the supplied snippet on an approved intranet and a different host with forum cookies unavailable.

**Acceptance Scenarios**:

1. **Given** embedding is enabled for the tile and intranet host, **when** a signed-out employee opens the intranet page, **then** the tile displays in the requested light or dark scheme.
2. **Given** the snippet is copied elsewhere, the host is removed, or Sam disables embedding, **when** the frame next loads outside the current authorization, **then** it reveals no result.

### User Story 5 - Move a dashboard between sites (Priority: P3)

Ade exports Alumni Office's staging dashboard and previews its replacement of the production layout.

**Why this priority**: Portability avoids rebuilding tested layouts and parameters by hand.

**Independent Test**: Import a dashboard with one matching report and one absent report whose definition and group share have standing destination-admin approval. Repeat with invalid parameters and compare the dashboard before and after.

**Acceptance Scenarios**:

1. **Given** Ade confirms the preview, **when** both reports are authorized, **then** the match is reused, the missing report is created and shared under the standing approval, and both tiles refresh with the imported settings.
2. **Given** a definition lacks approval or a tile has invalid parameters, **when** Ade attempts the import, **then** the preview or validation result identifies the affected tile and reason, and the existing reports, dashboard and layout remain intact.

### Edge Cases

- Before first refresh, show a waiting state. A failed refresh records no new freshness time. A previous result may be shown with its age only while its definition, parameters and permissions remain valid.
- Removing the group's last report closes dashboard access. Deleting a tile invalidates its tile subscriptions, links and embed. A dashboard subscription follows the remaining tiles.
- Empty results differ from refresh errors. Skip when empty suppresses a pack only when every included result is empty. Withhold a delivery if an eligible tile cannot supply a current authorized result.
- A duplicate address receives one copy and occupies one place. Concurrent additions cannot exceed the limit. An account holder must qualify as a member even when entered by email.
- Import cancellation, unsupported file versions, duplicate tile references, unknown layout references and excess tiles leave the destination untouched. Old tile URLs never point to replacement tiles.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Admins can enable dashboards site-wide with `data_explorer_dashboards_enabled` (default off). Each group with at least one shared report gets one dashboard alongside List. When disabled, dashboard access, refreshes, deliveries and public surfaces stop. Existing group reports and recurring-report automations continue to work.
- **FR-002** Admins manage any dashboard. Group owners manage their own and, like admins, can grant or withdraw report-manager status on the group's Reports tab. Delegated managers must be current members. Ordinary members see every published tile in their group and can subscribe themselves.
- **FR-003** Managers can add, edit, remove, resize and reorder tiles up to the site's `data_explorer_dashboard_max_tiles` (default 24). Each tile has a report, title of 1–120 characters, declared parameter values, Table, Number, Bar chart or Line chart visualization, and size 1×1, 2×1 or 2×2. Validate required values, types and allowed list values before saving. Members may vary parameters only when running the underlying report separately.
- **FR-004** The picker distinguishes This group's reports from Your other reports available through the manager's other memberships. Publishing requires a current admin share with the destination group. Only admins authorize SQL definitions, changes to SQL and report-to-group shares.
- **FR-005** Tiles show relative refresh time and the familiar user, topic, post, badge and group cards, including permitted excerpts and links. Refresh uses the tile creator's current report access, with the latest editor becoming creator. Content shown on each surface must also be authorized for its audience. Creator-only related objects, excerpts and links must never become visible through a shared result.
- **FR-006** Opening a dashboard, link or embed reads the latest eligible stored result without running a report. Every 15 minutes refresh unfilled or older-than-15-minute tiles, oldest first, up to 200 per site per interval, staggering excess work. Managers can request a background refresh once per tile per minute. Preserve existing read-only report execution and its ten-second timeout.
- **FR-007** Members can subscribe themselves to one tile or their whole dashboard. Managers can schedule others in their group and external email-only recipients. Enforce `data_explorer_subscription_max_external_recipients` (default ten distinct addresses per subscription), including colleagues.
- **FR-008** Support daily, Monday–Friday, weekly and monthly schedules at a selected local time and timezone, Table, CSV and Table + CSV, and optional Skip when empty. Evaluate due deliveries every five minutes. Refresh results older than 15 minutes before sending. Use current dashboard order for whole-dashboard deliveries.
- **FR-009** Send accounts a system-user PM and email-only recipients an email. Use the subject “[site title] dashboard or tile title — date”, identify the subscription in the footer and include Manage this subscription. Table formats show each tile's age and first 100 rows, including chart data as a table. CSV formats attach the authorized result for each tile.
- **FR-010** Give each recipient a stable, private, sign-in-free manage link that survives email link rewriting. It shows the schedule and allows pausing, resuming, changing personal format or time, unsubscribing and adding a colleague to the same subscription. Authority is specific to this recipient and subscription. Subscription and recipient numbers alone give no access. Link previews have no side effects.
- **FR-011** Managers can issue tile-specific signed-out links at `/reports/share/<token>`, inspect and revoke them in Sharing, and choose 7, 30, 90 days (default) or Never. The page shows title, latest result, age and Download CSV. Link identity survives rearrangement, renaming, resizing and report edits. After a definition edit it can display results only from the current authorized definition.
- **FR-012** Managers can enable or disable individual tile embeds in Sharing and copy a 600×400 iframe for `/reports/embed/tiles/<tile id>`. It works without forum sign-in or third-party cookies only on currently approved Admin > Customize > Embedding hosts. The snippet contains no share credential. Direct access to the frame outside an approved embedding context must not reveal results. Support light and dark scheme selection and Open in Discourse for signed-in members.
- **FR-013** At the next read, refresh, management action or send following access withdrawal, enforce current authority across the dashboard, PM/email delivery, related cards, CSV downloads, manage links, share links and embeds. Losing management ends publishing, team subscriptions, embeds and links authorized by that manager. A former manager who remains a member retains ordinary member access. Cached results cannot extend withdrawn authority.
- **FR-014** Export downloads `<group>.dcdashboard.json` version 1 with source site, group, layout positions and dimensions by tile reference, tile titles, visualizations, sizes, values and report definitions (name, description, SQL and parameter declarations). Exclude stored results, recipient details and live sharing credentials.
- **FR-015** Managers can import on their own dashboards and admins on any. List replacement tiles for confirmation. Match by name and identical SQL and verify target-group access. For an approved missing definition, create the report with the importer as owner, label it `imported-dashboard` and apply the approved group share. Validate all tiles and permissions before committing any replacement. Attribute new tiles to the importer and queue their refresh after successful import.
- **FR-016** Record tile creation/removal, subscription creation/removal, link creation/revocation, embedding changes and imports in the group's activity log with the actor. Count successful link views. Record email deliveries in email logs and account deliveries as PMs.

### Key Entities

- **Group dashboard and manager designation** — one layout per eligible group, with management granted by group ownership, admin status or an explicit group-specific designation.
- **Report, tile and result** — the admin-authorized definition and group shares determine eligibility. Multiple tiles may use the same report with different values. Each tile has a creator and one latest result with a refresh time.
- **Subscription and recipient** — a tile or dashboard schedule with a creator and individually managed deliveries, each belonging to an account or email address and recording who added it.
- **Share link and embed permission** — independent grants for one tile. A link tracks issuer, expiry, revocation and views. An embed depends on its authorizer and the site's current embedding hosts.
- **Dashboard export** — a portable, versioned description of a layout and its reports. A file alone grants no authority on the destination site.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** A 12-tile dashboard loads in under 400 ms at the 95th percentile. Opening it causes zero report runs.
- **SC-002** At Lumen, tile views replace at least 50% of baseline manual group-report runs. Compare weekly manual runs for the same reports before and after adoption and track distinct weekly dashboard viewers per group.
- **SC-003** Participating admins spend at least 80% fewer hours on recurring-report requests than in the comparable pre-beta period.
- **SC-004** In partner acceptance trials, each of the four teams completes its Appendix A workflow with pre-authorized reports and hosts, without an admin handling the individual dashboard, delivery or import request.
- **SC-005** Across acceptance tests for access withdrawal, zero subsequent reads or sends disclose a withdrawn result, including downloads and signed-out surfaces.

## Assumptions

- The PRD grants admins sole control of report authorship and group sharing. Cross-group discovery therefore does not itself publish a report. For unattended imports of missing reports, destination admins can approve exact definitions and target groups in advance. Changed or unapproved SQL needs fresh approval. This reconciles the cross-group and import examples with the permissions table.
- A manager publishing a tile externally intentionally authorizes its report values for that audience. Related-object enrichment still follows audience visibility. Losing the tile creator's management authority makes the tile unavailable until an authorized manager reviews and saves it. Revocation governs future access and sends. Previously received emails, PMs or downloaded copies cannot be recalled.
- Add a colleague extends manager-authorized external delivery only. Member self-subscriptions cannot grant an external audience. Added colleagues inherit the original subscription's authority and cap, receive their own manage links, and cannot edit anyone else's delivery.
- Weekly delivery uses the selected weekday. Monthly defaults to the first and uses the last day of shorter months if needed. Weekdays mean Monday–Friday in the recipient's delivery timezone. On clock changes deliver once at the chosen local time, using the next valid time if it is skipped.
- Keep List available at every tile count. Email charts remain tables throughout v1.x. Image delivery is deferred to v2 consideration. Apply no hosted-plan restriction in v1. Existing automation conversion is a v1.1 follow-up.
- The release depends on existing Data Explorer group reports, group membership, system PMs, site email and approved embedding hosts. Query building, non-admin SQL editing, per-member dashboard parameters, multi-site dashboards and Slack, Teams or webhook delivery are outside v1.
