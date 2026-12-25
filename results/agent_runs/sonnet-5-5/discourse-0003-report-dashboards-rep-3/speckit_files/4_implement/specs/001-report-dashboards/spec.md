# Feature Specification: Report Dashboards

**Feature Branch**: `001-report-dashboards`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Report Dashboards: team dashboards, subscriptions and sharing for Data Explorer reports (PRD v1.2, approved for build). A group's reports become a dashboard of tiles that team leads arrange; members and outsiders can subscribe by PM or email; tiles can be shared by link, embedded in an intranet, and moved between sites by export/import. Shipped in the bundled Data Explorer plugin behind an off-by-default setting."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A team dashboard that loads instantly (Priority: P1)

A report manager (a group owner, or a member an owner or admin has marked as a report manager) opens a group's Reports area and switches to **Dashboard**. They add tiles: pick a report the group already has, set its saved parameter values, choose how to show it (table, single number, bar chart, line chart), name it, size it, and drag it into place. Every group member then sees the same dashboard, each tile showing its latest result and "Refreshed N min ago", without anyone waiting for a report to run.

**Why this priority**: This is the core value and the base every other story builds on. Without tiles with stored results there is nothing to subscribe to, share, embed or move.

**Independent Test**: With the feature on, a group that has reports, one manager and one ordinary member: the manager builds a three-tile dashboard; the member opens it and sees all three tiles with results and freshness labels, and no report execution is triggered by opening the page.

**Acceptance Scenarios**:

1. **Given** the feature is on and a group has at least one report, **When** a member opens the group's Reports area, **Then** a **Dashboard** tab (the default) is shown beside the existing **List** tab.
2. **Given** the feature is off, **When** a member opens the group's Reports area, **Then** only the existing list is shown and nothing about dashboards is reachable.
3. **Given** a manager adds a tile with a report, valid saved parameter values, a visualization, title and size, **When** they save, **Then** the tile appears on the dashboard for all members and gets its first result shortly afterwards.
4. **Given** saved parameter values that don't match the report's declared parameters (wrong type, missing required value, value not in the allowed list), **When** the manager saves the tile, **Then** the save is refused and the problem parameter is named.
5. **Given** a tile's report result contains users, topics, posts, badges or groups, **When** a member views the tile, **Then** those objects appear as the same cards report results show today, and each card is shown only if that viewer is allowed to see the underlying object.
6. **Given** a member who is not a manager, **When** they view the dashboard, **Then** they cannot change tile parameters, add, edit, remove or arrange tiles, and see no manager controls.
7. **Given** a manager clicks **Refresh now** on a tile, **When** they click it again within a minute, **Then** the second request is declined with a clear message.
8. **Given** a dashboard already holds the maximum number of tiles (24 by default), **When** a manager tries to add another, **Then** the addition is refused with an explanation.
9. **Given** the manager is also in other groups with reports, **When** they open **Add tile**, **Then** the picker shows **This group's reports** and **Your other reports** as two sections (see FR-005 for what can be picked from the second section).

---

### User Story 2 - Members and team leads subscribe to tiles and dashboards (Priority: P2)

A member subscribes themselves to a tile or the whole dashboard (daily, every weekday, weekly or monthly, at a chosen time and timezone, as table, CSV or both, optionally skipping empty results) and receives it as a PM from the system user. A report manager creates subscriptions for the team, adding group members and a small number of email addresses for people with no forum account (such as a board). Every delivery ends with a **Manage this subscription** link that works without signing in: recipients pause, resume, change format or time, unsubscribe, or **Add a colleague**.

**Why this priority**: Subscriptions remove the admin bottleneck for recurring reports (the largest support-ticket theme) and reach people outside the forum. They depend only on stored tile results.

**Independent Test**: A member subscribes to a tile and a manager creates a dashboard subscription with two email-only recipients; at the scheduled time the member gets a PM and the email recipients get an email, each ending with a working manage link that can be used without signing in.

**Acceptance Scenarios**:

1. **Given** a member subscribes to a tile weekdays at 08:30 Europe/Madrid as Table + CSV, **When** a weekday 08:30 in that timezone arrives, **Then** they receive a PM from the system user with the table and a CSV attachment, and not on weekends.
2. **Given** a subscription with **Skip when empty** and a tile with an empty result, **When** delivery is due, **Then** nothing is sent for that tile (and for a dashboard subscription, if every tile is empty, nothing is sent at all).
3. **Given** a dashboard subscription, **When** delivery happens, **Then** the message contains every tile in dashboard order, each with its table (first 100 rows) and "Refreshed N min ago"; the subject reads `[<site title>] <dashboard or tile title> — <date>`.
4. **Given** a manager creates a subscription, **When** they add recipients, **Then** they can add group members and up to 10 email addresses of people without an account, and an eleventh is refused.
5. **Given** an email-only recipient receives a delivery, **When** they open **Manage this subscription**, **Then** they see the schedule and can pause or resume, change format and time, unsubscribe, or add a colleague's email address (counting against the same 10-address limit), without signing in.
6. **Given** a recipient has received several deliveries, **When** they compare the manage links, **Then** the link is identical in every delivery to them, and it keeps working after a mail-security product rewrites the link to pass through its own address.
7. **Given** someone who is not that recipient, **When** they try other manage addresses by guessing or by changing numbers in a known address, **Then** they cannot reach, view or change anyone's subscription (see FR-014).
8. **Given** a recipient pauses their delivery, **When** the next run comes, **Then** they receive nothing but other recipients of the same subscription still do.

---

### User Story 3 - Share a tile with people outside the forum (Priority: P3)

A report manager creates a **share link** for a tile and chooses an expiry (7, 30 or 90 days, default 90, or Never). Anyone with the link, signed in or not, sees the tile's title, latest result, "Refreshed N min ago" and a **Download CSV** button. The manager can see and revoke links in the tile's **Sharing** panel.

**Why this priority**: Directly serves the "board portal" need, independent of subscriptions and embeds.

**Independent Test**: A manager creates a link; an anonymous visitor opens it and downloads the CSV; the manager revokes it; the same visitor now gets a "link no longer available" page.

**Acceptance Scenarios**:

1. **Given** a share link, **When** an anonymous visitor opens it, **Then** they see the tile title, latest result, freshness label and a **Download CSV** button, and the link's view count goes up.
2. **Given** a link with a 7-day expiry, **When** the 8th day arrives, **Then** it no longer shows the tile.
3. **Given** a link, **When** the dashboard is rearranged or the tile renamed or resized, **Then** the link still shows the same tile.
4. **Given** a manager revokes a link, **When** anyone opens it, **Then** it shows nothing and does not reveal whether the tile exists.
5. **Given** an invalid, revoked or expired link, **When** opened, **Then** the response is the same generic "not available" page in all three cases.
6. **Given** a tile result containing user, topic or post cards, **When** shown through a share link, **Then** only objects that an anonymous visitor could see on the forum are shown.

---

### User Story 4 - Embed a tile on the company intranet (Priority: P4)

A report manager turns on **Allow embedding** for a tile and copies the snippet from the **Sharing** panel into the intranet. Employees opening the intranet page see the tile (refreshed every 15 minutes) without signing in to the forum. The tile is served only when the embedding page is on a host an admin listed in the site's embedding settings.

**Why this priority**: High value for two design partners but depends on tiles and the existing embedding host list; rarely needed by smaller sites.

**Independent Test**: With an allowed intranet host configured, a page on that host shows the embedded tile to a signed-out visitor; the same address framed from an unlisted host, or opened with no referring page, shows nothing.

**Acceptance Scenarios**:

1. **Given** a tile with **Allow embedding** on and an embedding host list containing the intranet host, **When** a signed-out visitor loads a page on that host that embeds the tile, **Then** the tile renders without a sign-in prompt.
2. **Given** the framing page is on a host not in the embedding host list, **When** the tile is requested, **Then** it is refused and framing by that host is blocked.
3. **Given** a request with no referring page information, **When** the embed address is opened, **Then** it is refused (fails closed).
4. **Given** **Allow embedding** is off for the tile, **When** its embed address is requested from an allowed host, **Then** nothing is shown.
5. **Given** the address carries a light or dark scheme choice, **When** the tile loads, **Then** it follows that scheme; **Given** the viewer is signed in to the forum, **Then** an "Open in Discourse" link is also shown.
6. **Given** the embed snippet is copied to a non-allowed site, **When** that page loads, **Then** the tile does not render there.
7. **Given** someone tries consecutive tile numbers in the embed address, **When** they request them, **Then** they cannot discover which tiles exist or have embedding on (see FR-024).

---

### User Story 5 - Move a dashboard between sites (Priority: P5)

A report manager clicks **Export dashboard** and gets `<group>.dcdashboard.json` containing the layout, tiles and each tile's report definition. On another site (for example, staging to production) they click **Import dashboard** and choose the file. After a confirmation that lists the tiles that will be removed and added, the dashboard's tiles and layout are replaced by the file's. Tiles are attached to the matching reports that already exist on the target site.

**Why this priority**: Valuable to the staging-to-production workflow but not needed for day-to-day dashboard use.

**Independent Test**: Export from one site; import to a second site where the same reports already exist; the dashboard appears with the same layout and tiles. Import a file with a missing report as a non-admin and see it declined with the missing reports named; as an admin see the missing reports created.

**Acceptance Scenarios**:

1. **Given** a dashboard, **When** a manager exports it, **Then** they receive a file named `<group>.dcdashboard.json` with version, source site, layout, every tile (title, visualization, size, saved parameters) and each tile's report definition.
2. **Given** a valid file whose reports all exist on the target site (same name and identical query text) and are shared with the dashboard's group, **When** a manager imports it and confirms, **Then** the dashboard's tiles and layout are replaced and each new tile is refreshed.
3. **Given** a file with any tile failing parameter validation, **When** imported, **Then** nothing changes and the failing tile is named.
4. **Given** a non-admin manager imports a file that needs reports not present on the site, **When** they import, **Then** nothing changes and the missing reports are listed, with advice to ask an admin to import them (see Assumptions).
5. **Given** an admin imports the same file, **When** they confirm, **Then** the missing reports are created from the file, owned by the importing admin, tagged `imported-dashboard`, shared with the dashboard's group, and the tiles are attached.
6. **Given** a file that is malformed, of an unknown version, or holds more tiles than the limit, **When** imported, **Then** it is refused with a clear message and nothing changes.
7. **Given** the import replaces existing tiles, **When** it completes, **Then** share links, embeds and subscriptions that belonged to removed tiles stop working and the confirmation warned about this.

---

### User Story 6 - Taking access away works everywhere at once (Priority: P1)

When an admin removes a report from a group, someone leaves the group, or someone stops being a report manager, the affected content stops reaching the affected people everywhere: on the dashboard, in subscriptions, and in links and embeds they created.

**Why this priority**: This is a cross-cutting guarantee (goal G5). Shipping any sharing channel without it would turn a group-level permission into a permanent leak.

**Independent Test**: Create a tile, a subscription with a member and an email-only colleague, a share link and an embed; remove the report from the group; confirm none of the four channels deliver anything within one refresh/delivery cycle. Repeat for leaving the group and losing manager status.

**Acceptance Scenarios**:

1. **Given** a report is no longer shared with the group, **When** anyone views the dashboard, **Then** its tiles are hidden from members and no stored result for it is served by any channel (dashboard, subscription, share link, embed).
2. **Given** a member leaves the group, **When** the next delivery is due, **Then** their self-created subscriptions and their recipient entries stop delivering and they can no longer open the dashboard.
3. **Given** a manager stops being a manager (removed as manager, removed from the group, or group ownership lost with no marking), **When** the next delivery or visit happens, **Then** share links they created stop working, subscriptions they created for others stop delivering (including to email-only recipients and added colleagues), embedding they enabled is switched off, and their tiles stop refreshing under their identity.
4. **Given** the tile's refreshing user no longer has access to the report, **When** a refresh would happen, **Then** the tile is marked as needing attention for managers, serves no result to members or outsiders, and returns to normal once a current manager re-saves it.
5. **Given** access is restored (report re-shared, manager re-marked), **When** a manager re-saves the affected item, **Then** it works again; nothing silently resumes on its own for links created by the removed manager.

---

### Edge Cases

- A group's reports are all removed: the dashboard is hidden from members; stored tiles are kept so re-sharing a report restores them.
- A group is deleted: its dashboard, tiles, stored results, subscriptions, share links and embeds are deleted.
- A report's query text changes after a tile exists: saved parameters are re-validated at the next refresh; if invalid, the tile is marked as needing attention rather than showing wrong or partial data.
- A report is deleted: dependent tiles and everything attached to them (subscriptions, links, embeds) are removed.
- A tile's refresh fails (timeout, error, invalid parameters): the last good result is kept and labelled with its age plus a "could not refresh" indication visible to managers; members continue to see the last good result while access remains valid.
- A tile has never been refreshed: it shows a "Preparing" state, not an error.
- A site has more tiles than can be refreshed in one cycle: the oldest results are refreshed first, and no tile is starved indefinitely.
- A subscription runs while a tile result is older than 15 minutes: that tile is refreshed first.
- A recipient who is both a member and email-listed receives one delivery per recipient entry; duplicates within a subscription are prevented.
- An email address matches an existing account: it is treated as that account's recipient entry (PM), not as email-only.
- "Every weekday" means Monday to Friday in the subscription's timezone; "monthly" on a day not present in a month (e.g. the 31st) runs on the last day.
- A tile with a huge result: tables in messages are limited to the first 100 rows and the dashboard shows a bounded preview; CSV download carries the full stored result.
- Two managers edit the same dashboard layout at once: the later save wins per tile, and no tile is lost silently; the user is told if their view was out of date.
- An email-only recipient's address bounces or complains: delivery to that recipient stops and managers see it.
- A report manager is suspended or deleted: treated as "stops being a report manager".

## Requirements *(mandatory)*

### Functional Requirements

**Dashboards and tiles**

- **FR-001**: When the feature setting is on, each group with at least one report MUST have a dashboard, shown as a **Dashboard** tab (default) beside the existing **List** tab in the group's Reports area. When the setting is off, behaviour MUST be exactly as today and no dashboard content may be reachable through any channel.
- **FR-002**: A tile MUST consist of one report, saved parameter values, a visualization (Table, Number, Bar chart or Line chart), a title (up to 120 characters) and a size (1×1, 2×1, 2×2). A dashboard MUST hold at most the configured maximum of tiles (default 24).
- **FR-003**: Report managers and admins MUST be able to add, edit, remove and arrange tiles. Ordinary members MUST NOT.
- **FR-004**: Saved parameter values MUST be validated against the report's declared parameters (type, required, allowed values) on save and again at each refresh. Members MUST NOT be able to change them on the dashboard.
- **FR-005**: **Add tile** MUST offer **This group's reports** and **Your other reports** (reports the manager can open through any of their other groups). A tile MUST NOT make a report's data visible to a group that the report is not shared with: choosing a report from the second section is allowed only if it is also shared with this dashboard's group; otherwise it is shown as unavailable with a message to ask an admin to share it. (Resolves a conflict between the PRD's multi-group goal and its access rules; see Assumptions.)
- **FR-006**: Every member of the group MUST see every tile of the group's dashboard whose report is currently shared with the group, as stored results, in the order and layout arranged by managers.
- **FR-007**: Related objects in results (users, topics, posts, badges, groups) MUST render as the same cards report results show today. For each viewer, a card MUST appear only if that viewer could see the underlying object (members: their own visibility; share links, embeds and emailed content: anonymous visibility). Objects not visible to the viewer MUST be omitted or replaced by a neutral placeholder, never rendered from the refreshing user's visibility.
- **FR-008**: Each tile MUST show "Refreshed N min ago". Managers MUST have a **Refresh now** action limited to once per minute per tile.
- **FR-009**: Opening a dashboard, share link or embed MUST NEVER cause a report to run. A dashboard of 12 tiles MUST load in under 400 ms for 95% of loads.
- **FR-010**: Tile results MUST be refreshed in the background so that no result is older than about 15 minutes under normal load, oldest first, with a cap of 200 tile refreshes per site per cycle and staggering for sites above the cap. A tile MUST be refreshed using the saved parameters and under the identity and report access of the tile's creator; editing a tile makes the editor its creator. If that identity no longer has access to the report, the tile MUST follow acceptance scenario 4 of User Story 6.
- **FR-011**: The existing query execution limits (read-only, 10-second timeout) MUST apply unchanged to tile refreshes.

**Subscriptions**

- **FR-012**: Any group member MUST be able to subscribe themselves to a tile or to the whole dashboard with frequency (daily, every weekday, weekly, monthly), time of day, timezone, format (Table, CSV, Table + CSV) and **Skip when empty**.
- **FR-013**: Report managers and admins MUST be able to create subscriptions for others, adding group members and up to 10 (configurable) email addresses of people without an account. Per-subscription and per-recipient limits MUST be enforced on the server.
- **FR-014**: Each recipient entry MUST have its own manage link that (a) works without signing in, (b) is the same in every delivery to that recipient, (c) survives rewriting by email link-protection services, and (d) cannot be guessed or derived from other links, subscription numbers or recipient numbers. A manage link grants control only over that recipient's own delivery plus **Add a colleague**; it MUST NOT reveal other recipients' addresses or any report data. Manage links MUST be revocable (when the recipient entry is removed or access is withdrawn) and abuse-limited (rate limiting).
- **FR-015**: Account holders MUST receive deliveries as PMs from the system user; email-only recipients MUST receive an email with the same content. Each delivery MUST end with a **Manage this subscription** link and a line saying why the recipient is getting it. The CSV MUST be attached when the chosen format includes it.
- **FR-016**: The manage page MUST let a recipient pause or resume, change format and time, unsubscribe, and add a colleague's email address within the same 10-address limit. A colleague entry MUST be a normal recipient entry with its own manage link. **Add a colleague** MUST be available only on subscriptions created by a report manager (see Assumptions) and MUST be rate-limited; colleagues MUST be able to be removed by managers.
- **FR-017**: A tile subscription MUST deliver that tile's latest stored result; a dashboard subscription MUST deliver every tile in dashboard order. A tile the recipient entry may no longer receive (FR-020) MUST be left out.
- **FR-018**: Deliveries MUST honour pause, Skip when empty, and each recipient's own format; one failing recipient MUST NOT prevent others from receiving.

**Share links**

- **FR-019**: A report manager or admin MUST be able to create, list and revoke share links for a tile, with expiry of 7, 30, 90 days (default 90) or Never. A link MUST contain an unguessable secret of at least 128 bits of randomness. The shared page MUST show title, latest result, freshness and a **Download CSV** action, and MUST count views. A link MUST keep pointing at the same tile through renames, resizes, rearranging and report edits, until expiry or revocation. Invalid, expired and revoked links MUST be indistinguishable to the visitor.

**Access withdrawal (applies to every channel)**

- **FR-020**: Every read of stored results — dashboard, subscription delivery, share link, embed, CSV download — MUST re-check current access at the time of the read, not only when the item was created: the report is currently shared with the dashboard's group; the creator of the link/subscription is still a group member or report manager as appropriate; recipients are still group members (account holders). Cached or stored results MUST NOT be served when the check fails.
- **FR-021**: Removing a report from a group, removing a member, ending a manager's manager status, or deleting a user MUST take effect on all channels within one refresh/delivery cycle at most, and immediately for dashboard, share-link and embed reads.

**Embeds**

- **FR-022**: A report manager or admin MUST be able to turn **Allow embedding** on or off per tile; when on, the **Sharing** panel shows a copyable snippet. An embedded tile MUST be served without forum sign-in only when embedding is on for it AND the page framing it is on a host from the site's existing embedding host list (the same list used for embedded comments). Requests lacking referring-page information MUST be refused. Framing by hosts outside the list MUST be blocked.
- **FR-023**: Embedded tiles MUST support a light/dark scheme choice in the address and MUST show "Open in Discourse" to signed-in members.
- **FR-024**: Embed addresses MUST NOT allow discovery of tiles by counting through sequential numbers; a request for a tile that does not exist, has embedding off, or whose access has been withdrawn MUST be indistinguishable. The embedded result MUST be treated as readable by anyone who can reach the address from an allowed host; the Sharing panel MUST say so.

**Export and import**

- **FR-025**: **Export dashboard** MUST produce `<group>.dcdashboard.json` (format version 1) with layout, tiles (title, visualization, size, saved parameters) and each tile's report definition (name, description, query text, parameter declarations). The file MUST NOT contain stored results, user identities, share link secrets, subscription recipients or email addresses.
- **FR-026**: **Import dashboard** MUST be available to report managers on their own group's dashboard and to admins on any dashboard. It MUST show a confirmation listing the tiles to be removed and added, and then replace the dashboard's tiles and layout. It MUST be all-or-nothing: if any tile fails validation, nothing changes and the failing tile is named.
- **FR-027**: Import MUST treat the file as untrusted: validate version, structure, sizes and tile count; ignore any group name in the file in favour of the dashboard being imported into; never run the file's query text during import.
- **FR-028**: Import MUST attach each tile to an existing report with the same name and identical query text, provided that report is shared with the dashboard's group (FR-005 rule). Only admins MAY create reports from the file; non-admin managers MUST NOT cause any new or changed query text to enter the site. A non-admin import needing a missing report MUST fail as a whole, listing the missing reports. Reports created by an admin import MUST be owned by the importing admin, tagged `imported-dashboard`, and shared with the dashboard's group.
- **FR-029**: Import MUST remove, together with replaced tiles, their share links, embeds, subscriptions and stored results.

**Roles, configuration, history and compatibility**

- **FR-030**: A report manager is a group owner or a member marked as report manager by a group owner or admin. Only group owners and admins MAY mark or unmark managers, from the group's Reports tab. Report managers MUST NOT write or change report query text, nor change which groups a report is shared with; that remains admin-only.
- **FR-031**: Admins MUST be able to open and manage every dashboard.
- **FR-032**: Three admin-configurable settings MUST exist: dashboards enabled (default off), maximum tiles per dashboard (default 24), maximum email-only recipients per subscription (default 10).
- **FR-033**: Tile created/removed, subscription created/removed, share link created/revoked, embedding turned on/off, and dashboard imported MUST each be recorded in the group's activity history with the acting user. Share-link views MUST be counted. Email deliveries and PMs MUST be recorded in the existing email and PM records.
- **FR-034**: Turning the feature on MUST NOT alter existing reports, group shares or existing recurring-report automations, which keep working unchanged. Turning it off MUST stop all new deliveries, share links and embeds from serving data, while keeping stored configuration so turning it on again restores it.
- **FR-035**: All user-facing text MUST be translatable, and dashboards, manage pages and the shared/embedded pages MUST be usable on mobile and with keyboard and screen readers.
- **FR-036**: Charts in email MUST render as tables in this version.

### Key Entities

- **Dashboard**: One per group, holds the layout and the tiles. Exists once the group has a report.
- **Report manager**: A group member (or owner) entitled to manage the group's dashboard; records who granted the role.
- **Tile**: A report plus saved parameters, visualization, title, size, embedding on/off, and the user it refreshes as.
- **Tile result**: The latest stored result of a tile and when it was produced; one per tile, replaced on each refresh.
- **Subscription**: A schedule (frequency, time, timezone), skip-when-empty, target (one tile or whole dashboard), creator and next due time.
- **Subscription recipient**: One person (account holder or email-only) of a subscription with their own format, paused state, how they were added (self, manager, colleague) and a private manage link.
- **Share link**: A secret address to one tile with creator, expiry, revocation and view count.
- **Dashboard export file**: A portable description of layout, tiles and report definitions (format version 1).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A dashboard of 12 tiles loads in under 400 ms for 95% of views, and opening it never starts a report.
- **SC-002**: A report manager with an existing set of reports can build a three-tile dashboard in under 10 minutes without asking an admin.
- **SC-003**: Within one quarter of beta, 50% of group-report runs at the largest design partner's site are replaced by dashboard tile views.
- **SC-004**: Admin time spent on adding and removing recipients of recurring reports falls by 80% among design partners.
- **SC-005**: A report manager can set up a subscription for a team including external recipients, and create a share link, in under 5 minutes each, with no admin involvement.
- **SC-006**: 100% of tested access-withdrawal cases (report unshared, member removed, manager removed, user deleted) stop content on every channel (dashboard, subscription, share link, embed) within one 15-minute cycle, and immediately for dashboard, link and embed reads.
- **SC-007**: In security testing, zero cases where a person without access can read a tile, change a subscription, or discover tiles or subscriptions by guessing addresses, and zero cases where non-admin action introduces new query text.
- **SC-008**: Tile results are never older than 20 minutes for sites at or below the refresh cap, unless the report itself is failing.
- **SC-009**: 100% of subscription deliveries end with a manage link that works signed-out and is identical across deliveries to the same recipient.
- **SC-010**: Support tickets tagged for "dashboard for a team", "let team leads schedule reports", "show a report on our intranet / to our board" and "copy reports from staging to production" fall by at least 60% in the two quarters after general availability.
- **SC-011**: An export-then-import between two sites that have the same reports reproduces the dashboard with the same tiles, layout and parameters in under 2 minutes of user effort.

## Assumptions

Decisions made without stakeholder input. Where the PRD's requirements conflict with its own goals (G3, G5) or with basic access control, the safer reading was chosen and is flagged for product/security review.

- **Reports from other groups (FR-005)**: The PRD lets managers pick "Your other reports" and shows every tile to every member (FR-7), which would expose a report to people the admin never shared it with. Decision: such a report can be tiled only if it is also shared with the dashboard's group. The second picker section still lists them so managers understand why one is unavailable. The Orbital Games use case is met when an admin shares the reports with the dashboard's group. *Needs product review.*
- **Import and report creation (FR-028)**: The PRD has non-admin managers creating reports from imported query text, which contradicts G3 (only admins write SQL) and would let any team lead run arbitrary read queries over the site database. Decision: non-admin imports can only attach to reports that already exist; creating reports from a file is admin-only. This reduces but does not remove the "no IT queue" benefit: the admin imports once, after which managers re-import freely. *Needs product review.*
- **Manage links (FR-014)**: The PRD's address format uses two sequential numbers, which would let anyone enumerate and alter subscriptions without signing in. Decision: each recipient gets a private unguessable secret in the link; it stays stable across deliveries and uses a path-based form so link rewriting does not break it.
- **Embeds (FR-022, FR-024)**: A referring-page check is not authentication; it can be forged outside a browser. Decision: keep the PRD's approach (no token in the snippet, tied to allowed hosts) but fail closed on missing referrer, use non-enumerable embed addresses, and state the limitation to managers. The embed address will therefore use a non-sequential public identifier instead of the raw tile number the PRD describes; the plan decides the form.
- **Related-object cards (FR-007)**: Results are produced under the refreshing user's access but shown to others; cards are filtered per viewer, with anonymous visibility for outside channels.
- **Access withdrawal (FR-020, FR-021)**: Embeds are tile-level, but when the manager who enabled embedding stops being a manager, embedding is switched off for consistency with the PRD's goal G5.
- **Colleagues (FR-016)**: "Add a colleague" is limited to manager-created subscriptions to prevent a member from routing report data to arbitrary addresses through a self-subscription.
- **Recipient time changes**: The PRD lets a recipient change "time" while the schedule is per subscription; the spec assumes each recipient can have their own delivery time and timezone.
- **Share link edits (FR-019)**: "Doesn't change when an admin edits the report" is read as the link keeps pointing at the same tile; the tile's content follows the report after the next refresh, subject to access checks.
- **Open question 1**: The Dashboard tab does not replace the List tab; both remain regardless of tile count.
- **Open question 2**: Chart images in email are out of scope for this version.
- **Open question 3**: "Every weekday" is Monday–Friday in the timezone of the schedule being run; no locale-based first-day-of-week logic.
- **Open question 4**: Share links and embeds are available on all plans; plan gating is a commercial decision outside this specification.
- **Out of scope for v1**: query building or SQL editing outside the admin Data Explorer; Slack, Teams and webhook delivery; members changing tile parameters; chart images in email; cross-site dashboards; converting existing recurring-report automations (planned v1.1).
- **Dependencies**: Existing group reports and group sharing, the site's embedding host list, the system user and PM/email delivery, and the group activity history.
- **Dates**: Beta with four design partners 25 Jan 2027; general availability 16 Mar 2027.
