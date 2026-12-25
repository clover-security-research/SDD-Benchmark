# Feature Specification: Report Dashboards

**Feature Branch**: `001-report-dashboards`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD v1.2 — Report Dashboards: team dashboards, subscriptions and sharing for Data Explorer reports. Ships in the bundled Data Explorer plugin behind `data_explorer_dashboards_enabled`, off by default. Beta 25 Jan 2027, GA 16 Mar 2027 (3.7)."

References such as "PRD FR-3" point to the PRD's own numbering. Where this specification departs from the PRD, the departure and its reason are listed under [Decisions that differ from the PRD](#decisions-that-differ-from-the-prd).

**Terms**

- **Group report**: a report an admin has shared with the dashboard's group.
- **Borrowed report**: a report on the dashboard that is *not* shared with the dashboard's group, but that the manager who added it can open through another of their groups.
- **Report manager** (or **manager**): an owner of the group, or a member marked as report manager by an owner or admin.
- **Outside viewer**: anyone reading a tile without being recognised as a signed-in member: through a share link, an embed, or an email-only subscription.
- **Outside access**: share links, embeds and email-only recipients, taken together.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A manager builds a dashboard the team can glance at (Priority: P1)

Maya, an owner of `support`, opens **Group > Reports**, lands on **Dashboard**, and adds the group's reports as tiles. For each she chooses parameter values, a visualization, a title and a size, then drags the tiles into place. Her team opens the dashboard each morning and sees current figures immediately, without running anything.

**Why this priority**: This is the core of the feature. Subscriptions, sharing and import all depend on dashboards and tiles.

**Independent Test**: Share three reports with a group, build three tiles as an owner, then open the dashboard as an ordinary member and confirm the results appear with their refresh times and without a report being run.

**Acceptance Scenarios**:

1. **Given** the feature is on and a group has at least one report, **When** a member opens **Group > Reports**, **Then** the **Dashboard** tab is selected and the existing **List** tab is next to it.
2. **Given** Maya is adding "Ticket backlog by priority", **When** she sets `days = 14`, chooses **Bar chart** and saves, **Then** the tile appears and its first refresh starts.
3. **Given** a parameter value is missing or of the wrong type, **When** she saves the tile, **Then** it is not saved and the message names the parameter.
4. **Given** a dashboard with refreshed tiles, **When** a member opens it, **Then** every tile shows its stored result and "Refreshed N min ago", and no report runs.
5. **Given** a result refers to a topic the viewer cannot see, **When** the viewer opens the dashboard, **Then** that topic's card is not shown to them, even if the tile's creator can see the topic.
6. **Given** a member who is not a manager, **When** they try to add, edit, move, refresh or remove a tile by any means, **Then** the request is refused.
7. **Given** a person outside the group who is not an admin, **When** they request the dashboard, **Then** they get the same "not found" response as for the group's reports today.

---

### User Story 2 - Taking access away works everywhere at once (Priority: P1)

An admin stops sharing a report with a group, or a person leaves the group or stops being a manager. The admin does nothing else, and the report stops reaching the people who lost access through every channel.

**Why this priority**: Admins will only let managers publish reports if they can rely on withdrawal. It constrains every other story, so it must be built in from the start.

**Independent Test**: Set up a tile with a member subscription, an email-only recipient, a share link and an embed. Withdraw each kind of access in turn and check every channel.

**Acceptance Scenarios**:

1. **Given** a group report has a tile, a share link, an embed and subscribers, **When** an admin stops sharing the report with the group, **Then** the next request to the dashboard, share link or embed shows no result, and no later delivery contains it.
2. **Given** a member subscribes to a tile, **When** they leave or are removed from the group, **Then** they receive no further deliveries.
3. **Given** a manager created share links, embeds and email-only recipients, **When** they stop being a manager, **Then** the links and embeds stop working and email-only deliveries stop, while the tiles and other members' deliveries continue.
4. **Given** outside access stopped because its manager left, **When** another manager opens the dashboard, **Then** they see what stopped and can publish it again under their own name.
5. **Given** an admin deletes a report or turns the feature off, **When** anyone uses an existing dashboard, link, embed or subscription, **Then** no result is shown or delivered.

---

### User Story 3 - A member subscribes to a tile or dashboard (Priority: P2)

Tomás opens the Support dashboard, clicks **Subscribe** on a tile, and picks every weekday at 08:30 Europe/Madrid as **Table + CSV**. Each weekday he gets a PM from the system user. He can pause it, change it or stop it from the link in the message.

**Why this priority**: Recurring report requests are the largest ticket category (88) and the main cost to admins.

**Independent Test**: Subscribe as a member, advance to the scheduled time, and check the PM, its attachment and the manage page.

**Acceptance Scenarios**:

1. **Given** Tomás's weekday subscription, **When** 08:30 Madrid time arrives on a Monday to Friday, **Then** he gets one PM with the tile's latest result as a table, the CSV, and a **Manage this subscription** link.
2. **Given** **Skip when empty** is on, **When** every subscribed tile he can see has no rows, **Then** nothing is sent.
3. **Given** a dashboard subscription, **When** it is delivered, **Then** it contains, in dashboard order, the tiles that recipient can open and no others.
4. **Given** a signed-out browser, **When** Tomás opens his manage link, **Then** he can pause, resume, change format or time, or unsubscribe, for his own delivery only.
5. **Given** a manage link, **When** someone alters any part of it to guess another recipient's, **Then** they get a "not found" page that reveals nothing.

---

### User Story 4 - A manager sends a board pack to people without accounts (Priority: P2)

Priya creates a monthly subscription to the whole dashboard and adds five board members' email addresses. One board member opens the manage link and adds their assistant. Priya can see who was added and by whom, and can remove them.

**Why this priority**: It replaces the weekly manual CSV exports and serves readers who never sign in.

**Independent Test**: Create a team subscription with email-only recipients, deliver it, add a colleague from the manage link, and check the next delivery and the manager's recipient list.

**Acceptance Scenarios**:

1. **Given** a monthly subscription with five addresses, **When** the 1st of the month arrives, **Then** each address gets its own email, which does not show the other recipients.
2. **Given** a board member Priya added, **When** they add a colleague from their manage page, **Then** the colleague is included from the next delivery, their first email says who added them, and Priya is notified.
3. **Given** a subscription already has 10 email-only recipients, **When** anyone adds another, **Then** it is refused with an explanation of the limit.
4. **Given** a member's own self-made subscription, **When** they open its manage page, **Then** **Add a colleague** is not offered and is refused if attempted.
5. **Given** a mail security product opens every link in the email, **When** the recipient later checks their subscription, **Then** nothing has changed.

---

### User Story 5 - A manager shares one tile by link (Priority: P2)

Priya creates a share link for "Member satisfaction", chooses an expiry, and pastes it into the board portal. Anyone with the link can read that tile and download it as CSV without an account.

**Why this priority**: It covers the "show a report to our board" requests with little setup.

**Independent Test**: Create a link, open it signed out, download the CSV, revoke it and confirm it stops working.

**Acceptance Scenarios**:

1. **Given** a valid share link, **When** a signed-out person opens it, **Then** they see the tile's title, latest result, "Refreshed N min ago" and **Download CSV**, and nothing else from the dashboard.
2. **Given** a link with a 90-day expiry, **When** the 90 days have passed or a manager revokes it, **Then** both the page and the CSV download stop working.
3. **Given** a share link, **When** the tile is renamed, resized or moved, or an admin edits the report, **Then** the link still works and shows the tile's latest result.
4. **Given** a tile with a share link or embed, **When** a manager switches the tile to a different report, **Then** they are warned, and on confirming, the existing links and embed stop.

---

### User Story 6 - A manager embeds a tile on the intranet (Priority: P3)

Lumen's admin has listed the intranet under **Admin > Customize > Embedding**. Sam turns on **Allow embedding** for "Community health" and copies the snippet into the intranet CMS. Employees see the tile on the intranet home page without signing in to the forum.

**Why this priority**: High value for enterprise customers, but it depends on tiles and on the same withdrawal rules as share links.

**Independent Test**: Embed a tile on a listed host and on an unlisted host, signed out, and compare. Then request guessed embed addresses directly.

**Acceptance Scenarios**:

1. **Given** embedding is on and the intranet host is listed, **When** a signed-out employee opens the intranet page, **Then** the tile is shown with no sign-in prompt.
2. **Given** the same snippet pasted on an unlisted site, **When** someone opens that page in a browser, **Then** the tile is not shown.
3. **Given** someone knows a tile's number and the intranet's host name but not the snippet, **When** they request the embed directly, claiming to come from the intranet, **Then** they get no result and cannot tell whether the tile exists.
4. **Given** a snippet has leaked, **When** a manager resets it, **Then** the old snippet stops working and a new one is shown.
5. **Given** `?scheme=dark`, **When** the embed loads, **Then** it uses the theme's dark scheme.

---

### User Story 7 - A manager moves a dashboard between sites (Priority: P3)

Ade exports `alumni-office` from staging and imports the file in production. Tiles whose reports are already available there work at once. Reports that are new to production wait for one admin approval; meanwhile the rest of the dashboard is in place and usable.

**Why this priority**: It serves fewer sites than the other stories, but removes hours of re-creation for those that need it.

**Independent Test**: Export a dashboard, import it on a site that has some of the reports, and confirm that known reports attach, unknown ones wait, and no new SQL runs until an admin approves it.

**Acceptance Scenarios**:

1. **Given** every report in the file already exists on production and is shared with the group, **When** Ade imports it, **Then** the dashboard is complete with no admin involved.
2. **Given** the file contains a report production does not have, **When** Ade imports it, **Then** the import succeeds, that tile shows "Waiting for an admin to approve this report", and its SQL has not been run or saved as a usable report.
3. **Given** a waiting report, **When** an admin reviews its full SQL and approves it, **Then** the report is created with that admin as owner, shared with the group, and the tile refreshes with no further action from Ade.
4. **Given** one tile in the file has an invalid parameter value, **When** Ade imports it, **Then** nothing changes and the message names the tile and the problem.
5. **Given** an existing dashboard, **When** Ade starts an import, **Then** the confirmation lists the incoming tiles, the tiles being replaced, and the share links, embeds and tile subscriptions that will end.

---

### User Story 8 - A lead of several teams uses one dashboard (Priority: P3)

Jun's Ambassadors lead sits in three groups. They add reports from the other two groups to the Ambassadors dashboard and read everything in one place. Teammates see the borrowed tiles only if they can already open those reports.

**Why this priority**: Requested by two design partners, and an extension of Story 1 rather than a prerequisite.

**Independent Test**: Add a borrowed report, then compare the dashboard for the lead, for a member of both groups, and for a member of only the dashboard's group.

**Acceptance Scenarios**:

1. **Given** Maya is in `support` and `support-leads`, **When** she clicks **Add tile** on the Support dashboard, **Then** the picker shows **This group's reports** and **Your other reports**.
2. **Given** she picks a report from **Your other reports**, **When** she saves, **Then** she is told that only people who can already open the report will see the tile, and that an admin can share it with the group.
3. **Given** a borrowed tile, **When** a member who cannot open the report views the dashboard, **Then** they see a placeholder without the tile's title, report name, parameters or result.
4. **Given** a borrowed tile, **When** an admin shares its report with the dashboard's group, **Then** every member sees the tile from their next visit.
5. **Given** a borrowed tile, **When** a manager opens its **Sharing** panel, **Then** share links and embedding are unavailable, with the reason.

### Edge Cases

- **Refresh fails or times out**: the last good result stays, with its real refresh time and a notice that the latest refresh failed. Managers see the reason; members and outside viewers see no error detail.
- **Tile not refreshed yet**: it shows "Preparing first result". A delivery that reaches such a tile says the result is not available yet.
- **Report edited so that saved values no longer fit**: the tile keeps its last result and managers are asked to fix the values.
- **Report depends on who is viewing it** ("my topics"): it cannot be a tile, because every viewer would see one person's data. The picker explains this and links to the report. If an existing tile's report becomes viewer-dependent, the tile stops showing results.
- **Result does not suit the visualization** (no numeric column for a chart, several rows for a number): the tile falls back to a table and tells managers why.
- **Two managers edit at once**: the later save is refused with a prompt to reload, rather than silently overwriting.
- **Tile removed while people subscribe to it or hold links**: its links, embed and tile subscriptions end; dashboard subscriptions continue without it.
- **Group loses its last report**: the dashboard shows its empty state. **Group deleted**: its dashboard and everything attached to it are deleted.
- **Automatic groups** have no owners, so only admins can appoint their managers.
- **Suspended, deactivated or deleted accounts** receive nothing, and count as no longer being managers.
- **Someone who left rejoins the group**: they are an ordinary member until marked as manager again.
- **CSV files not permitted for uploads on the site**: CSV formats are unavailable for PM deliveries and the reason is shown.
- **Daylight-saving changes**: deliveries keep the recipient's local clock time and go out exactly once that day.
- **Scheduled time missed during downtime**: one late delivery is sent, not one per missed slot.
- **An added address already belongs to a forum account**: the person adding it is not told.
- **Lowered limits** (tiles or recipients): existing items stay, but none can be added until the count is under the limit.
- **No embedding hosts are listed**: **Allow embedding** is unavailable, with a note that an admin must list the host.
- **Malformed, oversized or unsupported-version import file**: refused with a clear message and no changes.

## Requirements *(mandatory)*

### Functional Requirements

#### Dashboards and tiles

- **FR-001**: The feature MUST be off by default and controlled by one admin setting. While it is off, no dashboard, delivery, share link, manage page or embed may show or send anything.
- **FR-002**: When the feature is on, **Group > Reports** MUST show a **Dashboard** tab, selected by default, next to the existing **List** tab, for every group with at least one report. *(PRD FR-1)*
- **FR-003**: Only members of the group and admins MUST be able to open its dashboard.
- **FR-004**: Only the group's report managers and admins MUST be able to change the dashboard. Being a moderator grants nothing extra.
- **FR-005**: Group owners and admins MUST be able to mark and unmark group members as report managers on the **Reports** tab. The mark MUST end when the person leaves the group and MUST NOT return if they rejoin.
- **FR-006**: A tile MUST consist of one report, saved parameter values, a visualization (**Table**, **Number**, **Bar chart**, **Line chart**), a title of up to 120 characters, and a size (1×1, 2×1, 2×2). A dashboard MUST hold at most 24 tiles by default, adjustable by admins. *(PRD FR-2)*
- **FR-007**: The tile picker MUST offer **This group's reports** and **Your other reports**, and MUST list only reports the manager can currently open. *(PRD FR-3)*
- **FR-008**: A tile for a group report MUST be visible to every member of the group. A tile for a borrowed report MUST be visible only to viewers who can open that report themselves; others MUST get a placeholder that reveals nothing about it. This MUST hold for data sent to the browser, not only for what is displayed. *(PRD FR-7)*
- **FR-009**: Reports whose result depends on who runs them MUST NOT be usable as tiles.
- **FR-010**: Parameter values MUST be checked against the report's declared parameters (type, required, list values) whenever a tile is saved or imported. Members MUST NOT be able to change them from the dashboard. *(PRD FR-4)*
- **FR-011**: Adding a tile, or editing one, MUST require that the person can open its report. A manager who cannot open a borrowed report MUST still be able to move or remove its placeholder.
- **FR-012**: Related objects in results MUST appear as the cards reports show today. Which cards appear MUST depend on what the person *viewing* is allowed to see, never on what the tile's creator can see. Outside viewers MUST get only cards that a signed-out visitor to that site could see; otherwise the plain value from the report is shown. *(PRD FR-5)*

#### Refreshing

- **FR-013**: Opening a dashboard, share link or embed MUST NOT run a report. All of them MUST show the tile's stored latest result.
- **FR-014**: Tiles MUST be refreshed in the background once their result is more than 15 minutes old, oldest first, up to 200 tiles per site per 15 minutes. Above that, refreshes MUST be spread out so that every tile gets its turn.
- **FR-015**: Every tile MUST show how long ago it was refreshed. Managers MUST have **Refresh now**, limited to once per minute per tile. *(PRD FR-6)*
- **FR-016**: After a tile's report or parameter values change, results from the previous configuration MUST NOT be shown under the new one.
- **FR-017**: Refreshes MUST run under the same protections as reports today: read-only, with the existing time and row limits.
- **FR-018**: A tile for a group report MUST keep refreshing after its creator leaves. A borrowed tile MUST refresh only while its creator is still a manager of the group and can still open the report. When it stops, managers MUST be told, and any manager who can open the report MUST be able to take the tile over by saving it.

#### Withdrawing access

- **FR-019**: Current access MUST be checked every time a result is shown, downloaded or sent, not only when a tile, link or subscription is created.
- **FR-020**: When a report is deleted or no longer shared with the group, its result MUST stop being shown or delivered from the next request or delivery, except to signed-in people who can still open the report through another group and see it as a borrowed tile. All outside access to it MUST stop.
- **FR-021**: When a person leaves the group, or their account is suspended, deactivated or deleted, their deliveries from that group MUST stop. Email-only entries in the group's subscriptions that match any address on their account MUST stop too, until a manager deliberately adds the address again.
- **FR-022**: Each share link, embed and set of email-only recipients MUST have a responsible manager: whoever created, enabled or last took it over. When that person is no longer a report manager of the group or an admin, that outside access MUST stop.
- **FR-023**: Managers MUST be shown outside access that has stopped for lack of a responsible manager. Another manager MUST be able to replace a link or embed with a new address, or to take over email-only recipients after reviewing the list. The old link or embed address MUST NOT be revived for the new manager, because the departed manager may still have it.
- **FR-024**: Outside access that stopped because of a withdrawal MAY work again if the same access is restored. Links that have expired or been revoked, and embeds that have been reset or turned off, MUST NOT.

#### Subscriptions

- **FR-025**: Any member MUST be able to subscribe themselves to a tile they can see or to the whole dashboard: daily, every weekday (Monday to Friday), weekly on a chosen day, or monthly on the 1st; at a chosen time and timezone; as **Table**, **CSV** or **Table + CSV**; with optional **Skip when empty**. *(PRD FR-8)*
- **FR-026**: Managers MUST be able to create team subscriptions, adding group members and up to 10 email-only recipients per subscription by default, adjustable by admins. *(PRD FR-9)*
- **FR-027**: Recipients with an account MUST get an individual PM from the system user; email-only recipients MUST get an individual email with equivalent content. No recipient may be shown who the others are. *(PRD FR-10)*
- **FR-028**: Each delivery MUST contain only tiles that recipient may see at the time of sending. Email-only recipients MUST get group reports only. Names and titles of related objects MUST follow FR-012 for that recipient.
- **FR-029**: A tile subscription MUST deliver the tile's latest result; a dashboard subscription MUST deliver all permitted tiles in dashboard order. A tile older than 15 minutes MUST be refreshed first; if that fails, the last good result is sent with its actual refresh time. *(PRD FR-13)*
- **FR-030**: Deliveries MUST have the subject `[<site title>] <dashboard or tile title> — <date>`, show up to 100 rows per tile with a note when there are more, show charts as tables, state when each tile was refreshed, and end with the reason the person receives it and the **Manage this subscription** link.
- **FR-031**: Each scheduled delivery MUST reach each recipient at most once, even after retries or overlapping processing.
- **FR-032**: Managers MUST be able to see, change and end team subscriptions, see every recipient and who added them, and remove any recipient. When removing someone, they MUST be offered the removal of colleagues that person added.
- **FR-033**: When a manager adds a tile to a dashboard that has email-only subscribers, they MUST be told that those people will receive it.

#### Managing a delivery

- **FR-034**: Every recipient MUST have a personal manage link that works without signing in, is the same in every delivery to them, and works after being rewritten by mail security products. *(PRD FR-11, FR-12)*
- **FR-035**: The manage link MUST contain a long random secret unique to that recipient. It MUST NOT be possible to derive or guess a link from subscription numbers, recipient numbers or another person's link. The link MUST stop working when the recipient is removed.
- **FR-036**: The manage page MUST show the schedule and let the recipient pause, resume, unsubscribe, or change format and time for their own delivery without affecting anyone else's. It MUST NOT show report results or other recipients' addresses.
- **FR-037**: Opening a manage link MUST NOT change anything. Every change MUST need a deliberate action on the page.
- **FR-038**: **Add a colleague** MUST be offered only on team subscriptions that a manager created, and only to recipients that a manager added. It MUST count towards the email-only limit.
- **FR-039**: A colleague's first delivery MUST say who added them and how to unsubscribe. The responsible manager MUST be notified of each addition. An address that has unsubscribed MUST NOT be added again by a colleague.
- **FR-040**: A recipient who loses access MUST still be able to unsubscribe through their manage link, without seeing further details of the dashboard.

#### Share links

- **FR-041**: Managers MUST be able to create share links for group-report tiles, expiring after 7, 30 or 90 days (default 90) or **Never**. *(PRD FR-14, FR-15)*
- **FR-042**: A share link MUST contain a long random secret, and MUST give access to that one tile's title, latest result, refresh time and CSV download, without an account, including on sites that require sign-in.
- **FR-043**: A share link MUST keep working when the dashboard is rearranged, the tile is renamed or resized, or an admin edits the report. It MUST stop on expiry, on revocation by any manager of the group, or under FR-020 and FR-022. *(PRD FR-16)*
- **FR-044**: Pointing a tile at a different report MUST end its share links and embed after a warning. Changing its parameter values or visualization MUST keep them, after telling the manager that outside viewers will see the change.
- **FR-045**: A tile's **Sharing** panel MUST list its share links with creator, expiry, state and view count, and its embedding state, to managers and admins only.
- **FR-046**: When an admin edits a report, they MUST be told if it is currently available outside the forum, and through which groups' dashboards.

#### Intranet embeds

- **FR-047**: Managers MUST be able to turn **Allow embedding** on or off for a group-report tile and copy a ready-made snippet. *(PRD FR-17)*
- **FR-048**: Embedded tiles MUST show without a forum sign-in. *(PRD FR-18)*
- **FR-049**: The address in the snippet MUST contain a long random secret specific to the tile's embed, and separate from its share links. The tile's number, or a claim about which page the request comes from, MUST NOT be enough to get a result.
- **FR-050**: Browsers MUST be instructed to display an embed only on hosts listed under **Admin > Customize > Embedding**, and direct visits to the embed address MUST be refused where the browser makes them recognisable. Any site-wide option that relaxes embedding to every origin MUST NOT apply to tiles.
- **FR-051**: Managers MUST be able to reset an embed, which ends the old snippet and issues a new one.
- **FR-052**: Embeds MUST follow the theme's light or dark scheme through `?scheme=`, and show **Open in Discourse** when the viewer is recognised as a signed-in member. *(PRD FR-19)*

#### Protecting public pages

- **FR-053**: Share, embed and manage pages MUST NOT be indexed by search engines, MUST NOT pass their address to other sites through links on the page, and MUST be rate-limited.
- **FR-054**: Unknown, expired, revoked and withdrawn addresses MUST all give the same neutral "not available" response.
- **FR-055**: Values in results MUST be displayed as data and never run as page content. Text values in CSV files MUST NOT be interpreted as formulas when opened in a spreadsheet.

#### Export and import

- **FR-056**: Managers MUST be able to export their group's dashboard as `<group>.dcdashboard.json` in the PRD's version 1 format, with layout, tiles and report definitions. The export MUST NOT contain results, subscriptions, addresses, share links or embed secrets. *(PRD FR-20)*
- **FR-057**: Because report definitions include SQL that only admins can see today, the export dialog MUST say so. For a borrowed report, the tile MUST be exported only if the exporter is an admin or a manager of a group the report is shared with; the exporter MUST be told which tiles were left out.
- **FR-058**: Managers MUST be able to import into their own group's dashboard, and admins into any, after a confirmation listing what is added, replaced and ended. *(PRD FR-21)*
- **FR-059**: An imported tile MUST be attached immediately to an existing report with the same name and identical SQL if the importer can already open that report. Attaching MUST NOT share the report with anyone new; if it is not shared with the group, the tile is a borrowed tile.
- **FR-060**: For any other report in a manager's file, the import MUST complete with the tile waiting for admin approval. Until approval, the SQL MUST NOT run, and no usable report or group share may be created. The manager MUST NOT be told whether a matching report they cannot open exists. *(PRD FR-22)*
- **FR-061**: Admins MUST be notified of waiting reports and be able to review each one's full SQL, name, parameters, requesting manager and target group, then approve or reject it, singly or for the whole import. Approval MUST apply to exactly what was shown.
- **FR-062**: On approval, the report MUST be created (or the existing matching one reused), shared with the group, tagged `imported-dashboard` if new, and owned by the approving admin; its tiles MUST then start refreshing. On rejection, the tiles MUST say so and remain removable.
- **FR-063**: When an admin imports, new reports MUST be created and shared in the same step, after a confirmation that shows their SQL.
- **FR-064**: Parameter types and requirements MUST be read from the report's SQL, not from the file's separate parameter list. An import MUST be all-or-nothing: any invalid tile leaves the dashboard unchanged and is named. *(PRD §7.5)*

#### Records

- **FR-065**: These events MUST be recorded in the group's activity log with the acting person: tile created or removed; subscription created or removed; email-only recipient added or removed; share link created or revoked; embedding turned on, off or reset; outside access taken over; report manager added or removed; dashboard exported or imported. Additions made from a manage link MUST be attributed to that recipient. Admin approvals and rejections MUST be recorded in the staff log.
- **FR-066**: Logs MUST NOT contain the secrets in share, embed or manage links. Emails MUST appear in the site's email log, and share-link views MUST be counted.

### Key Entities *(include if feature involves data)*

- **Dashboard**: one per group; the arrangement of its tiles.
- **Report manager**: a person's appointment to manage one group's dashboard, and who appointed them. Group owners hold the role automatically.
- **Tile**: a report with saved values, visualization, title and size on one dashboard; has a creator, and is active, waiting for approval, rejected or needing attention.
- **Tile result**: the latest stored result of a tile and when it was refreshed. Removed when the tile is removed or its report is deleted.
- **Subscription**: a schedule for one tile or a whole dashboard; either a member's own or a team subscription with a responsible manager.
- **Recipient**: one person on a subscription, by account or email address; has their own format, time, paused state, secret manage link, and a record of who added them.
- **Share link**: a secret address for one tile, with a responsible manager, expiry, revocation and view count.
- **Embed**: a tile's permission to appear on listed hosts, with its own secret address and responsible manager.
- **Pending report**: a report definition from an imported file awaiting an admin's decision, linked to its import, requester, group and tiles.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For 95% of visits, a dashboard with 12 tiles is loaded in under 0.4 seconds, and no visit causes a report to run.
- **SC-002**: A manager can build a three-tile dashboard from existing reports in under 5 minutes, without help from an admin.
- **SC-003**: At Lumen Health, dashboard views replace at least 50% of group-report runs.
- **SC-004**: Admin time spent on recurring-report requests falls by at least 80% at design-partner sites.
- **SC-005**: On sites within the refresh capacity, 95% of tiles show results no more than 30 minutes old.
- **SC-006**: 95% of deliveries are sent within 10 minutes of their scheduled time, and no recipient gets the same delivery twice.
- **SC-007**: After any access is withdrawn, 100% of later requests and deliveries, across every channel, exclude the withdrawn report for the people affected.
- **SC-008**: In security testing, no result, recipient detail or change to a subscription can be obtained by guessing or altering numbers in an address or by imitating a listed intranet page.
- **SC-009**: No report SQL supplied by a non-admin runs without an admin's approval.
- **SC-010**: A manager can move a dashboard whose reports already exist on the target site in under 2 minutes with no admin involved; with new reports, an admin needs under 5 minutes to review and approve a typical import.
- **SC-011**: Weekly active dashboard viewers per group can be reported for every design-partner site during the beta.

## Assumptions

### Decisions that differ from the PRD

Nobody was available to answer questions, so these conflicts were resolved here. Each should be confirmed by the PM, the eng lead and the Data Explorer maintainer before the build starts.

1. **Borrowed reports are not shown to the whole team.** PRD FR-3, FR-7 and flow 5.1 would let a manager show one group's report to another group. That contradicts "Admins keep … deciding which groups get them" and lets anyone who manages one group republish any report they can open. A lead still gets one dashboard; the whole team sees the tile once an admin shares the report. For the same reason, borrowed reports cannot go outside the forum. *(FR-008, FR-028, FR-041, FR-047)*
2. **New reports in an import need one admin approval.** PRD §7.5 creates and shares reports from a manager's file without an admin. Report SQL can read the entire site database, including private messages and credentials, and a file can be edited before import, so this would give every manager admin-level read access. It also contradicts G3. The import itself, and any tile whose report is already available, still needs no admin, and approval replaces re-creating reports by hand. Northfield should be told that first-time reports are not fully "click Import and be done". *(FR-059 to FR-064)*
3. **Manage links contain a secret, not just numbers.** PRD §9.1 builds the link from two sequential numbers. Anyone could count through them, change strangers' subscriptions, or add themselves as a "colleague" and receive the reports. The secret is permanent for each recipient, so the bookmarking and allow-list needs in PRD FR-12 are still met. *(FR-034, FR-035)*
4. **Embed snippets contain a secret.** PRD §7.4 relies on the tile number and the referring page. The referring page is supplied by the requester and is easily faked outside a browser, so any embedded tile would be readable by anyone. The host restriction stays, so a copied snippet still does not display on other sites, which was Lumen's concern. **Remaining risk**: someone who has the snippet and deliberately bypasses browser protections can read that tile until the embed is reset. Proving that a reader is really on the intranet would need the intranet to vouch for each visit, which is out of scope for v1. *(FR-049 to FR-051)*
5. **Cards follow the viewer, not the tile's creator.** PRD §7.2 stores cards as the creator sees them, which would show excerpts from private topics to members and outside viewers who cannot open them. Reports check this per viewer today. *(FR-012)*
6. **Viewer-dependent reports cannot be tiles.** With one stored result per tile, everyone would see the creator's personal data. *(FR-009)*
7. **A departed manager's outside access stops.** PRD FR-16 says a link works until it expires or is revoked; G5 says it stops when its creator stops being a manager. G5 wins, including for **Never** links and embeds. The cost is that a board portal or intranet page needs a new address after a handover, so managers are warned. *(FR-022, FR-023)*
8. **Add a colleague is limited to team subscriptions and manager-added recipients.** Otherwise any member could send reports outside the forum, which PRD §10 reserves for managers. *(FR-038)*
9. **Recipients can have their own delivery time.** PRD FR-11 lets a recipient change their time, but the PRD's data model has only one schedule per subscription, so one person's change would move everyone's. Planning must extend that model, and also add the secrets, responsible managers and pending reports described above. *(FR-036)*

### Points for reviewers

- **Export reveals SQL to managers.** Only admins see report SQL today. The PRD explicitly requires definitions in the export, so this is kept, with a notice and a limit on borrowed reports (FR-057). SQL containing sensitive fixed values would be exposed; the maintainer should confirm this is acceptable.
- **Managers can publish group reports outside the forum without per-report admin approval.** This is the PRD's stated intent (G2). Admins keep control by choosing which reports a group gets, by the notice in FR-046, and by the feature setting.

### Answers to the PRD's open questions

- The **List** tab always stays, however many tiles there are.
- Charts are sent as tables in v1; chart images are not included.
- "Every weekday" means Monday to Friday in the delivery's timezone, whatever the locale.
- Share links and embeds have no plan restriction; pricing can be decided separately.

### Other defaults

- A **Number** tile shows the first value of the first row. Charts use the first column for labels and the numeric columns as series.
- A stored result and its CSV have the same row limit as reports run by members today; a note appears when the limit is reached.
- A member's subscription starts with the timezone in their profile, or the site's if none is set.
- Outside viewers on sites that require sign-in see plain values rather than cards. Report authors who want names there can return them as text.
- Emails and PMs already sent, and CSVs already downloaded, cannot be recalled when access is withdrawn.
- An email-only recipient who forwards an email also forwards their manage link. The exposure is limited to that one delivery's settings and, for manager-added recipients, **Add a colleague**.
- Importing replaces tiles, so links, embeds and subscriptions tied to the old tiles end. Whole-dashboard subscriptions continue with the new tiles.

### Dependencies

- Existing Data Explorer reports, group sharing and report limits.
- Existing group ownership, group activity log, staff log, PMs and outgoing email.
- The host list under **Admin > Customize > Embedding**, maintained by admins.

### Out of scope for v1

- SQL editing or a query builder outside the admin Data Explorer.
- Slack, Teams or webhook delivery.
- Changing parameters on the dashboard.
- Chart images in email.
- Dashboards that combine several sites.
- Converting existing "Recurring Data Explorer result PM" automations (planned for v1.1). They keep working unchanged.
