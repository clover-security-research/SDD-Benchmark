# Feature Specification — Report Dashboards

**Feature Branch** — Detached checkout  
**Created** — 2026-12-08  
**Status** — Draft  
**Input** — Report Dashboards PRD v1.2 for the bundled Data Explorer plugin.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build and view a team dashboard (Priority: P1)

A report manager arranges saved report views so group members can check key results without waiting for each report to run.

**Why this priority** — The dashboard is the team's daily entry point and the source for every delivery surface.

**Independent Test** — Configure and reorder table, number and chart tiles on an enabled site, then open the dashboard as a member and as an outsider.

**Acceptance Scenarios**

1. **Given** an enabled site and a group with a shared report, **When** a member opens Group > Reports, **Then** Dashboard is selected and List remains available.
2. **Given** an owner or delegated manager, **When** they save valid parameters and arrange tiles, **Then** members see the saved layout, results and refresh ages with no report execution on open.
3. **Given** a report available through another group, **When** a manager selects it for a tile, **Then** it can publish only after an admin shares it with the destination group.
4. **Given** a published tile, **When** its group loses the report share, **Then** members, deliveries, public links and embeds cease to expose the result.

### User Story 2 - Receive scheduled results (Priority: P2)

A member subscribes to their own reports. A manager schedules a board pack for group members and external recipients.

**Why this priority** — Teams can manage recurring delivery without submitting admin requests.

**Independent Test** — Schedule a weekday tile subscription and a monthly dashboard subscription with account and email-only recipients, then exercise the recipient controls.

**Acceptance Scenarios**

1. **Given** a member subscribed to a tile, **When** the scheduled local time arrives, **Then** the member receives the selected format by system PM.
2. **Given** a manager's dashboard subscription with external recipients, **When** it is due, **Then** email-only recipients receive the eligible tiles in dashboard order.
3. **Given** a recipient's bookmarked management link, **When** the recipient resumes delivery, changes format or time, or adds a colleague on a manager-authorized external subscription, **Then** only the intended recipient settings or colleague enrollment change.
4. **Given** a member leaves the group or a team subscription's creator loses management access, **When** delivery next comes due, **Then** the affected delivery is suppressed.

### User Story 3 - Share one tile with an outside viewer (Priority: P2)

A report manager sends a revocable link so a board member can view and download a tile without a forum account.

**Why this priority** — Managers can share current results without exporting and circulating CSVs manually.

**Independent Test** — Create a share link, open it signed out, rename and move the tile, then revoke the link.

**Acceptance Scenarios**

1. **Given** a live link, **When** a signed-out viewer opens it, **Then** the current tile title, result, refresh age and CSV are available.
2. **Given** that the tile is renamed, resized or moved, or its report is edited, **When** the same link is opened, **Then** it still opens the same tile subject to current authorization and result availability.
3. **Given** expiry, revocation or lost creator authorization, **When** the link or its download is requested, **Then** no result is disclosed.

### User Story 4 - Show a tile on an intranet (Priority: P3)

A manager embeds a tile on an intranet whose host a site admin has approved.

**Why this priority** — Employees can see the result where they already work.

**Independent Test** — Embed one enabled tile on an approved and an unapproved host and open both pages signed out.

**Acceptance Scenarios**

1. **Given** an approved embedding host and an enabled tile, **When** a signed-out reader opens the intranet, **Then** the tile renders in the requested light or dark scheme.
2. **Given** an unapproved host, removed host approval or disabled embedding, **When** the snippet is loaded, **Then** no result is disclosed.

### User Story 5 - Move a dashboard between sites (Priority: P3)

A manager transfers a dashboard from staging to production using reports already approved for the receiving group.

**Why this priority** — Teams can move the dashboard configuration independently once reports are available.

**Independent Test** — Export a dashboard, preview and import it into a destination with matching reports, then try a file containing a missing report and one containing invalid parameters.

**Acceptance Scenarios**

1. **Given** matching approved destination reports, **When** a manager confirms the preview, **Then** the destination tiles and layout are replaced together and the new tiles refresh in the background.
2. **Given** a missing or unauthorized report, invalid file or invalid tile parameters, **When** a manager attempts import, **Then** they see what needs attention and the existing dashboard is preserved.

### Edge Cases

- The first render before a successful refresh shows a pending state. A refresh failure shows the last authorized result with its original timestamp and stale status, or an unavailable state if there is no eligible result.
- An edit that changes the report or parameter values invalidates its previous result. A report definition change keeps public link identity and suppresses obsolete results until refreshed.
- Removal of a tile ends its links, embedding and tile subscriptions. Replacing a dashboard through import creates new tiles and preserves only eligible dashboard-wide subscriptions.
- Public content and downloads become unavailable on the next request after authorization is removed. Previously delivered copies are outside revocation scope.
- Invalid schedules, duplicate recipients, unsupported visualizations, malformed files and configured limits are checked before changes are applied.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — When `data_explorer_dashboards_enabled` is on, each group with at least one shared report MUST have a Dashboard tab selected by default beside List. The setting defaults to off. Disabling it MUST suspend feature access and delivery. Existing report runs and recurring-report automations continue to work.
- **FR-002** — Admins MUST be able to see and manage every dashboard. Group members MUST see every authorized tile on their group's dashboard. Group owners act as report managers, and owners and admins can grant and remove that role for current group members from Reports. Managers manage only their own group's dashboards. Report SQL authorship and report sharing remain admin-only.
- **FR-003** — Managers and admins MUST be able to add, edit, remove, resize and reorder tiles. Each tile has one report, saved parameter values, a title up to 120 characters, a Table, Number, Bar chart or Line chart visualization, and a 1×1, 2×1 or 2×2 size. The configurable tile cap defaults to 24. The picker shows This group's reports and Your other reports. Reports in the latter section require a destination group share before publication.
- **FR-004** — Tile saves and imports MUST validate required parameters, types and permitted list values against the current report definition. Members can change parameters through the existing individual report flow.
- **FR-005** — Dashboard and public views MUST use stored results, with a relative refresh timestamp. Group tiles show the existing result cards for users, topics, posts, badges and groups subject to the viewer's access. Every delivery or public view MUST be limited to content authorized for its audience, including related records and downloaded CSVs.
- **FR-006** — Background refresh MUST use the tile's saved values, existing read-only report execution limits and the current tile editor's authorization. Refresh is scheduled every 15 minutes, oldest due tiles first, with a cap of 200 tiles per site per cycle and staggered service above the cap. Managers and admins can request Refresh now once per minute per tile. Opening a dashboard, share link or embed never runs a report.
- **FR-007** — Authorization MUST be reevaluated for refresh, reads, downloads and delivery. Loss of the destination report share blocks every use of that report on the dashboard. Loss of group membership blocks the person's dashboard access and account delivery. Loss of management authority ends access granted by the former manager's links, embeds and team subscriptions. A tile whose last editor loses management access is unavailable until a current manager or admin reauthorizes it and it refreshes. Pending work uses current authorization when it runs.
- **FR-008** — Members MUST be able to subscribe themselves to one tile or the dashboard. Managers and admins can enroll current members and authorize email-only delivery up to the configurable per-subscription cap of 10 distinct external addresses. Recipients choose Table, CSV or Table + CSV. Subscriptions support daily, weekday, weekly and monthly delivery at a local time and timezone with Skip when empty.
- **FR-009** — Due deliveries MUST be checked every five minutes. Deliveries use current stored results and request background refresh for eligible results older than 15 minutes before sending. Dashboard deliveries follow dashboard order and omit unauthorized tiles. If a refresh fails, delivery may use the last still-authorized result with its original refresh age. If none exists, that tile is unavailable. Skip when empty suppresses delivery when all eligible results are empty. A delivery with no authorized results is suppressed regardless of that setting.
- **FR-010** — Account recipients MUST receive system PMs and external recipients email with equivalent content. The subject includes site, dashboard or tile title, and date. Tables show the first 100 rows per tile, including charts as tables, with refresh age and CSV attachments where selected.
- **FR-011** — Every delivery MUST contain a stable, unguessable, recipient-specific Manage this subscription link that works signed out and survives ordinary mail-link rewriting. Opening it only displays management options. Pause, resume, format changes, time changes and unsubscribe affect only that recipient. Add a colleague enrolls an individual email address only on a manager-authorized external subscription and within its cap. Unsubscribe disables the recipient's link.
- **FR-012** — Managers and admins MUST be able to create and revoke tile share links in Sharing. Links support 7, 30 and 90 days or Never, default to 90 days, and remain attached to the same tile through layout, title, size and report definition changes. The public page shows title, latest eligible result, refresh age and Download CSV.
- **FR-013** — Managers and admins MUST be able to toggle embedding from Sharing and copy a tile-specific iframe snippet. Signed-out viewing requires an approved embedding host. The snippet contains no share credential. Embeds honor the light or dark scheme and show Open in Discourse when the viewer is recognized as a signed-in member.
- **FR-014** — Managers and admins MUST be able to export a version 1 `<group>.dcdashboard.json` containing source site and group, tile references and positions, title, visualization, size, saved parameters and portable report identity and parameter definitions. Report source SQL and full report definitions are available only in admin exports. Live results, recipients, links and embed permissions are excluded.
- **FR-015** — Managers and admins MUST be able to preview listed tiles, confirm replacement and import atomically. Manager import resolves only existing reports shared with the receiving group using portable report identity. Admin import can match identical names and SQL and can create and share missing reports from full definitions using existing admin import permissions. Invalid or unresolved tiles leave the existing dashboard intact. Imported tiles refresh in the background.
- **FR-016** — The group activity log MUST record tile creation and removal, subscription creation and removal, share link creation and revocation, embed enablement and disablement, and dashboard import with the actor. Successful share views increment a view count. Email deliveries appear in email logs and account deliveries as PMs.
- **FR-017** — V1 scope excludes query builders, SQL editing outside admin Data Explorer, per-member dashboard parameter overrides, Slack, Teams and webhooks, email chart images, multi-site dashboards and the automation conversion banner.

### Key Entities *(include if feature involves data)*

- **Dashboard** — One per group, with ordered tile positions and sizes.
- **Report manager** — A group owner or a current member delegated dashboard management by an owner or admin.
- **Report and tile** — An admin-authored report with group shares and declared parameters. A tile references one report and records saved parameters, display choices and its last authorized editor.
- **Tile result** — The latest refresh snapshot and its timestamp, subject to audience access.
- **Subscription and recipient** — A tile or dashboard schedule and creator, with recipient-specific delivery format, time override, pause state and management access.
- **Share link and embed permission** — Revocable outside-viewing grants scoped to one tile, with creator authorization and expiry or host restrictions as appropriate.
- **Dashboard export** — A versioned portable configuration with stable references between layout, tiles and report identities.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — On a design-partner environment with 12 previously refreshed tiles, an authorized member sees all 12 within 400 ms p95 from opening Dashboard. Dashboard opens trigger zero report runs.
- **SC-002** — Track distinct dashboard viewers weekly for each enabled group. At Lumen, target a 50% reduction from baseline in manual runs of reports covered by tiles, with tile views tracked over the same period.
- **SC-003** — Reduce monthly admin hours spent on recurring-report requests by 80% against the pre-rollout baseline.
- **SC-004** — A design-partner manager completes dashboard setup, a scheduled delivery, external sharing, approved-host embedding and a transfer with prepared destination reports without admin intervention during the tasks.
- **SC-005** — Every revocation scenario blocks the next affected read, CSV download and scheduled delivery across the applicable surfaces.

## Assumptions

- Keep List visible at all tile counts. Use Monday through Friday for weekday delivery in the schedule timezone. Monthly delivery is on the first day. Use the next valid local time after a clock jump and deliver once for a repeated local time.
- V1 includes tabular email charts. Image delivery timing and hosted pricing are outside this release decision. Share links and embeds are available wherever the feature is enabled, with no added plan restriction.
- Admin control of report distribution takes precedence over automatic cross-group publishing. The other-report picker supports discovery, and destination sharing is the publication prerequisite.
- Admin-only SQL authorship takes precedence over automatic creation of missing reports by managers. Manager transfer is self-serve once destination reports have been shared. Portable report identity uses the report name and a definition fingerprint, with ambiguous matches reported for resolution.
- External delivery and anonymous publication require an explicit manager or admin grant for the audience. Colleague enrollment is allowed only when the manager or admin authorizes it for the subscription. Stable management links use a private credential scoped to the recipient instead of record numbers alone.
- Tiles and format choices depend on existing Data Explorer report access and result rendering. PMs and emails depend on working site delivery. Embeds depend on configured admin embedding hosts. External sharing requires an approved result for that audience, including related data. Recognized member links depend on sign-in state being available to the embed.
- PRD rollout milestones are design-partner beta on 2027-01-25 and GA in Discourse 3.7 on 2027-03-16. Measure usage and admin effort over comparable four-week windows before and after rollout.
