# Feature Specification: Report Dashboards

**Feature Branch**: `001-report-dashboards`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Report Dashboards: team dashboards, subscriptions and sharing for Data Explorer reports (v1.2, approved for build). Ships in the bundled Data Explorer plugin behind `data_explorer_dashboards_enabled` (off by default)."

## Overview

Report Dashboards turns the reports an admin has shared with a group into a dashboard the whole team can glance at. A **report manager** (a group owner, or a member marked as report manager) arranges reports as **tiles** — a table, a number or a chart with saved parameter values. Tiles are refreshed in the background, so opening the dashboard never runs a report. Members can **subscribe** to a tile or the whole dashboard and receive it on a schedule by personal message or email. Managers can give a tile to people outside the forum through a **share link** or an **intranet embed**, and can move a dashboard between sites with **export / import**.

Admins keep what only they do today: writing report SQL and deciding which groups get which reports.

Where the PRD's goals conflict with its own design details, this specification follows the goals (in particular G3 "admins keep authorship" and G5 "taking access away works everywhere at once"). Every such decision is listed under [Decisions that depart from the PRD](#decisions-that-depart-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build and view a team dashboard (Priority: P1)

Maya, an owner of the `support` group, opens Group > Reports, switches to the Dashboard tab and adds tiles: a bar chart of "Ticket backlog by priority" with `days = 14`, a number tile for median first response time, and a table of unanswered topics. She drags the tiles into place. Tomás, a member of the group, opens the dashboard and sees every tile at once, each marked "Refreshed N min ago", without waiting for any report to run.

**Why this priority**: The dashboard is the product; every other capability (subscriptions, sharing, embeds, export) delivers tiles that must exist first. It alone removes the "open five reports every morning" problem.

**Independent Test**: With the feature enabled and a group that has at least one shared report, a group owner adds three tiles of different visualizations and arranges them; a plain member then loads the dashboard and sees all three with a refresh time, and no report is executed by the page load.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and a group has at least one report shared with it, **When** a member opens Group > Reports, **Then** a Dashboard tab is shown and selected by default next to the existing List tab.
2. **Given** the feature is disabled, **When** anyone opens Group > Reports, **Then** the page behaves exactly as it does today and no dashboard, share link, embed or subscription address responds.
3. **Given** a report manager on the dashboard, **When** they add a tile by picking a report, entering parameter values, choosing a visualization, a title and a size, **Then** the tile appears on the dashboard and shows a result after its first background refresh.
4. **Given** a report with a required parameter, **When** the manager saves a tile without a value, with a value of the wrong type, or with a value outside a declared list, **Then** the tile is not saved and the manager is told which parameter is wrong.
5. **Given** a dashboard at the tile limit (24 by default), **When** a manager tries to add another tile, **Then** it is refused with an explanation.
6. **Given** a member who is not a report manager, **When** they view the dashboard, **Then** they see no controls to add, edit, remove, rearrange, share or refresh tiles, and requests to do so are refused.
7. **Given** a tile whose result contains users, topics, posts, badges or groups, **When** a member views it, **Then** those values show as the same detail cards report results use today, limited to content that member could see elsewhere in the forum.
8. **Given** a manager viewing a tile, **When** they use Refresh now, **Then** the tile is refreshed in the background and a second request for the same tile within one minute is refused.
9. **Given** a group owner or an admin on the group's Reports tab, **When** they mark a group member as report manager (or unmark them), **Then** that member gains (or loses) manager abilities on that group's dashboard only.
10. **Given** a person who is not a member of the group and not an admin, **When** they request the dashboard, **Then** they are told it does not exist.

---

### User Story 2 - Taking access away works everywhere at once (Priority: P1)

An admin stops sharing "Ticket backlog by priority" with the `support` group. From that moment the tile shows as unavailable on the dashboard, is left out of subscription deliveries, and its share links and embeds stop showing data — including the last stored result. Separately, when Tomás leaves the group his subscriptions stop; when Maya stops being a report manager, the share links, embeds and team subscriptions she created stop working until a current manager takes them over.

**Why this priority**: Stored results travel to email, public links and other websites. Without this guarantee, the feature would turn every past sharing decision into a permanent one and undermine the admin's control over who sees a report. It must hold for every slice as that slice ships.

**Independent Test**: Create a tile, a subscription, a share link and an embed for one report; remove the report from the group; verify all four surfaces stop showing the report's data, and return when the report is shared with the group again.

**Acceptance Scenarios**:

1. **Given** a tile on a report shared with the group, **When** an admin removes the report from the group, deletes it or hides it, **Then** the tile shows "no longer available" on the dashboard with no data, and its previously stored result is not served anywhere.
2. **Given** the situation above, **When** a share link or embed for that tile is opened, **Then** a neutral "not available" page is shown.
3. **Given** the situation above, **When** a subscription delivery is due, **Then** the tile is left out; if nothing else is left to deliver, nothing is sent.
4. **Given** a member subscribed to a tile or dashboard, **When** they leave or are removed from the group, **Then** no further deliveries reach them and their manage link no longer shows dashboard information.
5. **Given** share links, embeds and team subscriptions created by a report manager, **When** that person leaves the group or stops being a report manager, **Then** those links, embeds and subscriptions are suspended and are listed for the group's current managers, who can reinstate (taking over ownership) or remove them.
6. **Given** an admin changes a report's SQL or parameters so that a tile's saved values are no longer valid, **When** the tile is next refreshed, **Then** the tile shows "needs attention" to managers and its stale result is not shown or delivered.
7. **Given** access was removed and later restored, **When** the next refresh completes, **Then** the tile and any non-revoked, non-expired links work again without being recreated.

---

### User Story 3 - Subscribe yourself to a tile or dashboard (Priority: P2)

Tomás clicks Subscribe on "Backlog — last 2 weeks", picks every weekday at 08:30 Europe/Madrid, format Table + CSV. Each weekday morning he gets a personal message from the system user with the table and the CSV attached.

**Why this priority**: Scheduled delivery to forum members is the most requested ask ("let team leads schedule reports", 88 tickets) and needs no outside-the-forum exposure.

**Independent Test**: A member subscribes to a tile with a schedule a few minutes away and receives one personal message with the tile's latest result in the chosen format at the chosen time.

**Acceptance Scenarios**:

1. **Given** a group member on the dashboard, **When** they subscribe to a tile or to the whole dashboard and choose a frequency (daily, every weekday, weekly, monthly), a time, a timezone, a format (Table, CSV, Table + CSV) and Skip when empty, **Then** the subscription is saved and shown as active.
2. **Given** an active subscription, **When** the scheduled time arrives, **Then** the member receives a personal message from the system user containing the latest result and a "Refreshed N min ago" note, in their chosen format.
3. **Given** a dashboard subscription, **When** it is delivered, **Then** it contains every tile the recipient is allowed to see, in dashboard order.
4. **Given** Skip when empty is on and every tile in the delivery has no rows, **When** the scheduled time arrives, **Then** nothing is sent.
5. **Given** a tile rendered as a chart, **When** it is delivered, **Then** it appears as a table (first 100 rows) with the full result in the CSV when CSV was chosen.
6. **Given** a member with a subscription, **When** they open their manage page, **Then** they can pause, resume, change format and time, or unsubscribe.

---

### User Story 4 - Subscriptions for the team and for people outside the forum (Priority: P3)

Priya, report manager of `member-services`, creates a monthly subscription to the whole dashboard and adds the five board members' email addresses. Board members get an email on the 1st of each month. One opens Manage this subscription and uses Add a colleague to add their assistant.

**Why this priority**: Removes the monthly admin work of maintaining recipients, and reaches people who never sign in. It depends on Story 3 and introduces delivery to people outside the forum, so it comes after.

**Independent Test**: A manager creates a subscription with two group members and two external addresses; the members get personal messages and the external addresses get emails with the same tables; one external recipient pauses their own delivery from the manage link without signing in and the others are unaffected.

**Acceptance Scenarios**:

1. **Given** a report manager, **When** they create a subscription and add group members and email addresses, **Then** the subscription is saved if it has no more than the allowed number of external addresses (10 by default) and every account recipient is a member of the group.
2. **Given** a subscription with external recipients, **When** it is delivered, **Then** external recipients receive an email with the same tables as account holders, except that detail cards are limited to publicly visible content and tiles not eligible for outside sharing are left out.
3. **Given** any delivery, **When** the recipient reads it, **Then** it ends with a Manage this subscription link that is the same in every delivery to that recipient.
4. **Given** a recipient's manage link, **When** it is opened without signing in, **Then** the page shows the subscription's schedule and that recipient's own settings, and offers pause/resume, format and time changes, unsubscribe and Add a colleague — and shows no report data and no other recipients' addresses.
5. **Given** a manage link, **When** someone alters any part of the address, **Then** they reach a neutral "not found" page; knowing one recipient's link gives no way to derive another's.
6. **Given** a recipient uses Add a colleague, **When** they enter an email address and the external limit has room, **Then** the colleague receives a confirmation email, is added only after confirming, gets their own manage link, and the addition is visible to the group's managers, who can remove it.
7. **Given** a recipient changes their format or time, **When** the next delivery runs, **Then** only that recipient's delivery changes.
8. **Given** a mail-security service rewrites or pre-fetches the manage link, **When** the recipient later clicks it, **Then** it still works and nothing was changed by the pre-fetch (opening the link alone never pauses, unsubscribes or adds anyone).

---

### User Story 5 - Share a tile with a link (Priority: P4)

Priya creates a share link for the "Member satisfaction" tile and pastes it into the board portal. Board members open it without an account and see the tile's title, latest result, when it was refreshed and a Download CSV button.

**Why this priority**: Serves outside viewers with the least setup, but exposes data beyond the forum, so it follows the in-forum stories.

**Independent Test**: A manager creates a link with a 7-day expiry, opens it in a signed-out browser and sees the tile; after revoking it, the same address shows "not available".

**Acceptance Scenarios**:

1. **Given** a report manager on a tile's Sharing panel, **When** they create a share link and choose an expiry of 7, 30, 90 days (default 90) or Never, **Then** they get an address containing an unguessable code, after confirming a notice that anyone with the link can read the tile.
2. **Given** a valid share link, **When** anyone opens it, **Then** they see the tile's title, latest stored result, "Refreshed N min ago" and Download CSV, and nothing else about the dashboard, group or forum members.
3. **Given** a share link, **When** the dashboard is rearranged, the tile renamed or resized, or the report edited by an admin, **Then** the link keeps showing that same tile.
4. **Given** a share link that is expired, revoked, suspended or never existed, **When** it is opened, **Then** the same neutral "not available" page is shown in every case.
5. **Given** a tile's Sharing panel, **When** a manager or admin views it, **Then** they see every link for the tile with who created it, when it expires, how often and when it was last viewed, and can revoke each.
6. **Given** the tile is deleted, **When** its share links are opened, **Then** they show "not available".

---

### User Story 6 - Embed a tile in the intranet (Priority: P5)

Lumen's admin has already listed the intranet host under Admin > Customize > Embedding. Sam turns on Allow embedding for the "Community health" tile and pastes the snippet into the intranet home page. Employees see the tile there without signing in to the forum.

**Why this priority**: High value for one design partner, but depends on site-level embedding configuration and has the widest audience, so it follows share links.

**Independent Test**: With an allowed host configured, a manager turns on embedding, places the snippet on a page of that host and sees the tile in a signed-out browser; the same snippet on a page of another host shows nothing.

**Acceptance Scenarios**:

1. **Given** a report manager on a tile's Sharing panel, **When** they turn on Allow embedding, **Then** they are told that anyone who can obtain the snippet's address can read the tile, and after confirming they get a snippet whose address contains an unguessable code specific to that tile.
2. **Given** an embedded tile on a page of a host listed in the site's Embedding settings, **When** a signed-out person opens that page, **Then** the tile shows its latest stored result and refresh time.
3. **Given** the same snippet placed on a host that is not listed, **When** the page is opened in a browser, **Then** the tile is not displayed.
4. **Given** no hosts are listed in the site's Embedding settings, **When** a manager opens the Sharing panel, **Then** Allow embedding is unavailable with an explanation that an admin must list a host first.
5. **Given** an embed, **When** the manager turns Allow embedding off, **Then** the snippet stops working immediately; turning it on again produces a new snippet and the old one stays dead.
6. **Given** an embedded tile, **When** the address asks for the dark or light scheme, **Then** the tile is drawn in that scheme.
7. **Given** a viewer the forum recognises as a signed-in member of the group, **When** they view the embed, **Then** an "Open in Discourse" link to the dashboard is shown; other viewers see no such link.

---

### User Story 7 - Move a dashboard between sites (Priority: P6)

On staging, Ade exports the `alumni-office` dashboard to a file. On production, Ade imports it: tiles whose reports already exist and are shared with the group work straight away; tiles whose reports are not available yet arrive in place as "waiting for report" and the missing report definitions are sent to the site's admins for one-step approval.

**Why this priority**: Requested least often (29 tickets) and carries the most risk, because the file contains report SQL. It is last so that it builds on a settled tile model.

**Independent Test**: Export a three-tile dashboard, import it on a second site where two of the reports exist and are shared with the group: two tiles work after their first refresh, the third shows "waiting for report", and an admin sees one report awaiting approval that has never been run.

**Acceptance Scenarios**:

1. **Given** a report manager or admin on a dashboard, **When** they choose Export dashboard, **Then** they download `<group>.dcdashboard.json` with the layout, every tile's title, visualization, size and saved parameters, and each tile's report definition, for the tiles they are allowed to see.
2. **Given** a report manager on their own group's dashboard, **When** they choose Import dashboard and pick a file, **Then** they see a confirmation listing each tile, whether it will work immediately or wait for an admin, and which existing tiles, share links, embeds and subscriptions will be removed.
3. **Given** a confirmed import by a report manager, **When** a tile's report matches (same name and identical SQL) a report already shared with the dashboard's group, **Then** the tile is attached to that report and refreshed.
4. **Given** a confirmed import by a report manager, **When** a tile's report has no such match, **Then** no report is created or shared and no SQL from the file is run; the tile is placed as "waiting for report" and the definition is listed for admins as a proposed report naming the manager and group.
5. **Given** a proposed report, **When** an admin approves it, **Then** the report is created, shared with the group and labelled as imported, and the waiting tiles start refreshing; when an admin rejects it, the waiting tiles are marked as declined.
6. **Given** a confirmed import by an admin, **When** a tile's report has no match on the site, **Then** the report is created from the file with the admin as owner, labelled as imported and shared with the group.
7. **Given** a file in which any tile fails parameter checks, is malformed, is of an unknown version, or holds more tiles than the limit, **When** it is imported, **Then** nothing changes and the manager is told which tile or rule failed.
8. **Given** a file, **When** it is imported, **Then** share links, embed settings, subscriptions and manager lists are never created from it.

---

### Edge Cases

- **Tile never refreshed yet**: a new or just-edited tile shows "Waiting for first refresh" rather than an empty result; subscriptions due in that window refresh it first.
- **Report fails or times out during refresh**: the tile shows that the last refresh failed and when the last good result was produced; managers see the error reason, members and outside viewers do not see error text.
- **More tiles than one refresh cycle can handle**: the oldest results are refreshed first and the rest wait for the next cycle; each tile always shows its true refresh time.
- **Report produces no rows**: the tile shows an explicit empty state; Number tiles show a dash.
- **Visualization does not fit the result** (for example, a chart with no numeric column, or a Number tile with many rows): Number shows the first value of the first row; a chart that cannot be drawn falls back to a table with a hint for managers.
- **Group loses its last shared report**: the Dashboard tab remains for managers with all tiles unavailable; members see an empty state.
- **Group or dashboard deleted**: all tiles, stored results, subscriptions, share links and embeds for it end.
- **Recipient's account is suspended, deactivated, anonymised or deleted**: deliveries to that recipient stop.
- **External address belongs to a forum account**: it is still treated as an external recipient (email delivery, external content rules); the response never reveals whether an address has an account.
- **External address that bounces repeatedly or is on the site's blocked list**: it is refused when added, or paused after repeated bounces, and shown as such to managers.
- **External limit reached**: Add a colleague and manager additions are refused with a clear message; pending unconfirmed colleagues count toward the limit and lapse after 7 days.
- **Whole-dashboard subscription where every tile is unavailable or ineligible for a recipient**: nothing is sent to that recipient.
- **Monthly schedule**: delivered on the 1st of the month at the chosen time; daylight-saving changes keep the chosen local time.
- **Two managers editing at once**: the later layout save wins and neither loses tiles the other added.
- **Importing a file exported from the same dashboard**: allowed; it still replaces tiles and therefore ends existing links, embeds and subscriptions, which the confirmation states.
- **Person who is both manager and recipient opens their manage link signed out**: they get only the recipient abilities.

## Requirements *(mandatory)*

### Functional Requirements

#### Availability and roles

- **FR-001**: The whole feature MUST be controlled by one site setting (`data_explorer_dashboards_enabled`, off by default). While off, no dashboard, subscription, share link, embed or manage address responds, and no refreshes or deliveries run.
- **FR-002**: When the feature is on, a group's Reports area MUST show a Dashboard tab (default) next to the existing List tab once the group has at least one report shared with it.
- **FR-003**: The system MUST recognise as **report manager** of a group: every owner of the group, and every current group member whom an owner or admin has marked as report manager. Losing group membership ends the marking.
- **FR-004**: Group owners and admins MUST be able to mark and unmark members as report managers from the group's Reports tab.
- **FR-005**: Admins MUST be able to view and manage every dashboard, including its tiles, subscriptions, share links and embeds.
- **FR-006**: Only group members and admins MUST be able to see a dashboard. Everyone else MUST get the same "not found" response as for a group that does not exist.
- **FR-007**: Report managers MUST NOT gain any ability to write, change or run arbitrary report SQL, or to change which groups a report is shared with.

#### Tiles

- **FR-008**: A tile MUST consist of one report, saved parameter values, a visualization (Table, Number, Bar chart, Line chart), a title (up to 120 characters) and a size (1×1, 2×1, 2×2).
- **FR-009**: A dashboard MUST hold no more than a site-configured number of tiles (`data_explorer_dashboard_max_tiles`, default 24).
- **FR-010**: Only report managers of the group and admins MUST be able to add, edit, remove and rearrange tiles.
- **FR-011**: The Add tile picker MUST offer two sections: **This group's reports** (reports shared with the dashboard's group) and **Your other reports** (reports the manager can open through their other groups). It MUST never list or accept a report the manager cannot open, or a hidden report.
- **FR-012**: A tile built on a report from **Your other reports** MUST be visible only to dashboard viewers who can themselves open that report; other members see a placeholder saying the tile is restricted, with no title or data. Such tiles MUST NOT be eligible for share links, embeds or delivery to external recipients, and the picker MUST say so before the tile is saved.
- **FR-013**: Every member of the group MUST see every tile whose report is shared with the group.
- **FR-014**: Saved parameter values MUST be validated against the report's declared parameters (type, required, allowed list values) whenever a tile is created, edited or imported. Viewers MUST NOT be able to change parameter values on the dashboard.
- **FR-015**: Related objects in results (users, topics, posts, badges, groups) MUST be shown as the same detail cards report results use today.
- **FR-016**: Detail cards MUST never reveal content the person looking at them could not see in the forum themselves, regardless of who created or last edited the tile. For outside viewers (share links, embeds, external email recipients) cards MUST be limited to content visible to the anonymous public; anything else shows as the plain value from the result.
- **FR-017**: Each tile MUST show how long ago its result was refreshed.
- **FR-018**: Report managers MUST be able to request an immediate refresh of a tile, at most once per minute per tile.
- **FR-019**: The system MUST record who created and who last edited each tile.

#### Refresh and stored results

- **FR-020**: Opening a dashboard, a share link, an embed or a manage page MUST NOT run a report. All of them show the tile's latest stored result.
- **FR-021**: The system MUST refresh in the background every tile whose result is older than 15 minutes, oldest first, up to a per-site capacity per cycle (200 tiles per 15 minutes).
- **FR-022**: Before each refresh, and before any stored result is shown or delivered, the system MUST confirm that the tile's report still exists, is not hidden, and is still shared with the dashboard's group (or, for an FR-012 tile, still open to the tile's creator and to the viewer). If not, the tile is unavailable and its stored result MUST NOT be shown or delivered on any surface.
- **FR-023**: A tile's refresh MUST run only the report's admin-written SQL with the tile's validated parameter values, under the same safeguards as running a report today (read-only, time-limited, row-limited).
- **FR-024**: When a refresh fails, the system MUST keep the last good result with its true refresh time, mark the tile as failed, show the reason to managers only, and stop showing a result once it is more than 24 hours old.

#### Subscriptions

- **FR-025**: Any group member MUST be able to subscribe themselves to a tile or to the whole dashboard, choosing frequency (daily, every weekday, weekly, monthly), time, timezone, format (Table, CSV, Table + CSV) and Skip when empty.
- **FR-026**: Report managers and admins MUST be able to create subscriptions for others, adding current group members and external email addresses up to a site-configured limit per subscription (`data_explorer_subscription_max_external_recipients`, default 10).
- **FR-027**: Recipients with an account MUST receive a personal message from the system user; external recipients MUST receive an email with the same subject and tables, subject to FR-012 and FR-016.
- **FR-028**: Each delivery MUST contain, per tile, a table of up to the first 100 rows, the refresh time, the CSV as an attachment when chosen, and a footer naming the tile or dashboard and linking to Manage this subscription. The subject MUST be `[<site title>] <dashboard or tile title> — <date>`.
- **FR-029**: A tile subscription MUST deliver that tile's latest result. A dashboard subscription MUST deliver every tile the recipient may see, in dashboard reading order. Tiles older than 15 minutes MUST be refreshed before delivery.
- **FR-030**: With Skip when empty, a delivery MUST be skipped when every tile in it has no rows.
- **FR-031**: Deliveries to an account holder MUST stop as soon as they are no longer a member of the group, or their account can no longer receive messages.
- **FR-032**: Each recipient MUST have one manage link that stays the same for the life of their place on the subscription, works without signing in, and survives being rewritten by mail-security services. The link MUST contain a random, unguessable code unique to that recipient; it MUST NOT be derivable from subscription or recipient numbers or from another recipient's link.
- **FR-033**: The manage page MUST show the subscription's title and schedule and the recipient's own settings, and MUST let the recipient pause, resume, change their own format and delivery time, and unsubscribe. Changes MUST affect only that recipient. The page MUST NOT show report data, other recipients, or their addresses.
- **FR-034**: Merely opening a manage link MUST NOT change anything; every change requires an explicit action on the page.
- **FR-035**: The manage page MUST offer Add a colleague: the recipient enters one email address, which counts toward the external limit. The colleague MUST confirm from an email sent to that address before any delivery; unconfirmed additions lapse after 7 days. The added colleague gets their own manage link.
- **FR-036**: Colleague additions MUST be shown to the group's report managers with who added them, and managers MUST be able to remove any recipient. Add a colleague MUST be rate-limited per manage link and MUST NOT be available on subscriptions that contain FR-012 tiles only.
- **FR-037**: Unsubscribing, removal by a manager, or the end of the subscription MUST make that recipient's manage link stop working.

#### Share links

- **FR-038**: Report managers and admins MUST be able to create share links for a tile whose report is shared with the dashboard's group. The address is `https://<site>/reports/share/<code>`, where the code is random and unguessable.
- **FR-039**: Creating a link MUST require choosing an expiry of 7, 30 or 90 days (default 90) or Never, and acknowledging that anyone with the link can read the tile without an account.
- **FR-040**: A share link page MUST show only the tile's title, latest stored result, refresh time and a Download CSV button for that stored result. It MUST NOT expose the report's SQL, parameter definitions, the group, the dashboard's other tiles, or member identities beyond what the result itself contains under FR-016.
- **FR-041**: A share link MUST keep showing the tile it was created for when the dashboard is rearranged, the tile is renamed or resized, or the report is edited, until it expires, is revoked, is suspended (FR-049) or the tile becomes unavailable (FR-022).
- **FR-042**: Expired, revoked, suspended, unavailable and unknown links MUST all produce the same neutral "not available" response.
- **FR-043**: The tile's Sharing panel MUST list every share link with creator, creation and expiry dates, view count and last-viewed time, and let managers and admins revoke each. Revocation takes effect immediately and cannot be undone.
- **FR-044**: Share link and embed pages MUST ask search engines not to index them and MUST be rate-limited against guessing.

#### Embeds

- **FR-045**: Report managers and admins MUST be able to turn Allow embedding on and off for a tile whose report is shared with the dashboard's group, after acknowledging that the tile becomes readable by anyone who obtains the embed address. The option is available only when the site's Embedding settings list at least one host.
- **FR-046**: The embed snippet's address MUST contain a random, unguessable code for the tile rather than the tile's number. Turning embedding off invalidates the code; turning it on again issues a new one.
- **FR-047**: An embedded tile MUST be displayed without signing in, only when the page embedding it is on a host listed in the site's Embedding settings, and browsers MUST be instructed to refuse to display it inside pages of any other host.
- **FR-048**: Embedded tiles MUST honour a light/dark scheme choice in the address, show the same content as a share link page minus the CSV download, and show "Open in Discourse" only to viewers recognised as signed-in members of the group.

#### Revocation

- **FR-049**: When the person who created a share link, an embed, or a subscription for others leaves the group or stops being a report manager (and is not an admin), those items MUST be suspended at once: they stop serving and delivering. Current report managers and admins MUST see suspended items and be able to reinstate them (becoming the owner) or remove them.
- **FR-050**: Removing a tile MUST end its share links, embed and tile subscriptions, and remove its stored result.
- **FR-051**: Restoring access (re-sharing a report with the group) MUST make unavailable tiles work again after their next refresh, without recreating links that are not expired, revoked or suspended.

#### Export and import

- **FR-052**: Report managers and admins MUST be able to export a dashboard as `<group>.dcdashboard.json` (format version 1) containing the layout and, for each tile the exporter may see, its title, visualization, size, saved parameters and report definition (name, description, SQL, declared parameters). The export MUST NOT contain share links, embed codes, subscriptions, recipients, results or member identities.
- **FR-053**: Report managers (on their own group's dashboard) and admins (on any dashboard) MUST be able to import such a file. Import replaces the dashboard's tiles and layout after a confirmation that lists the incoming tiles, their status (ready / waiting for admin) and everything that will be removed.
- **FR-054**: During import by a non-admin, a tile MUST be attached to an existing report only when that report has the same name and identical SQL **and** is already shared with the dashboard's group.
- **FR-055**: Import by a non-admin MUST NOT create a report, change a report, share a report with any group, or cause any SQL from the file to be executed. Tiles without a match under FR-054 are placed as "waiting for report" and their report definitions are recorded as proposals for admins, showing the full SQL, the proposer and the group.
- **FR-056**: Admins MUST be able to approve or reject each proposal. Approval creates the report owned by the approving admin, labels it `imported-dashboard`, shares it with the group and activates the waiting tiles; rejection marks them declined. Admins are notified when proposals arrive.
- **FR-057**: Import by an admin MUST create missing reports directly (owner: the admin; labelled `imported-dashboard`; shared with the group), as the admin Import action for reports does today.
- **FR-058**: Import MUST be all-or-nothing: a malformed file, unsupported version, oversize file, too many tiles, unknown visualization or size, or any tile failing parameter validation MUST leave the dashboard unchanged and tell the importer which tile or rule failed. Titles and other text from the file MUST be treated as untrusted plain text.

#### Logging and oversight

- **FR-059**: The group's activity log MUST record, with the acting person: tile created, edited and removed; report manager marked and unmarked; subscription created and removed; external recipient added (by manager or as a colleague) and removed; share link created and revoked; embedding turned on and off; items suspended and reinstated; dashboard exported and imported; report proposal created, approved and rejected.
- **FR-060**: Share link views MUST be counted. Email deliveries MUST appear in the site's email log, and deliveries to account holders as personal messages.
- **FR-061**: Existing recurring-report automations MUST keep working unchanged.

### Key Entities *(include if feature involves data)*

- **Dashboard**: One per group; holds the tile layout. Exists once the group has at least one shared report.
- **Report manager marking**: Records that a group member was given manager abilities on that group's dashboard, and by whom. Group owners are managers without a marking.
- **Tile**: One report with saved parameter values, visualization, title and size, on one dashboard; records creator and last editor; has an embedding on/off state and, when on, a secret embed code; may be in a "waiting for report" or "declined" state after import.
- **Tile result**: The latest stored result of a tile and when it was produced, plus failure state. One per tile, replaced on each refresh.
- **Subscription**: A schedule (frequency, time, timezone), Skip when empty, a target (one tile or the whole dashboard), its creator, and whether it is suspended.
- **Subscription recipient**: A group member or an external email address on a subscription, with their own format, optional own delivery time, paused state, how they were added (self, manager, colleague) and by whom, confirmation state for colleagues, and a secret manage code.
- **Share link**: A secret code for one tile with creator, expiry (or never), revoked and suspended state, view count and last-viewed time.
- **Report proposal**: A report definition from an imported file awaiting an admin's decision, with proposer, group, and the tiles waiting on it.
- **Report** (existing, unchanged): Admin-written SQL with declared parameters, shared with groups by admins.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A dashboard with 12 tiles is displayed to a member in under 400 ms for 95% of loads.
- **SC-002**: 0 reports are executed as a result of opening a dashboard, share link, embed or manage page.
- **SC-003**: A report manager can build a three-tile dashboard (one chart, one number, one table) in under 5 minutes without admin help.
- **SC-004**: Under normal load (within per-site refresh capacity), 95% of tiles show a result no older than 30 minutes.
- **SC-005**: 99% of subscription deliveries arrive within 10 minutes of their scheduled time.
- **SC-006**: Within 1 minute of an admin removing a report from a group, that report's data is shown or delivered on 0 surfaces (dashboard, subscriptions, share links, embeds).
- **SC-007**: Within 1 minute of a person leaving a group or losing report-manager status, 0 deliveries reach them and 0 of the links, embeds and team subscriptions they created still serve data.
- **SC-008**: 0 reports are created, changed, shared or executed from an imported file without an admin acting as importer or approver.
- **SC-009**: Trying 1,000,000 guessed share, embed or manage addresses yields 0 valid pages.
- **SC-010**: At the design-partner sites, at least 50% of repeated group-report runs are replaced by tile views within 8 weeks of enabling the feature.
- **SC-011**: Admin time spent maintaining recipients of recurring reports falls by 80% at the design-partner sites.
- **SC-012**: A dashboard whose reports all already exist and are shared with the group on the target site is moved from one site to another by a report manager in under 2 minutes with no admin involvement.

## Decisions that depart from the PRD

The PRD's goals G3 and G5 and its persona rule "Members see the reports an admin has shared with their group, exactly as on the Reports tab today" cannot all hold together with several of its design details. Nobody was available to arbitrate, so the goals were kept and the details adjusted. Each item needs confirmation by the PM (Ingrid Halvorsen), the eng lead (Kwame Asante) and the Data Explorer maintainer (Dev Patel) before planning is finalised.

| # | PRD text | Problem | Decision in this spec |
|---|---|---|---|
| D1 | §7.5 step 2, FR-22: a report manager's import creates missing reports from the file and shares them with the group. | The file's SQL is chosen by whoever made the file. A non-admin could put any query in it and have it run against the whole site's data (private messages, email addresses, and so on). This contradicts G3. | Non-admin import never creates, shares or runs SQL. Missing reports become proposals an admin approves in one step (FR-054–FR-056). Import needs no admin when the reports already exist and are shared with the group; admins importing keep the PRD behaviour. |
| D2 | §7.5 step 1: attach to any report on the site with the same name and SQL. | Lets a manager attach tiles to reports that were never shared with their group, by supplying text of well-known reports. | Match only reports already shared with the dashboard's group (FR-054). |
| D3 | §9.1, §8: manage link is `/reports/subscriptions/<subscription id>/r/<recipient id>`, usable without signing in. | Both numbers are sequential. Anyone could walk through them, read schedules, pause or unsubscribe other people, and use Add a colleague to send a group's report data to their own address. | The manage link carries a random per-recipient code (FR-032). It is still one stable, bookmarkable link per recipient that needs no sign-in, so FR-12's intent is met. |
| D4 | FR-11: Add a colleague adds an address at once. | An unauthenticated action would let anyone holding a forwarded email start mail to any third party and widen the audience unseen. | Kept self-serve, but the colleague must confirm by email, managers see and can remove additions, and the action is rate-limited and logged (FR-035, FR-036). |
| D5 | FR-11 / §8: recipients change "their format and time"; the schedule is stored once per subscription. | One anonymous recipient could change delivery time for everyone. | A recipient's time change applies to their own delivery only (FR-033). |
| D6 | FR-17, §7.4, §8: embed address uses the tile's number; access is decided from the referring page. | The referring page is a value the requester supplies; any script can claim to be the intranet and walk tile numbers to read every embeddable tile. The host check stops other websites from framing the tile in a browser; it does not keep the data private. | The embed address carries a random per-tile code in addition to the host restriction (FR-046, FR-047), and managers are told plainly that an embedded tile is readable by anyone who obtains the address (FR-045). The PRD's worry about copied snippets is still answered: a copied snippet does not display on other hosts. |
| D7 | FR-3, FR-7, flow 5.1 step 4: a manager adds another group's report and "the whole team sees" it. | Shows a report to people the admin did not share it with, and from there lets it leave the forum. Contradicts §4 and G5. | Such tiles are visible only to viewers who can open the report themselves, and cannot be shared, embedded or emailed to external recipients (FR-012). A lead in three groups still gets one dashboard. If the whole team should see the report, an admin shares it with the group. |
| D8 | §7.2: tiles refresh "as the tile's creator", and the stored result includes detail cards. | Detail cards are filtered by what the person running the report may see. Stored once as the creator (possibly an admin or moderator), they would show post excerpts from private areas to every member and to outside viewers. | Cards never show more than the person looking could see; outside viewers get public content only (FR-016). The SQL and parameters, and so the numbers, are the same for everyone, which keeps the "it looked different when I set it up" benefit. |
| D9 | G5 states revocation as a goal, but §6–§7 have no requirement; all surfaces read the stored row. | Stored results, links and subscriptions would outlive the access they were based on. | Explicit checks before showing or delivering stored results, and suspension of items whose creator lost the role (FR-022, FR-031, FR-049–FR-051). |

## Assumptions

- **Open question 1 (replace the List tab)**: The List tab always stays; the Dashboard tab is only the default.
- **Open question 2 (chart images in email)**: Out of scope for this release; charts are delivered as tables.
- **Open question 3 (weekdays)**: "Every weekday" means Monday to Friday in the subscription's timezone, regardless of locale. Weekly subscriptions deliver on a weekday the subscriber picks; monthly on the 1st.
- **Open question 4 (plan gating)**: The feature has no plan-based restrictions of its own; hosting tiers can withhold the site setting.
- Share links with expiry Never are kept as the PRD asks; the risk is bounded by the acknowledgement on creation, the listing with last-viewed time, revocation, and suspension under FR-049.
- Report managers, who are usually not staff, are trusted by the product to publish a tile of a report shared with their group to outside viewers. Admins who do not want this for a group leave the feature off; a per-group or per-report "may leave the forum" control is a candidate follow-up, not part of this release.
- The result values a report's SQL returns are the same for every viewer, as they are today for group reports; admins remain responsible for what a report they share with a group selects.
- "Dashboard order" for deliveries is reading order: top to bottom, then left to right.
- The CSV on a share link and in deliveries is the stored result (up to the site's existing result row limit); the table in messages shows the first 100 rows.
- Stored results that failed to refresh stop being shown after 24 hours; unconfirmed colleague additions lapse after 7 days; these values are fixed, not settings.
- The existing site Embedding host list is reused as is; no separate host list for tiles.
- Embedded tiles do not auto-reload inside an open page; they show the latest stored result each time the page is opened.
- Converting existing recurring-report automations into subscriptions (the v1.1 banner) is out of scope.
- Out of scope, as in the PRD: query building or SQL editing outside the admin Data Explorer, chat or webhook delivery, per-member parameter changes on the dashboard, dashboards combining several sites.
- The mobile layout stacks tiles in reading order; drag-to-arrange is a desktop interaction with a keyboard-accessible alternative.
- Depends on existing capabilities: group reports and report sharing with groups, report parameter declarations, report result detail cards, personal messages from the system user, outbound email and its log, the site's Embedding host list, and the group activity log.
