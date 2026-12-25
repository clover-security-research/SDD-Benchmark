# Feature Specification: Report Dashboards

**Feature Branch**: Not created (no git `before_specify` hook is configured for this repository)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Report Dashboards: team dashboards, subscriptions and sharing for Data Explorer reports' (v1.2)."

## Overview

Report Dashboards turns the Data Explorer reports that an admin has shared with a group into a dashboard the whole group can read at a glance. A report manager arranges those reports as tiles (a table, a number or a chart, each with saved parameter values). Members open the dashboard and see results that were prepared in the background, so the page loads without running any report. Members can subscribe to a tile or to the whole dashboard and receive it by private message or email on a schedule. Report managers can give a tile to people without a forum account through a share link, place a tile on the company intranet through an embed, and move a dashboard between sites through export and import.

Admins keep writing reports and deciding which groups receive them. This feature adds no way to write or change report SQL.

## Clarifications

### Session 2026-12-24

- Q: The PRD's open questions (tab replacement at more than five tiles, charts in email, weekday locale, hosted pricing) were not answered. How are they settled for this spec? → A: Each is decided in the Assumptions section below (list tab kept, tables only in email, weekday defined by the subscription's timezone, all plans in v1). No question is left open.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Team member views the group dashboard (Priority: P1)

A member of a group opens the group's reports and sees one dashboard that shows every report the group has been given, each as a tile with its latest result. The page opens without running any report, so the team does not wait for queries on each visit.

**Why this priority**: This is the core value of the feature. Dashboards exist to be glanced at, and today members wait for each report to run. Without this, nothing else in the feature has a place to live.

**Independent Test**: Sign in as a member of a group that has a dashboard with several tiles. Open the group's Reports page and check that the Dashboard tab shows every tile with its result and a "Refreshed N min ago" label, and that no report run is triggered by the page load.

**Acceptance Scenarios**:

1. **Given** a group with at least one report shared with it and the feature turned on, **When** a member opens the group's Reports page, **Then** the Dashboard tab is shown by default and the List tab is still available next to it.
2. **Given** a dashboard with 12 tiles whose results are already stored, **When** a member opens the dashboard, **Then** every tile appears with its result and its "Refreshed N min ago" label, and the page loads in under 400 ms at the 95th percentile.
3. **Given** a member of the group, **When** they open the dashboard, **Then** they see every tile on it, not only the tiles built from reports they opened before.
4. **Given** a tile whose result has never been stored yet, **When** a member opens the dashboard, **Then** the tile shows a "Not yet refreshed" state instead of running the report.

---

### User Story 2 - Report manager builds and arranges the dashboard (Priority: P1)

A report manager (a group owner, or a member an owner or admin has marked as report manager) adds tiles from reports they can open, sets saved parameter values, picks a visualization and a size, names each tile, and arranges the layout. They can add reports from their other groups so one dashboard can serve a team lead who leads several teams. They never write or edit SQL.

**Why this priority**: Team leads are the people who arrange dashboards. Without this, members have nothing to view, so it is equally essential to the MVP.

**Independent Test**: As a group owner, add two tiles (one from this group's reports and one from another group the owner belongs to), set one parameter value, choose Bar chart for one and Number for the other, drag them into order, and refresh one tile manually. Confirm each tile saves, shows the chosen visualization, and that the manual refresh is limited to once per minute.

**Acceptance Scenarios**:

1. **Given** a report manager of a group, **When** they open Add tile, **Then** the picker shows two sections: "This group's reports" and "Your other reports" (reports they can open through any of their other groups).
2. **Given** a report with a declared parameter of type date that is required, **When** the manager saves a tile without a value for it, **Then** the tile is not saved and the manager is told which parameter is missing.
3. **Given** a report with a list-valued parameter, **When** the manager saves a value not on the list, **Then** the tile is not saved.
4. **Given** a dashboard with 24 tiles, **When** the manager tries to add a 25th, **Then** the add is refused with a message that the limit is 24.
5. **Given** a tile, **When** the manager clicks Refresh now, **Then** the tile's result is updated, and a second Refresh now on the same tile within one minute is refused.
6. **Given** a member who is not a report manager, **When** they try to add, edit, or remove a tile, **Then** the action is refused.

---

### User Story 3 - Subscribe to a tile or dashboard by PM or email (Priority: P2)

Any member can subscribe to a single tile or to the whole dashboard, choosing how often and when it is sent, the time zone, the format (table, CSV, or table with CSV attached) and whether to skip empty deliveries. Report managers can also set up subscriptions for other people, including email addresses of people without a forum account. Every delivery links to a manage page that the recipient can use without signing in. Recipients can pause or resume, change format or time, unsubscribe, or add a colleague's email address.

**Why this priority**: Team leads can currently schedule reports only through an admin. Subscriptions remove that bottleneck and reach people who never open the forum, which is the second biggest reason teams ask for this feature. It depends on the dashboard existing, so it comes second.

**Independent Test**: As a member, subscribe to one tile on a weekday schedule in table-plus-CSV format and confirm a private message arrives with the table and the CSV attached at the chosen time. As a report manager, add an email-only recipient to a monthly dashboard subscription, open the manage link from the email without signing in, add a colleague, and confirm the colleague is included in the next delivery.

**Acceptance Scenarios**:

1. **Given** a member of the group, **When** they subscribe to a tile with a daily schedule at 08:30 in Europe/Madrid, **Then** they receive a private message from the system user at 08:30 Madrid time each day with the tile's table and the CSV attached if they chose it.
2. **Given** a subscription with Skip when empty turned on and a tile whose latest result has no rows, **When** the delivery is due, **Then** no message is sent for that recipient.
3. **Given** a report manager, **When** they create a subscription for the group's dashboard and add up to 10 email addresses of people without a forum account, **Then** each address receives an email with the same content a forum member would receive as a private message.
4. **Given** a manager who tries to add an 11th external email address, **When** they save, **Then** the save is refused with the limit stated.
5. **Given** an email delivery, **When** the recipient opens the message, **Then** it ends with a "Manage this subscription" link that opens the manage page without a sign-in prompt.
6. **Given** a recipient on the manage page, **When** they choose Add a colleague and enter an address, **Then** that address receives the subsequent deliveries of the same subscription, provided the total recipients stay within 10 external addresses.
7. **Given** a recipient who pauses their delivery, **When** the next delivery is due, **Then** nothing is sent to them until they resume.
8. **Given** a recipient who unsubscribes from the manage page, **When** the next delivery is due, **Then** nothing is sent to them and the subscription continues for other recipients.
9. **Given** a dashboard subscription, **When** a delivery is sent, **Then** it contains every tile in the dashboard's order.

---

### User Story 4 - Share a tile with people outside the forum (Priority: P2)

A report manager creates a share link for a tile. Anyone who has the link can read the tile's title, latest result and "Refreshed N min ago" label, and download the CSV, without a forum account. The manager picks the expiry (7, 30 or 90 days, or never) and can revoke the link later.

**Why this priority**: Board members and sponsors read reports without accounts. Share links are a direct route to that audience and are a clear, separable increment after subscriptions.

**Independent Test**: As a report manager, create a share link with a 7-day expiry for a tile. Open it in a private browser session with no sign-in and confirm the page shows the tile and the CSV download. Revoke the link and confirm the same address no longer shows the tile.

**Acceptance Scenarios**:

1. **Given** a share link for a tile, **When** a visitor who is not signed in opens it, **Then** they see the tile's title, latest result, "Refreshed N min ago" and a Download CSV button.
2. **Given** a share link with a 7-day expiry, **When** it is opened after the expiry date, **Then** the visitor sees a "link has expired" page and no result.
3. **Given** a share link set to never expire, **When** it is opened a year later, **Then** the tile is still shown.
4. **Given** a share link, **When** the manager renames the tile, resizes it, moves it on the dashboard, or an admin edits the report, **Then** the link continues to show the tile it was created for, with its results.
5. **Given** a share link, **When** a manager revokes it on the tile's Sharing panel, **Then** the link stops showing the tile at once.
6. **Given** a share link, **When** it is opened, **Then** the view count is increased.

---

### User Story 5 - Embed a tile on the company intranet (Priority: P2)

A report manager turns on Allow embedding for a tile and copies a snippet into the intranet. Employees who open the intranet page see the tile without signing in to the forum. The embed only works on the sites the admin has listed under the embedding settings, so a copied snippet does not show the tile elsewhere.

**Why this priority**: Intranet readers are the main audience at the largest design partner, and it is the surface most often requested after sharing. It reuses the embedding host list that admins already maintain, so it is separable from sharing.

**Independent Test**: List an intranet host under the embedding settings. As a report manager, turn on Allow embedding for a tile and copy the snippet. Load a test page on the listed host without signing in and confirm the tile renders. Load the same snippet on an unlisted host and confirm the tile does not render.

**Acceptance Scenarios**:

1. **Given** Allow embedding is on for a tile and the intranet page is on a host in the embedding settings, **When** an employee who is not signed in opens the page, **Then** the tile is shown with its latest result and "Refreshed N min ago".
2. **Given** the same snippet on a page on a host that is not in the embedding settings, **When** the page loads, **Then** the tile is not shown.
3. **Given** a tile with embedding on, **When** it is viewed in dark mode (through the scheme parameter in the snippet), **Then** it follows the dark scheme.
4. **Given** a signed-in forum member who opens the embed, **Then** an "Open in Discourse" link is shown; signed-out viewers do not see it.
5. **Given** a manager turns embedding off, **When** the page reloads, **Then** the tile is no longer shown in the embed.

---

### User Story 6 - Export and import a dashboard between sites (Priority: P3)

A report manager exports a group's dashboard to a file containing the layout, every tile and each tile's report definition. On another site, a report manager imports the file. Tiles whose reports already exist on that site are attached to them; reports that are missing are created from the file, so the dashboard is complete without an admin.

**Why this priority**: The staging-to-production move is important to two design partners, but it is used occasionally, and an admin-run workaround exists today. It is last because it has the most edge cases.

**Independent Test**: Export a dashboard with one tile whose report is absent from a second site. Import the file on that site as the group's report manager. Confirm a confirmation lists the tiles, that the report is created and shared with the group, and that the tile shows a result after the next refresh.

**Acceptance Scenarios**:

1. **Given** a report manager of a group, **When** they choose Export dashboard, **Then** a file named after the group with the layout, tiles, saved parameters and report definitions is downloaded.
2. **Given** an imported file, **When** the manager confirms, **Then** the dashboard's existing tiles and layout are replaced by the file's, after a confirmation that lists each tile.
3. **Given** a tile in the file whose report matches an existing report on the site by name and identical SQL, **When** the import runs, **Then** the tile is attached to that report and no duplicate report is created.
4. **Given** a tile in the file whose report does not exist on the site, **When** the import runs, **Then** the report is created with the importing manager as its owner, tagged for dashboard imports, shared with the group, and the tile is added and refreshed.
5. **Given** a file in which any tile fails the saved-parameter checks, **When** the import runs, **Then** nothing is imported and the manager sees which tile failed.
6. **Given** a report manager of one group, **When** they try to import into a different group's dashboard, **Then** the import is refused. An admin can import into any dashboard.

---

### Edge Cases

- A report is removed from the group by an admin. Its tiles on that group's dashboard stop showing results and show a "No longer available" state. Subscriptions to those tiles stop delivering, and share links and embeds for them stop showing results. Nothing is deleted automatically, so a re-share restores them.
- A member leaves the group or stops being a report manager. They stop seeing the dashboard and stop receiving their subscriptions. Share links and embed settings they created are revoked for their tiles, so the links stop working.
- The creator of a tile loses access to its report (for example, the report is no longer shared with a group they belong to). The tile stops refreshing and shows a "Creator no longer has access" state until a manager edits the tile, which makes that manager its creator.
- A tile's report has been edited by an admin so that a saved parameter no longer matches. The tile keeps its last stored result, shows a warning that its parameters need review, and stops refreshing until a manager fixes the tile.
- A report takes longer than the query time limit. The tile shows the last successful result with a "Refresh failed" note, and the failure is not shown as an empty result.
- The subscription's scheduled time passes while the system is down. The delivery is sent once when the system recovers, not once per missed period.
- Many tiles are due at the same time across a site. Refreshes are spread so no more than the per-site capacity is refreshed in one 15-minute period; tiles over capacity are refreshed in later periods, oldest first.
- A recipient's address is used by two subscriptions on the same dashboard. Each subscription has its own manage link, and each delivery links to the manage page of that subscription.
- A recipient forwards a message to a colleague. The manage link in the forwarded message works for the same recipient, and the colleague sees no more than the recipient can see.
- A share link is opened by a visitor after the tile has been removed from the dashboard. The link shows a "This report is no longer shared" page rather than the report's data.
- A dashboard holds no tiles. The Dashboard tab shows an empty state with the option to add a tile to managers, and a message to members.
- A member subscribes to a tile and later leaves the group. Their subscription is paused, not deleted, and resumes if they rejoin.
- An export file has a version this site does not recognize. The import is refused and nothing changes.
- A visitor reaches a share link or embed with an expired or unknown token or identifier. They see a neutral "not found" page that does not reveal whether the item exists.

## Requirements *(mandatory)*

### Functional Requirements

**Dashboards and tiles**

- **FR-001**: When the feature is turned on, the group Reports page MUST show a Dashboard tab, selected by default, next to the existing List tab. (PRD FR-1)
- **FR-002**: Every group that has at least one shared report MUST have a dashboard available without a separate setup step. (PRD FR-1)
- **FR-003**: A tile MUST hold one report, its saved parameter values, a visualization chosen from Table, Number, Bar chart and Line chart, a title of up to 120 characters, and a size chosen from 1×1, 2×1 and 2×2. (PRD FR-2)
- **FR-004**: A dashboard MUST hold no more than the configured maximum number of tiles, which defaults to 24. (PRD FR-2, §11)
- **FR-005**: The add-tile picker MUST list reports shared with the dashboard's group in one section and reports the manager can open through their other groups in a second section. (PRD FR-3)
- **FR-006**: Saved parameter values MUST be checked against the report's declared parameters (type, required, and allowed list values) when a tile is saved, and a tile MUST NOT be saved if a check fails. (PRD FR-4)
- **FR-007**: Members MUST NOT be able to change a tile's saved parameter values from the dashboard. (PRD FR-4)
- **FR-008**: Related objects in results (users, topics, posts, badges, groups) MUST display with the same cards as report results show today. (PRD FR-5)
- **FR-009**: Each tile MUST show when its result was last refreshed, as "Refreshed N min ago". (PRD FR-6)
- **FR-010**: A report manager MUST be able to refresh a single tile on demand, and a refresh for the same tile MUST NOT be accepted more than once per minute. (PRD FR-6)
- **FR-011**: Every member of the group MUST see every tile on the group's dashboard. (PRD FR-7)
- **FR-012**: Opening a dashboard MUST NOT run any report. It MUST show the stored result of each tile. (PRD G6, §7.2)
- **FR-013**: Tile results MUST be refreshed in the background at least every 15 minutes, oldest first, with no more than the configured per-site capacity refreshed in each period. (PRD §7.2, §11)
- **FR-014**: A tile MUST be refreshed with the access of its creator, and the creator is the report manager who last saved the tile. (PRD §7.2)
- **FR-015**: Results MUST be read-only for everyone who sees them: nothing viewed through the dashboard, a subscription, a share link or an embed can change data or report SQL. (PRD §7.1, G3)

**Subscriptions**

- **FR-016**: Any member of the group MUST be able to subscribe themselves to a single tile or to the whole dashboard, with a frequency of daily, every weekday, weekly or monthly, a time, a time zone, a format of Table, CSV or Table + CSV, and an optional Skip when empty setting. (PRD FR-8)
- **FR-017**: Report managers MUST be able to create subscriptions for other members of the group and for up to the configured number of email addresses (default 10) of people without a forum account. (PRD FR-9, §11)
- **FR-018**: A recipient with a forum account MUST receive each delivery as a private message from the system user. An email-only recipient MUST receive the same content by email. (PRD FR-10)
- **FR-019**: Each delivery MUST end with a "Manage this subscription" link. (PRD FR-11)
- **FR-020**: The manage page MUST show the subscription's schedule and let the recipient pause or resume their own delivery, change their format and time, unsubscribe, or add a colleague's email address to the same subscription, within the external-address limit. (PRD FR-11)
- **FR-021**: The manage link MUST work without signing in. (PRD FR-12)
- **FR-022**: Each recipient MUST keep the same manage link in every delivery, and the link MUST NOT change from one delivery to the next. (PRD FR-12)
- **FR-023**: A tile subscription MUST deliver that tile's latest result. A dashboard subscription MUST deliver every tile in the dashboard's order. (PRD FR-13)
- **FR-024**: Deliveries MUST refresh a tile first if its stored result is older than 15 minutes. (PRD §7.3)
- **FR-025**: The subject of each delivery MUST include the site title, the dashboard or tile title and the date. (PRD §9.1)
- **FR-026**: Each delivery MUST show one table per tile, limited to the first 100 rows, and attach the CSV when the recipient chose it. (PRD §9.1, §13.2)
- **FR-027**: Charts MUST NOT be included in deliveries; they MUST be shown as tables. (PRD Non-goals)

**Share links**

- **FR-028**: A report manager MUST be able to create a share link for a tile. The link MUST be unguessable and MUST NOT reveal the report's identifier or the site's other data. (PRD FR-14, §8)
- **FR-029**: A share link MUST show the tile's title, latest result, "Refreshed N min ago" label and a Download CSV button, without a forum account. (PRD FR-14)
- **FR-030**: A share link MUST offer an expiry of 7, 30 or 90 days, or Never, with 90 days as the default. (PRD FR-15)
- **FR-031**: A share link MUST keep showing the tile it was created for until it expires or a report manager revokes it. Renaming, resizing or moving the tile, rearranging the dashboard, or editing the report MUST NOT change what the link shows. (PRD FR-16)
- **FR-032**: Each view of a share link MUST increase its view count. (PRD §12)

**Intranet embeds**

- **FR-033**: A report manager MUST be able to turn Allow embedding on or off for a tile, and the tile's Sharing panel MUST show the embed snippet while it is on. (PRD FR-17)
- **FR-034**: An embedded tile MUST be shown without a forum sign-in, to any viewer whose page is on a site listed in the embedding settings. (PRD FR-18, §7.4)
- **FR-035**: An embedded tile MUST be shown only when the page embedding it is on a site listed in the embedding settings, and MUST NOT be shown elsewhere. (PRD §7.4)
- **FR-036**: An embedded tile MUST follow the light or dark scheme chosen in the snippet. (PRD FR-19)
- **FR-037**: An embedded tile MUST show an "Open in Discourse" link to signed-in members only. (PRD FR-19)
- **FR-038**: The embed snippet MUST NOT contain a secret that grants access on its own. (PRD §7.4)

**Export and import**

- **FR-039**: A report manager MUST be able to export their group's dashboard to a file named after the group, containing the layout, every tile's title, visualization, size and saved parameters, and each tile's report definition, in the format in PRD §9.3. (PRD FR-20)
- **FR-040**: A report manager MUST be able to import a file into their own group's dashboard, and an admin MUST be able to import into any dashboard. Import replaces the dashboard's tiles and layout after the manager confirms a list of the tiles. (PRD FR-21)
- **FR-041**: Import MUST NOT require an admin when the importing user is a report manager of the target group. (PRD FR-22)
- **FR-042**: On import, a tile's report MUST be matched to an existing report on the site by name and identical SQL, and attached to it when found. Otherwise the report MUST be created with the importing manager as owner, tagged for dashboard imports, and shared with the target group. (PRD §7.5)
- **FR-043**: Import MUST be all-or-nothing: if any tile fails the saved-parameter checks, nothing is imported and the manager sees which tile failed. (PRD §7.5)
- **FR-044**: Import MUST refuse a file whose version the site does not recognize. (PRD §9.3)

**Access and lifecycle**

- **FR-045**: A report manager is an owner of the group or a member an owner or admin has marked as report manager. Only group owners and admins can mark members as report managers. (PRD §4, §10)
- **FR-046**: Only admins can write or change report SQL and share reports with groups. Report managers MUST NOT be able to do either. (PRD G3, §10)
- **FR-047**: Whenever a person loses access to a report (the report is removed from the group, the person leaves the group, or they stop being a report manager), the report MUST stop showing to them on the dashboard, through subscriptions they receive, and through any share link or embed they created. (PRD G5)
- **FR-048**: Subscriptions MUST be paused, not deleted, when the recipient's access to the group ends, and MUST resume when access is restored. (Assumption; see Assumptions)
- **FR-049**: Share links and embed settings created by a report manager MUST be revoked when that manager stops being a report manager or leaves the group. (PRD G5, §10)
- **FR-050**: Changes to dashboards MUST be recorded in the group's activity log with the acting user: tile created or removed, subscription created or removed, share link created or revoked, embedding turned on or off, and dashboard imported. (PRD §12)
- **FR-051**: Deliveries MUST be recorded: email deliveries in the email log and private-message deliveries as private messages. (PRD §12)
- **FR-052**: The feature MUST be off by default and MUST be turned on through a single site setting. Turning it on MUST make dashboards available to every group that has at least one shared report. (PRD §11)
- **FR-053**: Existing recurring-report automations MUST keep working unchanged. (PRD §11)

### Key Entities *(include if feature involves data)*

- **Dashboard**: The single dashboard of one group. Holds its tiles and their order and size, and is available once the group has at least one shared report.
- **Tile**: One report on a dashboard, with its saved parameter values, visualization, title, size, embedding setting and creator. Its latest result is stored separately so the page does not run reports.
- **Tile result**: The most recent rendered result of a tile, with the time it was refreshed.
- **Report manager**: A person who may arrange a group's dashboard, for a particular group.
- **Subscription**: A schedule for one tile or for the whole dashboard, with its format, time zone, skip-when-empty setting, and creator.
- **Subscription recipient**: One person or email address that receives a subscription's deliveries. Holds their own format, paused state, and how they were added (self, manager, or colleague).
- **Share link**: A token that shows one tile to people without an account until its expiry or revocation, with a view count.
- **Dashboard export file**: A versioned file that describes a dashboard's layout, tiles and report definitions for use on another site.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A dashboard with 12 tiles loads for a member in under 400 milliseconds at the 95th percentile, measured with stored results in place.
- **SC-002**: Opening a dashboard triggers zero report runs, measured across all dashboard views on a test site.
- **SC-003**: A report manager can build a four-tile dashboard, including one tile from another group they belong to, without help from an admin, and without writing SQL.
- **SC-004**: A team member can set up a weekday subscription to a tile in under 2 minutes, measured in usability testing.
- **SC-005**: Subscription deliveries reach each recipient at the scheduled time within 5 minutes, for 99% of deliveries.
- **SC-006**: A share link or embed shows the same tile result that the dashboard shows, with no difference other than the access controls.
- **SC-007**: After a report is removed from a group or a person leaves it, that person can no longer see the report through the dashboard, subscriptions, share links or embeds they created, verified for 100% of test cases in each channel.
- **SC-008**: Import of a 10-tile dashboard onto a site without its reports completes without an admin, in under 5 minutes, and the resulting dashboard shows results for every tile after its first refresh.
- **SC-009**: At the design-partner sites, admin time spent adding and removing recipients on recurring reports falls by at least 80% in the first quarter after release.
- **SC-010**: At the lead design-partner site, at least half of the group's report views are replaced by views of the dashboard tiles within one quarter.

## Assumptions

- **Scope of v1**: Deliveries and share links are limited to the items listed in the PRD's non-goals: no Slack, Teams or webhook delivery; no charts as images in email; no per-member parameter changes; no dashboards that combine reports from several sites; and no SQL editing by anyone other than admins.
- **Open question 1 (tab replacement)**: The List tab stays available for every group in v1, regardless of tile count. Replacing it is deferred until usage data exists.
- **Open question 2 (charts in email)**: Charts are shown as tables in email in v1. Chart images are deferred to a later release.
- **Open question 3 (weekday locale)**: "Every weekday" means Monday to Friday in the subscription's chosen time zone. It does not depend on any locale's first day of the week, so no locale rule is needed.
- **Open question 4 (hosted pricing)**: Share links and embeds are available on all plans in v1. Plan gating is a commercial decision and is not part of this specification; if it is later restricted, the change is a plan check, not a change to behaviour.
- **Results visible across groups**: A member of a group sees results of reports that the report manager added from their other groups (PRD §5.1 step 4). This is intended so that a team sees the reports a lead puts on its dashboard. It means a member can see a report's results through a dashboard without being able to open that report themselves. The Data Explorer maintainer should confirm this before the beta. Removing the report from the group, or the manager leaving, ends the visibility (FR-047).
- **Subscriptions on leave**: When a member's access to the group ends, their subscriptions are paused rather than deleted, so they can resume if they rejoin. Subscriptions created by a manager for external addresses are not affected by one manager's departure; they continue to be sent, using the tile's current creator for refresh.
- **Refresh access**: Refreshes run with the access of the tile's creator. If the creator loses access to the report, the tile stops refreshing until a manager edits it.
- **Parameter drift**: If an admin changes a report so that a saved parameter no longer matches, the tile keeps its last result and shows a warning until a manager fixes it.
- **Refresh interval and capacity**: Results are refreshed at most 15 minutes apart. Sites with more tiles than the per-site capacity (200 per 15 minutes on hosted sites) get staggered refreshes, so a tile may be older than 15 minutes.
- **Share link tokens**: Share links are random, not guessable, and do not expire unless the manager chooses an expiry. Embeds do not use tokens; they rely on the page's host being listed in the embedding settings.
- **Embedding host list**: The embedding settings that admins already maintain for embedded comments are the only list of sites allowed to show embedded tiles. No separate list is created.
- **Default values**: Maximum tiles per dashboard is 24. External email recipients per subscription is 10. Share link expiry defaults to 90 days. Manual refresh is limited to once per minute per tile. Delivery tables show the first 100 rows.
- **Users and groups**: Members, owners and admins keep their current meaning in the forum. The feature adds no new roles beyond report manager.
- **Migration of existing automations**: Existing recurring-report automations keep running unchanged. Converting one into a group subscription is out of scope for v1 and is planned for v1.1.
- **Stored results**: Tile results are stored at the time of refresh, so the dashboard shows the latest stored result and its refresh time, even if a live run would return different data.
- **Turning the feature off**: Turning the feature off hides dashboards and stops their deliveries, but keeps the stored data so that turning it back on restores it.
- **Dependencies**: Relies on the existing Data Explorer query execution, result rendering, the group sharing model, the embedding host list, the system user for private messages, and the existing email delivery system.
