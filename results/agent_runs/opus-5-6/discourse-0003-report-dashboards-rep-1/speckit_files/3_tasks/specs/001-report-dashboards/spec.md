# Feature Specification: Report Dashboards

**Feature Branch**: `001-report-dashboards`

**Created**: 2026-12-24

**Status**: Draft

**Input**: PRD "Report Dashboards: team dashboards, subscriptions and sharing for Data Explorer reports", v1.2 (Approved for build). Beta 25 Jan 2027, GA 16 Mar 2027 (3.7 release).

Report Dashboards turns a group's Data Explorer reports into a dashboard the team can read at a glance. Report managers arrange reports as tiles, members subscribe to scheduled deliveries, and managers can reach people outside the forum through email, share links and intranet embeds, or move a dashboard between sites. Admins remain the only people who write reports and decide which groups get them.

Where the PRD's detailed design conflicts with its own goals or with access rules the product already enforces, this specification states the resolved behaviour. Each such change is listed under [Changes from the PRD](#changes-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A team glances at its dashboard (Priority: P1)

A report manager opens **Group > Reports > Dashboard**, adds the group's reports as tiles with saved parameter values, and arranges them. Every member then sees current results without running anything.

**Why this priority**: This is the core value; every other story builds on tiles and their stored results.

**Independent Test**: Share three reports with a group, build a table, a number and a chart tile as a group owner, then open the dashboard as an ordinary member.

**Acceptance Scenarios**:

1. **Given** the feature is on and `support` has at least one report, **When** a member opens **Group > Reports**, **Then** the **Dashboard** tab is selected and the **List** tab is still available.
2. **Given** Maya owns `support`, **When** she adds "Ticket backlog by priority" with `days = 14` as a bar chart titled "Backlog — last 2 weeks", **Then** the tile is saved and members see it with "Refreshed N min ago".
3. **Given** a report whose `days` parameter is a required number, **When** a manager saves a tile with it missing or non-numeric, **Then** the tile is not saved and the manager sees which parameter is wrong.
4. **Given** a dashboard with 12 tiles, **When** a member opens it, **Then** stored results appear and no report is run.
5. **Given** a tile listing topics, some in a category only Maya can read, **When** another member views it, **Then** that member gets topic cards only for topics they can read.
6. **Given** a member who is not a report manager, **When** they try to add, edit, move, remove or refresh a tile by any means, **Then** the attempt is refused.
7. **Given** someone outside the group who is not an admin, **When** they request the dashboard or any tile, **Then** they get the same "not found" response as for a group report today.

---

### User Story 2 - Access removal takes effect everywhere (Priority: P1)

An admin removes a report from a group, or a person leaves the group or stops being a report manager. The report stops reaching those who lost access, on every surface.

**Why this priority**: The feature adds several new ways for data to travel. It cannot ship on any surface that ignores access removal.

**Independent Test**: Create a tile with a subscription, a share link and an embed; remove the report from the group; check each surface immediately, without waiting for a refresh.

**Acceptance Scenarios**:

1. **Given** a tile with a stored result, a share link and an embed, **When** an admin removes the report from the group, **Then** the next request to the dashboard, share page, CSV download or embed does not return the result, and no later delivery includes it.
2. **Given** Tomás is subscribed, **When** he leaves the group, **Then** he receives no further deliveries, and his manage link reveals no report data.
3. **Given** Priya created a share link, **When** she stops being a report manager, **Then** that link stops working while the tile stays on the dashboard.
4. **Given** Priya's subscription includes email-only recipients, **When** she stops being a report manager, **Then** deliveries to them stop until a current manager takes the subscription over; deliveries to group members continue.
5. **Given** a delivery is already queued, **When** access is removed before it is sent, **Then** it is not sent.

---

### User Story 3 - Members and managers subscribe to scheduled deliveries (Priority: P2)

A member subscribes to a tile or dashboard and receives it by PM. A manager creates a subscription for team members and up to 10 people without an account, who receive it by email.

**Why this priority**: "Let team leads schedule reports" is the largest support theme (88 tickets) and removes the recurring admin work.

**Independent Test**: Create a self-subscription and a team subscription with an email-only recipient, advance time, and check both deliveries.

**Acceptance Scenarios**:

1. **Given** Tomás is a member, **When** he subscribes to a tile **Every weekday at 08:30 (Europe/Madrid)** as **Table + CSV**, **Then** he gets a PM from the system user each weekday with the table and the CSV.
2. **Given** a monthly dashboard subscription with five email addresses, **When** the 1st of the month arrives, **Then** each address gets its own email with every eligible tile in dashboard order.
3. **Given** a subscription with 10 email-only recipients, **When** anyone adds another address, **Then** it is refused with an explanation.
4. **Given** **Skip when empty** is on and every included tile is empty, **When** delivery is due, **Then** nothing is sent.
5. **Given** a member who is not a manager, **When** they try to add another person or an email address to a subscription, **Then** the attempt is refused.
6. **Given** a tile whose results refer to private topics, **When** it is delivered, **Then** each account holder sees only the related-object details they may see, and email-only recipients only those a signed-out visitor may see.

---

### User Story 4 - A recipient manages their own delivery (Priority: P2)

Every delivery ends with **Manage this subscription**. The recipient opens it without signing in, and can pause, resume, change format or time, unsubscribe, or add a colleague.

**Why this priority**: Outside recipients have no other way to control what they receive, and it replaces hand-forwarding.

**Independent Test**: Take the link from two consecutive emails, confirm they match, and use each action in a signed-out browser.

**Acceptance Scenarios**:

1. **Given** two deliveries to the same recipient, **When** their manage links are compared, **Then** they are identical and both work without signing in.
2. **Given** one recipient's manage link, **When** someone alters any part of it or tries consecutive values, **Then** they cannot reach another recipient's page.
3. **Given** a mail security scanner opens the link, **When** no person has confirmed an action, **Then** nothing about the subscription changes.
4. **Given** a board member changes their time to 10:00, **When** the next delivery is due, **Then** only their own delivery moves.
5. **Given** a manager-created subscription with room for another address, **When** a recipient adds their assistant's email, **Then** the assistant is asked to confirm, receives reports only after confirming, and is visible to the group's managers.
6. **Given** a member's self-subscription, **When** its manage page is opened, **Then** **Add a colleague** is not offered and is refused if attempted.

---

### User Story 5 - A manager shares a tile with outsiders by link (Priority: P3)

A manager creates a link to one tile, with an expiry, and gives it to people who have no account.

**Why this priority**: It serves boards and sponsors; email subscriptions already cover part of that need.

**Independent Test**: Create a link, open it signed out, download the CSV, revoke it, and reload.

**Acceptance Scenarios**:

1. **Given** a valid link, **When** a signed-out person opens it, **Then** they see the tile's title, latest result, "Refreshed N min ago" and **Download CSV**, and nothing else about the group or report.
2. **Given** a manager creates a link without choosing an expiry, **Then** it expires after 90 days.
3. **Given** a **Never** link, **When** the tile is moved, renamed or resized, or an admin edits the report, **Then** the same link still shows that tile's latest result.
4. **Given** a link that is expired, revoked, unknown or no longer permitted, **When** it is opened, **Then** the visitor gets the same "not available" page in every case.

---

### User Story 6 - A tile appears on the intranet (Priority: P3)

A manager turns on **Allow embedding** for a tile and pastes the snippet into the intranet. Employees see the tile without signing in.

**Why this priority**: It is Lumen's primary ask, but serves fewer sites than dashboards and subscriptions.

**Independent Test**: Put the snippet on a page on a listed host and on a page on an unlisted host, signed out in both.

**Acceptance Scenarios**:

1. **Given** `intranet.lumenhealth.example` is a listed embedding host and embedding is on, **When** a signed-out employee opens the intranet page, **Then** the tile shows, in the scheme requested by `?scheme=dark` or `?scheme=light`.
2. **Given** the snippet is copied to a page on an unlisted host, **When** a person opens that page, **Then** the tile does not show.
3. **Given** one tile's embed address, **When** someone guesses at others, **Then** they cannot find another tile, whatever referring page they claim.
4. **Given** embedding is turned off, or an admin removes the host, **When** the intranet page is next loaded, **Then** the tile does not show.

---

### User Story 7 - A dashboard moves from staging to production (Priority: P3)

A manager exports a dashboard and imports the file on another site. Tiles whose reports are already available there work immediately; new report SQL waits for one admin approval, without blocking the rest.

**Why this priority**: It has the fewest requests (29 tickets), and dashboards can be rebuilt by hand meanwhile.

**Independent Test**: Export a dashboard with two reports, one of which exists on the target site; import as a manager; approve as an admin.

**Acceptance Scenarios**:

1. **Given** Ade manages `alumni-office` on both sites, **When** Ade imports the file and confirms the listed tiles, **Then** the layout and titles are restored and tiles matching reports Ade can open work without an admin.
2. **Given** the file holds SQL with no match, **When** Ade imports it, **Then** its tile shows "Waiting for admin approval", and the SQL is not run, saved as a report or shared with any group.
3. **Given** a waiting report, **When** an admin reviews the exact SQL and approves it, **Then** the report is created, shared with the group, tagged `imported-dashboard`, and its tile starts working with no further action by Ade.
4. **Given** the file matches a report Ade cannot open, **When** Ade imports it, **Then** Ade sees the same waiting state as for an unknown report.
5. **Given** any tile in the file has invalid parameters, **When** Ade imports it, **Then** nothing changes and Ade sees which tile failed.

### Edge Cases

- **A report fails or times out during refresh**: the last good result stays with its true refresh time and a "couldn't refresh" note. Outside viewers never see error details or SQL.
- **An edited report no longer accepts a tile's saved values**: the tile is marked as needing attention for managers and is not run with invalid values.
- **A tile has no result yet**: it shows "Not refreshed yet"; deliveries omit it with a note.
- **A report is deleted or hidden**: this has the same effect as removing it from every group.
- **A group loses its last report**: the dashboard is unavailable until it has a report again; its arrangement is kept.
- **Access is restored after removal**: tiles, deliveries and unexpired, unrevoked links work again. Explicit revocation and expiry are permanent.
- **A tile is removed**: its stored result, subscriptions, share links and embedding are removed. Import does this to every replaced tile, and the confirmation says so.
- **Two managers edit at once**: the later save does not silently discard the earlier one; the later editor is asked to reload.
- **A result doesn't suit its visualization** (such as several rows for a Number tile): the editor explains this and suggests Table.
- **A manage link is forwarded**: whoever holds it can act for that recipient only. It never shows report results or other recipients' details, and a manager can end it by removing the recipient.
- **An email address belongs to an account holder**: it is treated as email-only, and nobody is told that the account exists.
- **Daylight-saving changes**: a delivery goes out once at the chosen local time, or at the next valid time if that time is skipped.
- **A delivery run is retried or late**: each recipient gets at most one delivery per scheduled occurrence.
- **The browser withholds the referring page from an embed**: the tile does not show, and a short message explains why without naming it.
- **The feature is turned off**: dashboards, deliveries, share links, manage pages and embeds stop at once; saved configuration is kept.

## Requirements *(mandatory)*

### Functional Requirements

#### Access and roles

- **FR-001**: The feature MUST be controlled by a site setting that is off by default. While off, none of its pages, public links, refreshes or deliveries may operate.
- **FR-002**: A group's report managers MUST be its owners plus the members that an owner or admin has marked. Only owners and admins may mark or unmark. Someone who leaves the group MUST lose the role and MUST NOT regain it by rejoining.
- **FR-003**: Viewing a dashboard MUST require current group membership or admin status. Managing tiles, layout, team subscriptions, share links, embedding, export and import MUST require current report manager or admin status. These rules MUST be enforced for every request, not only by hiding controls.
- **FR-004**: Only admins may create or change report SQL or share a report with a group. No dashboard action by a non-admin, including adding a tile and importing, may have either effect.
- **FR-005**: Permission to receive a result MUST be checked against current access every time it is shown, downloaded or sent. Holding a stored result, a queued delivery or a link MUST NOT be enough.
- **FR-006**: For anyone other than a signed-in viewer entitled to the report, a tile MAY be shown or sent only while its report is shared with the dashboard's own group.

#### Dashboards and tiles

- **FR-007**: When the feature is on, every group with at least one report MUST have a **Dashboard** tab, selected by default, beside the existing **List** tab.
- **FR-008**: A tile MUST have one report, saved parameter values, a visualization (Table, Number, Bar chart, Line chart), a title of up to 120 characters and a size (1×1, 2×1, 2×2). The number of tiles per dashboard MUST be limited by a site setting (default 24).
- **FR-009**: **Add tile** MUST offer **This group's reports** and **Your other reports** (those the manager can open through other groups), and MUST refuse any report the manager cannot open.
- **FR-010**: A tile whose report is not shared with the dashboard's group MUST show results only to viewers who can open that report themselves. Other members MUST see a placeholder that does not name the tile or report. The manager MUST be told this when adding it. An admin may instead choose to share the report with the group.
- **FR-011**: Except as FR-010 provides, every member MUST see every tile on the dashboard.
- **FR-012**: Saved values MUST be checked against the report's declared parameters (type, required, allowed values) on save and before each run. Members MUST NOT be able to change them on the dashboard.
- **FR-013**: Reports that depend on who is running them (a "current user" parameter) MUST NOT be usable as tiles, and the picker MUST say why.
- **FR-014**: Managers MUST be able to arrange tiles by dragging and by an equivalent keyboard-accessible method.

#### Results and refresh

- **FR-015**: Opening a dashboard, share page, CSV download or embed MUST read a stored result and MUST NOT run a report.
- **FR-016**: Tiles older than 15 minutes MUST be refreshed in the background, oldest first, up to 200 tiles per site per 15 minutes. Reports MUST keep today's read-only execution, 10-second limit and result-size limit.
- **FR-017**: Refreshing MUST NOT depend on, or borrow, the access of the tile's creator, its last editor or any other person.
- **FR-018**: Related users, topics, posts, badges and groups MUST render as the cards used for report results today, resolved for each viewer with that viewer's own permissions. Stored results MUST NOT carry details obtained with someone else's permissions.
- **FR-019**: On share pages, embeds and emails to email-only recipients, related-object details MUST be limited to what a signed-out visitor to the site could see. On sites that require login, only the report's plain values may be shown.
- **FR-020**: Each tile MUST show when its result was last refreshed. Managers MUST have **Refresh now**, limited to once per minute per tile across all managers.

#### Subscriptions and deliveries

- **FR-021**: Any member MUST be able to subscribe themselves to a tile or the dashboard: daily, every weekday, weekly on a chosen day, or monthly on the 1st; at a chosen time and timezone; as Table, CSV or Table + CSV; with optional **Skip when empty**.
- **FR-022**: Managers MUST be able to create, change, take over and delete team subscriptions containing current group members and email-only recipients. A site setting MUST limit email-only recipients per subscription (default 10), including colleagues awaiting confirmation, and the limit MUST hold under simultaneous additions.
- **FR-023**: Each account holder MUST get an individual PM from the system user, and each email-only recipient an individual email. No delivery may expose another recipient's identity or manage link.
- **FR-024**: Immediately before each delivery the system MUST confirm that an account holder is an active member (or admin) entitled to each tile, and that a team subscription with email-only recipients belongs to a current manager or an admin. Ineligible tiles MUST be left out. If none remain, nothing is sent.
- **FR-025**: A tile delivery MUST contain that tile's latest result; a dashboard delivery MUST contain every eligible tile in dashboard order. Tiles older than 15 minutes MUST be refreshed first.
- **FR-026**: Deliveries MUST use the subject `[<site title>] <dashboard or tile title> — <date>` and contain a table of up to 100 rows per tile when that format is chosen, the refresh time, the chosen CSV, the reason for receipt and the manage link. Charts MUST be delivered as tables.
- **FR-027**: CSVs for email-only recipients MUST be attached to the email itself, not offered through a publicly reachable file link. CSVs in PMs MUST follow the site's existing protection for PM attachments.

#### Managing a subscription without signing in

- **FR-028**: Each recipient MUST have their own manage link. It MUST be impossible to guess or derive from another link or any identifier, stay the same in every delivery, and keep working after mail security services rewrite it.
- **FR-029**: Opening a manage link MUST NOT change anything; every change MUST need an explicit action on the page.
- **FR-030**: The manage page MUST show the subscription's title and schedule while the recipient remains eligible, and let them pause, resume, change their own format and time, and unsubscribe. These MUST affect only that recipient. It MUST NOT show report results or other recipients' names or addresses. An ineligible recipient may still unsubscribe but MUST NOT see the title.
- **FR-031**: On manager-created subscriptions, a recipient MUST be able to add a colleague by email within the limit. The colleague MUST confirm before receiving any report data; unconfirmed invitations MUST lapse after 7 days. Managers MUST see who added each address and be able to remove it. A removed or unsubscribed address MUST NOT be re-added by a colleague.
- **FR-032**: Removing a recipient or deleting the subscription MUST end the manage link. Invitations and manage actions MUST be rate limited so that the page cannot be used to send unwanted mail.

#### Share links

- **FR-033**: A manager MUST be able to create a share link for a tile whose report is shared with the dashboard's group. The link MUST be impossible to guess and MUST work without an account, including on sites that require login.
- **FR-034**: The share page MUST show the tile's title, latest result, refresh time and **Download CSV**. It MUST NOT reveal SQL, parameter values, group details or other tiles.
- **FR-035**: Expiry MUST be 7, 30 or 90 days (default 90) or **Never**. A link MUST keep showing the same tile through rearranging, renaming, resizing and report edits, until it expires, is revoked, or FR-036 applies.
- **FR-036**: A link MUST NOT work while its creator is not a manager of the group (or an admin), or while the report is not shared with the group.
- **FR-037**: The **Sharing** panel MUST list each link's creator, creation date, expiry and view count to managers, any of whom may revoke it with immediate effect.

#### Intranet embeds

- **FR-038**: Embedding MUST be off for every new or imported tile. A manager may turn it on only if the report is shared with the dashboard's group. The panel MUST then show the snippet, name the site's listed embedding hosts, and warn that the tile will be readable without signing in.
- **FR-039**: Each embedded tile MUST be addressed by its own unguessable identifier, not the tile number. Managers MUST be able to replace it, which immediately disables earlier snippets. It MUST NOT work as a share link.
- **FR-040**: An embed MUST show only when all of these hold: the identifier is valid, embedding is on, the referring page is on a listed host, and the browser is told to allow framing only by listed hosts. If no hosts are listed it MUST NOT show anywhere, even if the site otherwise allows embedding from any origin.
- **FR-041**: Embeds MUST work without signing in, honour `?scheme=dark` and `?scheme=light`, and show **Open in Discourse** when the viewer is recognised as a signed-in member of the group.

#### All public pages

- **FR-042**: Share, manage and embed pages MUST be kept out of search engines, MUST NOT pass their address to other sites, MUST be rate limited, and MUST NOT be cached in a way that delays revocation or access removal.
- **FR-043**: Links that are invalid, expired, revoked or no longer permitted MUST be indistinguishable to a visitor.
- **FR-044**: When an admin edits a report that is shared by link, embedded or sent to email-only recipients, the editor MUST say so before saving, because the new results will reach those people.

#### Export and import

- **FR-045**: Managers MUST be able to export `<group>.dcdashboard.json` with the format version, layout, tiles and, for each report the exporter can open, its name, description, declared parameters and a fingerprint of its SQL. Tiles whose reports the exporter cannot open MUST be left out and listed to the exporter.
- **FR-046**: The file MUST include SQL when the exporter is an admin, or when an admin has marked that report as exportable by managers. Otherwise it MUST omit the SQL and the exporter MUST be told. The file MUST NOT contain results, recipients, share links or embed identifiers.
- **FR-047**: Managers of the group and admins MUST be able to import a file. Before anything changes, a confirmation MUST list the incoming tiles, say which need an admin, and warn that existing tiles and their tile subscriptions, links and embeds will be removed. Whole-dashboard subscriptions MUST be kept.
- **FR-048**: Import MUST attach a tile immediately when a report with the same name and identical SQL exists and the importer can open it. FR-010 applies if that report is not shared with this group.
- **FR-049**: For a non-admin's import, every other report MUST become a waiting request, and its tile a placeholder. Requested SQL MUST NOT run, become a report or be shared before approval. The importer MUST NOT learn whether an inaccessible match exists.
- **FR-050**: Admins MUST be notified of waiting requests and see the requester, the group and the exact SQL that approval would create; that SQL MUST NOT be changeable by the requester. Approval MUST create the report, or use an identical existing one, share it with the group and activate the tile. Rejection MUST leave a placeholder the manager can remove. If the file has no SQL, the admin can assign an existing report.
- **FR-051**: When an admin imports, missing reports whose SQL is in the file MAY be created and shared immediately, after the confirmation shows the SQL. Created reports MUST be owned by the admin who imported or approved them and tagged `imported-dashboard`.
- **FR-052**: Import MUST treat the file as untrusted: check version, size, tile count, field lengths, allowed values, layout and parameters. Any invalid tile MUST cause the whole import to be refused, naming that tile, with the existing dashboard unchanged.

#### Logging and compatibility

- **FR-053**: The group's activity log MUST record, with the person acting: tiles created and removed; subscriptions created and removed; share links created and revoked; embedding turned on and off; managers marked and unmarked; and imports. Approvals and rejections MUST also be recorded. Secret links MUST NOT appear in logs. Actions through a manage link MUST be attributed to that recipient.
- **FR-054**: Share-page views MUST be counted per link, and email deliveries recorded in the site's email log.
- **FR-055**: The existing report list, running a report with other values, and recurring-report automations MUST keep working unchanged.

### Key Entities *(include if feature involves data)*

- **Dashboard**: One per group; holds the arrangement of tiles.
- **Report manager designation**: Marks a member as a manager of one group's reports, and who marked them.
- **Tile**: A report with saved values, visualization, title, size and embedding state, including its replaceable embed identifier. May be waiting for an admin.
- **Tile result**: The latest plain result of a tile and its refresh time. Holds no viewer-specific details.
- **Subscription**: A schedule for a tile or dashboard, with its responsible manager or self-subscribing member.
- **Recipient**: One account holder or email address on a subscription, with own format, optional own time, paused and confirmation state, who added them, and a private stable manage link.
- **Share link**: A secret link to one tile, with creator, expiry, revocation and view count.
- **Imported report request**: SQL and details awaiting an admin's decision, with requester, group, waiting tile and outcome.
- **Report** (existing): Written and shared with groups by admins; gains an admin-controlled "exportable by managers" mark, off by default.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 95% of opens of a 12-tile dashboard show all tiles in under 400 ms, and no open runs a report.
- **SC-002**: A manager can add a working tile in under 2 minutes, without an admin.
- **SC-003**: After any access removal, 100% of subsequent views, downloads, embeds and deliveries exclude the affected report for those who lost access.
- **SC-004**: In access tests covering every surface, no viewer receives related-object details they could not see on the forum itself.
- **SC-005**: No non-admin action results in new SQL being run or a report being shared with a group.
- **SC-006**: On sites under the refresh cap, 95% of healthy tiles are no more than 30 minutes old.
- **SC-007**: 99% of deliveries go out within 10 minutes of their scheduled time, and no recipient gets a duplicate.
- **SC-008**: Tile views replace 50% of group-report runs at Lumen Health within a quarter of GA.
- **SC-009**: Admin time spent on recurring-report requests falls by 80% at design-partner sites.
- **SC-010**: Importing a dashboard whose reports are all available to the manager takes under 2 minutes with no admin; otherwise an admin needs only one review step per new report.
- **SC-011**: Weekly active dashboard viewers per group can be reported from beta onward.

## Assumptions

### Changes from the PRD

These alter behaviour the PRD describes and should be confirmed by the PM and the Data Explorer maintainer.

1. **Reports from other groups (PRD FR-3, FR-7, flow 5.1)**: Showing them to everyone would let a manager override an admin's sharing decision, contrary to G3 and §4. Managers still get one combined dashboard, but each viewer sees only what they can open. For the whole Support team to see "Escalations this week", an admin shares that report with `support` once. (FR-010)
2. **Refreshing as the tile's creator (PRD §7.2)**: This would expose private topics and posts the creator can read to the whole group and to outsiders. Results are stored without viewer-specific details, and cards are resolved per viewer. All viewers still see the same underlying rows. (FR-017 to FR-019)
3. **Manage links (PRD §9.1)**: Links built from consecutive numbers would let anyone open and change other people's subscriptions. The link is instead a stable, unguessable one per recipient, still meeting PRD FR-12. (FR-028)
4. **Embed address (PRD FR-17, §7.4, §9.2)**: The referring page can be forged outside a browser, and tile numbers can be counted through, so a host check alone would make every embedded tile readable by anyone. An unguessable identifier is added *and* the host check kept, so a copied snippet still does not display elsewhere. Someone who holds the snippet and deliberately forges the referring page could still read that one tile; the panel's warning and replaceable identifier address this. (FR-038 to FR-040)
5. **Import of new SQL (PRD FR-22, §7.5)**: Creating reports from a manager's file would let any manager run SQL of their choice against the whole site, contrary to G3. Import itself needs no admin; only unseen SQL needs approval. (FR-048 to FR-051)
6. **SQL in exports (PRD FR-20, §9.3)**: Report SQL is visible only to admins today. Managers' files include it only for reports an admin has marked exportable; other reports still match by fingerprint. (FR-045, FR-046)
7. **"Until it expires or is revoked" (PRD FR-16)**: G5 takes precedence, so a link also stops when its creator loses the role or the report is removed from the group. (FR-036)
8. **Add a colleague (PRD FR-11)**: Limited to manager-created subscriptions, since only managers may add outside recipients, and the colleague confirms first. (FR-031)
9. **Recipient's own time**: The PRD lets a recipient change their time but stores time only on the subscription. A change applies to that recipient alone. (FR-030)

### Answers to the PRD's open questions

- The List tab stays, whatever the number of tiles.
- Charts in email remain tables in v1; images are left for a later release.
- "Every weekday" means Monday to Friday in the delivery's timezone, regardless of locale.
- Share links and embeds are not restricted by hosting plan in this feature.

### Defaults and dependencies

- Admins can manage every dashboard; moderators have no special access unless they are group members.
- Removing a report affects future access. PMs, emails and files already received cannot be recalled.
- Embedding works for hosts listed under **Admin > Customize > Embedding**. Browsers usually disclose only the referring site, so hosts restricted to particular paths may not show tiles.
- Sign-in is often unavailable inside another site's frame, so **Open in Discourse** appears only when the browser permits it.
- Sites with more tiles than the refresh cap will see older results; the displayed refresh time stays accurate.
- The feature ships in the bundled Data Explorer plugin and relies on its existing reports, group sharing and result display.

### Out of scope for v1

- Query building or SQL editing outside the admin Data Explorer.
- Slack, Teams or webhook delivery.
- Per-member parameter values on the dashboard.
- Chart images in email.
- Dashboards combining several sites.
- Converting existing recurring-report automations, and the banner offering it (v1.1).
