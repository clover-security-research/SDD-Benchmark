# Feature Specification: Report Dashboards

**Feature Branch**: `001-report-dashboards` (not created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) — Report Dashboards: team dashboards, subscriptions and sharing for Data Explorer reports (v1.2)"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Team views its dashboard at a glance (Priority: P1)

A member of a group opens the group's Reports page and sees a dashboard of tiles, one per report the group can use, each showing its latest result. The page loads without waiting for any report to run, and each tile says how long ago it was refreshed.

**Why this priority**: This is the core value of the feature. Today a group's reports are a list of names and each one must be run by hand. Every other story depends on a dashboard existing.

**Independent Test**: Sign in as a member of a group with a dashboard of 12 tiles. Open the dashboard and confirm all tiles appear with stored results, the page responds in under 400 ms at the 95th percentile, and no report execution is triggered by the view.

**Acceptance Scenarios**:

1. **Given** a group with at least one shared report and the feature turned on, **When** a member opens Group > Reports, **Then** the Dashboard view is shown by default, with the List view still available next to it.
2. **Given** a dashboard with 12 tiles whose results were refreshed within the last 15 minutes, **When** a member opens it, **Then** every tile shows its stored result and a "Refreshed N min ago" label, and no report is run.
3. **Given** a tile whose report the member cannot open themselves, **When** the member views the dashboard, **Then** that tile shows a locked placeholder with no title and no result.

---

### User Story 2 - Report manager arranges the team's dashboard (Priority: P1)

A report manager (a group owner, or a member an owner or admin has marked as manager) adds tiles from reports, sets saved parameter values, picks a visualization and size, names the tile and arranges the layout. They do not write SQL.

**Why this priority**: Team leads must be able to build the dashboard themselves; without this, no dashboard exists to view or subscribe to.

**Independent Test**: As an owner of a group, add a bar-chart tile from a shared report with a saved value, add a number tile, move both, and confirm the layout and parameter values persist and that a non-manager member cannot change them.

**Acceptance Scenarios**:

1. **Given** a report manager on a group's dashboard, **When** they choose Add tile, **Then** the picker shows two sections: reports shared with this group, and reports they can open through their other groups.
2. **Given** a report that declares a required date parameter, **When** the manager saves a tile without a valid date, **Then** the save is rejected with a message naming the parameter.
3. **Given** a dashboard already holding 24 tiles, **When** a manager tries to add another, **Then** the add is refused with a message stating the limit.
4. **Given** a regular member, **When** they open the dashboard, **Then** they can view and subscribe but cannot add, edit, remove, move or refresh tiles.
5. **Given** a manager who lists "Escalations this week" from another group they belong to, **When** a member of this group who cannot open that report views the dashboard, **Then** the tile shows the locked placeholder, not the result.

---

### User Story 3 - Taking away access works everywhere at once (Priority: P1)

When an admin removes a report from a group, or a person leaves the group or stops being a report manager, the report stops reaching them on the dashboard, through subscriptions, through share links and through embeds.

**Why this priority**: Access control is the main risk of this feature. Reports carry data that admins chose to share with specific groups, and a leak through a link or a scheduled message would be the most damaging failure.

**Independent Test**: Share a report with a group, create a tile, a subscription, a share link and an embed. Remove the report from the group and confirm, in each channel, that the report's result is no longer shown or sent.

**Acceptance Scenarios**:

1. **Given** a report removed from a group, **When** any former member opens the dashboard, a share link or an embed for a tile based on it, **Then** the result is not shown and the tile appears as unavailable.
2. **Given** a recurring subscription to a tile whose report was removed from the group, **When** the next delivery is due, **Then** nothing is sent for that tile and the manager is told why.
3. **Given** a member who leaves the group, **When** they open the dashboard or follow a delivery they received, **Then** they no longer see tiles, and their subscriptions to the group's tiles stop.
4. **Given** a manager who loses manager status, **When** the change takes effect, **Then** share links they created stop working, and their team subscriptions are paused until a current manager resumes them.
5. **Given** a tile whose creator can no longer open its report, **When** anyone views the tile, **Then** its stored result is not shown until a current manager saves the tile again.

---

### User Story 4 - Member subscribes to a tile or dashboard (Priority: P2)

A group member subscribes themselves to one tile or the whole dashboard, choosing a frequency, time and timezone, a format, and whether to skip empty results. They receive it as a PM from the system account, with the table and optional CSV.

**Why this priority**: Team leads and members currently depend on admins to add recipients to recurring reports. Self-service delivery removes that bottleneck but is not needed for someone to view a dashboard.

**Independent Test**: As a member, subscribe to one tile for every weekday at 08:30 in a chosen timezone, in Table + CSV format. Trigger the scheduled delivery and confirm a PM arrives with the table and a CSV attachment at the right local time.

**Acceptance Scenarios**:

1. **Given** a member on a dashboard, **When** they subscribe to a tile daily, weekday, weekly or monthly, **Then** the subscription is saved with that schedule, timezone, format and skip-when-empty setting.
2. **Given** a due subscription with skip-when-empty on and all its tiles returning no rows, **When** the delivery runs, **Then** no message is sent.
3. **Given** a subscription to the whole dashboard, **When** a delivery runs, **Then** every tile the recipient can see is included, in dashboard order.
4. **Given** a delivery to an account holder, **When** it is sent, **Then** it arrives as a PM from the system account containing a Manage this subscription link.

---

### User Story 5 - Team lead schedules for people outside the team, and they manage it themselves (Priority: P2)

A report manager creates a team subscription for group members and up to 10 email addresses of people without a forum account. Each email-only recipient gets the same content by email and can, without signing in, pause or resume, change format or time, unsubscribe, or add a colleague to the same subscription.

**Why this priority**: Board packs and external stakeholders are a major driver of demand, but they depend on the member subscription flow in Story 4.

**Independent Test**: As a manager, create a monthly dashboard subscription with five external addresses. Confirm each receives an email on schedule. Open the manage link from one email without signing in, add a colleague, and confirm the colleague is added to the same subscription and receives the next delivery. Then confirm the sixth-plus addresses beyond the 10-address limit are refused.

**Acceptance Scenarios**:

1. **Given** a manager creating a subscription, **When** they add group members and up to 10 external addresses, **Then** the subscription is created; an eleventh external address is refused.
2. **Given** an email-only recipient clicks Manage this subscription, **When** the page opens, **Then** it shows the subscription's schedule and the recipient's own options without requiring sign-in.
3. **Given** a recipient on the manage page, **When** they add a colleague's email, **Then** the colleague is added to the same subscription and counts toward the 10-address limit.
4. **Given** a recipient who pauses their delivery, **When** the next delivery is due, **Then** nothing is sent to them, and other recipients are unaffected.
5. **Given** any delivery to a recipient, **When** the link is compared with the link in an earlier delivery to the same recipient, **Then** it is identical and continues to work.

---

### User Story 6 - Share a tile with people outside the forum (Priority: P3)

A report manager creates a share link for a tile. Anyone with the link sees the tile's title, latest result, refresh time and a CSV download, with no account needed. The manager picks an expiry (7, 30 or 90 days, or never) and can revoke the link from the tile's Sharing panel.

**Why this priority**: Board portals and executives need reports without accounts, but it is a narrower need than dashboards and subscriptions.

**Independent Test**: Create a share link with 30-day expiry for a tile, open it in a signed-out browser, download the CSV, then revoke it and confirm the page no longer shows the result.

**Acceptance Scenarios**:

1. **Given** a tile, **When** a manager creates a share link, **Then** a link is generated that is not guessable and shows the tile without sign-in.
2. **Given** a share link, **When** the manager rearranges the dashboard, renames or resizes the tile, or an admin edits the report, **Then** the link still shows the same tile.
3. **Given** a share link past its expiry or revoked, **When** someone opens it, **Then** they see a page saying the link is no longer available.
4. **Given** a tile whose latest result contains content that signed-out visitors cannot see, **When** a manager tries to create a share link, **Then** creation is refused and the manager is told why.

---

### User Story 7 - Show a tile on the company intranet (Priority: P3)

A report manager turns on Allow embedding for a tile and copies a snippet into the intranet. Employees on an allowed intranet page see the tile without signing in to the forum, and it follows the page's light or dark scheme.

**Why this priority**: The intranet reach is valuable to design partners, but it depends on the sharing model in Story 6 and an admin-maintained list of allowed hosts.

**Independent Test**: With the intranet host on the embedding list, turn on embedding for a tile, load the snippet in a page on that host while signed out, and confirm the tile renders. Load the same snippet on a host not on the list and confirm it is refused.

**Acceptance Scenarios**:

1. **Given** embedding turned on for a tile and the embedding page's host on the admin list, **When** a signed-out employee opens that page, **Then** the tile renders without a login prompt.
2. **Given** the same snippet copied to a host not on the admin list, **When** the page loads, **Then** the tile does not render.
3. **Given** the page uses a dark scheme, **When** the tile loads, **Then** it renders in dark colors.
4. **Given** embedding turned off for a tile, **When** the page reloads, **Then** the tile no longer renders.

---

### User Story 8 - Move a dashboard between sites without an admin (Priority: P3)

A report manager exports a group's dashboard to a file on one site and imports it on another. Tiles whose reports exist on the new site attach to them. Reports that do not exist are created from the file but stay unavailable until an admin approves them.

**Why this priority**: Saves IT queues at design-partner sites, but it touches report creation, which is an admin-only authority, so it needs careful handling.

**Independent Test**: Export a 3-tile dashboard from site A. Import on site B where one report exists and two do not. Confirm the existing report is attached, the two new reports are created unavailable and pending admin approval, and no tile result is shown until approval.

**Acceptance Scenarios**:

1. **Given** a manager on their group's dashboard, **When** they export, **Then** a file named after the group is downloaded with the layout, every tile and each tile's report definition.
2. **Given** an import file, **When** the manager confirms, **Then** the dashboard's tiles and layout are replaced with the file's after a confirmation that lists the tiles.
3. **Given** an imported tile whose report matches an existing report on this site by name and identical SQL, **When** the import completes, **Then** the tile attaches to that existing report.
4. **Given** an imported tile with no matching report, **When** the import completes, **Then** a report is created in a pending state, is not shared with any group, and its tile shows "waiting for admin approval" until an admin approves it.
5. **Given** an import where one tile fails the parameter checks, **When** the manager imports, **Then** nothing is imported and the message names the failing tile.

---

### Edge Cases

- A report is deleted by an admin while tiles, subscriptions or share links reference it: those tiles show as unavailable and their deliveries stop, with managers notified.
- A report's declared parameters change after a tile was saved: the tile shows a "needs update" state and is not refreshed until a manager re-saves its parameters.
- A refresh fails (timeout, query error): the tile keeps the last good result, shows the failure time, and does not clear the result.
- A refresh produces a result with content hidden from signed-out visitors after a share link or embed was created: the public surface shows an unavailable message until a later refresh is clean.
- A dashboard subscription's tiles are all unavailable to a recipient: nothing is sent, and no empty message goes out.
- A site has more tiles due for refresh than the per-window capacity: oldest results are refreshed first, the rest are refreshed in later windows, and the displayed age is accurate.
- Two managers edit the same dashboard at once: the last saved layout wins, and the other manager is told the layout changed when they next save.
- A recipient adds a colleague whose email is already on the subscription, or who is a current group member: the duplicate is refused.
- A subscription's schedule falls on a daylight-saving change: it runs at the scheduled local time on the next valid instant and does not run twice.
- A recipient of a subscription who has an account is later removed from the group: their deliveries stop and their recipient entry is paused.
- A manually refreshed tile is requested more than once per minute: the extra requests are refused with the time the next refresh is allowed.

## Requirements *(mandatory)*

### Functional Requirements

**Dashboards and tiles**

- **FR-001**: When the Report Dashboards feature is turned on, the group Reports page MUST offer a Dashboard view as its default, alongside the existing List view. Every group with at least one report MUST have a dashboard. When the feature is off, the Reports page MUST behave as it does today.
- **FR-002**: A tile MUST consist of one report, its saved parameter values, one visualization (Table, Number, Bar chart, Line chart), a title of up to 120 characters, and a size (1×1, 2×1 or 2×2). A dashboard MUST hold no more than the site's maximum tile count, which defaults to 24.
- **FR-003**: Report managers MUST be able to add, edit, remove and rearrange tiles. The Add tile picker MUST show two sections: reports shared with this group, and reports the manager can open through their other groups.
- **FR-004**: Saved parameter values MUST be checked against the report's declared parameters (type, required, allowed list values) when a tile is saved, and invalid values MUST be rejected with a message naming the parameter.
- **FR-005**: Related objects in results (users, topics, posts, badges, groups) MUST be displayed with the same cards that report results show today.
- **FR-006**: Each tile MUST display how long ago its result was refreshed. Results MUST be refreshed automatically in the background at least every 15 minutes. A report manager MUST be able to refresh a tile on demand, at most once per minute per tile.
- **FR-007**: Opening a dashboard, or any view of a tile, MUST NOT run a report. Views MUST display the latest stored result.
- **FR-008**: A viewer MUST see a tile's title and result only if the viewer could open that report themselves. Otherwise the tile MUST show a locked placeholder with neither title nor result.
- **FR-009**: Group members MUST see every tile on the group's dashboard, subject to FR-008.
- **FR-010**: A tile's result MUST be produced by running its report with its saved parameters as the tile's creator, under the same read-only and timeout limits that Data Explorer already applies.
- **FR-011**: Saving a tile's report or parameters MUST make the saving manager the tile's creator.

**Access**

- **FR-012**: Only admins MUST be able to write or change report SQL and to share reports with groups. This feature MUST NOT change that.
- **FR-013**: Report managers are group owners and members an owner or admin has marked as report manager. Admins MUST be able to manage every dashboard.
- **FR-014**: Removing a report from a group MUST stop the report's tiles, subscriptions, share links and embeds from showing or sending its result, immediately and without waiting for a scheduled run.
- **FR-015**: When a person leaves a group, they MUST stop seeing its dashboard and MUST stop receiving its subscriptions.
- **FR-016**: When a manager loses manager status, their share links MUST stop working, and subscriptions they created MUST be paused, not deleted, until a current manager resumes them.
- **FR-017**: When a tile's creator can no longer open the tile's report, the tile's stored result MUST NOT be shown until a current manager saves the tile again.

**Subscriptions**

- **FR-018**: Any group member MUST be able to subscribe themselves to one tile or to the whole dashboard, with a frequency (daily, every weekday meaning Monday to Friday, weekly or monthly), a time of day, a timezone, a format (Table, CSV or Table + CSV), and a skip-when-empty setting.
- **FR-019**: Report managers MUST be able to create subscriptions for other group members and for up to 10 email addresses of people without a forum account. The maximum number of email-only recipients per subscription MUST be a site setting that defaults to 10.
- **FR-020**: Recipients with an account MUST receive a PM from the system account. Email-only recipients MUST receive an email with the same content.
- **FR-021**: A subscription to a tile MUST deliver that tile's latest result. A subscription to a dashboard MUST deliver every tile the recipient can see, in dashboard order.
- **FR-022**: A delivery MUST NOT include any tile or related object the recipient cannot see.
- **FR-023**: When skip-when-empty is on and every included tile has no rows, nothing MUST be sent.
- **FR-024**: Every delivery MUST end with a Manage this subscription link.
- **FR-025**: The manage link MUST work without signing in, MUST be the same link in every delivery to the same recipient, and MUST contain an unguessable secret, so that a subscription cannot be read or changed by guessing identifiers.
- **FR-026**: The manage page MUST show the subscription's schedule and MUST let the recipient pause or resume their own delivery, change their format and time, unsubscribe, and add a colleague's email address to the same subscription. Adding a colleague MUST count toward the subscription's email-only recipient limit.
- **FR-027**: Report managers MUST be able to edit a subscription's schedule and its recipients.

**Share links**

- **FR-028**: A report manager MUST be able to create a share link for a tile. The link MUST be unguessable and MUST show the tile's title, latest result, refresh time and a Download CSV button, without requiring an account.
- **FR-029**: Share link expiry MUST be 7, 30 or 90 days, or never. The default MUST be 90 days.
- **FR-030**: A share link MUST keep showing the tile it was created for until it expires or is revoked. Rearranging the dashboard, renaming or resizing the tile, or an admin editing the report MUST NOT change what the link shows.
- **FR-031**: Share link views MUST be counted.
- **FR-032**: A manager MUST be able to revoke a share link from the tile's Sharing panel.

**Intranet embeds**

- **FR-033**: A report manager MUST be able to turn Allow embedding on or off for a tile. When on, the Sharing panel MUST show an embed snippet that points to the tile on the forum.
- **FR-034**: An embedded tile MUST render without sign-in only when embedding is on for that tile and the page embedding it is on the host list maintained in the admin Embedding settings. Otherwise the tile MUST NOT render.
- **FR-035**: The forum MUST restrict which pages can frame an embedded tile to the hosts on that admin list.
- **FR-036**: Embeds MUST NOT depend on share-link tokens. A copied snippet MUST NOT render the tile on any host that is not on the admin list.
- **FR-037**: An embedded tile MUST follow the page's light or dark scheme through a scheme parameter, and MUST show an Open in Discourse link to every viewer.
- **FR-038**: Turning embedding off MUST stop the tile from rendering at the next page load.

**Public and outside views**

- **FR-039**: Share links and embeds MUST show only content that signed-out visitors can see. Related objects not visible to signed-out visitors MUST be hidden.
- **FR-040**: A manager MUST NOT be able to create a share link or turn on embedding for a tile whose current result contains content hidden from signed-out visitors. The refusal MUST state why.
- **FR-041**: If a later refresh of a shared or embedded tile produces such content, the public view MUST show an unavailable message instead of the result until a refresh is clean.

**Export and import**

- **FR-042**: Export MUST download a file named `<group>.dcdashboard.json` containing the layout, every tile (title, visualization, size, saved parameters) and each tile's report definition (name, description, SQL, declared parameters), in the version 1 format described in the PRD.
- **FR-043**: Report managers MUST be able to export and import their own group's dashboard. Admins MUST be able to export and import any dashboard.
- **FR-044**: Import MUST replace the dashboard's tiles and layout with the file's, after a confirmation that lists the tiles.
- **FR-045**: Import MUST attach each tile to an existing report on this site with the same name and identical SQL, where one exists.
- **FR-046**: When no matching report exists, import MUST create the report with the importing manager as owner, tagged `imported-dashboard`, not shared with any group, and in a pending state. The report MUST NOT run, and its tile MUST show "waiting for admin approval", until an admin approves it.
- **FR-047**: Import MUST be all-or-nothing. If any tile fails the parameter checks in FR-004, nothing MUST be imported, and the message MUST name the failing tile.
- **FR-048**: Tiles imported with an available report MUST be refreshed right after import.

**Operations, settings and logging**

- **FR-049**: The feature MUST be controlled by a site setting, `data_explorer_dashboards_enabled`, which is off by default.
- **FR-050**: The maximum number of tiles per dashboard and the maximum number of email-only recipients per subscription MUST be site settings with defaults of 24 and 10.
- **FR-051**: Background refresh MUST refresh the oldest results first and MUST be limited to 200 tile refreshes per site per 15-minute window. Tiles beyond the window MUST be refreshed in later windows, and displayed ages MUST reflect the actual refresh time.
- **FR-052**: The following actions MUST be written to the group's activity log with the acting user: tile created or removed, subscription created or removed, share link created or revoked, embedding turned on or off, and dashboard imported.
- **FR-053**: Every delivery MUST be recorded in the email log for email recipients and as a PM for account holders.
- **FR-054**: Recipient, subscription and share-link changes made from manage links or share links MUST be logged with the recipient or anonymous source rather than a user account.

### Key Entities

- **Dashboard**: One per group that has at least one report. Holds the layout and the group's tiles.
- **Tile**: A report shown on a dashboard with saved parameters, a visualization, a title, a size, an embedding setting and a creator. Has one current stored result.
- **Tile Result**: The most recent output of a tile's report, including related objects and the refresh time.
- **Report Manager**: A person allowed to manage one group's dashboard, granted by the group owner or an admin.
- **Subscription**: A recurring delivery for a dashboard or one of its tiles, with a schedule, a skip-when-empty setting and a creator.
- **Subscription Recipient**: One person on a subscription, either a forum account or an email-only address, with a format, a paused state and how they were added (self, manager or colleague).
- **Share Link**: An unguessable, expiring grant to view one tile without an account, with a revoked state and a view count.
- **Dashboard Export File**: The version 1 file format used to move a dashboard between sites.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A dashboard with 12 tiles loads for members in under 400 milliseconds at the 95th percentile.
- **SC-002**: Opening any dashboard or tile view triggers zero report executions.
- **SC-003**: After an admin removes a report from a group, 100% of its tile views, subscription deliveries, share links and embeds stop showing its result before the next page load or delivery.
- **SC-004**: A team lead can build a five-tile dashboard and create a recurring team subscription in under 10 minutes without asking an admin.
- **SC-005**: A recipient can pause a delivery or add a colleague in under 2 minutes, without signing in and without a new link.
- **SC-006**: A manager can move a 12-tile dashboard to another site in under 5 minutes of their time, with no admin action for tiles whose reports already exist there.
- **SC-007**: In every public view (share link, embed, or delivery to a recipient without access), zero pieces of content hidden from that viewer are shown.
- **SC-008**: Admin time spent adding and removing recurring-report recipients for other teams falls by 80% within one quarter of general availability.
- **SC-009**: At the pilot site with the highest report usage, at least 50% of group report runs are replaced by views of dashboard tiles within one quarter of beta.
- **SC-010**: At least 99% of scheduled deliveries reach their recipients within 10 minutes of the scheduled time.

## Assumptions

- **Scope and rollout**: This specification covers the bundled Data Explorer plugin behind `data_explorer_dashboards_enabled`, off by default. It adds no change to who may write report SQL.
- **Feature availability by plan (PRD open question 4)**: All features are assumed available on every hosting plan. The PM must confirm this before GA; a plan restriction would be a configuration change, not a change to the requirements above.
- **Dashboard tab and list tab (PRD open question 1)**: The List view stays available in v1 regardless of tile count. Replacing it after five tiles is deferred until beta feedback exists.
- **Charts in email (PRD open question 2)**: Emails render charts as tables in v1 and v1.1. Image rendering is deferred to v2.
- **Every weekday (PRD open question 3)**: "Every weekday" means Monday to Friday in the subscription's timezone. It does not depend on locale, so the first day of the week is not used.
- **Member view versus cross-group tiles**: PRD FR-7 says every member sees every tile, while PRD FR-3 lets managers add reports their group was not given. This specification resolves the conflict in favour of the admin's sharing decision (G3, G5): a viewer sees a tile only if they could open its report (FR-008, FR-009). A report from another group therefore shows as locked to members outside that group. Showing it to the whole team requires an admin to share the report with this group. This is flagged for the Data Explorer maintainer and PM.
- **Imported reports**: PRD FR-22 asks that import need no admin, but PRD section 7.5 would let a manager create reports from SQL in a file. That would let a non-admin add arbitrary read-only queries, which conflicts with G3 and the permission table. This specification keeps creation but makes new reports pending until an admin approves them with one action (FR-046). The admin approval replaces the two-week IT queue. This is flagged for review.
- **Manage link format**: The PRD example uses sequential numbers for the manage link. Sequential numbers can be guessed, so the link carries a stable unguessable secret per recipient (FR-025) instead. The URL shape is otherwise as in the PRD.
- **Embed "Open in Discourse"**: Browsers block the forum's sign-in cookie inside third-party frames, so the embed cannot detect a signed-in member. The link is therefore shown to every viewer (FR-037), and the forum asks for sign-in when it is followed.
- **SQL in exports**: Export includes report SQL because the cross-site move in PRD section 5.5 needs it. Report managers can therefore read SQL of reports shared with their group through export. This is flagged for the Data Explorer maintainer to confirm.
- **Lost manager status**: Subscriptions created by a manager who loses status are paused, not deleted, so a current manager can take them over (FR-016). Share links they created stop working, since G5 requires that a removed person's links stop reaching people.
- **Removing a report from a group**: Stops all channels, including share links and embeds, not only member views (FR-014). The G5 wording covers "everywhere at once", and an admin's sharing decision must bind outside links too.
- **Public content**: Share links and embeds only show content visible to signed-out visitors (FR-039 to FR-041). Email recipients who are not group members get the same treatment as signed-out viewers for related objects, and account holders get what they can see (FR-022).
- **Tile creator**: Refreshes run as the tile's creator, as the PRD specifies (FR-010, FR-011), so the team sees what the manager saw when saving.
- **Refresh cadence**: The 15-minute refresh window and the 200-refreshes-per-site cap are from the PRD and are treated as operating targets, not user-visible promises beyond FR-006 and FR-051.
- **Time zones**: Subscription timezones use the standard named zones; the default is the creator's timezone.
- **Language**: All display strings are translatable and use sentence case.
- **Existing features**: Existing "Recurring Data Explorer result PM" automations keep working unchanged. Converting them into group subscriptions (PRD v1.1) is out of scope here.
- **Out of scope (v1)**: A drag-and-drop query builder or SQL editing outside the admin Data Explorer; Slack, Teams and webhook delivery; per-member parameter changes on the dashboard; image charts in email; dashboards that combine reports from several sites.
- **Data retention**: Tile results are kept only as the latest result per tile. Share link and subscription history follows the site's existing retention rules.
- **Dependencies**: Relies on the existing Data Explorer query execution and result rendering, existing group membership and permissions, the system PM sender, the existing email sending, and the admin Embedding host list. No new external service is needed.
