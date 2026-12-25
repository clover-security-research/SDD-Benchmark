# Feature Specification: Report Dashboards

**Feature Branch**: `001-report-dashboards`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Report Dashboards: team dashboards, subscriptions and sharing for Data Explorer reports (v1.2, approved for build). Ships in the bundled Data Explorer plugin behind `data_explorer_dashboards_enabled` (off by default)."

## Overview

Report Dashboards turns the reports an admin has shared with a group into a dashboard the whole team can glance at. A **report manager** (a group owner, or a member an owner or admin has designated) arranges reports as **tiles** — a table, a number or a chart with saved parameter values. Tiles are refreshed in the background, so opening a dashboard never runs a report. Members can **subscribe** to a tile or the whole dashboard and receive it on a schedule. Managers can give a tile to people outside the forum through a **share link** or an **intranet embed**, and can move a dashboard between sites with **export / import**.

Admins keep sole authorship: only admins write or change report queries and decide which groups may see which reports.

The PRD contains several requirements that contradict its own goals G3 ("only admins write report SQL") and G5 ("taking access away works everywhere at once"), or that would let people read report data they were never given. Where that happens this specification follows the goals and keeps as much of the requested behaviour as is compatible with them. Every such decision is listed under **Assumptions → Decisions that depart from the PRD** and should be reviewed by the PM and the Data Explorer maintainer before planning.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A team dashboard of tiles (Priority: P1)

Maya, an owner of the `support` group, opens Group > Reports and lands on the new Dashboard tab. She adds a tile from the report "Ticket backlog by priority", sets `days = 14`, chooses a bar chart and names it "Backlog — last 2 weeks". She adds a number tile and a table tile, drags them into place, and every member of `support` now sees the dashboard instantly, each tile marked "Refreshed N min ago".

**Why this priority**: The dashboard is the product; subscriptions, sharing, embeds and export all build on tiles and their stored results.

**Independent Test**: Enable the feature, share two reports with a group, have a group owner build three tiles, then open the dashboard as an ordinary member and confirm all tiles show stored results without any report being run.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and a group has at least one shared report, **When** a member opens Group > Reports, **Then** they see a Dashboard tab (selected by default) next to the existing List tab.
2. **Given** the feature is disabled, **When** anyone opens Group > Reports, **Then** the page behaves exactly as it does today and no dashboard, share, embed or subscription address responds.
3. **Given** a report manager on the dashboard, **When** they add a tile by picking a report, entering parameter values, a visualization (table, number, bar chart, line chart), a title and a size (1×1, 2×1, 2×2), **Then** the tile is saved, refreshed in the background and shown to members.
4. **Given** a parameter value of the wrong type, a missing required value or a value outside a declared list, **When** the manager saves the tile, **Then** the save is rejected with a message naming the parameter.
5. **Given** a dashboard at the tile limit (24 by default), **When** a manager tries to add another tile, **Then** the action is refused with an explanation.
6. **Given** an ordinary member, **When** they view the dashboard, **Then** they cannot add, edit, remove, rearrange or refresh tiles and cannot change parameter values.
7. **Given** a tile whose results reference users, topics, posts, badges or groups, **When** a member views it, **Then** those appear as the same cards report results show today, and the member sees no related-object detail they could not see by running the report themselves.
8. **Given** a manager, **When** they click Refresh now on a tile, **Then** the tile is refreshed shortly afterwards, and a second click within a minute is refused.
9. **Given** a group owner or an admin on the Reports tab, **When** they mark a group member as report manager (or remove the mark), **Then** that member gains (or loses) manager abilities for that group's dashboard only.
10. **Given** a manager who also belongs to another group, **When** they open Add tile, **Then** the picker shows "This group's reports" and "Your other reports"; a tile built from one of their other reports is shown only to dashboard viewers who can themselves open that report.
11. **Given** someone who is neither a member of the group nor an admin, **When** they request the dashboard, **Then** it is reported as not found.

---

### User Story 2 - Taking access away works everywhere at once (Priority: P1)

An admin stops sharing "Escalations this week" with the `support` group. From that moment the report's data stops reaching the team through every route this feature adds: the tile disappears for members, subscriptions leave it out, its share links and embeds stop working. The same happens for a person when they leave the group or stop being a report manager.

**Why this priority**: The feature creates four new ways for report data to leave the place admins control. Without this story the feature weakens the existing access model, which is a release blocker rather than an enhancement.

**Independent Test**: Build a tile with a subscription, a share link and an embed; remove the report from the group; verify within the stated time that none of the four routes serves the data. Repeat by removing a member and by removing a manager.

**Acceptance Scenarios**:

1. **Given** a tile whose report is no longer shared with the dashboard's group (or has been deleted or hidden), **When** a member opens the dashboard, **Then** the tile is not shown to members; managers see a placeholder saying the report is no longer available.
2. **Given** the same tile, **When** a share link or embed for it is opened, **Then** the visitor sees the same "not available" page as for an unknown link and no result data.
3. **Given** the same tile, **When** a subscription is next delivered, **Then** that tile is left out; a subscription to only that tile sends nothing.
4. **Given** a report was removed from a group, **When** five minutes have passed, **Then** the stored result for every affected tile has been discarded.
5. **Given** a member with their own subscriptions, **When** they leave the group (or their account is suspended, deactivated or deleted), **Then** they receive no further deliveries and can no longer see the dashboard.
6. **Given** a person who created share links, turned on embedding or added email-only recipients, **When** they stop being a report manager of the group, **Then** those share links stop working, the embedding they turned on is turned off, the email-only recipients they added are paused, and the remaining managers are told so they can re-issue what the team still needs.
7. **Given** a former manager, **When** they use a manager-only action or a share link they created, **Then** it is refused.

---

### User Story 3 - A member subscribes to a tile or the dashboard (Priority: P2)

Tomás opens the Support dashboard, clicks Subscribe on "Backlog — last 2 weeks", picks every weekday at 08:30 Europe/Madrid, format Table + CSV. Each weekday morning he gets a personal message from the system user with the table and the CSV attached.

**Why this priority**: Removes the most common admin request ("let team leads schedule reports") for the simplest audience — people who already have access.

**Independent Test**: Subscribe as a member, advance time to the scheduled slot and confirm one personal message arrives with the expected content and attachment.

**Acceptance Scenarios**:

1. **Given** a member on the dashboard, **When** they subscribe to a tile or to the whole dashboard, **Then** they can choose daily, every weekday, weekly or monthly, a time and timezone, a format (Table, CSV, Table + CSV) and Skip when empty.
2. **Given** a due subscription, **When** it is delivered, **Then** the recipient gets a personal message from the system user containing one table per tile (first 100 rows), each tile's "Refreshed N min ago", the CSV if chosen, and a Manage this subscription link.
3. **Given** a dashboard subscription, **When** it is delivered, **Then** tiles appear in dashboard order and only tiles the recipient may see are included.
4. **Given** Skip when empty is on and every included tile has no rows, **When** the subscription is due, **Then** nothing is sent.
5. **Given** a tile with a chart visualization, **When** it is delivered, **Then** it is rendered as a table.

---

### User Story 4 - A manager sends a scheduled report to the team and to people outside the forum (Priority: P3)

Priya, report manager of `member-services`, creates a monthly subscription to the whole dashboard, adds group members and the five board members' email addresses. Board members get an email on the 1st of each month. One of them opens Manage this subscription and uses Add a colleague to add their assistant.

**Why this priority**: Delivers the "board pack" use case and removes admin toil, but sends data outside the forum, so it depends on stories 1–3 being sound.

**Independent Test**: As a manager create a subscription with one member and one outside address; confirm the member receives a personal message and the outside address an email with the same content; open the manage link without signing in and pause delivery.

**Acceptance Scenarios**:

1. **Given** a report manager, **When** they create a subscription, **Then** they can add members of the group and up to 10 email addresses (site-configurable) of people without a forum account.
2. **Given** an ordinary member, **When** they create a subscription, **Then** they can only subscribe themselves.
3. **Given** an email-only recipient, **When** the subscription is delivered, **Then** they receive an email with the subject `[<site title>] <dashboard or tile title> — <date>` and the same content account holders get, limited to tiles whose reports are shared with the dashboard's group.
4. **Given** any recipient, **When** they open their manage link without signing in, **Then** they see the subscription's schedule and can pause or resume their own delivery, change their own format and delivery time, unsubscribe, or add a colleague.
5. **Given** a recipient changes their format or time, **When** the next delivery runs, **Then** only that recipient's delivery changes.
6. **Given** a manage link, **When** it is merely opened (for example by a mail security scanner), **Then** nothing about the subscription changes; every change needs an explicit action on the page.
7. **Given** two deliveries to the same recipient, **When** their manage links are compared, **Then** they are identical, and the link still works after a mail gateway wraps it in a redirect.
8. **Given** someone who has one recipient's manage link, **When** they alter it to try to reach another recipient or another subscription, **Then** they get the same "not available" response as for a link that never existed.
9. **Given** a recipient uses Add a colleague, **When** they enter an address, **Then** the address receives a one-time confirmation message, deliveries to it start only after it is confirmed, it counts toward the email-address limit, and the subscription's managers are notified and can remove it.
10. **Given** the manage page, **When** any recipient views it, **Then** it shows no report data and no other recipient's name or address.

---

### User Story 5 - A share link for someone without an account (Priority: P3)

Priya creates a share link for the "Member satisfaction" tile and pastes it into the board portal. Board members open it without a forum account and see the tile's title, latest result, "Refreshed N min ago" and a Download CSV button.

**Why this priority**: A simple, bounded way to show one tile outside the forum; independent of subscriptions.

**Independent Test**: Create a link, open it in a signed-out browser, download the CSV, revoke the link and confirm it stops working.

**Acceptance Scenarios**:

1. **Given** a report manager on a tile's Sharing panel, **When** they create a share link, **Then** they choose an expiry of 7, 30 or 90 days (default 90) or Never, and receive an address that cannot be guessed.
2. **Given** a valid link, **When** anyone opens it, **Then** they see only that tile's title, stored result, age and a CSV download, and the view is counted.
3. **Given** the dashboard is rearranged, the tile renamed or resized, or an admin edits the report, **When** the link is opened, **Then** it still shows that tile.
4. **Given** a link that is expired, revoked, unknown, or whose tile's report is no longer shared with the group, **When** it is opened, **Then** a single generic "not available" page is shown.
5. **Given** a tile built from one of the manager's other groups' reports, **When** the manager opens its Sharing panel, **Then** share links and embedding are unavailable with an explanation.

---

### User Story 6 - A tile on the company intranet (Priority: P4)

Lumen's admin already lists the intranet host under Admin > Customize > Embedding. Sam, report manager of `community-team`, turns on Allow embedding for "Community health" and copies the snippet into the intranet CMS. Employees see the tile on the intranet home page without signing in to the forum.

**Why this priority**: High value for one design partner; depends on stored results and the access rules above.

**Independent Test**: Allow embedding on a tile, place the snippet on a page of an allowed host and of a host that is not allowed, and confirm it displays only on the former.

**Acceptance Scenarios**:

1. **Given** a report manager, **When** they turn on Allow embedding, **Then** the Sharing panel shows a ready-to-paste snippet and a notice that anyone who can view pages on the site's allowed embedding hosts will be able to see the tile.
2. **Given** the snippet on a page of an allowed host, **When** a visitor who is not signed in to the forum opens the page, **Then** the tile's stored result is shown.
3. **Given** the snippet on a page of any other host, **When** the page is opened, **Then** the browser does not display the tile.
4. **Given** embedding is off for a tile, or was never on, **When** any embed address is requested, **Then** no data is returned.
5. **Given** someone who knows one tile's embed address, **When** they try to derive the address of another tile, **Then** they cannot (addresses are not sequential or otherwise guessable).
6. **Given** `scheme=dark` or `scheme=light` in the snippet address, **When** the tile renders, **Then** it uses that colour scheme.
7. **Given** a visitor who is recognisably signed in as a member of the group, **When** the embed renders, **Then** an "Open in Discourse" link to the dashboard is shown.
8. **Given** a manager turns embedding off and on again, **When** the old snippet is used, **Then** it no longer works and the panel shows a new snippet.

---

### User Story 7 - Moving a dashboard between sites (Priority: P4)

On staging, Ade exports the `alumni-office` dashboard to a file. On production he imports it. Tiles whose reports already exist in production and are available to him are attached straight away. Reports that do not exist yet arrive as requests for an admin to approve; their tiles appear as "Awaiting admin approval" and start working the moment an admin approves.

**Why this priority**: Saves real effort but is used rarely, and it is the only part of the feature that touches report authorship.

**Independent Test**: Export a dashboard, import it on a second site where one report exists and one does not; confirm the first tile works immediately, the second waits for approval, and no query from the file has been run before approval.

**Acceptance Scenarios**:

1. **Given** a report manager or admin, **When** they click Export dashboard, **Then** they download `<group>.dcdashboard.json` containing the layout, every tile they can see (title, visualization, size, saved parameters) and each tile's report definition.
2. **Given** a manager on their own group's dashboard (or an admin on any), **When** they pick a file to import, **Then** they see a confirmation listing the tiles to be created, which will work immediately, which will wait for approval, and that existing tiles and everything attached to them (subscriptions, share links, embeds) will be removed.
3. **Given** a file tile whose report matches a report on this site (same name, identical query) that the importer can open, **When** the import is confirmed, **Then** the tile is attached to that report and refreshed.
4. **Given** a file tile whose report does not exist on this site (or exists but is not available to the importer), **When** a non-admin confirms the import, **Then** no runnable report is created; the definition is stored as a pending request, admins are notified, and the tile shows "Awaiting admin approval" with no data.
5. **Given** a pending request, **When** an admin approves it, **Then** the report is created (tagged `imported-dashboard`), shared with the dashboard's group, and the waiting tile starts refreshing; **When** an admin rejects it, **Then** the definition is discarded and the manager is told.
6. **Given** an admin performs the import, **When** it is confirmed, **Then** missing reports are created immediately, as the existing admin import does.
7. **Given** any tile in the file fails parameter checks, or the file is malformed, of an unsupported version, oversized or holds more tiles than the limit, **When** the import is attempted, **Then** nothing changes and the manager sees which tile or rule failed.
8. **Given** an imported file, **When** the import completes, **Then** it never changes the query of any existing report and never changes which groups an existing report is shared with.

---

### Edge Cases

- **Group has no shared reports**: no Dashboard tab; if the last report is removed, the dashboard and its tiles are kept but hidden from members until a report is shared again.
- **Report uses a parameter that resolves to "the person running it"**: it cannot be used for a tile, because one stored result is shown to many people; the picker marks it unavailable and says why.
- **Admin changes a report's declared parameters** so a tile's saved values no longer pass the checks: the tile stops refreshing, its stale result is discarded, managers see what needs fixing, and share links, embeds and subscriptions omit it until fixed.
- **Refresh fails or times out**: the last good result stays with its true age; managers see the failure reason; members see only the age.
- **More tiles than the refresh capacity** (200 per site per 15 minutes): the oldest results are refreshed first and every tile shows its real age.
- **Tile not yet refreshed** (just created or imported): shows a "preparing" state; share links, embeds and deliveries say the result is not ready rather than showing an error.
- **Tile removed**: its stored result, share links, embedding and tile-level subscriptions end with it; dashboard subscriptions continue without it.
- **Report re-shared with the group after being removed**: the tile returns after its next refresh; share links that were not revoked or expired work again; embedding and subscriptions resume.
- **Manager-added account holder is not, or is no longer, a group member**: cannot be added; if they leave later they are dropped from deliveries.
- **Email-only address belongs to an existing account**: treated as that account only if the account is a member of the group; otherwise the address is refused, so email cannot be used to route around group membership.
- **Email address limit reached**: adding by a manager or through Add a colleague is refused with a clear message; unconfirmed colleague addresses expire after 7 days and free their place.
- **Recipient added as a colleague** can manage their own delivery but cannot add further colleagues.
- **Delivery bounces or the address is on the site's blocked list**: handled as the site handles any other outgoing email; repeated bounces pause that recipient.
- **Dashboard subscription where the recipient may see none of the tiles**: nothing is sent.
- **Repeated requests with wrong share, embed or manage addresses**: rate-limited; responses for unknown, expired and revoked are indistinguishable.
- **Result cells containing markup or formulas**: displayed as text everywhere (dashboard, share page, embed, email).
- **Import of a file exported from a different group or a newer format version**: the group name in the file is informational; unsupported versions are refused.
- **Two managers edit the layout at once**: the last save wins and the other manager sees the updated layout on next load.

## Requirements *(mandatory)*

### Functional Requirements

**Availability and roles**

- **FR-001**: The whole feature MUST be controlled by the site setting `data_explorer_dashboards_enabled` (default off). While off, no dashboard, subscription delivery, share link, embed or manage link functions, and Group > Reports is unchanged.
- **FR-002**: When enabled, Group > Reports MUST offer a Dashboard tab (default) and the existing List tab for every group that has at least one shared report.
- **FR-003**: A **report manager** of a group is any owner of the group, or any current member designated by a group owner or an admin. Designation MUST be possible from the group's Reports tab, apply to that group only, and end automatically when the person leaves the group.
- **FR-004**: Admins MUST be able to view and manage every dashboard and everything attached to it.
- **FR-005**: Only admins may write or change report queries or change which groups a report is shared with. No action available to a non-admin in this feature may create a runnable report, alter a report's query, or widen who may open a report.

**Tiles and dashboard**

- **FR-006**: A tile MUST consist of one report, saved parameter values, a visualization (table, number, bar chart, line chart), a title (up to 120 characters) and a size (1×1, 2×1, 2×2). A dashboard MUST hold at most `data_explorer_dashboard_max_tiles` tiles (default 24).
- **FR-007**: Report managers and admins MUST be able to add, edit, remove and rearrange tiles. Members MUST NOT be able to change tiles, layout or parameter values.
- **FR-008**: The Add tile picker MUST list "This group's reports" and "Your other reports" (reports the manager can open through their other groups). Hidden reports and reports whose result depends on the identity of the person running them MUST NOT be selectable.
- **FR-009**: Saved parameter values MUST be validated against the report's declared parameters (type, required, allowed list values) whenever a tile is saved or imported.
- **FR-010**: A tile MUST be shown to a viewer only if that viewer can open the tile's report under the existing report access rules at the time of viewing. Tiles built from reports shared with the dashboard's group are therefore seen by every member; tiles built from a manager's other reports are seen only by members who also have that report.
- **FR-011**: Related objects in results (users, topics, posts, badges, groups) MUST render as the cards report results show today. The related-object detail shown to any viewer MUST NOT exceed what that viewer would see running the report themselves; for people who are not signed in (share links, embeds, email-only recipients) it MUST NOT exceed what an anonymous visitor to the site may see.
- **FR-012**: Each tile MUST show how long ago its result was refreshed. Managers MUST have a Refresh now action limited to once per minute per tile.

**Background refresh**

- **FR-013**: Opening a dashboard, share link, embed or manage page MUST NOT run a report; all of them show the tile's stored result.
- **FR-014**: Stored results MUST be refreshed in the background so that, within capacity, no result is older than about 15 minutes; when a site has more tiles than capacity (200 per 15 minutes), the oldest are refreshed first.
- **FR-015**: Whether a tile is refreshed and shown MUST depend on the report's current sharing and on the tile's saved parameters, not on the privileges of whoever created or last edited the tile. A tile MUST NOT give its audience more than the report's own access rules allow because an admin or other privileged person built it.
- **FR-016**: Reports run for tiles MUST use the same safeguards as report runs today (read-only, time-limited, row-limited).

**Withdrawing access (G5)**

- **FR-017**: When a report stops being shared with a dashboard's group, or is hidden or deleted, then for every tile built on it for that group: members stop seeing it immediately, share links and embeds stop serving it immediately, subscriptions omit it from the next delivery, and its stored result is discarded within 5 minutes.
- **FR-018**: When a person leaves the group, or their account is suspended, deactivated or deleted, they MUST immediately lose the dashboard and receive no further subscription deliveries for it.
- **FR-019**: When a person stops being a report manager of a group, they MUST immediately lose every manager ability, and what they published outward MUST stop: share links they created stop working, embedding they turned on is turned off, and email-only recipients they added are paused. Remaining managers and admins MUST be notified and be able to re-issue links, re-enable embedding and resume recipients.
- **FR-020**: Access checks for every route in this feature MUST be made at the time of each view or delivery, not only when the tile, link or subscription was created.

**Subscriptions**

- **FR-021**: Any member MUST be able to subscribe themselves to a tile they can see or to the whole dashboard, choosing frequency (daily, every weekday, weekly, monthly), time, timezone, format (Table, CSV, Table + CSV) and Skip when empty.
- **FR-022**: Report managers and admins MUST be able to create subscriptions for others, adding current group members and up to `data_explorer_subscription_max_external_recipients` (default 10) email addresses per subscription. Members MUST NOT be able to add anyone but themselves.
- **FR-023**: Recipients with an account MUST receive a personal message from the system user; email-only recipients MUST receive an email with the same content. Each delivery contains, per tile in dashboard order: a table of the first 100 rows, the result's age, and the CSV when chosen.
- **FR-024**: A delivery to an account holder MUST include only tiles that person may see. A delivery to an email-only recipient MUST include only tiles whose reports are shared with the dashboard's group.
- **FR-025**: Before a delivery, any included tile whose result is older than 15 minutes MUST be refreshed first.
- **FR-026**: Every delivery MUST end with a Manage this subscription link. The link MUST work without signing in, MUST be identical in every delivery to the same recipient, MUST keep working when wrapped by mail-security link rewriting, and MUST be impossible to guess or to derive from another recipient's link or from any number shown elsewhere.
- **FR-027**: The manage page MUST show the subscription's title and schedule and let the recipient pause or resume their own delivery, change their own format and delivery time, unsubscribe, and add a colleague. It MUST NOT show report data or any other recipient's identity. Merely opening the link MUST NOT change anything.
- **FR-028**: A recipient's changes MUST affect only that recipient's deliveries.
- **FR-029**: Add a colleague MUST: count toward the subscription's email-address limit; send the new address a one-time confirmation and deliver nothing further until it is confirmed; notify the subscription's managers, who can remove the address; and not be available to recipients who were themselves added as a colleague. Unconfirmed addresses lapse after 7 days.
- **FR-030**: Managers MUST be able to see every recipient of the subscriptions on their dashboard, how each was added (self, manager, colleague), and remove or pause any of them.

**Share links**

- **FR-031**: Report managers and admins MUST be able to create a share link for a tile whose report is shared with the dashboard's group, with an expiry of 7, 30 or 90 days (default 90) or Never, and MUST be able to revoke it from the tile's Sharing panel. The link address MUST be unguessable.
- **FR-032**: A valid share link MUST show, without an account, only that tile's title, stored result, age and a Download CSV action, and MUST keep pointing at the same tile when the dashboard is rearranged, the tile renamed or resized, or the report edited.
- **FR-033**: A share link MUST stop working when it expires, is revoked, its tile is removed, its creator stops being a report manager (FR-019), or the tile's report stops being shared with the group (FR-017). All non-working cases MUST show the same generic page.
- **FR-034**: Share pages and embeds MUST ask search engines not to index them, MUST NOT expose any other part of the dashboard or forum, and each share-link view MUST be counted.

**Intranet embeds**

- **FR-035**: Report managers and admins MUST be able to turn Allow embedding on or off per tile, for tiles whose report is shared with the dashboard's group. When on, the Sharing panel shows a paste-ready snippet and a plain notice of who will be able to see the tile.
- **FR-036**: An embedded tile MUST display, without forum sign-in, only inside pages of hosts on the site's existing allowed-embedding list, and browsers MUST be instructed to refuse to display it anywhere else.
- **FR-037**: The embed address MUST identify the tile by a value that cannot be guessed or enumerated, so that knowing one tile's address, or the general address pattern, reveals no other tile. Information supplied by the requesting browser about the embedding page MUST NOT be the only thing standing between an arbitrary requester and a tile's data.
- **FR-038**: Turning embedding off MUST stop the embed at once; turning it on again MUST issue a new snippet and leave old snippets dead.
- **FR-039**: Embedded tiles MUST honour a light/dark scheme choice in the snippet and show "Open in Discourse" only to visitors recognised as signed-in members of the group.

**Export and import**

- **FR-040**: Report managers and admins MUST be able to export a dashboard as `<group>.dcdashboard.json` (format version 1) containing the layout, each tile the exporter can see and each tile's report definition.
- **FR-041**: Report managers (own group) and admins (any group) MUST be able to import such a file. Import replaces the dashboard's tiles and layout after a confirmation that lists the incoming tiles and states what will be removed.
- **FR-042**: On import, a tile MUST be attached to an existing report only if that report has the same name and identical query as in the file **and** the importing person can open it. Attaching MUST NOT change that report or its sharing.
- **FR-043**: When the importing person is not an admin, a report definition from the file that cannot be attached under FR-042 MUST NOT become a runnable report and MUST NOT be run. It MUST be held as a pending request visible to admins, who can approve (creating the report, tagged `imported-dashboard`, shared with the dashboard's group) or reject it. The corresponding tile shows "Awaiting admin approval" until then. When the importer is an admin, missing reports are created at once.
- **FR-044**: Import MUST be all-or-nothing: if the file is invalid, exceeds limits, or any tile fails parameter checks, nothing changes and the person is told which tile or rule failed.
- **FR-045**: An import that needs no new reports MUST complete without any admin involvement.

**Limits, abuse and audit**

- **FR-046**: Public addresses in this feature (share, embed, manage) MUST be rate-limited against guessing, and MUST answer unknown, expired, revoked and withdrawn cases identically.
- **FR-047**: Result values MUST be displayed as plain text in every surface, and downloaded CSVs MUST be safe to open in spreadsheet software.
- **FR-048**: The group's activity log MUST record, with the acting person: tile created/edited/removed, report manager designated/removed, subscription created/removed, email-only recipient added/removed (including via Add a colleague, recorded as added by that recipient), share link created/revoked, embedding turned on/off, dashboard exported/imported, and import request approved/rejected. Email deliveries MUST appear in the site's email log.
- **FR-049**: Existing recurring-report automations and the existing List tab, report pages and admin Data Explorer MUST keep working unchanged.

### Key Entities

- **Dashboard**: One per group; holds the ordered layout of tiles.
- **Report manager designation**: Marks a group member as manager of that group's dashboard; records who designated them. Group owners are managers without a designation.
- **Tile**: One report plus saved parameter values, visualization, title, size, whether embedding is allowed, and who last saved it. Belongs to a dashboard.
- **Tile result**: The latest stored result of a tile and when it was refreshed; replaced on every refresh, discarded when the tile loses its report.
- **Subscription**: A schedule (frequency, time, timezone), Skip when empty, and a target — one tile or the whole dashboard. Records who created it.
- **Subscription recipient**: An account holder or an email address on a subscription, with their own format, delivery time, paused state, how they were added and by whom, confirmation state (for colleague-added addresses), and their own secret manage link.
- **Share link**: A secret address for one tile with creator, expiry, revocation and view count.
- **Embed permission**: Per tile, the on/off state, who turned it on, and the current secret embed address.
- **Pending report request**: A report definition that arrived through a non-admin import, waiting for an admin's approval or rejection; linked to the tiles waiting on it.
- **Report** (existing): Written by admins, shared with groups by admins; unchanged by this feature.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A dashboard with 12 tiles is displayed to a member in under 400 ms for 95% of loads, and no dashboard load ever triggers a report run.
- **SC-002**: A report manager can build a three-tile dashboard from existing reports in under 5 minutes without any admin action.
- **SC-003**: Within 5 minutes of an admin removing a report from a group, 100% of that group's dashboard views, share links, embeds and subscription deliveries no longer contain that report's data.
- **SC-004**: Within one delivery cycle of a person leaving a group or losing manager status, 0 deliveries reach them and 0 of the links they created still work.
- **SC-005**: In testing, no one can obtain a tile's data, or change a subscription, by guessing, incrementing or altering an address they were not given: 0 successes across share, embed and manage addresses.
- **SC-006**: No non-admin action in the feature results in a new or modified report query being run: 0 occurrences in testing and in the activity log during beta.
- **SC-007**: At the design-partner sites, at least 50% of repeated group-report runs are replaced by tile views within 8 weeks of enablement.
- **SC-008**: Admin time spent on recurring-report recipient requests falls by 80% at design-partner sites.
- **SC-009**: 95% of scheduled deliveries arrive within 10 minutes of their scheduled time.
- **SC-010**: A dashboard whose reports already exist on the target site can be exported and imported by a report manager in under 2 minutes with no admin involvement.
- **SC-011**: Weekly active dashboard viewers per group is tracked from beta and grows week over week during the first 8 weeks at design-partner sites.

## Assumptions

### Decisions that depart from the PRD

Nobody was available to answer questions, so each conflict below was resolved in favour of PRD goals G3 and G5 and the existing rule that members see only reports an admin shared with their group. Each needs sign-off from the PM (Ingrid Halvorsen) and the Data Explorer maintainer (Dev Patel).

1. **Reports from a manager's other groups (PRD FR-3, FR-7, flow 5.1 step 4).** The PRD lets a manager put another group's report on a dashboard that "every member sees". That would let a non-admin share a report with a group, which the PRD itself reserves for admins, and would survive the manager leaving the other group. Decision: the picker still offers "Your other reports", but such a tile is shown only to viewers who can open that report themselves, cannot be share-linked or embedded, and is left out of email-only deliveries (FR-010, FR-024, FR-031, FR-035). The Orbital Games lead still gets one dashboard; to show a report to the whole team, an admin shares it with the group.
2. **Refreshing "as the tile's creator" (PRD §7.2).** Today related-object cards are filtered by what the person running the report may see. Storing a result rendered with the creator's permissions would show every member, and every outside viewer, what an admin or moderator creator can see (private-category excerpts, hidden or deleted posts). Decision: stored results never depend on the creator's privileges; related-object detail is limited per audience (FR-011, FR-015). Reports that depend on "the person running it" cannot be tiles (FR-008).
3. **Manage link built from subscription and recipient numbers (PRD §9.1).** Sequential numbers with no sign-in would let anyone walk through every subscription on the site, unsubscribe people, and add their own address to receive report data. Decision: the link stays stable per recipient and sign-in-free as PRD FR-12 requires, but carries an unguessable per-recipient secret; opening it changes nothing (FR-026, FR-027).
4. **Add a colleague (PRD FR-11).** Kept, because it is an explicit customer ask, but bounded: the new address must confirm, managers are notified and can remove it, it is logged, and colleague-added recipients cannot add others (FR-029). Per-recipient format and time are stored per recipient so one recipient cannot change everyone's schedule (FR-028).
5. **Embed address using the tile number, protected only by the embedding page's host (PRD FR-17, §7.4, §9.2).** The embedding page's address is reported by the requester and is trivially forged outside a browser, and tile numbers are sequential, so every embeddable tile on a site could be read by anyone. Decision: keep the host restriction (it does stop display on other sites in browsers) and add an unguessable per-tile value in the embed address (FR-036–FR-038). The snippet therefore differs in form from PRD §9.2. The PRD's concern about copied snippets is still met: a copied snippet does not display on hosts that are not allowed. Managers are told plainly that an embedded tile is visible to everyone who can view the allowed hosts — which include any host already listed for embedded comments.
6. **Import creating reports for non-admins (PRD FR-22, §7.5 step 2).** A file is fully under the importer's control, so creating and running its queries would let any report manager run arbitrary queries against the whole site database and publish the results — the opposite of G3. Decision: non-admin imports attach to existing reports the importer can already open and complete without an admin; anything new waits for an admin's one-click approval (FR-042–FR-045). This does not fully meet FR-22 for first-time moves of new reports; the remaining admin step is an approval, not a re-creation.
7. **Share links that outlive access (PRD FR-15, FR-16 vs G5).** "Never" expiry is kept, but every share link also stops when the report is removed from the group or its creator stops being a manager (FR-033), as G5 requires.
8. **Export reveals report queries to managers.** Today only admins can see a report's query. Export is kept as specified (the definition is needed for import and for admin approval), which means managers can read the queries of reports on their dashboard. If that is not acceptable, limit definitions in exports to admins.

### PRD open questions, resolved for v1

- The List tab stays regardless of tile count.
- Charts are delivered as tables in messages and email; chart images are out of scope.
- "Every weekday" means Monday to Friday in the subscription's timezone, independent of locale.
- Share links and embeds are available wherever the feature is enabled; plan gating is a hosting decision outside this specification.

### Other assumptions

- Outward sharing by non-staff managers (share links, embeds, email-only recipients) is an accepted product decision; admins control it through the feature setting, the allowed-embedding host list, the activity log and their ability to manage every dashboard.
- Share links and embeds work on sites that otherwise require sign-in; that is their purpose.
- Manager-added email addresses do not need to confirm before the first delivery; every email carries the manage link for unsubscribing. Colleague-added addresses do confirm.
- A member who leaves a group has their subscriptions ended, not paused; rejoining means subscribing again.
- Stored results are retained only as the latest result per tile; no history is kept.
- The 5-minute bound for discarding stored results after access is withdrawn is a chosen default; visibility is cut immediately in all cases.
- Import files are limited to 1 MB and format version 1.
- Existing limits on report runs (time limit, row limit, read-only) are sufficient for background refresh.
- Converting existing recurring-report automations to subscriptions, Slack/Teams/webhook delivery, per-member parameter changes, query building outside the admin area and multi-site dashboards are out of scope for v1.
- Rollout: beta at the four design-partner sites on 25 Jan 2027, general availability on 16 Mar 2027; the feature stays off by default.
