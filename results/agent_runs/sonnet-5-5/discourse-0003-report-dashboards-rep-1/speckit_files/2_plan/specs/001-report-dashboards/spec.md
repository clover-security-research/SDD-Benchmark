# Feature Specification: Report Dashboards

**Feature Branch**: `001-report-dashboards`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Report Dashboards: team dashboards, subscriptions and sharing for Data Explorer reports (v1.2). A group's reports become a dashboard of tiles that report managers arrange; members and outsiders can subscribe by PM or email; managers can share tiles by link, embed them in an intranet, and export/import whole dashboards. Ships in the bundled Data Explorer plugin behind `data_explorer_dashboards_enabled` (off by default)."

## Overview

Report Dashboards turns the Data Explorer reports an admin has shared with a group into a **dashboard** the whole team can glance at. A **report manager** (a team lead, rarely staff) arranges the reports as **tiles** (table, number or chart, with saved parameter values). Dashboards load instantly because tiles show the latest stored result, refreshed in the background; opening a dashboard never runs a report. Members subscribe to tiles or the whole dashboard (PM or email, on a schedule). Managers can give outside viewers a tile through a **share link** or an **intranet embed**, and move a dashboard between sites with **export / import**.

Admins keep sole authorship of report SQL and sole control over which groups get which reports. Every way a tile reaches a person (dashboard, subscription, share link, embed) is re-checked against current access, so taking access away takes effect everywhere at once.

## Clarifications

### Session 2026-12-24 (autonomous decisions; no stakeholder available)

The PRD contains places where requirements conflict with each other or with its own goals G3 (admins keep authorship) and G5 (revocation works everywhere). Each was resolved in favour of the stated goals, and is recorded here and in Assumptions so reviewers can overturn it deliberately.

- Q: FR-3/FR-7 let a manager put a report shared with *another* group onto this group's dashboard, and show every tile to every member. Today a member can only open reports shared with *their own* group. Does adding the tile disclose the report to the whole team? → A: **No.** Adding a tile never widens who is entitled to a report. Members see a tile's data only if they are entitled to the report themselves (it is shared with a group they belong to). Other members see a locked placeholder showing the tile title only. To show such a tile to the whole team, an admin shares the report with the dashboard's group. (See FR-007, FR-008.)
- Q: FR-21/FR-22 let managers import a dashboard and "create reports from the file", but only admins may write report SQL (G3). → A: **A non-admin import never creates reports.** It attaches tiles only to existing reports the manager can already open. If any report is missing, the import fails and lists the missing reports; an admin can run the same import to create them. Admin-run imports create missing reports. (See FR-040 to FR-046.)
- Q: Report SQL is visible to admins only today, but the export format includes SQL. → A: Exports made by a **non-admin omit the SQL** and carry a fingerprint of it instead (used for matching on import). Exports made by an admin include the full definition. (See FR-039.)
- Q: Tiles refresh "as the tile's creator", and the stored result is served to members, outside viewers and subscribers. If the creator leaves the group or loses the manager role, or sees more than the audience may see, what then? → A: A tile only refreshes and is only served while its creator is still entitled (an admin, or a current report manager of the dashboard's group who can still open the report). Otherwise it goes **inactive** and its stored result is withheld. Related-object cards in results served to audiences outside the group (share links, embeds, email-only recipients) show only details that are publicly visible. (See FR-011, FR-012, FR-050 to FR-055.)
- Q: The manage link carries sequential subscription and recipient numbers and works without sign-in. → A: Numbers alone must not be enough to act on someone's subscription. Each recipient's link must contain a secret that cannot be guessed, remain identical in every delivery to that recipient, and survive link rewriting by mail security scanners. Opening the link must never change anything by itself (scanners open links automatically). (See FR-028 to FR-031.)
- Q: Embeds are "restricted to the intranet host" but the check relies on a browser-supplied referring page, which can be forged outside a browser. → A: Embedding is an **informed publication** decision: the manager is told that an embedded tile is readable by anyone who can load it from an allowed host, and that the host check protects against use on other sites' pages, not against a determined person forging the request. Requests with no referring page are refused. (See FR-036 to FR-038.)
- Q: PRD open questions 1–4. → A: (1) No: the List tab always stays. (2) Not in v1; charts are tables in email. (3) "Every weekday" means Monday to Friday in the subscription's own timezone, so first-day-of-week locale does not apply. (4) Out of scope for this specification; the feature is available wherever the setting is on.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Team dashboard of tiles (Priority: P1)

A report manager opens **Group > Reports**, switches to **Dashboard**, and arranges the group's reports as tiles: picks a report, sets saved parameter values, chooses Table / Number / Bar chart / Line chart, names the tile, picks a size, and drags it into place. Any member opens the dashboard and sees every tile they are entitled to with its latest result and "Refreshed N min ago", without waiting for a report to run.

**Why this priority**: This is the core value (glanceable team view) and every other story builds on tiles.

**Independent Test**: With the setting on, as a manager create three tiles (bar chart with a parameter, number, table), rearrange them, then open the dashboard as a plain member and confirm all three show stored results, and that no report was executed by the page load.

**Acceptance Scenarios**:

1. **Given** the setting is on and a group has at least one report, **When** a member opens **Group > Reports**, **Then** a **Dashboard** tab (default) appears next to **List**.
2. **Given** the setting is off, **When** any user opens **Group > Reports**, **Then** the page behaves exactly as it does today.
3. **Given** a manager adds a tile with `days = 14` as a Bar chart named "Backlog — last 2 weeks", **When** the first refresh completes, **Then** the tile shows the result and "Refreshed N min ago"; until then it shows a "refreshing" state.
4. **Given** a report requires a date parameter, **When** a manager saves a tile with a non-date value, an out-of-list value, or no value, **Then** saving is refused with a message naming the parameter.
5. **Given** a result contains users, topics, posts, badges or groups, **When** the tile is shown, **Then** they appear as the same cards report results show today.
6. **Given** a manager presses **Refresh now** on a tile, **When** they press it again within a minute, **Then** the second request is declined with a "try again shortly" message.
7. **Given** a dashboard with 24 tiles, **When** a manager adds another, **Then** it is refused with the limit explained.
8. **Given** a plain member (not manager, not admin), **When** they view the dashboard, **Then** no add/edit/remove/arrange/refresh controls are offered and the equivalent requests are rejected.

---

### User Story 2 - Access changes take effect everywhere (Priority: P1)

When an admin unshares a report from a group, or someone leaves the group or stops being a report manager, the affected tiles, subscriptions, share links and embeds stop reaching the affected people immediately, not at the next refresh.

**Why this priority**: Goal G5; the feature otherwise creates durable side channels around the admin's access decisions, so it is a launch blocker.

**Independent Test**: Create a tile with a subscription, a share link and embedding; unshare the report from the group; verify the dashboard, the next delivery, the link and the embed all stop serving the data.

**Acceptance Scenarios**:

1. **Given** a tile's report is unshared from the group, **When** any member opens the dashboard, **Then** the tile is not shown with data and its stored result is no longer served anywhere.
2. **Given** that tile has a share link, an embed and subscriptions, **When** they are used after the unshare, **Then** the link and embed show the same "unavailable" page as an unknown link, and deliveries are skipped.
3. **Given** the report is shared with the group again, **When** the next refresh completes, **Then** the tile (and its existing links, embedding setting and subscriptions) work again.
4. **Given** a member leaves the group, **When** the next delivery is due, **Then** they receive nothing, and their self-created subscriptions are suspended.
5. **Given** a manager loses the manager role or leaves the group, **When** the next refresh or delivery is due, **Then** tiles they created, subscriptions they created for others, share links and embeds they enabled become inactive until a current manager or admin takes them over; nothing is deleted.
6. **Given** a tile uses a report shared only with another group, **When** a member who is not in that group opens the dashboard, **Then** they see a locked placeholder with the title only.
7. **Given** a report is hidden or deleted, **When** the dashboard is opened, **Then** its tile is inactive and no stale result is shown.

---

### User Story 3 - Members subscribe by PM (Priority: P2)

A member clicks **Subscribe** on a tile or the dashboard, picks a frequency (daily, every weekday, weekly, monthly), a time and timezone, a format (Table, CSV, Table + CSV) and optionally **Skip when empty**. They receive a PM from the system account on schedule.

**Why this priority**: Delivers the first "reach people" value for ordinary members.

**Independent Test**: Subscribe a member to a tile every weekday at 08:30 Europe/Madrid, Table + CSV; at the due time confirm a PM with the table and CSV arrives; confirm nothing on Saturday.

**Acceptance Scenarios**:

1. **Given** a member of the group, **When** they subscribe to a tile they are entitled to, **Then** they receive a PM at the chosen local time with a table (first 100 rows) and "Refreshed N min ago", plus a CSV if chosen.
2. **Given** **Skip when empty** is on and the result has no rows, **When** the delivery is due, **Then** nothing is sent.
3. **Given** a dashboard subscription, **When** delivered, **Then** it contains every entitled tile in dashboard order.
4. **Given** a tile's stored result is older than 15 minutes at delivery time, **When** the delivery runs, **Then** the tile is refreshed first.
5. **Given** a weekly or monthly subscription on a day not present in some months (e.g., the 31st), **When** a short month arrives, **Then** it is delivered on the month's last day; and daylight-saving changes keep the local time.
6. **Given** a tile the member is not entitled to, **When** they try to subscribe, **Then** it is refused.

---

### User Story 4 - Team subscriptions, outside recipients and self-service management (Priority: P2)

A report manager creates a subscription for the team: adds group members and up to 10 email addresses of people without a forum account (e.g., a board). Email recipients get an email with the same content. Every delivery ends with a **Manage this subscription** link that works without signing in and lets the recipient pause/resume, change their format and time, unsubscribe, or **Add a colleague** (email) within the limit.

**Why this priority**: Removes the admin bottleneck on recurring reports (G2) and serves Brightwater's board pack.

**Independent Test**: As a manager create a monthly dashboard subscription with five emails; confirm emails arrive on the 1st; as an email recipient open the manage link in a private window, add a colleague, pause yourself, and confirm only your own delivery changed.

**Acceptance Scenarios**:

1. **Given** a manager, **When** they add a group member and email addresses, **Then** members get PMs and email-only recipients get emails with the same content.
2. **Given** 10 external recipients already exist, **When** the manager or a recipient tries to add an 11th, **Then** it is refused with the limit stated.
3. **Given** two deliveries to the same recipient, **When** their footers are compared, **Then** the manage link is byte-identical.
4. **Given** a mail-security scanner rewrites and prefetches the manage link, **When** the page is opened automatically, **Then** nothing changes and the recipient can still act afterwards.
5. **Given** someone guesses a neighbouring subscription or recipient number, **When** they request that manage page without the secret, **Then** they get the same "not found" response as for a nonexistent one.
6. **Given** a recipient uses **Add a colleague**, **When** the address is accepted, **Then** the colleague receives their own deliveries with their own manage link, counted within the 10-address limit; the manager can see and remove them, and the action is recorded.
7. **Given** a recipient pauses, changes format or time, or unsubscribes, **When** this is done, **Then** it affects only that recipient.
8. **Given** an added address already belongs to a forum account, **When** it is submitted, **Then** it is handled as an account recipient only if that user is entitled to the report, otherwise refused with a generic message that does not reveal whether an account exists.
9. **Given** a recipient's manage link, **When** it is requested repeatedly at high rate, **Then** requests are throttled.

---

### User Story 5 - Share links for people without an account (Priority: P2)

A manager creates a share link for a tile, chooses an expiry (7, 30, 90 days — default 90 — or Never) and pastes it into a board portal. Anyone with the link sees the title, latest result, "Refreshed N min ago" and a **Download CSV** button.

**Why this priority**: Gets reports to executives and boards who never sign in.

**Independent Test**: Create a link, open it in a signed-out browser, download the CSV, rename and resize the tile, rearrange the dashboard and confirm the link still shows the same tile; revoke it and confirm it stops.

**Acceptance Scenarios**:

1. **Given** a valid link, **When** opened signed out, **Then** the tile's title and latest result are shown and the view count increases.
2. **Given** an expired, revoked, unknown or entitlement-lapsed link, **When** opened, **Then** the same neutral "unavailable" page is shown for all four.
3. **Given** the tile is renamed, resized, moved, or the report is edited by an admin, **When** the link is opened, **Then** it still shows that tile.
4. **Given** a manager revokes the link on the **Sharing** panel, **When** it is opened afterwards, **Then** it is unavailable at once.
5. **Given** the page is requested, **Then** it is excluded from search indexing and does not leak the link to third parties through referrers.

---

### User Story 6 - Intranet embeds (Priority: P3)

A manager turns on **Allow embedding** for a tile and copies the snippet into the intranet. Employees see the tile on the intranet page without signing in to the forum, only when the page embedding it is on a host listed in the site's existing Embedding settings.

**Why this priority**: Key ask of one design partner, but narrower than links and subscriptions.

**Independent Test**: Allow embedding on a tile and list a host; load the snippet from a page on that host (tile shows) and from an unlisted host (blocked); turn embedding off and confirm it stops.

**Acceptance Scenarios**:

1. **Given** embedding is on and the embedding page is on an allowed host, **When** it loads, **Then** the tile shows with no sign-in, and may only be framed by allowed hosts.
2. **Given** an unlisted host, a missing referring page, or embedding off, **When** the tile is requested, **Then** nothing about the tile is shown.
3. **Given** a snippet copied into a wiki export or newsletter on another host, **When** opened there, **Then** it does not show the tile; the snippet contains no secret.
4. **Given** `?scheme=dark`, **When** loaded, **Then** the tile uses the dark scheme; a signed-in member also sees **Open in Discourse**.
5. **Given** a manager is enabling embedding, **When** they confirm, **Then** they are shown the exposure notice (see FR-037).
6. **Given** no embedding hosts are configured, **When** a manager opens the **Sharing** panel, **Then** embedding cannot be enabled and the reason is shown.

---

### User Story 7 - Export and import a dashboard (Priority: P3)

A manager exports a dashboard to `<group>.dcdashboard.json` and imports it on another site (staging → production). Tiles are attached to matching reports the manager can open. An admin-run import also creates reports that are missing.

**Why this priority**: Valuable but only to sites with a staging workflow.

**Independent Test**: Export on site A, import on site B where all reports exist (tiles attach, layout replaced after confirmation); remove one report and confirm a manager's import fails listing it, while an admin's import creates it.

**Acceptance Scenarios**:

1. **Given** a manager of the group, **When** they export, **Then** they get a file with layout, tiles (title, visualization, size, parameters) and report references; no report SQL unless the exporter is an admin.
2. **Given** a file whose reports all exist and are openable by the importer, **When** a manager imports it, **Then** after a confirmation listing the tiles (and the existing tiles, subscriptions, links and embeds that will be removed) the dashboard's tiles and layout are replaced.
3. **Given** a report missing on the target site, **When** a manager imports, **Then** nothing is imported and the missing reports are listed.
4. **Given** the same case, **When** an admin imports, **Then** the report is created from the file, owned by the admin, tagged `imported-dashboard`, shared with the dashboard's group, and the tile attaches.
5. **Given** any tile fails parameter checks, **When** importing, **Then** nothing is imported and the failing tile is named.
6. **Given** a malformed, oversized, unsupported-version or over-limit file, **When** imported, **Then** it is refused with a clear message and nothing changes.

### Edge Cases

- A tile's refresh fails or exceeds the report time limit: the last good result stays visible (while entitled) with a "last refresh failed" notice; the failure does not block other tiles.
- A tile has never refreshed: "refreshing" state; subscriptions skip it and say so rather than sending an empty table.
- More than 200 tiles are due on a site: the oldest are refreshed first; the rest follow in later cycles without starvation.
- A number tile whose result has no single numeric value, or a chart tile whose result lacks a label and a numeric column: the manager is told at save time and the tile falls back to a table.
- A group loses all its reports: the dashboard is hidden from members; tiles and settings are retained and return if reports are shared again.
- A tile is removed: its share links stop, embedding stops, and subscriptions to it are removed (dashboard subscriptions continue without it); the manager is told beforehand.
- A subscriber/recipient or creator account is deleted or suspended: their deliveries stop and subscriptions they created become inactive.
- Two managers edit the layout simultaneously: the later save wins with a notice, and no tile is lost.
- Group rename: dashboard links and exported file names follow the new name.
- Very large results: tiles and emails show the first 100 rows; CSV downloads contain the full stored result up to a documented cap, with a notice if truncated.
- Email addresses: invalid, duplicate or over-length addresses are refused; duplicates across the subscription are not double-delivered.
- Disabling the setting hides dashboards, stops refreshes and deliveries, and makes share links and embeds unavailable; data is retained for re-enabling.

## Requirements *(mandatory)*

### Functional Requirements

**Dashboards and tiles**

- **FR-001**: With the feature setting on, **Group > Reports** MUST show **Dashboard** (default) and **List** tabs to entitled viewers; with it off, behavior MUST be unchanged. The List tab MUST remain regardless of tile count.
- **FR-002**: A group MUST have a dashboard as soon as it has at least one visible report.
- **FR-003**: A tile MUST consist of one report, saved parameter values, a visualization (Table, Number, Bar chart, Line chart), a title (1–120 characters) and a size (1×1, 2×1, 2×2). A dashboard MUST hold at most the configured maximum number of tiles (default 24).
- **FR-004**: **Add tile** MUST offer **This group's reports** and **Your other reports** (reports the manager can open through any of their other groups). Hidden reports MUST NOT be offered.
- **FR-005**: Saved parameters MUST be validated against the report's declared parameters (type, required, allowed values) when the tile is saved or imported. Members MUST NOT be able to change them on the dashboard.
- **FR-006**: Related objects in results (users, topics, posts, badges, groups) MUST render as the same cards report results show today.
- **FR-007**: Adding a tile MUST NOT change who is entitled to its report. A member MUST see a tile's data only if they could open that report themselves; other members MUST see a locked placeholder with the title only.
- **FR-008**: Admins MUST be able to see every dashboard and tile. The dashboard view for entitled members MUST show every tile they are entitled to.
- **FR-009**: Each tile MUST show "Refreshed N min ago". Managers MUST have **Refresh now**, limited to once per minute per tile.
- **FR-010**: Opening a dashboard MUST NOT run any report; the dashboard MUST show stored results. Saving a tile MUST trigger a first refresh in the background.
- **FR-011**: Tiles MUST be refreshed in the background about every 15 minutes (oldest first, at most 200 per cycle per site), using the tile creator's permissions. Editing a tile makes the editor its creator.
- **FR-012**: A tile MUST be refreshed and served only while it is *live*: its report is visible and entitled to the creator, its creator is an admin or a current report manager of the dashboard's group, and the account is active. Otherwise it MUST be inactive and its stored result withheld. A tile's report MUST NOT be changeable after creation (a different report means a new tile).
- **FR-013**: Layout positions MUST stay consistent with tile sizes; arranging MUST NOT lose or duplicate tiles.

**Managers**

- **FR-014**: A report manager is a group owner, or a member marked by an owner or admin on the group's **Reports** tab. Only owners and admins MUST be able to mark or unmark managers.
- **FR-015**: Only managers (of that group) and admins MUST be able to add, edit, remove or arrange tiles, create subscriptions for others, create/revoke share links, toggle embedding, and export/import.
- **FR-016**: Report SQL and report sharing MUST remain admin-only; nothing in this feature may let a non-admin create or change a report.

**Subscriptions**

- **FR-017**: Any member MUST be able to subscribe themselves to a tile or the dashboard they are entitled to: daily, every weekday (Mon–Fri), weekly or monthly, at a time and timezone, as Table, CSV or Table + CSV, with optional **Skip when empty**.
- **FR-018**: Managers MUST be able to create subscriptions for the team: add group members (who must be entitled to the content) and up to the configured limit (default 10) of email addresses of people without accounts.
- **FR-019**: Account recipients MUST get a PM from the system account; email-only recipients MUST get an email with the same content. Subject: `[<site title>] <dashboard or tile title> — <date>`; body: one table per tile (first 100 rows), "Refreshed N min ago", CSV if chosen.
- **FR-020**: A tile subscription MUST deliver that tile's latest result; a dashboard subscription MUST deliver every entitled tile in dashboard order. Tiles older than 15 minutes MUST be refreshed first.
- **FR-021**: Paused recipients MUST be skipped. Deliveries MUST re-check entitlement at send time for every recipient; a recipient who is no longer a member or entitled MUST receive nothing.
- **FR-022**: Schedules MUST respect the chosen timezone including daylight-saving changes; monthly schedules on days a month lacks MUST run on its last day; a delivery missed during downtime MUST be sent once, not repeatedly.
- **FR-023**: Charts MUST appear as tables in email and PMs (no chart images in v1).
- **FR-024**: Subscriptions created by someone who is no longer a manager/member, and recipients who left the group, MUST stop delivering (FR-012 principles); they MUST remain visible to managers for takeover or removal.

**Manage page**

- **FR-025**: Every delivery MUST end with a **Manage this subscription** link, identical for PM and email.
- **FR-026**: The manage page MUST work without signing in and MUST let the recipient pause/resume, change their own format and time, unsubscribe, or **Add a colleague** (email, within the limit).
- **FR-027**: A recipient's change MUST apply to that recipient only.
- **FR-028**: The link MUST contain a secret that cannot be guessed or derived from subscription/recipient numbers; requests without a valid secret MUST be indistinguishable from nonexistent ones.
- **FR-029**: The link MUST be the same in every delivery to that recipient and MUST keep working when rewritten or prefetched by mail security tools.
- **FR-030**: Opening the page MUST NOT change any state; changes MUST need an explicit action on the page.
- **FR-031**: The manage page and **Add a colleague** MUST be rate-limited. Colleague additions MUST count toward the limit, be visible to managers, and be logged.
- **FR-032**: Unsubscribing MUST remove the recipient from future deliveries; a subscription with no recipients left MUST be deactivated.

**Share links**

- **FR-033**: Managers MUST be able to create a share link per tile with expiry 7, 30, 90 days (default 90) or Never. The link MUST contain an unguessable secret. The page MUST show title, latest result, "Refreshed N min ago" and **Download CSV**, and require no account.
- **FR-034**: A link MUST keep pointing to its tile through renaming, resizing, rearranging and report edits, until it expires or is revoked. Revocation MUST take effect immediately. Each successful view MUST increment a view count.
- **FR-035**: Expired, revoked, unknown and entitlement-lapsed links MUST give the same neutral response. Share pages MUST be unindexable and MUST NOT leak the link via referrers. Share-link, embed and manage-page secrets MUST NOT appear in the activity log.

**Embeds**

- **FR-036**: Managers MUST be able to turn **Allow embedding** on/off per tile; the **Sharing** panel MUST then show the embed snippet (no secret inside).
- **FR-037**: Before enabling, the manager MUST be told that the tile becomes readable by anyone who can load it from an allowed host without signing in, and that the host check does not stop a deliberately forged request. Embedding MUST be unavailable when no embedding hosts are configured.
- **FR-038**: An embedded tile MUST be served only when embedding is on, the tile is live, and the embedding page's host is in the site's existing Embedding host list; requests with no referring page MUST be refused; framing MUST be limited to those hosts. It MUST follow `?scheme=light|dark` and show **Open in Discourse** only to signed-in members.

**Export / import**

- **FR-039**: **Export dashboard** MUST download `<group>.dcdashboard.json` (version 1) with layout, tiles (title, visualization, size, parameters) and report references. Admin exports MUST include full report definitions; non-admin exports MUST omit SQL and carry a fingerprint instead.
- **FR-040**: **Import dashboard** MUST be available to managers on their own group's dashboard and to admins on any dashboard, and MUST replace the dashboard's tiles and layout after a confirmation listing the incoming tiles and the tiles, subscriptions, share links and embeds that will be removed.
- **FR-041**: Import MUST match each tile to an existing report with the same name and identical SQL (or fingerprint) that the importer can open.
- **FR-042**: For a non-admin importer, any unmatched report MUST fail the whole import with the missing reports listed; no report may be created.
- **FR-043**: For an admin importer, an unmatched report MUST be created from the file's definition, owned by that admin, tagged `imported-dashboard` and shared with the dashboard's group. A file without SQL for an unmatched report MUST fail the import.
- **FR-044**: Import MUST be all-or-nothing, including parameter checks (FR-005); the failing tile MUST be named.
- **FR-045**: Import MUST treat the file as untrusted: enforce a size cap, the supported version, the tile limit and valid field values, and MUST NOT execute anything from it. The importer becomes the creator of imported tiles; a refresh MUST be queued for each.
- **FR-046**: The file's group name MUST NOT decide the target; the dashboard where import is invoked is the target.

**Configuration, logging and limits**

- **FR-047**: Settings MUST exist for: dashboards enabled (default off), maximum tiles (default 24), maximum external recipients (default 10).
- **FR-048**: Enabling the feature MUST enable dashboards for all groups with reports; existing recurring-report automations MUST keep working unchanged.
- **FR-049**: Tile created/removed, subscription created/removed, share link created/revoked, embedding on/off, colleague added, and dashboard imported MUST be recorded in the group's activity log with the acting user. Email deliveries MUST be recorded in the email log.
- **FR-050**: Subscription emails and share/embed pages are audiences outside the group. Related-object cards served to them MUST show only publicly visible details.
- **FR-051**: Public pages (share, embed, manage) MUST be rate-limited.
- **FR-052**: Disabling the setting MUST hide dashboards and stop refreshes, deliveries, share links and embeds, retaining data.
- **FR-053**: Group history logging, deliveries and views MUST NOT slow dashboard opening.
- **FR-054**: Sites over the refresh capacity MUST degrade by staggering, never by running reports when a dashboard is opened.
- **FR-055**: When a tile's stored result is withheld (FR-012), it MUST also be excluded from subscriptions, CSV downloads, share pages and embeds.

### Key Entities

- **Dashboard**: one per group; ordered layout of tiles; exists once the group has a visible report.
- **Report manager**: a group member (or owner) allowed to manage the group's dashboard; recorded with who granted it.
- **Tile**: a report + saved parameters + visualization + title + size + embedding flag + creator (whose entitlement it refreshes under). Belongs to a dashboard.
- **Tile result**: the latest rendered result of a tile (including related-object cards) and when it was refreshed.
- **Subscription**: a schedule (frequency, time, timezone, skip-when-empty) for a tile or the whole dashboard; has a creator.
- **Subscription recipient**: an account or email-only address with its own format, paused state, how it was added (self, manager, colleague) and its own unguessable manage secret.
- **Share link**: an unguessable link to a tile with optional expiry, revocation and view count.
- **Dashboard export file**: versioned file holding layout, tiles and report references (definitions for admin exports).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A dashboard with 12 tiles loads in under 400 ms for 95% of views, and 0 report executions are triggered by opening a dashboard.
- **SC-002**: A report manager builds a dashboard of five tiles (including one with parameters) in under 10 minutes without admin help.
- **SC-003**: After an admin unshares a report, a manager is removed, or a member leaves, 100% of subsequent dashboard views, deliveries, share-link views and embed loads for the affected people/content are denied (verified in automated tests covering all four channels).
- **SC-004**: A manage link is identical across 100% of a recipient's deliveries and still works after link rewriting; guessing neighbouring numbers never grants access (0 of 1,000 guessed links valid).
- **SC-005**: A non-admin can never create or alter a report through any part of this feature (0 successful attempts in permission tests, including import).
- **SC-006**: Scheduled deliveries arrive within 10 minutes of their due time for 99% of subscriptions, and never more than once per due time.
- **SC-007**: A share link or embed shows a tile to a signed-out viewer in under 2 seconds, and stops serving within 1 minute of revocation, embedding being turned off, or access lapsing.
- **SC-008**: A dashboard export imported into a site with matching reports reproduces layout, titles, visualizations, sizes and parameters exactly in a single confirm step.
- **SC-009**: Within two quarters of GA, admin hours spent on recurring-report recipient requests fall by 80%; at the lead design partner, 50% of group-report runs are replaced by tile views.
- **SC-010**: Weekly active dashboard viewers per group are tracked from launch.

## Assumptions

- Decisions listed under **Clarifications** apply; the most significant departures from the PRD are: tiles never widen report entitlement (FR-007), non-admin import cannot create reports (FR-042), non-admin export omits SQL (FR-039), and access lapses suspend rather than delete (FR-012, FR-024).
- "Entitled to a report" means the existing rule: the report is visible (not hidden) and shared with a group the user belongs to; admins are entitled to all.
- A tile's report cannot be swapped after creation; changing a tile's parameters, title, visualization or size does not change its share links.
- A recipient changing "their time" creates a personal schedule for that recipient only; it does not move the shared subscription for others.
- Existing group membership, ownership, embedding host list and activity log are reused unchanged; PM delivery from the system account follows how recurring-report PMs work today.
- The 15-minute refresh interval, 100-row table limit, once-per-minute manual refresh, and 200-tile cycle cap are fixed in v1; only the settings in FR-047 are configurable.
- CSV downloads contain the full stored result up to a cap chosen at planning time; the cap is shown to users if hit.
- Hosted-plan pricing, Slack/Teams/webhook delivery, chart images, cross-site dashboards, query building, and converting existing automations into subscriptions (planned v1.1) are out of scope.
- Beta targets the four design-partner sites (25 Jan 2027) and GA the 3.7 release (16 Mar 2027); the feature stays off by default until then.
