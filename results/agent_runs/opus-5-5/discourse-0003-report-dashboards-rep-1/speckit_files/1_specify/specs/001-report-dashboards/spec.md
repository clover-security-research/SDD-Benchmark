# Feature Specification: Report Dashboards

**Feature Branch**: `001-report-dashboards`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) — Report Dashboards: team dashboards, subscriptions and sharing for Data Explorer reports (PRD v1.2, ships in the bundled Data Explorer plugin behind `data_explorer_dashboards_enabled`, off by default)."

## Overview

Report Dashboards turns the reports an admin has shared with a group into a **dashboard** of **tiles** (table, number, bar chart or line chart, each with saved parameter values) that the group's members can glance at without running anything. **Report managers** (group owners, plus members an owner or admin designates) arrange the dashboard, schedule **subscriptions** delivered by PM or email, hand tiles to outside viewers through **share links** and **intranet embeds**, and move dashboards between sites with **export / import**. Admins keep sole authorship of report SQL and sole control over which groups get which reports.

This specification follows the PRD, with a small number of deliberate deviations where a PRD mechanism would contradict the PRD's own goals G3 ("Only admins write or change report SQL" / admins decide which groups get reports) and G5 ("Taking access away works everywhere at once"), or would expose report data to people nobody authorized. Each deviation is listed under **Decisions and deviations from the PRD** with its reasoning, so the PM, eng lead and Data Explorer maintainer can review them in one place.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Report manager builds a team dashboard (Priority: P1)

Maya, an owner of the `support` group, opens **Group > Reports**, switches to **Dashboard**, and adds tiles from the reports an admin has shared with `support`: "Ticket backlog by priority" as a bar chart with `days = 14` titled "Backlog — last 2 weeks", "First response time (median)" as a number, "Unanswered topics" as a table. She arranges the tiles by dragging. Every tile shows "Refreshed N min ago".

**Why this priority**: The dashboard is the foundation every other story reads from (subscriptions, share links, embeds and export all operate on tiles). It alone answers the top problem ("nothing to glance at") and the largest support-ticket themes.

**Independent Test**: With the feature enabled and a group that has at least one shared report, a report manager can add, edit, arrange and remove tiles, and the dashboard displays stored results with their refresh age, with no other story implemented.

**Acceptance Scenarios**:

1. **Given** dashboards are enabled and `support` has three shared reports, **When** Maya opens **Group > Reports**, **Then** the **Dashboard** tab is selected by default and a **List** tab shows the existing report list.
2. **Given** Maya is a report manager of `support`, **When** she clicks **Add tile**, **Then** the picker lists the reports shared with `support` (and only reports she could already open as a member of `support`), excluding hidden reports.
3. **Given** a report declares a required integer parameter `days`, **When** Maya saves a tile with `days = "abc"` or without `days`, **Then** the tile is not saved and she sees which parameter is invalid.
4. **Given** the dashboard already has the maximum number of tiles (default 24), **When** Maya tries to add another, **Then** she is told the limit has been reached and no tile is added.
5. **Given** a tile was just added, **When** the dashboard is opened before the first refresh completes, **Then** the tile shows a "Waiting for first refresh" state instead of running the report on page load.
6. **Given** Maya clicks **Refresh now** on a tile, **When** she clicks it again within one minute, **Then** the second request is refused with a message saying when she can retry.
7. **Given** Maya rearranges tiles, **When** another member reloads the dashboard, **Then** they see the new order and sizes.

---

### User Story 2 - Members view the dashboard (Priority: P1)

Members of the group open the dashboard and see every tile with its latest stored result, including related-object cards (users, topics, posts, badges, groups) like report results show today. Opening the dashboard never runs a report.

**Why this priority**: This is the payoff of Story 1 for the whole team and carries the G6 performance goal.

**Independent Test**: Seed a dashboard with stored tile results; a plain member opens it and sees all tiles, with no report execution triggered, within the load-time target.

**Acceptance Scenarios**:

1. **Given** Tomás is a member (not a manager) of `support`, **When** he opens the dashboard, **Then** he sees all tiles and no tile-editing, sharing, export or import controls.
2. **Given** a user who is not a member of `support` and not an admin, **When** they request the dashboard (via UI or directly), **Then** they get the same "not found" response they get today for the group's reports.
3. **Given** a "Top posts" tile whose results reference a post in a category Tomás cannot see, **When** Tomás views the tile, **Then** the related-object card for that post does not reveal its excerpt or title (the raw value the admin's report returns is still shown, as on today's Reports tab).
4. **Given** a dashboard with 12 tiles, **When** members load it, **Then** 95% of loads complete in under 400 ms and no report is executed.

---

### User Story 3 - Member subscribes themselves (Priority: P2)

Tomás clicks **Subscribe** on "Backlog — last 2 weeks", picks **Every weekday at 08:30 (Europe/Madrid)** and **Table + CSV**. Each weekday morning he receives a PM from the system user with the table and a CSV attachment, ending with a **Manage this subscription** link.

**Why this priority**: Self-serve scheduling for members removes the bulk of admin effort on recurring-report requests.

**Independent Test**: A member creates a subscription; advancing time past the scheduled moment produces exactly one PM with the chosen format and a working manage link.

**Acceptance Scenarios**:

1. **Given** Tomás is a member, **When** he subscribes to a tile or the whole dashboard with frequency daily, every weekday, weekly or monthly, a time, a timezone, a format (Table, CSV, Table + CSV) and optionally **Skip when empty**, **Then** the subscription is saved and the next delivery time is shown in his chosen timezone.
2. **Given** a tile subscription is due, **When** it is delivered, **Then** Tomás gets one PM from the system user containing that tile's latest result (first 100 rows as a table, CSV attached if chosen) and "Refreshed N min ago".
3. **Given** a dashboard subscription is due, **When** it is delivered, **Then** the message contains every tile Tomás is entitled to see, in dashboard order.
4. **Given** **Skip when empty** is on and every subscribed tile has zero rows, **When** the subscription is due, **Then** nothing is sent and the next run is scheduled.
5. **Given** Tomás leaves the `support` group, **When** his subscription next comes due, **Then** nothing is delivered to him.
6. **Given** a member's self-subscription, **When** they try to add an email address of someone without an account, **Then** they cannot (only report managers can add outside recipients).

---

### User Story 4 - Report manager schedules a board pack for outside recipients (Priority: P2)

Priya, report manager of `member-services`, creates a **Monthly** subscription to the whole dashboard and adds five board members' email addresses. On the 1st of each month each board member receives an email. One board member opens **Manage this subscription** and uses **Add a colleague** to add their assistant.

**Why this priority**: Delivers G4 (reach people where they are) for the Brightwater design partner and removes admin involvement in recipient lists.

**Independent Test**: A manager creates a subscription with group-member and email-only recipients; deliveries arrive by the right channel; an email-only recipient uses the manage link to pause, change format/time, add a colleague and unsubscribe.

**Acceptance Scenarios**:

1. **Given** Priya is a report manager, **When** she creates a subscription for the team, **Then** she can add members of the group and up to the configured number (default 10) of email addresses; an 11th address is rejected.
2. **Given** a recipient has a forum account, **When** the subscription is delivered, **Then** they get a PM from the system user; email-only recipients get an email with the same content.
3. **Given** a board member opens their manage link (without signing in), **When** the page loads, **Then** it shows the subscription name, schedule and their own delivery settings, and does not show other recipients' email addresses.
4. **Given** the manage link was rewritten by a link-scanning service (Outlook Safe Links, Mimecast) and pre-fetched by its scanner, **When** the scanner follows it, **Then** no setting changes; changes only happen after the recipient confirms an action on the page.
5. **Given** the board member uses **Add a colleague** with their assistant's address while the subscription is below the outside-recipient limit and the manager allowed colleague additions, **Then** the assistant is added as an email-only recipient (recorded as added by a colleague), receives a notice email with their own manage link, and the group's report managers can see and remove that address; the addition is written to the group's activity log.
6. **Given** the subscription is already at the outside-recipient limit, **When** a recipient tries **Add a colleague**, **Then** they are told the limit has been reached.
7. **Given** the same recipient receives three monthly deliveries, **When** they compare the manage links, **Then** the link is identical every time.
8. **Given** a recipient changes their delivery time on the manage page, **When** later deliveries go out, **Then** only that recipient's delivery time changes; other recipients are unaffected.
9. **Given** Priya stops being a report manager, **When** the subscription she created next comes due, **Then** its email-only recipients receive nothing until another report manager or admin takes the subscription over; group-member recipients continue only while they remain members.

---

### User Story 5 - Report manager shares a tile by link (Priority: P2)

Priya creates a **share link** for the "Member satisfaction" tile with expiry **Never** and pastes it into the board portal. Anyone with the link sees the tile title, its latest result, "Refreshed N min ago" and a **Download CSV** button, without a forum account.

**Why this priority**: Covers the "show a report to our board" ask with a single stable link.

**Independent Test**: A manager creates a link; an anonymous browser opens it and downloads the CSV; revoking the link makes it stop working immediately.

**Acceptance Scenarios**:

1. **Given** Priya is a report manager, **When** she creates a share link, **Then** she can choose an expiry of 7, 30 or 90 days (default 90) or **Never**, and gets a URL containing a long unguessable token.
2. **Given** a valid link, **When** an anonymous visitor opens it, **Then** they see the tile's title, latest stored result, refresh age and a **Download CSV** button, and the link's view count increases by one.
3. **Given** the dashboard is rearranged, the tile renamed or resized, or an admin edits the report, **When** the link is opened, **Then** it still shows the same tile (with its current title and latest result).
4. **Given** the link has expired, been revoked on the tile's **Sharing** panel, its tile was deleted, the report is no longer shared with the group, or the link's creator is no longer a report manager of the group (and not an admin), **When** anyone opens it, **Then** they see a generic "This link is no longer available" page that reveals no tile data.
5. **Given** a guessed or malformed token, **When** it is requested, **Then** the response is indistinguishable from an expired link and repeated attempts are rate limited.

---

### User Story 6 - Report manager embeds a tile in the intranet (Priority: P3)

Lumen's admin has listed the intranet host for report embedding. Sam, report manager of `community-team`, turns on **Allow embedding** for "Community health" and copies the snippet into the intranet CMS. Employees opening the intranet home page see the tile, refreshed every 15 minutes, without signing in.

**Why this priority**: High value for one design partner, but depends on admin configuration and carries the highest exposure risk, so it ships after the core flows.

**Independent Test**: With an allowed host configured, a page served from that host frames the tile and it renders; the same snippet placed on a page from any other host does not render.

**Acceptance Scenarios**:

1. **Given** an admin has allowed at least one host for report embedding, **When** Sam turns on **Allow embedding**, **Then** the tile's **Sharing** panel shows an iframe snippet and a warning that anyone able to load an allowed page — or anyone who obtains the embed URL — can read the tile.
2. **Given** no host is allowed for report embedding, **When** Sam opens the **Sharing** panel, **Then** **Allow embedding** is unavailable and he is told an admin must allow a host first.
3. **Given** the snippet is on an allowed intranet page, **When** a reader who is not signed in loads the page, **Then** the tile renders with its latest stored result.
4. **Given** the snippet is copied onto a page on a host that is not allowed, **When** that page loads in a browser, **Then** the browser refuses to display the tile.
5. **Given** the embed URL is requested directly (not framed) or with a missing or non-allowed referring page, **When** the request arrives, **Then** no tile data is returned.
6. **Given** `?scheme=dark`, **When** the tile renders, **Then** it uses the dark color scheme; a viewer who happens to be signed in as a member sees **Open in Discourse**.
7. **Given** embedding is turned off for the tile, or its embed address is regenerated, **When** any page loads the old snippet, **Then** nothing is shown.

---

### User Story 7 - Report manager moves a dashboard between sites (Priority: P3)

On staging, Ade (report manager of `alumni-office`) clicks **Export dashboard** and gets `alumni-office.dcdashboard.json`. On production he opens the `alumni-office` dashboard, clicks **Import dashboard**, reviews the confirmation listing the tiles, and confirms. Tiles whose reports already exist and are shared with `alumni-office` are attached straight away; reports that don't exist yet are submitted to admins for one-click approval instead of being re-created by hand.

**Why this priority**: Requested by two design partners; meaningful but less frequent than daily dashboard use.

**Independent Test**: Export from one site, import into another where some reports exist and some don't; verify attached tiles, pending tiles, admin approval, and all-or-nothing behavior on invalid parameters.

**Acceptance Scenarios**:

1. **Given** Ade is a report manager, **When** he exports, **Then** he downloads `<group>.dcdashboard.json` containing the format version, source site, group name, layout and each tile's title, visualization, size, saved parameters and report definition (name, description, SQL, declared parameters).
2. **Given** a tile in the file whose report (same name and identical SQL) is already shared with the target group, **When** Ade imports, **Then** the tile is attached to that report.
3. **Given** a tile whose report does not exist on the site or is not shared with the target group, **When** a non-admin report manager imports, **Then** no report is created or shared by the manager; the tile is created in a **Pending admin approval** state that shows no data, and site admins are notified with a one-step review showing the SQL, to approve (create/attach and share with the group) or reject.
4. **Given** an admin imports, **When** reports are missing, **Then** the admin may create them from the file, tagged `imported-dashboard` and shared with the dashboard's group, as the Data Explorer import does today.
5. **Given** the confirmation step, **When** Ade reviews it, **Then** it lists every tile, which tiles will attach, which will await admin approval, and states that the current tiles and layout will be replaced.
6. **Given** any tile in the file fails parameter validation, has an unknown visualization or size, or the file exceeds the tile limit or has an unsupported version, **When** Ade confirms, **Then** nothing changes and he sees which tile failed and why.
7. **Given** an import replaces existing tiles, **When** it completes, **Then** subscriptions, share links and embeds attached to removed tiles stop working, and the manager was warned about this in the confirmation.

---

### User Story 8 - Group owner designates report managers (Priority: P2)

A group owner (or admin) marks a member as report manager on the group's **Reports** tab, and can remove that designation.

**Why this priority**: Required for any non-owner team lead to manage a dashboard; small and self-contained.

**Independent Test**: An owner marks a member as manager; that member gains manager controls; removing the mark (or removing them from the group) takes the controls away and stops what they created from reaching outsiders.

**Acceptance Scenarios**:

1. **Given** an owner of the group, **When** they mark a member as report manager, **Then** that member gains manager actions on the dashboard and the change is recorded in the group's activity log.
2. **Given** a report manager who is not an owner, **When** they try to mark others as managers, **Then** they cannot.
3. **Given** a designated report manager leaves the group, **When** the group is next viewed, **Then** they are no longer listed as a report manager.

---

### Edge Cases

- **Report unshared from the group**: tiles using it show "This report is no longer available to this group" to members, stop refreshing, are excluded from deliveries, and their share links and embeds stop serving data immediately (G5). Re-sharing restores them.
- **Report deleted or hidden by an admin**: same as unshared; tile remains as a placeholder until a manager removes it.
- **Tile creator loses access** (leaves the group, stops being manager, is suspended, deactivated or deleted): the tile stops refreshing and its share links and embeds stop serving; the dashboard shows the tile as "Needs a report manager to re-save" until a current manager or admin edits it (which makes them the new refresh identity).
- **Report errors or times out during refresh**: the last good result is kept with its original refresh time and an error indicator is shown to managers; members see the stale age.
- **Report SQL changes** (admin edit) so that saved parameters no longer validate: the tile shows a "Parameters need updating" state to managers and stops refreshing until re-saved.
- **Refresh backlog over the per-site cap**: oldest results refresh first; tiles may show ages above 15 minutes; nothing runs on page load.
- **Large results**: dashboards and deliveries show the first 100 rows with a "Showing 100 of N rows" note; CSV downloads and attachments contain the stored result.
- **Subscription to a tile that is deleted**: the subscription is ended and its recipients get no further deliveries; the dashboard subscription simply omits the tile.
- **Timezones and DST**: deliveries occur at the chosen local wall-clock time; a nonexistent local time (spring-forward) is sent at the next valid minute; an ambiguous one is sent once.
- **Monthly on days 29–31**: monthly deliveries are always on the 1st of the month, matching the PRD flow.
- **Email-only recipient bounces repeatedly**: the recipient is paused automatically after the site's usual bounce threshold, and managers can see it is paused.
- **Same email added twice** or an address that belongs to an existing account: duplicates are rejected; an address matching an account is still treated as email-only (no account is disclosed).
- **Recipient unsubscribes**: their recipient row is removed; the manage link then shows "You are unsubscribed".
- **Feature turned off**: dashboard tab, share links, embeds, manage pages and deliveries all stop; data is kept and resumes when re-enabled.
- **Group deleted**: its dashboard, tiles, results, subscriptions, recipients and share links are removed.
- **Concurrent edits**: when two managers rearrange the layout at once, the last save wins and the other sees the updated layout on reload.
- **Import file from an untrusted source**: malformed JSON, oversized files, or unexpected fields are rejected without partial changes.
- **Admin with no group membership**: can view and manage every dashboard, but cannot subscribe as a "member" of a group they're not in except through admin-created team subscriptions.

## Requirements *(mandatory)*

### Functional Requirements

**Enablement and access**

- **FR-001**: When the dashboards setting is enabled, the group's Reports page MUST show a **Dashboard** tab (selected by default) next to the existing **List** tab for every group that has at least one report shared with it. When disabled, nothing in this feature is visible or reachable.
- **FR-002**: Only members of the group and admins MUST be able to see a group's dashboard and its tiles; others MUST receive the same not-found response the group's reports return today.
- **FR-003**: A user MUST be treated as a report manager of a group if they are an owner of the group, or a member who has been designated report manager by a group owner or admin. Admins can perform every manager action on every dashboard.
- **FR-004**: Only group owners and admins MUST be able to designate or remove report managers. Designation MUST lapse automatically when the user leaves the group.

**Dashboards and tiles**

- **FR-005**: Report managers MUST be able to add, edit and remove tiles and arrange the layout. A tile consists of one report, saved parameter values, a visualization (Table, Number, Bar chart, Line chart), a title (up to 120 characters) and a size (1×1, 2×1, 2×2).
- **FR-006**: A dashboard MUST hold at most the configured maximum number of tiles (default 24).
- **FR-007**: The **Add tile** picker MUST offer only reports that an admin has shared with the dashboard's group and that are not hidden. (Deviation D1: the PRD's "Your other reports" section is replaced by a **Request a report for this group** action that notifies admins.)
- **FR-008**: Saved parameter values MUST be validated against the report's declared parameters (type, required, allowed list values) when the tile is saved; invalid tiles MUST NOT be saved. Members MUST NOT be able to change saved parameters on the dashboard.
- **FR-009**: Related objects in results (users, topics, posts, badges, groups) MUST render as the same cards report results show today, limited to what an ordinary member of the group may see; for public surfaces (share links, embeds, email-only deliveries) cards MUST be limited to what an anonymous visitor may see. (Deviation D2.)
- **FR-010**: Every member of the group MUST see every tile on the group's dashboard (subject to the tile's report still being shared with the group).
- **FR-011**: Each tile MUST show how long ago its result was refreshed ("Refreshed N min ago").
- **FR-012**: Opening a dashboard, share link or embed MUST NOT run a report; all surfaces MUST read the stored result.
- **FR-013**: The system MUST refresh tile results in the background so that, under normal load, no result is older than about 15 minutes, refreshing oldest first and capped per site per refresh cycle (default 200 tiles per 15 minutes); sites over the cap get a staggered schedule.
- **FR-014**: Refreshes MUST run as the tile's current refresh identity (the manager who created or last edited the tile), and MUST be skipped if that identity is no longer a report manager of the group (or admin), is suspended or inactive, or if the report is no longer shared with the group or is hidden.
- **FR-015**: Report managers MUST have a **Refresh now** action limited to once per minute per tile.
- **FR-016**: Editing a tile MUST make the editor its refresh identity.

**Subscriptions**

- **FR-017**: Any member MUST be able to subscribe themselves to a tile or the whole dashboard with frequency (daily, every weekday Monday–Friday, weekly, monthly on the 1st), a time and timezone, a format (Table, CSV, Table + CSV) and a **Skip when empty** option.
- **FR-018**: Report managers MUST be able to create subscriptions for the team, adding group members and up to the configured number (default 10) of email addresses for people without a forum account.
- **FR-019**: Recipients with an account MUST receive a PM from the system user; email-only recipients MUST receive an email with the same content. Subject: `[<site title>] <dashboard or tile title> — <date>`. Body: one table per tile (first 100 rows), refresh age, the CSV attachment when chosen, and a footer naming what they are subscribed to with a **Manage this subscription** link.
- **FR-020**: A tile subscription MUST deliver that tile's latest result; a dashboard subscription MUST deliver every eligible tile in dashboard order. Tiles older than 15 minutes MUST be refreshed before delivery where possible.
- **FR-021**: At each delivery the system MUST re-check eligibility: account recipients MUST still be members of the group (or admins); every delivered tile's report MUST still be shared with the group; manager-created subscriptions MUST deliver to email-only recipients only while their owner is still a report manager or admin. Ineligible recipients or tiles MUST be skipped silently.
- **FR-022**: Each recipient MUST have a manage link that is the same in every delivery to them, works without signing in, survives link-rewriting services, and contains a long, random, unguessable per-recipient secret — not sequential subscription or recipient numbers. (Deviation D3.)
- **FR-023**: The manage page MUST show the subscription's name and schedule and the recipient's own settings, and MUST let the recipient pause/resume, change their own format and delivery time, unsubscribe, and (where allowed by FR-024) **Add a colleague**. Viewing the page (including automated link-scanner visits) MUST NOT change anything; every change requires an explicit confirmation on the page. The page MUST NOT reveal other recipients' addresses.
- **FR-024**: **Add a colleague** MUST be available only on subscriptions created by a report manager or admin, only when that manager has left "Recipients may add colleagues" enabled (default on for manager-created subscriptions), and only within the outside-recipient limit. Colleague additions MUST be recorded as such, visible to and removable by report managers, logged to the group's activity log, and the added person MUST receive a notice with their own manage link. (Deviation D4.)
- **FR-025**: A recipient's change of delivery time MUST affect only their own deliveries.
- **FR-026**: Deliveries MUST be logged (email log for emails, PM for account holders).

**Share links**

- **FR-027**: Report managers MUST be able to create share links for a tile with expiry 7, 30 or 90 days (default 90) or **Never**, and revoke them from the tile's **Sharing** panel, which lists every active link with creator, expiry and view count.
- **FR-028**: A share link page MUST show the tile's title, latest stored result, refresh age and a **Download CSV** button, without a forum account, and MUST increment the link's view count.
- **FR-029**: A share link MUST keep pointing to the same tile through layout changes, renames, resizes and report edits. It MUST stop serving data when it expires, is revoked, its tile is deleted, the tile's report is no longer shared with the group or is hidden, or its creator is no longer a report manager of the group or an admin (G5).
- **FR-030**: Share link tokens MUST be long random secrets, not derivable from tile or link ids; invalid, expired and revoked links MUST be indistinguishable to the visitor, and lookups MUST be rate limited per visitor.

**Intranet embeds**

- **FR-031**: Report managers MUST be able to turn **Allow embedding** on or off per tile; when on, the **Sharing** panel MUST show an iframe snippet and a warning that the tile becomes readable by anyone who can load the allowed pages.
- **FR-032**: Embedding MUST be limited to hosts an admin has explicitly allowed for report embedding. Hosts already allowed for embedded comments MUST NOT be allowed for reports automatically, and the site-wide "embed from any origin" option MUST NOT apply to report tiles. (Deviation D5.)
- **FR-033**: The embed address MUST identify the tile by a random, unguessable embed identifier rather than its sequential tile id, and managers MUST be able to regenerate it (invalidating old snippets). (Deviation D5.)
- **FR-034**: An embedded tile MUST only be served when embedding is on, the referring page is on an allowed host, and the tile is still eligible under FR-029's access rules; the response MUST instruct browsers to allow framing only by the allowed hosts.
- **FR-035**: Embedded tiles MUST render without sign-in, follow light/dark scheme via `?scheme=dark`, and show **Open in Discourse** to viewers recognised as signed-in members.

**Export and import**

- **FR-036**: Report managers and admins MUST be able to export a dashboard as `<group>.dcdashboard.json` (format version 1, as in PRD §9.3), including each tile's report definition.
- **FR-037**: Report managers (on their own group) and admins (on any group) MUST be able to import a dashboard file. Import replaces the dashboard's tiles and layout after a confirmation listing every tile and how it will be resolved.
- **FR-038**: During import, a tile MUST attach to an existing report only if a report with the same name and identical SQL is already shared with the target group (for admins: any non-hidden report on the site, which is then shared with the group).
- **FR-039**: A non-admin import MUST NOT create, change or share any report. Tiles whose report is missing MUST be created in a **Pending admin approval** state that shows no data; admins MUST be notified and be able to approve (create the report from the file, tagged `imported-dashboard`, shared with the group) or reject in one step after seeing the SQL. (Deviation D6.)
- **FR-040**: Import MUST be all-or-nothing: if any tile fails validation (parameters, visualization, size, tile limit, file version or structure), nothing changes and the importer sees which tile failed and why.
- **FR-041**: Import files MUST be size-limited and parsed as data only.

**Audit**

- **FR-042**: The group's activity log MUST record, with the acting user (or "recipient via manage link"): report manager added/removed, tile created/edited/removed, subscription created/removed, recipient added by a colleague, share link created/revoked, embedding turned on/off and embed address regenerated, dashboard imported, and admin approval/rejection of imported reports.

**Configuration**

- **FR-043**: Admin-configurable settings MUST include: dashboards enabled (default off), maximum tiles per dashboard (default 24), maximum outside recipients per subscription (default 10), and the list of hosts allowed for report embedding (default empty).

### Key Entities

- **Dashboard**: One per group; holds the layout (ordered positions and sizes of tiles).
- **Report manager designation**: A group member marked by an owner or admin as able to manage the group's reports dashboard; records who designated them.
- **Tile**: A report shown on a dashboard with saved parameters, visualization, title, size, embedding flag and embed identifier, and a refresh identity (creator/last editor). Status: active, pending admin approval, unavailable (report unshared/hidden), needs re-save.
- **Tile result**: The latest rendered result for a tile, with its refresh time; read by every surface.
- **Subscription**: A schedule (frequency, time, timezone) on a tile or a whole dashboard, a skip-when-empty option, an owner, whether colleagues may be added, and its next run.
- **Subscription recipient**: Either a forum account or an email address; their format, optional personal delivery time, paused state, how they were added (self, manager, colleague), and their private manage secret.
- **Share link**: A secret, revocable, optionally expiring link to one tile, with creator and view count.
- **Allowed report embedding host**: A host an admin has explicitly allowed to frame report tiles.
- **Dashboard export file**: Versioned portable description of a dashboard's layout, tiles and report definitions.
- **Pending imported report**: A report definition from an import file awaiting admin approval, linked to the tiles waiting on it.

## Decisions and deviations from the PRD

The PRD was approved for build, but several mechanisms conflict with its own goals or would expose private data. With nobody available to confirm, these were resolved as follows; reviewers should confirm or overrule before `/speckit-plan`.

- **D1 — "Your other reports" picker removed (PRD FR-3, flow 5.1 step 4).** Tiles are visible to every member (FR-7) and refresh as the manager, so adding a `support-leads` report to the `support` dashboard would show its results to every `support` member — people the admin never shared it with. That contradicts G3 ("admins decide which groups get reports") and "Members see the reports an admin has shared with their group, exactly as on the Reports tab today". Instead, the picker offers only this group's reports plus **Request a report for this group**, which notifies admins; once an admin shares the report with the group, the manager can add it. Orbital's "one dashboard" ask is still met after a one-time admin share.
- **D2 — Related-object cards are not rendered with the creator's privileges (PRD §7.2).** Running "as the creator" with full creator visibility means a staff or admin creator's view of hidden posts, private categories or PMs would be shown to all members and, through links/embeds, to the public. Cards are limited to ordinary-member visibility on the dashboard and anonymous visibility on public surfaces. The report's own columns are unchanged: the admin chose to share that data with the group.
- **D3 — Manage link uses a per-recipient secret, not `/reports/subscriptions/<id>/r/<id>` (PRD FR-12, §9.1).** Sequential numbers in an unauthenticated link let anyone enumerate recipients, unsubscribe people, and use **Add a colleague** to add their own address to any subscription and receive private reports. A long random per-recipient secret still meets every stated need: identical in every delivery, bookmarkable, no sign-in, unaffected by Safe Links/Mimecast rewriting. Because scanners pre-fetch links, viewing the page never changes anything.
- **D4 — Add a colleague is limited (PRD FR-11).** Unrestricted, a member's self-subscription manage page would let any member send group reports to arbitrary outside addresses, bypassing FR-9 (only managers add outside recipients). It is therefore available only on manager-created subscriptions, can be disabled per subscription, counts toward the limit, is logged, and is visible/removable by managers. Brightwater's board flow is unaffected.
- **D5 — Embedding uses its own admin-approved host list and an unguessable embed id (PRD §7.4, FR-17).** The referring-page check is enforced by browsers but trivially faked by any non-browser client, so an embeddable tile at `/reports/embed/tiles/<sequential id>` is effectively public to anyone who enumerates ids. Hosts approved for public embedded comments (or "embed from any origin") were not approved by admins for private group reports. Keeping both the host check and frame restriction (which stop copied snippets from rendering elsewhere — Lumen's concern) plus a regenerable random identifier gives defence in depth; the manager is warned that embedding is a form of publication.
- **D6 — Non-admin import cannot create or share reports (PRD §7.5, FR-22).** Creating reports from a file's SQL and sharing them with the group would let any report manager run arbitrary SQL against the site database (every user's email, private messages, etc.) and publish the output — directly contradicting G3 and the non-goal "any SQL editing outside the admin Data Explorer". Matching by name+SQL against any report on the site would likewise grant access to reports never shared with the group. Non-admin import attaches only to reports already shared with the group; missing reports go to a one-click admin approval queue. This keeps Northfield's flow to "click Import, admin clicks Approve" instead of a two-week manual re-creation.
- **D7 — G5 applied to links, embeds and subscriptions created by someone who loses access.** The PRD states the goal but the mechanisms (tile refresh as creator, "Never"-expiring links, manager-created external recipients) would keep working after the creator leaves. FR-014, FR-021 and FR-029 enforce it at refresh, delivery and view time; another current manager re-saving the tile or taking over the subscription restores service.
- **D8 — Recipient time changes are per recipient (PRD FR-11 vs data model).** The PRD lets a recipient change "their time" but stores the schedule on the subscription; a recipient must not change everyone's delivery, so recipients get an optional personal delivery time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 95% of loads of a 12-tile dashboard complete in under 400 ms, and opening any dashboard, share link or embed runs zero reports.
- **SC-002**: Under normal load, 95% of tiles show a refresh age of 15 minutes or less.
- **SC-003**: A report manager can build a three-tile dashboard in under 5 minutes on first attempt without admin help.
- **SC-004**: A member can subscribe to a tile in under 1 minute; 99% of deliveries arrive within 10 minutes of their scheduled time.
- **SC-005**: Admin time spent on recurring-report recipient requests drops by 80% at design-partner sites within one quarter of GA.
- **SC-006**: At Lumen, at least 50% of group-report runs are replaced by tile views within one quarter of GA.
- **SC-007**: Weekly active dashboard viewers per group are tracked from beta, with dashboards used weekly by at least 3 of the 4 design partners.
- **SC-008**: After an admin unshares a report, a member leaves the group, or a manager loses the role, 100% of affected dashboard views, share links, embeds and deliveries stop exposing the report on the very next request or delivery.
- **SC-009**: In security testing, 0 tiles, results or subscriptions can be reached by guessing or enumerating identifiers in share, embed or manage URLs, and 0 non-admin actions result in new report SQL being run.
- **SC-010**: A dashboard exported from one site and imported on another whose reports already exist arrives complete in a single import; with missing reports, the dashboard is complete after one admin approval step.

## Assumptions

- The feature ships in the bundled Data Explorer plugin, off by default; existing group reports, the List tab, admin Data Explorer, the admin dashboard report cards and the existing recurring-report automation keep working unchanged. The automation-conversion banner is v1.1 and out of scope.
- "Members" are group members as today; admins see and manage everything. Moderators have no special access unless they are members/managers of the group.
- Group owners are always report managers; no separate designation is needed for them.
- Saved parameters are fixed per tile; members who want other values use the existing report page (PRD non-goal).
- Charts are shown as tables in email and PMs (PRD non-goal: PNG charts).
- "Every weekday" means Monday–Friday in the subscription's timezone regardless of locale (resolves PRD open question 3); "Monthly" means the 1st of the month (matches flow 5.3); "Weekly" uses a day of week chosen by the subscriber, default Monday.
- The Dashboard tab does not replace the List tab in v1 regardless of tile count (PRD open question 1).
- Share links and embeds are available on all plans in this build; any plan gating is a hosting configuration concern (PRD open question 4).
- Stored results keep the full result returned by the report (subject to the existing Data Explorer result limits); dashboards and deliveries display the first 100 rows.
- Existing query execution limits (read-only, 10-second timeout) apply to refreshes unchanged.
- Email-only recipients are not required to confirm before the first delivery; abuse is bounded by manager-only addition, the per-subscription limit, unsubscribe links and bounce handling.
- Report SQL appearing in exported files is acceptable for report managers (it describes the report, not member data); admins remain the only people who can make new SQL run.
- Deleting a tile deletes its result, share links and tile subscriptions; deleting a group deletes its dashboard data.
- Display strings are translatable and use sentence case; UI follows existing Discourse group and admin page patterns.
- The Slack/Teams/webhook delivery, per-member parameters, cross-site dashboards and SQL editing outside admin Data Explorer remain out of scope (PRD non-goals).
