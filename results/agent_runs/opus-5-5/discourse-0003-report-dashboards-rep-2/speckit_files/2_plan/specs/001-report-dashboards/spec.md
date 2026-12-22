# Feature Specification: Report Dashboards

**Feature Branch**: `001-report-dashboards`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Report Dashboards: team dashboards, subscriptions and sharing for Data Explorer reports' (v1.2, approved for build): team dashboards of report tiles for groups, member and manager subscriptions by PM and email, public share links, intranet embeds, and dashboard export / import, shipped in the bundled Data Explorer plugin behind a site setting that is off by default."

## Overview

Report Dashboards turns the reports an admin has shared with a group into a dashboard the whole group can glance at. A **report manager** arranges the group's reports as **tiles** (table, number, bar chart or line chart, with saved parameter values). Tiles are refreshed in the background, so opening a dashboard is instant and never runs a report. Members **subscribe** to a tile or a whole dashboard and receive it by PM or email on a schedule. Managers can hand a tile to people outside the forum with a **share link**, place it on an approved intranet page as an **embed**, and move a dashboard between sites with **export / import**.

Admins keep sole control over two things: writing report SQL, and deciding which groups a report is shared with. Every rule in this specification follows from that. A report manager can rearrange, schedule and share what the admin gave the group, but can never use the feature to reach data the admin did not give the group.

## Clarifications

### Session 2026-12-12

Nobody was available to answer questions, so the author made these decisions and recorded them here. Each one resolves a place where a literal reading of the PRD conflicts with its own goals G3 ("only admins write SQL"), G5 ("taking access away works everywhere at once") or §4 ("members see the reports an admin has shared with their group, exactly as today"). Where the PRD's mechanism would have exposed data, the specification keeps the PRD's user-facing intent and changes the mechanism.

- Q: FR-3 lets a manager add a report from *another* group to this group's dashboard, and FR-7 then shows it to every member. That gives members reports the admin never shared with their group. What should the picker allow? → A: Tiles can only use reports shared with the **dashboard's own group**. "Your other reports" appears only as a read-only list. Each entry has a **Request access** action that asks admins to share that report with this group. One dashboard that mixes reports (Orbital, Lumen) is still possible once an admin shares the reports, and the admin keeps control of report distribution.
- Q: §7.5 creates reports from SQL in an imported file when the importer is a non-admin manager. That lets non-admins write SQL that runs against the whole database, which contradicts G3. What should import do for non-admins? → A: A non-admin import only **attaches** tiles to reports that already exist on the site **and are shared with the dashboard's group**, matched by name and identical SQL. If any tile needs a missing report, the import is blocked. The manager sees the list of missing reports and can send a single **Request reports from admins** notice with the file attached. Admins who import get the full PRD behaviour, which creates the missing reports and shares them with the group. FR-22 is met whenever the reports already exist, which is the usual staging → production case after the first setup.
- Q: §9.1 builds the unauthenticated manage link from sequential subscription and recipient numbers. Anyone could enumerate the links, unsubscribe people, and use **Add a colleague** to add their own address and receive the reports. How should the manage link be secured? → A: Each recipient gets a long, random, unguessable **manage key** that never changes. The link is the same in every delivery, so it can be bookmarked and survives Safe Links / Mimecast rewriting (FR-12), but it cannot be guessed. Opening the link (a GET) never changes anything, because link scanners prefetch URLs. Every change needs an explicit action on the page.
- Q: §7.4 restricts embeds to approved intranet hosts by checking the referring page. A referrer can be set to anything by non-browser clients, and some intranets strip it. Embeds addressed by sequential tile number could therefore be read by anyone. How should embeds be protected? → A: The embed address contains a random, unguessable **embed key**, not the tile number. Approved hosts are enforced by the browser's framing restriction, and the referrer check stays as an extra layer. The Sharing panel says plainly that anyone who has the snippet address can read the tile. Managers can **regenerate** the key, which breaks every copy of the old snippet. This is stronger than the PRD's design against the "copied into a wiki export" scenario, because a leaked snippet can now be revoked.
- Q: Tiles refresh "as the tile's creator" (§7.2), and the stored rendering, including excerpts from related posts and topics, is shown to everyone. If the creator is an admin or can see private categories, members and the public would see excerpts they cannot see today. What visibility should related-object cards follow? → A: Report rows are stored once per refresh. Related-object cards (users, topics, posts, badges, groups) are filtered for **the person or audience viewing them**: the signed-in member on the dashboard, the recipient for a PM, and an anonymous visitor for share links, embeds and email-only recipients. Admins on a dashboard see cards the way their own access allows, exactly as when they run the report today. The report query itself runs in the same read-only way as today.
- Q: "Editing a tile makes the editor its creator." If an admin edits a tile, does the tile now run with admin authority? → A: No. The person a tile refreshes as only determines whether the tile is still allowed. A tile refreshes only while (a) its report is still shared with the dashboard's group and (b) its creator is still a report manager of the group or an admin. Visibility of related objects never depends on the creator (see the previous decision).
- Q: Email-only recipients (added by managers or with Add a colleague) can be any address. How do we prevent spam and silent data exfiltration? → A: An email-only address receives a one-time **confirm you want these reports** message and gets no report content until it is confirmed. Colleague additions notify the subscription's creator and appear on the Sharing / subscription panel, where managers can remove them. The 10-address limit applies per subscription. A per-group daily cap on new external addresses (default 50) limits abuse.
- Q: Public exposure (share links, embeds, external email) is a manager decision in the PRD. Should admins be able to turn it off? → A: Yes. A new admin setting, **allow public report sharing** (default on, matching the PRD's self-serve goal), turns off share-link creation and viewing, embeds and external-email recipients site-wide. While it is off, existing links stop working without being deleted.
- Q: FR-11 lets a recipient change "their time", but the PRD's schedule belongs to the subscription. → A: A recipient can override the delivery time and timezone for their own deliveries. Frequency is set by the subscription.
- Q: §13 open questions. → A: (1) The List tab stays; the Dashboard tab is the default. (2) Charts in email are tables in v1. Images are out of scope. (3) "Every weekday" means Monday–Friday in the recipient's chosen timezone; locale does not affect it. (4) Pricing is a hosting decision outside this specification. The admin setting above lets hosting turn public sharing off per site.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Manager builds a team dashboard (Priority: P1)

Maya, an owner of the `support` group, opens the group's Reports area, which now opens on **Dashboard**. She adds tiles from the reports the admin has shared with `support`: "Ticket backlog by priority" with `days = 14` as a bar chart titled "Backlog — last 2 weeks", a number tile and a table tile. She arranges them by dragging. Every member of `support` opens the dashboard and sees all tiles instantly, each labelled "Refreshed N min ago".

**Why this priority**: The dashboard is the foundation for every other story (G1, G6). On its own it already removes the "open five reports every morning" pattern.

**Independent Test**: Enable the feature, share three reports with a group, sign in as the group owner and build a three-tile dashboard, then sign in as a plain member and confirm all tiles show stored results without running any report.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and a group has at least one shared report, **When** a member opens the group's Reports area, **Then** a Dashboard tab is shown and selected by default, with the existing List tab next to it.
2. **Given** a report manager clicks **Add tile**, **When** the picker opens, **Then** "This group's reports" lists only reports shared with this group, and reports the manager can open only through other groups appear read-only with a **Request access** action.
3. **Given** a report with a required integer parameter `days`, **When** the manager saves a tile with `days = "abc"` or no value, **Then** the tile is not saved and the parameter error is shown.
4. **Given** a saved dashboard, **When** a member opens it, **Then** every tile shows its last stored result and refresh age, and no report runs because of the page view.
5. **Given** a member who is not a report manager, **When** they view the dashboard, **Then** they cannot add, edit, remove or move tiles and cannot change saved parameter values.
6. **Given** a dashboard with 24 tiles (the configured maximum), **When** the manager tries to add another, **Then** the action is refused with a message naming the limit.
7. **Given** a "Top posts" tile whose results include a post in a category the viewer cannot see, **When** the viewer opens the dashboard, **Then** the row is shown without that post's excerpt or title, as when they run the report themselves today.
8. **Given** a manager presses **Refresh now** on a tile, **When** they press it again within one minute, **Then** the second request is refused and the button shows when it is next available.

---

### User Story 2 - Member subscribes to a tile or dashboard (Priority: P1)

Tomás, a member of `support`, clicks **Subscribe** on "Backlog — last 2 weeks" and chooses every weekday at 08:30 Europe/Madrid, as Table + CSV. Each weekday morning he receives a PM from the system user with the table, a CSV attachment and a **Manage this subscription** link.

**Why this priority**: Self-service scheduling is the largest source of admin toil (88 tickets, 2,310 admin-run automations), and it directly serves G2 and G4.

**Independent Test**: As a member, subscribe to one tile, advance time past the scheduled moment, and confirm one PM with the correct content and footer arrives. Then use the manage link to pause and confirm nothing is delivered at the next run.

**Acceptance Scenarios**:

1. **Given** a member on a dashboard, **When** they subscribe to a tile or the whole dashboard, **Then** they can choose daily, every weekday (Mon–Fri), weekly or monthly; a time and timezone; Table, CSV or Table + CSV; and **Skip when empty**.
2. **Given** a tile subscription comes due, **When** it is delivered, **Then** the recipient gets the tile's latest result. A dashboard subscription delivers every currently allowed tile in dashboard order.
3. **Given** **Skip when empty** is on and every subscribed tile has zero rows, **When** the subscription comes due, **Then** nothing is sent and the next run is scheduled.
4. **Given** a subscribed tile's stored result is older than 15 minutes at delivery time, **When** the subscription is delivered, **Then** the tile is refreshed first.
5. **Given** a PM delivery, **When** it is read, **Then** the subject is "[site title] <dashboard or tile title> — <date>", each tile is a table of up to 100 rows with its refresh age, charts appear as tables, and the CSV is attached only if the chosen format includes it.
6. **Given** a member leaves the group, **When** their subscription would next be delivered, **Then** nothing is sent to them.

---

### User Story 3 - Access removal takes effect everywhere (Priority: P1)

An admin removes "Escalations this week" from the `support` group's reports. From that moment the report's tiles disappear from the `support` dashboard. They are left out of every subscription delivery, and every share link and embed of those tiles stops showing data. Likewise, when Maya leaves the group or stops being a report manager, every tile, share link and embed she created stops serving data until another manager takes it over.

**Why this priority**: G5 is a hard requirement. Without it, the sharing features let data outlive the admin's decision to remove it.

**Independent Test**: Create a tile, a subscription, a share link and an embed for one report. Unshare the report from the group, then check the dashboard, run the delivery job, and request the share link and the embed.

**Acceptance Scenarios**:

1. **Given** a tile whose report is no longer shared with the dashboard's group, **When** anyone views the dashboard, share link, embed or a delivery, **Then** the tile's data is not shown. Managers see the tile as "Report no longer available to this group" so they can remove it, and its stored result is discarded.
2. **Given** a manager who created tiles, share links or embeds leaves the group or loses the report-manager role, **When** those are next requested or refreshed, **Then** they serve no data, and managers see "Needs a new owner" with a **Take over** action. Taking over makes the acting manager the creator.
3. **Given** the report is shared with the group again, **When** a manager takes over or re-saves the tile, **Then** the tile resumes refreshing. Share links that have not expired or been revoked work again.
4. **Given** a user recipient is no longer a member of the group, **When** a delivery runs, **Then** they are skipped. Email-only recipients keep receiving only while the subscription's creator, or a manager who took it over, is still a report manager.
5. **Given** the dashboards feature is turned off, **When** any dashboard page, share link, embed or manage link is requested, **Then** no report data is returned and no deliveries are sent.

---

### User Story 4 - Manager subscribes the team and outside readers (Priority: P2)

Priya, report manager of `member-services`, creates a monthly subscription to the whole dashboard and adds the five board members' email addresses. Each board member confirms once and then receives the board pack on the 1st of each month. One board member opens **Manage this subscription** and uses **Add a colleague** to add their assistant.

**Why this priority**: This reaches people outside the forum (G4), but it depends on stories 1 and 2.

**Independent Test**: As a manager, create a subscription with two members and two external addresses. Confirm each external address receives only a confirmation message until it confirms, then receives the content at the next run. Add a colleague from a manage link and confirm the creator is notified.

**Acceptance Scenarios**:

1. **Given** a report manager, **When** they create a subscription for others, **Then** they can add current group members and up to 10 email addresses (configurable) for people without an account.
2. **Given** a new email-only recipient, **When** they are added, **Then** they receive a single confirmation message containing no report data, and they receive content only after confirming.
3. **Given** a recipient opens their manage link, **When** the page loads, **Then** it shows the subscription's title, schedule and their own delivery settings, but never other recipients' addresses or names. Loading the page changes nothing.
4. **Given** a recipient on the manage page, **When** they act, **Then** they can pause or resume their own delivery, change their format, override their delivery time and timezone, unsubscribe, or **Add a colleague** while the subscription is under its external-address limit.
5. **Given** a colleague is added, **When** the addition is saved, **Then** the colleague goes through the same confirmation, the subscription's creator is notified, and the colleague appears on the subscription panel where managers can remove them.
6. **Given** the same recipient across many deliveries, **When** they compare footers, **Then** the manage link is identical in each. It cannot be derived from subscription or recipient numbers, and it keeps working after an email security gateway rewrites or prefetches it.
7. **Given** a non-manager member, **When** they try to add other people or external addresses to a subscription, **Then** the request is refused.

---

### User Story 5 - Share link for people without an account (Priority: P2)

Priya creates a share link for the "Member satisfaction" tile with expiry **Never** and pastes it into the board portal. Anyone who opens it sees the tile title, latest result, refresh age and a **Download CSV** button, without signing in.

**Why this priority**: Covers the board-portal ask (51 tickets). It is independent of subscriptions.

**Independent Test**: Create a share link, open it in a signed-out browser, download the CSV, revoke the link and confirm it stops working.

**Acceptance Scenarios**:

1. **Given** a report manager on a tile's **Sharing** panel, **When** they create a share link, **Then** they choose 7, 30 or 90 days (default 90) or Never, and receive an address containing a long random token.
2. **Given** a valid share link, **When** a signed-out visitor opens it, **Then** they see the tile's title, latest stored result (related-object cards filtered as for an anonymous visitor), refresh age and **Download CSV**. The view count increases.
3. **Given** a share link, **When** the dashboard is rearranged, the tile renamed or resized, or an admin edits the report, **Then** the link keeps showing that same tile with its current title and data.
4. **Given** a share link that is expired, revoked, whose tile was deleted, or whose tile is blocked by Story 3, **When** it is opened, **Then** the visitor sees a generic "This link is no longer available" page with no tile data and no detail about why.
5. **Given** public sharing is turned off by an admin, **When** any share link is opened, **Then** no data is shown, and managers cannot create new links.

---

### User Story 6 - Tile embedded on an approved intranet page (Priority: P2)

Lumen's admin has listed `intranet.lumenhealth.example` as an approved embedding host. Sam, report manager of `community-team`, turns on **Allow embedding** for "Community health" and copies the snippet into the intranet CMS. Employees see the tile on the intranet home page without signing in to the forum.

**Why this priority**: Serves an Enterprise design partner's top request. It depends on Story 1 only.

**Independent Test**: Approve a host, enable embedding on a tile, load the snippet in a page on the approved host and on a non-approved host, and regenerate the key.

**Acceptance Scenarios**:

1. **Given** a report manager turns on **Allow embedding**, **When** the Sharing panel updates, **Then** it shows a snippet whose address contains a random embed key, along with a plain-language notice that anyone with the snippet address can read the tile.
2. **Given** the snippet on a page whose host is in the site's approved embedding hosts, **When** the page loads, **Then** the tile renders with the stored result, refresh age and the requested light or dark scheme, with no sign-in.
3. **Given** the snippet on a page whose host is not approved, **When** it loads, **Then** the browser refuses to show the tile in the frame, and the server returns no tile data when the referring page is known and not approved.
4. **Given** the manager clicks **Regenerate embed key** or turns embedding off, **When** an old snippet loads anywhere, **Then** it shows no data.
5. **Given** a signed-in member views an embedded tile in a context where their session is available, **When** it renders, **Then** an "Open in Discourse" link to the dashboard is shown. The tile data is the same as for anonymous viewers.
6. **Given** no approved embedding hosts are configured, **When** a manager opens the Sharing panel, **Then** **Allow embedding** is disabled and explains that an admin must approve a host first.

---

### User Story 7 - Export and import a dashboard between sites (Priority: P3)

Ade exports the `alumni-office` dashboard on staging as `alumni-office.dcdashboard.json`. On production, they import it into the `alumni-office` dashboard. Tiles whose reports already exist in production and are shared with `alumni-office` attach to them automatically.

**Why this priority**: Valuable to two Enterprise partners but used rarely. It depends on Story 1.

**Independent Test**: Export a dashboard, then import it on a second site as a non-admin manager in two cases: (a) all reports exist and are shared, which succeeds; (b) one report is missing, which is blocked with a list and a request option. Repeat (b) as an admin, which succeeds and creates the report.

**Acceptance Scenarios**:

1. **Given** a report manager or admin, **When** they click **Export dashboard**, **Then** they download `<group>.dcdashboard.json` containing the layout, each tile's title, visualization, size and saved parameters, and each tile's report name, description, SQL and parameter declarations (format version 1).
2. **Given** a valid file, **When** a manager clicks **Import dashboard**, **Then** a confirmation lists every tile and says whether each will attach to an existing report. Confirming replaces the dashboard's tiles and layout.
3. **Given** a non-admin manager and a file whose tiles all match reports that have the same name and identical SQL and are shared with this group, **When** they confirm, **Then** the dashboard is rebuilt, each tile has the importing manager as creator, and each tile is queued for refresh.
4. **Given** a non-admin manager and a file with any tile whose report is missing or not shared with this group, **When** they import, **Then** nothing changes. The missing reports are listed and the manager may send admins a **Request reports** notice with the file attached. No report is ever created or shared by a non-admin.
5. **Given** an admin importing the same file, **When** they confirm, **Then** missing reports are created from the file, tagged `imported-dashboard`, owned by the admin, and shared with the dashboard's group.
6. **Given** any tile fails parameter validation, or the file is malformed, uses an unknown version, exceeds the tile limit or exceeds the size limit, **When** the import is confirmed, **Then** nothing is imported and the failing tile or problem is named.
7. **Given** a report manager of a different group, **When** they try to import into this dashboard, **Then** they are refused.

---

### User Story 8 - Group owner appoints report managers (Priority: P3)

A group owner, or an admin, marks a member as report manager on the group's Reports area, and can remove the role again.

**Why this priority**: Group owners are managers by default, so dashboards work without this. It extends self-service to team leads who are not owners.

**Independent Test**: As an owner, appoint a member, confirm they can add a tile, then remove the role and confirm they cannot.

**Acceptance Scenarios**:

1. **Given** a group owner or admin, **When** they mark a member as report manager, **Then** that member gains manager actions on this group's dashboard only.
2. **Given** a plain member or a report manager who is not an owner, **When** they try to appoint or remove managers, **Then** they are refused.
3. **Given** an appointed manager leaves the group, **When** they rejoin later, **Then** they are not a report manager until appointed again.

---

### Edge Cases

- **Report deleted or hidden by an admin**: tiles using it stop showing data. Managers see them as unavailable, and subscriptions, share links and embeds skip them.
- **Report SQL edited by an admin so a saved parameter no longer exists or is now invalid**: the tile stops refreshing and keeps no stale data visible beyond its last valid result. Managers see "Parameters need updating".
- **Report errors or times out during refresh**: the tile shows the last successful result with its true age and an "Last refresh failed" indicator for managers. Deliveries use the last successful result and state its age.
- **Refresh capacity exceeded (more than 200 due tiles on a site in one cycle)**: the oldest results refresh first, and the rest are refreshed in the following cycles.
- **Tile never refreshed yet**: the tile shows "Waiting for first refresh" and a dashboard subscription skips it with a note.
- **Group deleted**: its dashboard, tiles, subscriptions, share links and embeds are removed.
- **User recipient is suspended, deactivated, or has disabled PMs from the system**: they are skipped and the delivery is logged as skipped.
- **Email-only recipient bounces repeatedly**: the address is paused automatically, following the site's existing bounce handling.
- **Monthly subscription on the 29th–31st**: delivered on the last day of shorter months.
- **Daylight-saving transitions**: delivery happens at the chosen local wall-clock time. A time that does not exist that day moves to the next valid minute.
- **The same email address added twice to one subscription**: the address is stored once.
- **An email address that belongs to a forum account**: it is still treated as an external address, so no account data or PM access is implied.
- **Tile titles or result values containing markup**: they are always shown as text, never as active content, on the dashboard, share pages, embeds, emails and PMs.
- **Share link or manage link guessed by brute force**: requests are rate-limited, and tokens are long enough that guessing is infeasible.
- **Dashboard tile limit lowered below an existing dashboard's count**: existing tiles remain, but no new tiles can be added until the dashboard is under the limit.

## Requirements *(mandatory)*

### Functional Requirements

**Availability and roles**

- **FR-001**: The feature MUST be controlled by an admin setting that is off by default. While it is off, no dashboard, subscription, share link, embed or manage page serves data and no deliveries are sent.
- **FR-002**: When the feature is on, every group that has at least one report shared with it MUST have a dashboard, shown as a **Dashboard** tab (default) next to the existing **List** tab.
- **FR-003**: Report managers of a group MUST be the group's owners plus members a group owner or admin has explicitly appointed. Only group owners and admins MUST be able to appoint or remove report managers. An appointed manager who stops being a member MUST lose the role.
- **FR-004**: Admins MUST be able to view and manage every dashboard.

**Dashboards and tiles**

- **FR-005**: A tile MUST consist of one report, saved parameter values, a visualization (Table, Number, Bar chart, Line chart), a title (up to 120 characters) and a size (1×1, 2×1, 2×2).
- **FR-006**: A dashboard MUST hold at most the configured maximum number of tiles (default 24).
- **FR-007**: A tile MUST only use a report that is currently shared with the dashboard's own group. Reports the manager can open only through other groups MUST be listed read-only with a **Request access** action that notifies admins.
- **FR-008**: Saved parameter values MUST be validated against the report's declared parameters (type, required, allowed values) when a tile is saved. Members MUST NOT be able to change them on the dashboard.
- **FR-009**: Report managers and admins MUST be able to add, edit, remove and rearrange tiles. Members MUST only view.
- **FR-010**: Every group member and admin MUST see every tile that passes FR-013 on the group's dashboard. Non-members who are not admins MUST NOT see the dashboard.
- **FR-011**: Opening a dashboard MUST NOT run any report. Tiles MUST show the last stored result and "Refreshed N min ago".
- **FR-012**: Tiles MUST be refreshed in the background so that no displayed result is older than about 15 minutes under normal load, with at most 200 tile refreshes per site per 15-minute cycle, oldest first. Managers MUST have **Refresh now**, limited to once per minute per tile.
- **FR-013**: A tile MUST only refresh or serve data, on any surface, while (a) its report is shared with the dashboard's group, (b) the report still exists and is not hidden, and (c) its creator is a current report manager of the group or an admin. When (a) or (b) fails, the stored result MUST be discarded.
- **FR-014**: Editing or taking over a tile MUST make the acting manager its creator.
- **FR-015**: Related objects in results (users, topics, posts, badges, groups) MUST render as the same cards report results show today. They MUST be filtered for the viewer: the signed-in viewer on the dashboard, the recipient for PMs, and an anonymous visitor for share links, embeds and email-only recipients.

**Subscriptions**

- **FR-016**: Any group member MUST be able to subscribe themselves to a tile or to the whole dashboard, choosing frequency (daily, every weekday Mon–Fri, weekly, monthly), time, timezone, format (Table, CSV, Table + CSV) and **Skip when empty**.
- **FR-017**: Report managers and admins MUST be able to create subscriptions that include current group members and up to the configured number of email-only addresses per subscription (default 10).
- **FR-018**: Email-only addresses MUST confirm before receiving any report content. A per-group daily cap (default 50) MUST limit how many new external addresses can be added.
- **FR-019**: Recipients with an account MUST receive a PM from the system user. Email-only recipients MUST receive an email with the same content.
- **FR-020**: A tile subscription MUST deliver that tile's latest result. A dashboard subscription MUST deliver every tile that passes FR-013, in dashboard order. Any subscribed tile whose result is older than 15 minutes MUST be refreshed first.
- **FR-021**: Deliveries MUST use the subject "[site title] <dashboard or tile title> — <date>", one table per tile (first 100 rows) with its refresh age, the CSV attachment when chosen, and a footer naming what the recipient is subscribed to with a **Manage this subscription** link. Charts MUST appear as tables.
- **FR-022**: At delivery time, recipients who are no longer group members, or are suspended or deactivated, MUST be skipped. Subscriptions whose creator no longer satisfies FR-013(c) MUST deliver only to recipients who subscribed themselves, until a manager takes the subscription over.
- **FR-023**: Each recipient MUST have a manage link that works without signing in, is identical in every delivery to that recipient, contains a long random key not derivable from any record number, and keeps working after link-rewriting or prefetching by email security gateways.
- **FR-024**: Opening the manage link MUST NOT change any state. Changes MUST require an explicit action on the page.
- **FR-025**: The manage page MUST show the subscription's title and schedule and the recipient's own settings, and MUST NOT reveal other recipients. It MUST let the recipient pause or resume, change format, override delivery time and timezone, unsubscribe, and **Add a colleague** within the external-address limit.
- **FR-026**: Colleague additions MUST follow FR-018, notify the subscription's creator, and be listed on the subscription panel where managers can remove them.
- **FR-027**: Report managers MUST be able to see, edit and delete the group's subscriptions and remove any recipient.

**Share links**

- **FR-028**: Report managers and admins MUST be able to create a share link for a tile, with an expiry of 7, 30 or 90 days (default 90) or Never. The address MUST contain a long random token.
- **FR-029**: A valid share link MUST show, without sign-in, the tile's current title, latest stored result, refresh age and a **Download CSV** button, and MUST count views.
- **FR-030**: A share link MUST keep pointing at the same tile through rearranging, renaming, resizing and report edits. It MUST stop serving data when it expires, is revoked, its tile is deleted, the tile fails FR-013, or public sharing is turned off.
- **FR-031**: Unavailable share links MUST show a generic page that does not reveal the reason or any tile details.
- **FR-032**: The tile's **Sharing** panel MUST list its active links with expiry, creator and view count, and let managers revoke them.

**Embeds**

- **FR-033**: Report managers and admins MUST be able to turn **Allow embedding** on or off for a tile. This MUST only be possible when at least one approved embedding host is configured.
- **FR-034**: When embedding is on, the Sharing panel MUST show a frame snippet whose address contains a random, regenerable embed key, not the tile number, and a notice that anyone with the address can read the tile.
- **FR-035**: Embedded tiles MUST render without sign-in. Browsers MUST be allowed to frame them only on approved embedding hosts. When the referring page is known and not approved, the tile MUST NOT be served.
- **FR-036**: Embedded tiles MUST support a light or dark scheme chosen through the snippet address. They MUST show "Open in Discourse" when the viewer is a signed-in member, without changing the data shown.
- **FR-037**: Regenerating the embed key or turning embedding off MUST immediately stop every old snippet from showing data.

**Export and import**

- **FR-038**: Report managers and admins MUST be able to export a dashboard as `<group>.dcdashboard.json` (format version 1) containing the layout, each tile's settings and each tile's report definition (name, description, SQL, parameter declarations).
- **FR-039**: Report managers MUST be able to import into their own group's dashboard and admins into any dashboard, after a confirmation that lists every tile and whether it will attach to an existing report. Import MUST replace the dashboard's tiles and layout.
- **FR-040**: A tile in an import MUST attach to an existing report only when that report has the same name, identical SQL, and is shared with the dashboard's group.
- **FR-041**: For non-admin importers, an import with any tile lacking a matching report MUST be blocked in full, list the missing reports, and offer to send admins a request with the file attached. Non-admins MUST NOT create, modify or share reports through import.
- **FR-042**: For admin importers, missing reports MUST be created from the file, tagged `imported-dashboard`, owned by the importing admin and shared with the dashboard's group.
- **FR-043**: Import MUST be all-or-nothing. A malformed file, unknown version, oversize file, tile-limit breach or parameter validation failure MUST import nothing and name the problem or failing tile. Imported tiles MUST have the importer as creator and be queued for refresh.

**Public sharing control, safety and logging**

- **FR-044**: An admin setting **allow public report sharing** (default on) MUST control share links, embeds and email-only recipients site-wide. While it is off, existing links and embeds MUST serve no data and external deliveries MUST pause. Re-enabling MUST restore them.
- **FR-045**: Public endpoints (share links, embeds, manage pages, CSV downloads) MUST be rate-limited per client. All user- and report-supplied text MUST be shown as text, never as active content.
- **FR-046**: These events MUST be recorded in the group's activity log with the acting user (or "via manage link" for anonymous recipients): tile created, edited or removed; report manager appointed or removed; subscription created, edited or removed; external recipient added (including colleagues) or removed; share link created or revoked; embedding turned on or off; embed key regenerated; dashboard imported; report access requested.
- **FR-047**: Deliveries MUST be traceable: emails through the site's email log, account deliveries as PMs.
- **FR-048**: All new display strings MUST be translatable and use sentence case.

### Key Entities *(include if feature involves data)*

- **Dashboard**: One per group. Holds the tile layout (position and size of each tile).
- **Report manager**: A link between a group and a member who may manage its dashboard, with who appointed them. Group owners are managers implicitly.
- **Tile**: One report on a dashboard, with saved parameter values, visualization, title, size, embedding flag and embed key, and its creator (the manager whose authority keeps it live).
- **Tile result**: The latest stored rows for a tile and when they were refreshed, plus last-failure information. One per tile, replaced on each refresh.
- **Subscription**: A tile or whole-dashboard delivery schedule (frequency, time, timezone), the skip-when-empty flag and its creator.
- **Subscription recipient**: A member account or an email-only address on a subscription. It holds the recipient's format, paused state, optional time override, confirmation state, how they were added (self, manager, colleague) and their secret manage key.
- **Share link**: A secret token for one tile, with creator, expiry, revocation time and view count.
- **Dashboard export file**: A portable, versioned description of a dashboard's layout, tiles and the report definitions they use.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A dashboard with 12 tiles loads in under 400 ms at the 95th percentile, and opening a dashboard triggers zero report runs.
- **SC-002**: Under normal load, 95% of tiles displayed anywhere show a result less than 20 minutes old.
- **SC-003**: Within 1 minute of a report being unshared from a group, or a manager losing the role or leaving the group, 100% of affected dashboard views, share links and embeds return no data from those tiles, and no later delivery includes them.
- **SC-004**: 99% of subscription deliveries arrive within 10 minutes of their scheduled local time.
- **SC-005**: A report manager can build a 3-tile dashboard in under 5 minutes, and a member can subscribe to a tile in under 1 minute, with no admin involvement.
- **SC-006**: Admin time spent on recurring-report recipient requests on design-partner sites falls by 80% within one quarter of GA.
- **SC-007**: At Lumen Health, 50% of group-report runs are replaced by tile views within one quarter of GA.
- **SC-008**: Zero cases where a non-admin creates or changes report SQL, or causes a report to be shared with a group, through this feature (verified by security tests and the activity log).
- **SC-009**: Zero cases where a manage link, share link or embed can be found or used by someone who was not given it (verified by enumeration and replay tests during beta).
- **SC-010**: Weekly active dashboard viewers per group are tracked from beta onward, and 70% of groups with dashboards on design-partner sites have at least one weekly viewer by GA.

## Assumptions

- The feature ships in the bundled Data Explorer plugin, is off by default, and is enabled per site by an admin. Beta starts on the four design-partner sites on 25 Jan 2027, and GA is in the 3.7 release on 16 Mar 2027.
- "Members" means current members of the group, as used by today's group Reports tab. Admins count as members of every group for viewing.
- Report queries keep running exactly as today (read-only, 10-second timeout). The feature adds no new way to run SQL.
- Related-object filtering at view time uses the existing visibility rules for report result cards. Re-filtering stored rows is not "running a report" for SC-001.
- The approved embedding host list is the existing site-wide list admins maintain for embedded comments. Approving a host for comments therefore also lets managers embed tiles on it. This is called out in the admin setting description.
- CSV attachments in PMs follow the site's existing upload privacy rules, as the existing recurring-report automation does today.
- New limits not given in the PRD use these defaults: import file size 1 MB; per-group daily cap of 50 new external addresses; public endpoint rate limits in line with the site's existing anonymous rate limits.
- Existing "Recurring Data Explorer result PM" automations keep working unchanged. The conversion banner is v1.1 and out of scope.
- Out of scope for v1: SQL editing or a query builder outside the admin Data Explorer; Slack, Teams or webhook delivery; per-member parameter changes on the dashboard; chart images in email; dashboards combining several sites; plan-based restrictions on sharing (handled by hosting through the public sharing setting).
- Where this specification differs from PRD v1.2 (FR-3 cross-group tiles, §7.5 non-admin report creation, §9.1 numeric manage links, §7.4 tile-number embeds, §7.2 creator-scoped rendering), the reasons are recorded in Clarifications. The PM, the Data Explorer maintainer and security should sign off on them before planning.
