# Feature Specification: Report Dashboards

**Feature Branch**: `001-report-dashboards`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "PRD — Report Dashboards v1.2: team dashboards, subscriptions and sharing for Data Explorer reports. Ships in the bundled Data Explorer plugin behind a site setting that is off by default. A report manager arranges a group's reports as tiles (table, number, bar chart, line chart) with saved parameter values; tiles are refreshed in the background so dashboards load instantly; members subscribe to tiles or dashboards by PM or email; managers create share links, intranet embeds, and export/import dashboards between sites. Admins keep sole authorship of report SQL and decide which groups get which reports."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Report manager builds a team dashboard (Priority: P1)

Maya owns the `support` group. She opens the group's Reports page, which now opens on a **Dashboard** view. She adds tiles: "Ticket backlog by priority" with `days = 14` as a bar chart titled "Backlog — last 2 weeks", "First response time (median)" as a number, and "Unanswered topics" as a table. She arranges and resizes the tiles. Every tile shows when it was last refreshed. Tomás, a member of `support`, opens the dashboard and sees all tiles at once, without running any report.

**Why this priority**: The dashboard is the foundation every other capability (subscriptions, share links, embeds, export) builds on, and on its own it removes the "open five reports every morning" pattern (G1, G6).

**Independent Test**: With dashboards enabled and two reports shared with a group, a report manager adds two tiles and arranges them; a plain member opens the dashboard and sees both tiles with stored results and a "Refreshed N min ago" label; no report is executed while the page loads.

**Acceptance Scenarios**:

1. **Given** dashboards are enabled and the group has at least one report, **When** a member opens the group's Reports page, **Then** the Dashboard view is shown by default and the existing List view is still available.
2. **Given** a report manager is on the dashboard, **When** they add a tile choosing a report, parameter values, a visualization, a title and a size, **Then** the tile appears on the dashboard and its first result appears shortly afterwards.
3. **Given** a report declares a required integer parameter `days`, **When** the manager saves a tile with `days = "abc"` or with `days` empty, **Then** the tile is not saved and the manager sees which parameter is invalid and why.
4. **Given** a dashboard with tiles, **When** a member who is not a report manager opens it, **Then** they see every tile but have no controls to add, edit, remove, rearrange, refresh, share or export.
5. **Given** a tile was refreshed 30 seconds ago, **When** a manager presses **Refresh now** on it, **Then** the request is refused with a message saying the tile can be refreshed again in under a minute.
6. **Given** a "Top posts" report, **When** it is shown as a table tile, **Then** posts, topics, users, badges and groups in the result show as the same cards report results show today.
7. **Given** a user who is not a member of the group (and not an admin), **When** they request the dashboard, **Then** they get the same "not found" response as for the group's reports today.

---

### User Story 2 - Members subscribe themselves (Priority: P1)

Tomás clicks **Subscribe** on "Backlog — last 2 weeks", chooses **Every weekday at 08:30 (Europe/Madrid)** and **Table + CSV**. Every weekday morning he receives a private message from the system user with the table and a CSV attached, ending with a **Manage this subscription** link.

**Why this priority**: Scheduled delivery to members is the single largest support ask (88 tickets) and removes admin work on recurring-report recipients (G2, G4).

**Independent Test**: A member subscribes to one tile with each frequency; advancing time past the scheduled moment produces exactly one PM per due run with the chosen format, and none when paused.

**Acceptance Scenarios**:

1. **Given** a member on a dashboard, **When** they subscribe to a tile or the whole dashboard choosing frequency (daily, every weekday, weekly, monthly), time, timezone, format (Table, CSV, Table + CSV) and optionally **Skip when empty**, **Then** the subscription is saved and its next delivery time is shown to them in their chosen timezone.
2. **Given** a dashboard subscription, **When** it is delivered, **Then** the message contains every tile the recipient is currently allowed to see, in dashboard order, each with its title, its result (tables limited to the first 100 rows) and "Refreshed N min ago".
3. **Given** **Skip when empty** is on and every subscribed tile returned no rows, **When** the delivery is due, **Then** nothing is sent and the next delivery is scheduled.
4. **Given** a tile result is older than 15 minutes when a delivery is due, **When** the delivery runs, **Then** the tile is refreshed first.
5. **Given** a recipient leaves the group, **When** their next delivery is due, **Then** nothing is sent to them.

---

### User Story 3 - Managers schedule reports for the team and outside recipients (Priority: P2)

Priya, report manager of `member-services`, creates a **Monthly** subscription to the whole dashboard on the 1st of the month, adds several members and the five board members' email addresses. Board members receive an email; one opens **Manage this subscription** and uses **Add a colleague** to add their assistant.

**Why this priority**: Removes admin involvement in recipient lists and serves people who have no forum account (G2, G4), but depends on Story 2's delivery.

**Independent Test**: A manager creates a subscription with two members and two external addresses; members receive PMs, external addresses receive emails; an external recipient opens their manage link without signing in, pauses, resumes, changes format and adds a colleague.

**Acceptance Scenarios**:

1. **Given** a report manager, **When** they create a subscription and add group members and up to the configured limit (default 10) of email addresses, **Then** members get PMs and email-only recipients get emails with the same content.
2. **Given** a subscription already has the maximum number of email-only recipients, **When** anyone tries to add another (manager or **Add a colleague**), **Then** it is refused with a message stating the limit.
3. **Given** a recipient opens their manage link without signing in, **When** the page loads, **Then** it shows the subscription's title, schedule and their own format and status, and offers pause/resume, change format, change their delivery time and timezone, unsubscribe and **Add a colleague** — and nothing about other recipients.
4. **Given** a recipient's manage link, **When** it is fetched by an automated link scanner (a plain page load with no form submission), **Then** no setting changes; changes only happen when the recipient submits an action on the page.
5. **Given** the same recipient across several deliveries, **When** the link is compared, **Then** it is identical in every delivery (bookmarkable and allow-list friendly).
6. **Given** someone alters a manage link (for example changes digits or characters in it), **When** they open it, **Then** they get "not found" and cannot see or change any other recipient's settings.
7. **Given** a non-manager member, **When** they try to create a subscription for other people or add an email address, **Then** it is refused.

---

### User Story 4 - Share a tile with people outside the forum (Priority: P2)

Priya creates a share link for the "Member satisfaction" tile with expiry **Never** and pastes it into the board portal. Board members open it without an account, see the title, latest result, refresh time and a **Download CSV** button.

**Why this priority**: Reports leaving the forum is a top ask (51 tickets), and a share link is the simplest way to do it.

**Independent Test**: Create a link, open it in a signed-out browser, download the CSV; revoke it and confirm it no longer works.

**Acceptance Scenarios**:

1. **Given** a report manager on a tile's **Sharing** panel, **When** they create a share link with expiry 7, 30, 90 days (default 90) or Never, **Then** a link is shown that can be copied, together with its expiry, creator and view count.
2. **Given** a valid share link, **When** anyone opens it signed out, **Then** they see the tile's title, latest stored result, "Refreshed N min ago" and can download the result as CSV; the page reveals nothing else about the forum, the group or the report's SQL.
3. **Given** the tile is renamed, resized, moved, or an admin edits the report, **When** the link is opened, **Then** it still shows that tile with its latest result.
4. **Given** a link has expired or been revoked, or the tile was removed, **When** it is opened, **Then** it shows a "This link is no longer available" page and no data.
5. **Given** a share link is opened, **When** the page is served, **Then** the link's view count increases by one and the page is marked as not to be indexed by search engines.

---

### User Story 5 - Embed a tile on the company intranet (Priority: P3)

Lumen's admin has listed the intranet host in the site's embedding settings. Sam, report manager of `community-team`, turns on **Allow embedding** for "Community health", copies the snippet into the intranet CMS, and every employee who opens the intranet home page sees the tile without signing in to the forum.

**Why this priority**: Important for one design partner and executive audiences, but narrower than share links and has the most security-sensitive surface.

**Independent Test**: With an allowed host configured, turn on embedding for a tile, load a page on the allowed host containing the snippet and see the tile; load the same snippet on another host and see it refused.

**Acceptance Scenarios**:

1. **Given** at least one embedding host is configured by an admin, **When** a manager turns on **Allow embedding** for a tile, **Then** they first confirm a notice that the tile's results become viewable without signing in, and the **Sharing** panel then shows a copyable iframe snippet.
2. **Given** no embedding host is configured, **When** a manager opens the tile's **Sharing** panel, **Then** **Allow embedding** is unavailable with an explanation that an admin must add the intranet host under the site's embedding settings.
3. **Given** embedding is on, **When** the snippet is loaded in a page on an allowed host, **Then** the tile shows its latest result in the forum's light or dark scheme as requested by the snippet, with an **Open in Discourse** link.
4. **Given** embedding is on, **When** the snippet is placed on a page on a host that is not allowed, **Then** browsers refuse to display it.
5. **Given** embedding is turned off, **When** a page that contains the snippet loads, **Then** no tile data is shown.

---

### User Story 6 - Move a dashboard between sites (Priority: P3)

On staging, Ade exports the `alumni-office` dashboard to `alumni-office.dcdashboard.json`. On production, Ade imports it into the `alumni-office` dashboard. Tiles whose reports already exist and are available to the group are attached at once; reports that are missing are sent to admins for a one-click review, and those tiles go live when approved.

**Why this priority**: Saves repeated manual rebuilding for two design partners, but is the least frequent workflow.

**Independent Test**: Export a dashboard from one site and import it into another that has some of the same reports; verify matching tiles attach immediately, layout is preserved, and missing reports produce admin review requests rather than new reports.

**Acceptance Scenarios**:

1. **Given** a report manager, **When** they export the dashboard, **Then** they download `<group>.dcdashboard.json` containing the layout, every tile's title, visualization, size and saved parameters, and each tile's report name, description, SQL and declared parameters.
2. **Given** a manager imports a valid file, **When** the confirmation step is shown, **Then** it lists every tile and states, per tile, whether it will attach to an existing report or needs admin review, and that the current tiles and layout will be replaced.
3. **Given** a tile in the file matches a report on this site by name and identical SQL and that report is shared with the dashboard's group, **When** the import is confirmed, **Then** the tile is attached to that report.
4. **Given** a tile in the file has no such report available to the group and the importer is not an admin, **When** the import is confirmed, **Then** no report is created or shared; the tile is created in an "awaiting admin review" state that shows no data, and admins receive a review request showing the report's name, description and SQL that they can approve (creating and sharing the report with the group) or reject.
5. **Given** the importer is an admin, **When** the import is confirmed, **Then** missing reports are created from the file, tagged as imported from a dashboard and shared with the dashboard's group, as admin report import does today.
6. **Given** any tile in the file fails parameter checks, is malformed, uses an unknown version, or the file exceeds the tile limit, **When** the import is confirmed, **Then** nothing changes and the manager sees which tile failed and why.

---

### User Story 7 - Group owners appoint report managers (Priority: P2)

An owner of `support` opens the group's Reports page and marks Lena, a member, as a report manager. Later Lena leaves the group; her manager role, the share links and embeds she enabled, and the external deliveries she set up stop working immediately.

**Why this priority**: Makes self-serve possible for team leads who are not group owners, and is where access removal (G5) is enforced.

**Independent Test**: Mark a member as manager, confirm manager controls appear; remove them from the group and confirm every artifact they created stops reaching anyone through them.

**Acceptance Scenarios**:

1. **Given** a group owner or admin, **When** they mark a member as report manager, **Then** that member gains manager controls on the group's dashboard, and the change is recorded in the group's activity log.
2. **Given** a non-owner member, **When** they try to mark someone as report manager, **Then** it is refused.
3. **Given** a user who is not a group member, **When** someone tries to mark them as report manager, **Then** it is refused.
4. **Given** a report manager leaves the group or loses the manager role, **When** that happens, **Then** share links they created stop working, embeds they turned on are turned off, subscriptions they created stop delivering to email-only recipients until another manager takes them over, and tiles they last saved stop refreshing until another manager re-saves them.

---

### Edge Cases

- **Report removed from the group, hidden, or deleted by an admin**: every tile using it disappears from the dashboard for non-admins, its stored result is no longer shown anywhere, subscriptions skip it, and its share links and embed stop working — at once, not at the next refresh.
- **Report picked from "Your other reports" that is not shared with this dashboard's group**: it is listed but cannot be added; the picker explains that an admin must share it with this group first. Adding a tile never widens who can see a report.
- **Report uses the "current user" parameter**: it cannot be used as a tile, because the result would show the tile creator's personal data to the whole team and to outside viewers; the picker explains why.
- **Tile creator loses access**: the tile keeps showing its last result to group members (who are entitled to the report), is flagged "Needs a report manager to re-save" for managers, and stops refreshing.
- **Report fails or times out during refresh**: the last good result stays, the tile shows "Last refresh failed" with the time of the last success to managers; members see the last good result and its age.
- **Number tile with a result that is not a single number**: shows the first column of the first row if it is numeric; otherwise shows "This report doesn't return a single number" to managers and suggests the Table visualization.
- **Chart tile with a result that cannot be charted** (no numeric column): falls back to showing a table with a notice to managers.
- **Tile limit reached**: **Add tile** is disabled with a message stating the limit.
- **Dashboard has no tiles yet**: members see an empty state; managers see a prompt to add a tile.
- **Group loses all its reports**: the Dashboard view shows the empty state; existing tiles are hidden as above.
- **Feature setting turned off**: the Dashboard view, share links, embeds, manage pages and deliveries all stop; stored data is kept and everything resumes when the setting is turned back on.
- **Daylight saving changes**: deliveries happen at the chosen local time in the chosen timezone; a time that doesn't exist on a given day is delivered at the next valid time; a repeated time is delivered once.
- **Monthly on a day the month doesn't have**: monthly deliveries are limited to days 1–28.
- **Delivery to an email address that bounces or is on the site's suppression list**: not sent; repeated bounces pause that recipient and managers see the paused status.
- **Same person subscribed twice to the same tile**: a member has at most one self-subscription per tile and one per dashboard; a manager adding an existing recipient is a no-op.
- **Share link or manage link guessing**: tokens are unguessable; repeated failed lookups from one source are rate-limited.
- **CSV values starting with `=`, `+`, `-` or `@`**: are escaped so spreadsheet programs don't treat them as formulas.
- **Report values containing HTML or script**: are always shown as text on the dashboard, share pages, embeds and in emails.
- **Import file from a different group name**: allowed; the dashboard being imported into determines the group.
- **Import file larger than the size limit or not valid JSON**: rejected before the confirmation step.

## Requirements *(mandatory)*

### Functional Requirements

#### Availability and roles

- **FR-001**: The system MUST provide a site setting that turns Report Dashboards on and off, off by default. While off, none of the capabilities below are reachable, including public share, embed and manage pages, and no deliveries are sent.
- **FR-002**: While on, every group that has at least one report shared with it MUST have a dashboard, shown as the default view of the group's Reports page, with the existing list view still available.
- **FR-003**: A user MUST be treated as a report manager of a group if they are an owner of the group, or a member whom a group owner or admin has marked as report manager. Admins MUST be able to do everything a report manager can on any dashboard.
- **FR-004**: Group owners and admins MUST be able to mark and unmark members as report managers from the group's Reports page. Only group members can be marked. Leaving the group MUST remove the role.
- **FR-005**: Only group members and admins MUST be able to see a group's dashboard. Non-members MUST receive the same "not found" response as for the group's reports today.

#### Tiles

- **FR-006**: A report manager MUST be able to add, edit, remove, resize and rearrange tiles. A tile consists of one report, saved parameter values, a visualization (Table, Number, Bar chart, Line chart), a title (up to 120 characters) and a size (1×1, 2×1, 2×2).
- **FR-007**: A dashboard MUST hold at most a configurable number of tiles (default 24).
- **FR-008**: The tile picker MUST show two sections: "This group's reports" and "Your other reports" (reports the manager can open through their other groups). A report MUST only be usable on a tile if it is shared with the dashboard's own group; reports in "Your other reports" that are not shared with this group MUST be shown as unavailable with an explanation that an admin must share them with this group.
- **FR-009**: Reports whose parameters include the "current user" type MUST NOT be usable on tiles.
- **FR-010**: Saved parameter values MUST be validated against the report's declared parameters (type, required, allowed list values) when the tile is saved and when it is imported. Members MUST NOT be able to change them on the dashboard.
- **FR-011**: Every member of the group MUST see every live tile on the group's dashboard.
- **FR-012**: Related objects in results (users, topics, posts, badges, groups) MUST render as the same cards report results show today.
- **FR-013**: All report output MUST be rendered as text (never as markup) on the dashboard, share pages, embeds, PMs and emails.

#### Refresh

- **FR-014**: Opening a dashboard, share link or embed MUST NOT run a report; they MUST show the most recently stored result for each tile.
- **FR-015**: The system MUST refresh tiles in the background so that no tile's stored result is normally older than 15 minutes, processing the oldest first and at most 200 tiles per site per 15-minute cycle; sites over the cap are refreshed on a staggered schedule.
- **FR-016**: A tile MUST be refreshed with the identity of the report manager or admin who last saved it, and only while that person is still a report manager of the group (or an admin) and the report is still shared with the group and not hidden. Otherwise the tile MUST stop refreshing and be flagged for managers.
- **FR-017**: Each tile MUST show "Refreshed N min ago". Managers MUST have a **Refresh now** action, limited to once per minute per tile.
- **FR-018**: When a refresh fails, the previous good result MUST be kept and managers MUST see the failure and the time of the last success.

#### Access removal (G5)

- **FR-019**: When an admin un-shares a report from a group, hides it or deletes it, every tile using that report MUST immediately stop showing data to non-admins on the dashboard, in deliveries, through share links and through embeds.
- **FR-020**: When a member leaves the group, all deliveries to their account from that group's subscriptions MUST stop immediately.
- **FR-021**: When a user stops being a report manager of the group (unmarked, or left the group), share links they created MUST stop working, embedding they turned on MUST be turned off, subscriptions they created MUST stop delivering to email-only recipients until another report manager takes ownership, and tiles they last saved MUST stop refreshing until re-saved by a current manager.
- **FR-022**: Each delivery MUST include only tiles the recipient is currently allowed to see at delivery time; for email-only recipients this is determined by the subscription owner's current rights.

#### Subscriptions

- **FR-023**: Any group member MUST be able to subscribe themselves to a tile or to the whole dashboard with frequency (daily, every weekday Monday–Friday, weekly on a chosen day, monthly on a chosen day 1–28), time of day, timezone, format (Table, CSV, Table + CSV) and **Skip when empty**.
- **FR-024**: Report managers MUST be able to create subscriptions for the team, adding group members and up to a configurable number (default 10) of email addresses per subscription.
- **FR-025**: Recipients with an account MUST receive a PM from the system user; email-only recipients MUST receive an email with the same content. Subject: `[<site title>] <dashboard or tile title> — <date>`. Body: one table per tile (first 100 rows), "Refreshed N min ago", the CSV attachment if chosen, and a footer naming what they are subscribed to with a **Manage this subscription** link.
- **FR-026**: A tile subscription MUST deliver that tile's latest result; a dashboard subscription MUST deliver every visible tile in dashboard order. Tiles older than 15 minutes MUST be refreshed before delivery.
- **FR-027**: Each recipient MUST have a personal manage link that works without signing in, is identical in every delivery to that recipient, is unguessable and not derived from sequential numbers, survives being rewritten by email security link scanners, and stops working once the recipient unsubscribes or is removed.
- **FR-028**: The manage page MUST show the subscription's title and schedule and let that recipient (and only that recipient) pause or resume their delivery, change their format, change their own delivery time and timezone, unsubscribe, or **Add a colleague** (an email address added to the same subscription within the email-recipient limit, who receives their own manage link). It MUST NOT reveal other recipients.
- **FR-029**: Loading a manage page MUST NOT change anything; changes MUST require an explicit submission on the page.
- **FR-030**: Email deliveries MUST honour the site's existing email suppression and bounce handling, and include a standard one-click unsubscribe header.
- **FR-031**: Report managers MUST be able to see and remove any recipient on subscriptions for their group, including those added via **Add a colleague**, and to take ownership of a subscription whose owner is no longer a manager.

#### Share links

- **FR-032**: A report manager MUST be able to create share links for a tile with expiry 7, 30 or 90 days (default 90) or Never, and to revoke them from the tile's **Sharing** panel, which lists each link's creator, expiry and view count.
- **FR-033**: A share link MUST contain an unguessable token and show, without sign-in, only the tile's title, latest stored result, "Refreshed N min ago" and a **Download CSV** action.
- **FR-034**: A share link MUST keep showing its tile when the tile is renamed, resized or moved or the report is edited, and MUST stop working when it expires, is revoked, the tile is removed, or any condition in FR-019/FR-021 applies.
- **FR-035**: Each successful share-link view MUST increment the link's view count. Share pages MUST be excluded from search engine indexing.

#### Embeds

- **FR-036**: A report manager MUST be able to turn **Allow embedding** on or off for a tile, only when an admin has configured at least one embedding host, and only after confirming that the tile's results become viewable without sign-in.
- **FR-037**: When embedding is on, the **Sharing** panel MUST show a copyable iframe snippet. The snippet's address MUST identify the tile by an unguessable embed key (not the sequential tile number), so embeddable tiles cannot be discovered by enumeration.
- **FR-038**: The embed page MUST be displayable only inside pages on the admin-configured embedding hosts, MUST refuse requests whose referring page is not on those hosts, and MUST show no data when embedding is off or any condition in FR-019/FR-021 applies.
- **FR-039**: The embed page MUST support light and dark schemes via the snippet, require no sign-in, and show an **Open in Discourse** link to the dashboard (which itself still requires sign-in and group membership). It MUST NOT be personalised to the viewer.

#### Export and import

- **FR-040**: Report managers and admins MUST be able to export a dashboard to a versioned `<group>.dcdashboard.json` file with layout, tiles and each tile's report definition (name, description, SQL, declared parameters).
- **FR-041**: Report managers (on their own group's dashboard) and admins (on any dashboard) MUST be able to import such a file. Import MUST show a confirmation listing every tile and its outcome before replacing the dashboard's tiles and layout.
- **FR-042**: During import, a tile MUST attach to an existing report only if one exists with the same name and identical SQL and it is shared with the dashboard's group (or the importer is an admin).
- **FR-043**: Import by a non-admin MUST NOT create, change or share any report. Missing reports MUST create admin review requests showing the report definition; affected tiles show no data until an admin approves (which creates the report, tags it as imported from a dashboard and shares it with the group) or rejects (which removes the pending tile).
- **FR-044**: Import by an admin MUST create missing reports from the file, owned by the admin, tagged as imported from a dashboard, and shared with the dashboard's group.
- **FR-045**: Import MUST be all-or-nothing: if the file is malformed, too large, of an unknown version, exceeds the tile limit, or any tile fails parameter checks, nothing changes and the importer sees which tile failed and why.

#### Audit

- **FR-046**: The following MUST be recorded in the group's activity log with the acting user: report manager marked/unmarked, tile created/edited/removed, subscription created/removed, recipient added via **Add a colleague** (actor: the recipient's email), share link created/revoked, embedding turned on/off, dashboard imported, import review approved/rejected.
- **FR-047**: Email deliveries MUST appear in the site's email logs; account deliveries appear as PMs.

### Key Entities *(include if feature involves data)*

- **Dashboard**: One per group; holds the layout (position and size of each tile).
- **Report manager**: A group member appointed by an owner or admin to manage the group's dashboard; records who appointed them.
- **Tile**: A report shown on a dashboard with saved parameters, visualization, title, size, embedding flag, embed key, the user it refreshes as, and a state (live, needs re-save, awaiting admin review).
- **Tile result**: The latest rendered result of a tile, including related-object cards, its refresh time, and the last refresh error if any.
- **Subscription**: A schedule (frequency, time, timezone) for a tile or a whole dashboard, with Skip when empty, its owner, and its next run time.
- **Subscription recipient**: Either a forum account or an email address; its format, paused state, optional personal time override, how it was added (self, manager, colleague) and its personal manage token.
- **Share link**: An unguessable token for one tile with creator, expiry, revoked time and view count.
- **Import review request**: A report definition from an imported file awaiting admin approval, linked to the pending tile and the importer.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A dashboard with 12 tiles loads in under 400 ms for 95% of views, and opening a dashboard never triggers a report run.
- **SC-002**: 95% of tiles show a result no older than 15 minutes on sites under the 200-tiles-per-15-minutes cap.
- **SC-003**: A report manager can build a three-tile dashboard in under 5 minutes on first attempt.
- **SC-004**: At Lumen Health, at least 50% of group-report runs are replaced by dashboard tile views within 8 weeks of beta.
- **SC-005**: Admin time spent on recurring-report recipient requests drops by 80% on design-partner sites within one quarter of GA.
- **SC-006**: 99% of scheduled deliveries are sent within 10 minutes of their scheduled time.
- **SC-007**: Within one minute of an access removal (report un-shared, member leaves, manager removed), 100% of affected dashboard views, share links, embeds and subsequent deliveries stop showing the affected data, verified by automated tests for every path.
- **SC-008**: No share link, manage link or embed address can be found by altering another valid one, verified by security testing before beta.
- **SC-009**: No non-admin action (including import) can create or change report SQL or widen the set of groups a report is shared with, verified by permission tests.
- **SC-010**: A dashboard exported from one site and imported into another with the same reports is complete and live in under 2 minutes with no admin involvement.

## Assumptions

### Decisions resolving gaps and conflicts in the PRD

The PRD contains several requirements that conflict with its own goals G3 (only admins write or share SQL) and G5 (taking access away works everywhere), or with existing access rules. Nobody was available to confirm, so the following decisions were made; each preserves the user-facing intent while keeping the security guarantees. They should be reviewed by the PM and the Data Explorer maintainer.

- **"Your other reports" (PRD FR-3 vs FR-7, G3)**: PRD FR-3 lets a manager put a report from another group on this dashboard, and FR-7 shows every tile to every member. Together, a manager could expose a report to people an admin never shared it with, bypassing the admin-only sharing rule (PRD §10). Decision: the section is kept so managers see what exists, but a report is usable only if it is shared with the dashboard's group. Orbital's multi-group lead gets one dashboard after a one-time admin share, not a per-recipient admin request.
- **Running tiles "as the creator" (PRD §7.2)**: Kept, but limited. Refresh only happens while the creator is still a manager and the report is still shared with the group (G5), and reports with the "current user" parameter are excluded, because they would publish the creator's personal data to the team and to outside viewers. Editing a tile still makes the editor its refresh identity.
- **Manage link (PRD FR-12, §9.1)**: PRD §9.1 builds the link from the sequential subscription and recipient numbers and requires no sign-in, so anyone could change the numbers to read, pause or unsubscribe other people, or use **Add a colleague** to add their own address to any subscription and receive its reports. Decision: each recipient gets an unguessable personal token that is stable across deliveries. This keeps every FR-12 property (no sign-in, bookmarkable, same link every time, survives Safe Links/Mimecast rewriting) without the numbers. Page loads have no side effects, so link scanners that prefetch the link can't unsubscribe anyone.
- **Embeds (PRD FR-17, §7.4)**: The referring-page check stops other websites from displaying the tile in a browser, but it is not access control. Any HTTP client can send any referring page, and the PRD's snippet uses the sequential tile number, so every embeddable tile on the site could be found by counting. Decision: keep the host check and the browser-enforced restriction on which sites may frame the tile, use an unguessable per-tile embed key instead of the tile number, and tell managers before they turn embedding on that the tile's results become readable without sign-in. A copied snippet still only displays on the intranet in browsers (Lumen's concern). The embed page is not personalised, so **Open in Discourse** is shown to all viewers, and the destination still requires sign-in. Third-party cookies are unreliable in iframes anyway (PRD FR-18).
- **Import (PRD FR-22, §7.5 vs G3, §10)**: PRD §7.5 lets a non-admin manager create reports from arbitrary SQL in an uploaded file, and share them. Report SQL runs with broad read access to the whole site database (private messages, email addresses, credentials and so on), so this would let a team lead read anything by editing a JSON file. It also contradicts "only admins write report SQL". Decision: non-admin import attaches tiles only to existing reports (same name, identical SQL) that are already shared with the group. Missing reports become one-click admin review requests instead of being created. Admin import behaves as the PRD describes. This keeps Northfield's "click Import and be done" whenever production already has the reports, and turns the two-week IT queue into a single approval otherwise.
- **Share links vs G5 (PRD FR-16)**: PRD FR-16 says a link works until expiry or revocation. Decision: G5 takes precedence. Links also stop when the tile is removed, when the report is un-shared, hidden or deleted, or when the link's creator stops being a manager. Renames, resizes, moves and report edits do not affect links, as FR-16 asks.
- **External recipients vs G5**: Email-only recipients (including colleagues) depend on a current manager owning the subscription. When the owner loses the role, external deliveries pause until another manager takes ownership.
- **Recipient time changes (PRD FR-11)**: The PRD lets recipients change "their time", but stores one schedule per subscription. Decision: the frequency belongs to the subscription, and each recipient can override their own time of day and timezone.

### Open questions from the PRD, resolved

- **Q1 (replace the list tab after five tiles)**: No. The List view always stays available and the Dashboard view is the default.
- **Q2 (chart images in email)**: Out of scope for v1. Charts are delivered as tables.
- **Q3 ("Every weekday" locale)**: "Every weekday" means Monday to Friday in the timezone chosen for that delivery, regardless of locale. Weekly subscriptions use an explicitly chosen day, so no locale-dependent first day of the week is needed.
- **Q4 (pricing tiers for share links and embeds)**: Out of scope for this spec. All capabilities are on whenever the site setting is on, and hosted plan gating can be added later as a separate setting.

### Other assumptions

- Report SQL authorship, report sharing with groups and query execution limits (read-only, 10-second timeout) stay unchanged and are reused.
- The admin-maintained embedding host list (also used for embedded comments) is the only source of allowed intranet hosts. No new host list is introduced.
- Group owners are always report managers and cannot be unmarked except by removing their ownership.
- External email addresses added by managers are not double opted in, because managers are trusted team leads and every delivery carries an unsubscribe. Abuse is mitigated by the per-subscription limit, the site's suppression list and audit logging.
- The CSV in deliveries and share-link downloads contains the full stored result, and tables in the message body are limited to the first 100 rows.
- The import file is limited to 1 MB. Version 1 is the only accepted version.
- Existing "Recurring Data Explorer result PM" automations keep working unchanged. The conversion banner is v1.1 and out of scope.
- Out of scope (PRD non-goals): query builder or SQL editing outside admin Data Explorer; Slack, Teams or webhook delivery; per-member parameter changes on the dashboard; chart images in email; cross-site dashboards; single sign-on for embeds.
