# Feature Specification — Report Dashboards

**Feature Branch** — Detached HEAD  
**Created** — 2026-12-08  
**Status** — Draft  
**Input** — Report Dashboards PRD v1.2, approved for build

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Build and view a team dashboard (P1)

A report manager arranges frequently used reports as tiles so group members can see recent results in one place.

**Why this priority** — A dashboard removes repeated manual report runs and supports all other flows.

**Independent Test** — Enable dashboards for a group with a report, build tiles as its manager, then open the dashboard as a member and as an outsider.

**Acceptance Scenarios**

1. **Given** a group with reports, **when** a member opens Group > Reports, **then** Dashboard is selected and List remains available.
2. **Given** a manager with reports in two groups, **when** the manager adds tiles, **then** the picker separates the destination group's reports from other accessible reports and explains when destination-group approval is required.
3. **Given** an eligible report, **when** the manager saves valid parameters, chooses a visualization, resizes and reorders the tile, **then** members see the saved configuration and latest authorized result without running the report.
4. **Given** a member loses membership or a tile loses its report authorization, **when** the former member or a remaining reader opens an affected surface, **then** the revoked access takes effect immediately.

### User Story 2 — Receive scheduled results (P2)

Members subscribe themselves and managers schedule delivery for teammates and external recipients.

**Why this priority** — Teams can keep recipients up to date without recurring admin requests.

**Independent Test** — Schedule a weekday tile PM and a monthly dashboard email, then verify delivery and manage one recipient from its footer link.

**Acceptance Scenarios**

1. **Given** a member subscribes to a tile at 08:30 Europe/Madrid on weekdays with Table + CSV, **when** delivery becomes due on a weekday, **then** the system sends a PM with the table, CSV and manage link.
2. **Given** a manager schedules a dashboard delivery to external recipients, **when** delivery is due, **then** each eligible recipient receives the authorized tiles in dashboard order.
3. **Given** an email recipient opens a bookmarked manage link through a mail link rewriter, **when** they change the delivery time or pause it, **then** only their delivery changes. A colleague invitation requires confirmation before the colleague receives any results.

### User Story 3 — Share a tile with an outside reader (P3)

Managers issue links so outside readers can view a tile or download its results.

**Why this priority** — Outside readers can retrieve current results without manual CSV exports.

**Independent Test** — Open a share link while signed out, then revoke it and retry both the page and download.

**Acceptance Scenarios**

1. **Given** a valid share link, **when** a signed-out reader opens it after the tile is renamed, moved or resized or the same report is edited, **then** the link still opens the same tile and displays only an authorized result for its current configuration.
2. **Given** a link expires, is revoked, or loses its creator or report authorization, **when** the URL or CSV is requested, **then** the result is unavailable.

### User Story 4 — Publish a tile on an intranet (P3)

Managers embed a tile on a site approved by an admin so intranet readers can see it without signing in to Discourse.

**Why this priority** — Teams can publish reports where employees already work.

**Independent Test** — Open the same embed on an approved and an unapproved site while signed out.

**Acceptance Scenarios**

1. **Given** embedding is enabled and the tile is framed by an approved site, **when** a reader opens the page without forum cookies, **then** the result renders using the requested light or dark scheme.
2. **Given** the snippet is copied to an unapproved site, opened directly, or used after embedding is disabled, **when** someone requests it, **then** no tile data is disclosed.

### User Story 5 — Move a dashboard between sites (P3)

Managers move layouts and tile settings from staging to production using a dashboard file.

**Why this priority** — Teams can replace manual reconstruction with a repeatable transfer.

**Independent Test** — Export a dashboard and import it on a second site with eligible matching reports, then repeat with a missing report and invalid parameters.

**Acceptance Scenarios**

1. **Given** every report has an eligible destination match, **when** the manager confirms the listed replacement tiles, **then** the layout, titles, visualizations, sizes and saved parameters are restored.
2. **Given** a report is missing, inaccessible, or has invalid saved parameters, **when** a manager attempts import, **then** the dashboard stays intact and the import identifies the affected tiles and the action needed to proceed.

### Edge Cases

- A tile awaiting its first result shows a pending state. A failed refresh may show the last authorized result with its actual age. A report or parameter change invalidates results from the previous definition or configuration.
- A removed or replaced tile stops tile-specific delivery and sharing. A dashboard subscription follows the replacement layout subject to current authorization.
- Duplicate email addresses consume one slot per subscription. Pending invitations count toward the cap. Expired or withdrawn invitations release their slot.
- Empty deliverable tiles are omitted when Skip when empty is selected. An entirely empty or unauthorized delivery is skipped. A refresh failure is distinguishable from a successful empty result.
- Unsupported file versions, malformed layouts, invalid tile references and tile counts above the configured limit leave the dashboard intact.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — The bundled Data Explorer feature MUST be off by default under `data_explorer_dashboards_enabled`. When enabled, every group with at least one report MUST have a Dashboard view selected by default alongside List. Disabling the feature MUST stop dashboard access, scheduled deliveries and public sharing. Existing report access and recurring report automations MUST continue.
- **FR-002** — Group members and admins MUST be able to view the group's authorized tiles. Group owners and admins MUST be able to appoint or remove current members as report managers from Reports. Group owners, appointed managers who remain members, and admins MUST be able to manage the group's dashboard. Report SQL authoring, changes and grants of report access remain admin-only.
- **FR-003** — Managers MUST be able to add, edit, remove and drag tiles into order. A tile MUST reference one report and support a title up to 120 characters, saved parameters, Table, Number, Bar chart or Line chart, and sizes 1×1, 2×1 or 2×2. The configurable tile limit defaults to 24.
- **FR-004** — The report picker MUST show This group's reports and Your other reports. The latter lists reports the manager can open through other groups. Before a cross-group report becomes a live tile, an admin MUST authorize it for the destination group. All destination members then see the tile. Parameter types, required values and allowed lists MUST be checked on save. Members may use the existing report flow to run alternate values.
- **FR-005** — Dashboard views MUST display previously refreshed results and MUST never execute a report. Authorized results MUST show refresh age and existing related-object cards for users, topics, posts, badges and groups, subject to applicable visibility rules. Cards and downloads MUST respect the intended audience's permissions.
- **FR-006** — The service MUST refresh eligible results in the background on a 15-minute cadence, prioritizing the oldest and handling up to 200 tiles per site per cycle. Managers MUST be able to request a background refresh at most once per minute per tile. Refreshes MUST use the most recent tile editor's current authority, initially the creator's, and recheck the report's destination-group grant before publication. Query runs MUST be read-only with the existing 10-second execution limit.
- **FR-007** — A group member MUST be able to subscribe themselves to a tile or dashboard. Managers MUST be able to create subscriptions for group members and email-only recipients, with a configurable external address cap of 10 per subscription by default. Supported frequencies are daily, weekday, weekly and monthly with local time and timezone, Table, CSV, or Table + CSV, and Skip when empty.
- **FR-008** — Due deliveries MUST be checked every five minutes. Eligible account holders MUST receive a system-user PM and eligible email-only recipients MUST receive equivalent email content. The subject MUST include site title, dashboard or tile title and date. Results older than 15 minutes MUST be refreshed before inclusion. Dashboard deliveries MUST follow tile order. Tables show up to 100 rows per tile, including for charts, and identify refresh age. CSV attachments MUST be included when selected and MUST respect the same audience restrictions as the delivered results.
- **FR-009** — Every delivery MUST include a stable recipient-specific Manage this subscription link that works without sign-in and survives mail link rewriting. The link MUST be unguessable, scoped to the recipient's delivery settings, invalidated when that recipient is removed, and safe to open without making changes. Recipients MUST be able to view the schedule, pause, resume, change their format and delivery time, unsubscribe or invite a colleague within the address cap. An email invitation MUST contain no report results and requires confirmation before delivery. A colleague invitation MUST be covered by an active manager-approved external subscription.
- **FR-010** — Managers MUST be able to issue and revoke tile links from Sharing. Links MUST support 7, 30 and 90 days, defaulting to 90, and Never. Signed-out readers with a valid link MUST see the current tile title, latest authorized result, refresh age and Download CSV. Layout, size, title and report edits MUST preserve link identity.
- **FR-011** — Managers MUST be able to enable and disable tile embedding through Sharing and copy a snippet. Embedding MUST use the existing admin Embedding allowlist and work without forum sign-in cookies. Results MUST be available only in an authorized framing context. The service MUST enforce the allowlist against the full framing context, deny direct views or requests lacking valid framing evidence, and prevent copied snippets from acting as access credentials. Embeds MUST support light and dark schemes and show Open in Discourse when the reader is recognized as a signed-in group member.
- **FR-012** — Managers MUST be able to export their dashboard as `<group>.dcdashboard.json` using the version 1 interchange format with source site and group, layout, tile references, titles, visualizations, sizes, saved values and report definitions where authorized. Full report definitions include name, description, SQL and parameter declarations. Non-admin managers MUST have explicit admin authorization to export report definitions. A full export MUST identify any report blocking export.
- **FR-013** — Managers MUST be able to preview and confirm replacement of their dashboard from a version 1 file. Admins MUST be able to do so for any group. A manager import MUST attach only to reports with matching name and identical SQL that are already authorized for the destination group. Admins MAY explicitly approve creating missing reports and granting destination access during import. With a missing or unauthorized report or any invalid tile or layout, the manager MUST receive actionable errors and the dashboard MUST stay intact. Successful replacement MUST refresh tiles in the background and MUST exclude subscriptions, public links and embedding permissions from the file.
- **FR-014** — Every read, download, refresh and scheduled send MUST honor current report grants and applicable membership and manager authority. Report grant removal MUST immediately suppress affected tiles and further distribution. Loss of membership MUST stop that person's dashboard access, deliveries and creator-dependent publishing. Loss of management authority MUST disable that person's manager-created links, embeds, team subscriptions and tile refresh authority. A currently authorized manager may take over a tile through editing and explicitly re-enable publishing. Revoked links MUST remain revoked. Revocation applies to future access via the service. Previously received messages and downloaded files are outside its control.
- **FR-015** — Group activity history MUST record acting users for tile creation/removal, subscription creation/removal, link creation/revocation, embedding changes and dashboard imports. Successful share views MUST increment a per-link count. Email and PM deliveries MUST be recorded in their existing delivery histories. Rollout measurement MUST track weekly active dashboard viewers per group, tile views versus manual group-report runs, time admins spend on recurring-report requests and dashboard load latency.

### Key Entities *(include if feature involves data)*

- **Dashboard** — One group's ordered layout of tiles.
- **Report manager** — A group owner or appointed group member with dashboard management authority. Admins have equivalent authority across groups.
- **Report and destination grant** — An admin-authored definition with declared parameters and admin-approved access for a group.
- **Tile and result** — A report reference, saved parameters, visualization, title, size, current editor and latest authorized result with refresh time.
- **Subscription and recipient** — A tile or dashboard schedule and a set of independently managed recipient delivery preferences, including pending or confirmed external recipients.
- **Share link and embed permission** — Tile publication authorizations. A link has an issuer, expiry and revocation status. Embed permission depends on the enabling manager and authorized framing sites.
- **Dashboard file** — A portable versioned description of layout, tile settings and authorized report definitions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — For a dashboard with 12 populated tiles under representative beta conditions, p95 time from opening the dashboard to visible tile results is below 400 ms. Opening it executes zero reports.
- **SC-002** — At Lumen, tile views replace 50% of baseline manual group-report runs for dashboarded reports during the beta measurement period.
- **SC-003** — Participating teams reduce monthly admin time spent on recurring-report requests by 80% from their pre-beta baseline.
- **SC-004** — At least 90% of participating members and managers complete their assigned primary workflow on the first unassisted attempt in beta validation, using preauthorized reports for import and publication exercises.
- **SC-005** — All revocation acceptance checks prevent subsequent unauthorized dashboard views, downloads, link and embed views, and scheduled sends.

## Assumptions

- The List tab stays available at every tile count in v1. Email charts use tables. Image delivery and hosted pricing tiers are deferred. All sites with the feature enabled can use sharing and embeds. Automation conversion remains v1.1. SQL editing outside admin Data Explorer, per-member dashboard parameters, cross-site dashboards and Slack, Teams and webhook delivery are outside v1.
- Weekdays mean Monday through Friday in the recipient's delivery timezone. Weekly delivery uses a selected weekday and monthly delivery uses the first day. A local time skipped by a clock change runs at the next valid local time, and a repeated local time runs once.
- Admin report authorship and group grants take precedence over immediate cross-group visibility and automatic creation from imported SQL. Managers can coordinate a self-service transfer after the destination reports are provisioned and the source definitions are authorized for export. Definitions are treated as separately permissioned content because they may contain sensitive logic or values.
- Existing admin Embedding settings are the source of approved framing sites. Reports chosen for external distribution must be suitable for that audience. The tile editor's access alone is insufficient to authorize disclosure, including through related-object cards.
- Recipient links require possession of a private credential. The PRD's example using only subscription and recipient numbers is treated as illustrative. Colleague invitations require manager authorization for the subscription and confirmation by the invitee.
- Authorization that enables publication is checked at point of use. Manager-controlled distribution created by a former manager requires an authorized manager to re-establish it. Existing delivery copies cannot be recalled.
- At sites above the background refresh cap, results refresh on a staggered schedule and show actual age. The beta target is 25 January 2027 on the four design-partner sites, with GA targeted for 16 March 2027 in 3.7. The first-attempt workflow target is a proposed beta validation threshold.
