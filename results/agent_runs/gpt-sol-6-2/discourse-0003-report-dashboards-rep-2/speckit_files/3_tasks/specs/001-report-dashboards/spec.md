# Feature Specification: Report Dashboards

**Feature Branch**: Detached checkout

**Created**: 2026-12-08

**Status**: Draft

**Input**: Approved Report Dashboards PRD v1.2

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build and view a team dashboard (Priority: P1)

A report manager arranges saved views of Data Explorer reports so the team can read current results when it opens Group > Reports.

**Why this priority**: A dashboard replaces repeated manual runs of the team's most-used reports.

**Independent Test**: Give a group several reports and verify that its owner can publish and reorder tiles and that a member can view them.

**Acceptance Scenarios**

1. **Given** the feature is enabled and a group has a report, **when** a member opens Reports, **then** Dashboard opens by default and List remains available.
2. **Given** valid saved parameters, **when** a manager adds and arranges tiles, **then** members see the configured order, sizes, visualizations and freshness without starting report runs.
3. **Given** a manager can open a report through another group, **when** the destination group lacks an admin share for it, **then** the picker explains how to make it eligible and the dashboard exposes no result.
4. **Given** a group member has no manager role, **when** they attempt to edit a tile, **then** access is denied and they can still use the existing report list and manual run flow.

### User Story 2 - Receive scheduled reports (Priority: P2)

Members subscribe themselves. Managers can also send scheduled updates to teammates and people outside the forum.

**Why this priority**: Teams can maintain recurring distribution without admin intervention.

**Independent Test**: Schedule a tile PM and a dashboard email, advance to the scheduled times and verify content and recipient controls.

**Acceptance Scenarios**

1. **Given** a weekday tile subscription in Europe/Madrid with Table + CSV, **when** the weekday delivery is due at the selected local time, **then** the member receives a system PM with both formats.
2. **Given** a monthly dashboard subscription with external recipients, **when** delivery is due, **then** each eligible recipient receives an email containing the available tiles in dashboard order.
3. **Given** a valid recipient link rewritten by a mail gateway, **when** the recipient opens it and confirms a change, **then** only their delivery preferences change, or a colleague is added within the cap. Opening the page alone causes no change.

### User Story 3 - Publish a tile through a share link (Priority: P3)

A manager gives an outside viewer a link to a specific tile for a board portal or similar audience.

**Why this priority**: Outside viewers can get the latest available result without asking for a manual export.

**Independent Test**: Create a link and visit it signed out before and after revocation.

**Acceptance Scenarios**

1. **Given** a valid link, **when** a signed-out viewer opens it, **then** they see the tile title, result, freshness and CSV download.
2. **Given** the tile is renamed or reordered, **when** the link is opened, **then** it still addresses the same tile. Expiry, revocation or loss of sharing authority blocks both viewing and downloading.

### User Story 4 - Display a tile on an intranet (Priority: P3)

A manager embeds a tile on a host the site admin allows for embedding.

**Why this priority**: Employees can read reports from the intranet without a forum session.

**Independent Test**: Load the snippet from an allowed intranet host and an unlisted host as a signed-out viewer.

**Acceptance Scenarios**

1. **Given** embedding is enabled for an eligible tile, **when** it is framed from an allowed host, **then** the viewer sees the result in the requested light or dark scheme without signing in. Signed-in members also see Open in Discourse.
2. **Given** an unlisted host, missing origin evidence, a direct visit or disabled embedding, **when** the tile is requested, **then** access is denied.

### User Story 5 - Move a dashboard between sites (Priority: P3)

A manager exports a dashboard and restores its tile settings and layout on a destination site where the reports are authorized.

**Why this priority**: Teams can move prepared dashboards without rebuilding them by hand.

**Independent Test**: Export a dashboard on staging and import it on a destination where the matching reports have already been shared with the target group.

**Acceptance Scenarios**

1. **Given** all reports match eligible destination reports and settings are valid, **when** a manager confirms the preview, **then** the new layout and tiles replace the prior dashboard and refresh in the background.
2. **Given** a missing or unauthorized report or an invalid saved parameter, **when** import is attempted, **then** the manager sees which tile failed and the current dashboard remains intact.

### Edge Cases

- A tile awaiting its first result shows a pending state. A failed refresh shows a last successful result with its age only while access is valid, or an unavailable state if none exists. A configuration or report revision change suppresses the old result until a new result is ready.
- When a report share is removed, the tile creator loses management authority, or a tile is removed, affected results and downloads stop being available immediately across all surfaces. A former member stops receiving account deliveries, and their recipient link stops working. Previously delivered copies cannot be recalled.
- When an authorized dashboard subscription encounters an unavailable tile, omit that tile and preserve the order of the remaining tiles. If there are no available results, skip the delivery. Skip when empty additionally suppresses deliveries whose available results are all empty.
- When a local delivery time is skipped by daylight saving, deliver at the first valid time after the gap. When it occurs twice, deliver once at the first occurrence. Retries must avoid duplicate deliveries to a recipient for the same scheduled occurrence.
- A manager-created subscription stops delivering if its creator loses management authority. An external colleague added by a recipient also loses access if the inviting recipient loses eligibility or unsubscribes.
- A malformed or unsupported export, duplicate tile references, invalid layout or excess tile count blocks replacement with a clear error. Successful replacement retires old tile links, embeds and tile subscriptions. Dashboard subscriptions follow the new layout.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Enable dashboards in the bundled Data Explorer plugin through the off-by-default `data_explorer_dashboards_enabled` setting. Groups with at least one report get Dashboard as the default and retain List. When disabled, dashboard views, refresh, delivery and external access stop. Existing recurring Data Explorer PM automations continue working.
- **FR-002** Allow admins to manage every dashboard, group owners to manage their dashboard, and designated current members to manage theirs. Group owners and admins can grant or remove the designation from group members on Reports. Group members and admins can view all eligible tiles. SQL authorship and report sharing remain admin-only.
- **FR-003** Let managers add, edit, remove, resize and reorder tiles up to the configurable limit `data_explorer_dashboard_max_tiles` (default 24). Each tile has a report, title, saved parameters, Table, Number, Bar chart or Line chart visualization, and size 1×1, 2×1 or 2×2. Validate required, typed and list parameters on save. Members use the existing report flow to run with other values.
- **FR-004** Show This group's reports and Your other reports in the picker. Cross-group reports cannot be published until an admin shares them with the destination group, even if the manager can open them elsewhere. Apply the destination-group share rule to admin-managed tiles too.
- **FR-005** Refresh eligible tiles in the background on a 15-minute cadence, oldest due first, with a hosted cap of 200 per site per 15 minutes and staggered refresh for larger sites. Use the same report access and read-only execution limits as Data Explorer, in the context of the manager who last saved the tile. Managers can request a refresh once per minute per tile. Viewing any surface never executes a report.
- **FR-006** Display the latest eligible saved result and its age on tiles. Render related user, topic, post, badge and group cards as in Data Explorer subject to audience permissions. Suppress restricted card details in PMs, emails, shares, embeds and downloads where the viewer cannot be authorized for those details. Only allow external publishing of reports an admin has authorized for external distribution to that group.
- **FR-007** Support member self-subscriptions and manager subscriptions for group members and external email recipients. Support daily, weekdays, weekly and monthly schedules with a local time and timezone, Table, CSV or Table + CSV and Skip when empty. Enforce `data_explorer_subscription_max_external_recipients` (default 10 distinct external addresses per subscription, including colleague additions).
- **FR-008** Check due delivery at least every five minutes under normal operations. Use stored results and request background refresh for stale tiles before delivery. Send system PMs to eligible account holders and email to external addresses. Include the site, dashboard or tile title and date in the subject, freshness in the body, up to 100 rows per included table, and CSV attachments according to the chosen format. Represent charts as tables in messages.
- **FR-009** Include a stable Manage this subscription link unique to each recipient and usable without sign-in after standard mail-gateway rewriting. Possession of the link authorizes only that recipient's controls. Links must be unguessable and invalidated when eligibility ends. Show the schedule and allow pause, resume, format and time changes, unsubscribing and adding a colleague, with duplicate addresses rejected and mutations requiring deliberate submission. Colleague additions must respect the same external publishing policy and recipient cap.
- **FR-010** Allow managers to issue and revoke individual share links from the Sharing panel. Support 7, 30 and 90 days (default 90) and Never. Preserve the link through tile renames, resizes, rearrangement and eligible report edits. Show the current eligible result, title, age and CSV option to signed-out viewers.
- **FR-011** Allow managers to enable or disable per-tile embedding and copy an iframe snippet from Sharing. Allow anonymous framing only from hosts and pages permitted by the existing Embedding configuration, enforce the permitted framing origins in the browser and deny requests that cannot establish the embedding context. Support light and dark schemes and an Open in Discourse link for signed-in group members.
- **FR-012** Recheck live authorization before publishing, refreshing, viewing, delivering or downloading results. A lost destination report share or lost tile creator authority makes the tile unavailable. Revoke a share link if its creator loses authority and disable embedding if the manager who enabled it loses authority. Revoked external grants require explicit recreation or re-enablement. External publishing permissions apply to every delivery and download as well as views.
- **FR-013** Export a version 1 `<group>.dcdashboard.json` with source site and group, stable file-local tile references, layout, titles, visualizations, sizes, saved parameters, and report name and matching information. Admin exports include full report definitions. Managers export the layout and report references without SQL or restricted report data. Result snapshots, subscriptions and sharing grants are excluded.
- **FR-014** Allow admins and destination managers to preview the named tiles and confirm a full replacement. Match reports by name and identical definition, and verify destination-group authorization. For admin imports, allow creation and sharing of missing definitions, attributed to the importer and labeled imported-dashboard. For manager imports, require all reports to be provisioned and shared on the destination. Validate all tiles before committing, leave existing state intact on any error and refresh new tiles in the background.
- **FR-015** Record tile creation/removal, subscription creation/removal, link creation/revocation, embedding changes and imports in the group's activity log with actor attribution. Count successful share-link views and record channel-specific deliveries. Measure weekly active viewers per group, report runs displaced by views, recurring-report support time and dashboard load latency.
- **FR-016** Roll out to the four design partners on 25 January 2027 with GA targeted for Discourse 3.7 on 16 March 2027. Automation conversion and chart images are deferred past v1. SQL authoring on dashboards, Slack, Teams, webhooks, per-member dashboard parameters and multi-site dashboards are outside v1.

### Key Entities *(include if feature involves data)*

- **Dashboard** — One per eligible group, with ordered tile layout.
- **Report manager** — A group owner or current group member designated by an owner or admin.
- **Report tile** — A report reference, display configuration, saved parameters, responsible manager and optional embedding grant.
- **Tile result** — Latest successful result for the current tile configuration and report revision, with refresh time.
- **Subscription** — A tile or dashboard with a schedule, creator and empty-result preference.
- **Recipient** — An eligible account or external address with preferences, optional time override, invitation provenance and recipient-specific management link.
- **Share link** — A revocable grant for one tile, with creator, expiry and view count.
- **Dashboard export** — A versioned layout and tile file that identifies matching reports on another site.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At p95, a member opening a 12-tile dashboard sees the latest available results in under 400 ms under representative beta load, with zero report executions caused by opening it.
- **SC-002** During beta, at least 90% of participating managers complete dashboard creation and scheduling on their first attempt without admin help when the necessary reports are already shared.
- **SC-003** At Lumen, tile views replace at least 50% of baseline group-report runs for the reports represented on dashboards, measured against a comparable pre-beta period.
- **SC-004** Design partners spend at least 80% fewer admin hours on recurring-report requests than before rollout, comparing comparable monthly periods.
- **SC-005** All access-revocation acceptance cases block subsequent viewing, downloads and deliveries across applicable surfaces, including when a stored result exists.
- **SC-006** An authorized export/import round trip preserves every tile's order, layout, visualization, report match and saved parameters. Invalid files produce zero partial replacements.

## Assumptions

- Keep List available regardless of tile count. Weekdays mean Monday through Friday in the delivery timezone, independent of locale. Choose a weekday for weekly delivery and default monthly delivery to the first day. Recipients can override their local delivery time while retaining their subscription's frequency and timezone.
- Include sharing and embedding wherever the feature is enabled. Hosted plan restrictions are outside this specification. Defer any decision on chart images to a later release.
- Admin report shares define the dashboard audience. Cross-group discovery remains useful for requesting a destination share, but manager membership in a source group does not extend that share. External distribution requires separate admin authorization before managers can grant it.
- Admin-only authorship takes precedence over automatic manager creation of missing reports in PRD §7.5. Self-service portability covers already authorized destination reports. Full-definition portability is available to admins. This narrows the absent-report flow in FR-22 and protects SQL definitions in manager exports.
- The stable recipient link is a bearer credential with an unguessable component. The sequential identifiers shown in the PRD do not by themselves grant access.
- An allowlisted framing origin is required in addition to the per-tile grant. A tile identifier or referring-page value alone is insufficient for external access.
- Data Explorer report execution and rendering, group membership, site PM/email delivery and the existing Embedding configuration are dependencies. External delivery assumes the site can send email and the destination host can preserve the embedding context.
