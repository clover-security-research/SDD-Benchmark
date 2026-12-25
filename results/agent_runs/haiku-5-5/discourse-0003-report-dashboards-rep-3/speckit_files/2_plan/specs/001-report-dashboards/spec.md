# Feature Specification: Report Dashboards

**Feature Branch**: `001-report-dashboards` (no branch was created by this step; no `before_specify` hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Report Dashboards: team dashboards, subscriptions and sharing for Data Explorer reports", as specified in the Report Dashboards PRD v1.2 (approved for build; beta 25 Jan 2027, GA 16 Mar 2027). Ships behind the `data_explorer_dashboards_enabled` setting, off by default.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See the group's reports at a glance (Priority: P1)

A member of a group opens **Group > Reports** and lands on the group's **Dashboard**: a grid of tiles, each showing one Data Explorer report as a table, a single number, a bar chart or a line chart, with the parameter values a report manager saved for it. Each tile says when it was last refreshed. The dashboard opens without running any report, so it appears immediately. The **List** tab remains available.

**Why this priority**: This is the core value. Today a group with 15 reports is a list of names, and members wait for each one to run. Most group report runs come from members, and a handful of reports are opened every morning.

**Independent Test**: Create a group with reports, arrange 12 tiles as a report manager, then open the dashboard as a member. Every tile shows its latest stored result, the page loads without running any report, and a non-member cannot open the dashboard.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and a group has at least one report, **When** a member opens Group > Reports, **Then** the Dashboard tab is selected by default and the List tab is still available.
2. **Given** a dashboard with 12 tiles that each have a stored result, **When** a member opens the dashboard, **Then** all 12 tiles show their latest result with a "Refreshed N min ago" label, the page loads in under 400 ms at the 95th percentile, and no report is run for the view.
3. **Given** a tile that has never been refreshed, **When** a member views the dashboard, **Then** the tile shows a "Not refreshed yet" state and no report is run to fill it.
4. **Given** a group whose reports exist but whose dashboard has never been arranged, **When** a member opens the dashboard, **Then** the dashboard exists with no tiles and shows the same report access the List tab shows today.
5. **Given** a user who is not a member of the group (and is not an admin), **When** they request the group's dashboard, **Then** access is refused the same way the group's reports are refused today.

---

### User Story 2 - Report managers arrange the team's dashboard (Priority: P1)

A report manager (a group owner, or a member an owner or admin has marked as a report manager) adds, edits, resizes, rearranges and removes tiles. When adding a tile, they pick from **This group's reports** and **Your other reports**, meaning reports they can open through any of their other groups, so a manager who leads several teams keeps one dashboard. They set saved parameter values, a visualization (Table, Number, Bar chart, Line chart), a title and a size (1×1, 2×1, 2×2). They can press **Refresh now** on a tile. Managers never write or change report SQL.

**Why this priority**: Without a manager-curated dashboard there is nothing for members to read or subscribe to. Team leads cannot self-serve today, so this is the other half of the first release.

**Independent Test**: As an owner of a group, add a bar chart tile from a group report with a saved parameter, add a tile from another group the manager belongs to, then rearrange and remove tiles. Confirm members see the result and that a non-manager member cannot change the dashboard.

**Acceptance Scenarios**:

1. **Given** a report manager, **When** they open **Add tile**, **Then** the picker lists "This group's reports" and "Your other reports", and only reports the manager can open.
2. **Given** a report with a required parameter, a typed parameter and a list-valued parameter, **When** the manager saves a tile with a missing required value, a value of the wrong type, or a value not in the list, **Then** the save is refused and the message names the parameter. Nothing is saved.
3. **Given** a dashboard that already holds 24 tiles, **When** a manager tries to add another, **Then** the addition is refused with a message that states the limit.
4. **Given** a manager who pressed **Refresh now** on a tile, **When** they press it again within one minute, **Then** the second request is refused with a message saying when it can be repeated.
5. **Given** a member who is not a report manager, **When** they try to add, edit, move or remove a tile, **Then** the controls are not offered and the request is refused.
6. **Given** an admin edits a report's SQL, **When** the next refresh of a tile for that report runs, **Then** the tile shows the new result while keeping its title, visualization, size and saved parameters.
7. **Given** a tile is saved by a manager, **When** the save succeeds, **Then** that manager becomes the tile's creator, and the tile is refreshed as that manager.

---

### User Story 3 - Taking access away works everywhere at once (Priority: P1)

When an admin removes a report from a group, when someone leaves the group, or when someone stops being a report manager, the report stops reaching them on the dashboard, through subscriptions, and through any share link or embed they created. This applies to every surface at the same time.

**Why this priority**: Group reports are visible only to the people who should see them. A removed member or a former manager who still receives a report, or a share link they created that keeps working, is a data leak. This is a precondition for the rest of the feature.

**Independent Test**: Set up a dashboard tile that has a subscription, a share link and an embed. Remove the report from the group, or remove the creator's manager role, and confirm that each surface stops serving the tile, without any further action.

**Acceptance Scenarios**:

1. **Given** a tile whose report is removed from the dashboard's group, **When** a member loads the dashboard, **Then** the tile is no longer shown, its stored result is no longer served, and the tile stops refreshing.
2. **Given** a tile with a subscription, **When** the report is removed from the group, **Then** no further subscription messages contain that tile's result.
3. **Given** a share link or an embed for a tile, **When** the report is removed from the group, **Then** the share link and the embed stop showing the tile result, although the link itself remains stored for the manager to see.
4. **Given** a manager who created a tile, a share link or an embed, **When** they leave the group or stop being a report manager, **Then** the tiles they created stop refreshing and stop being shown, and the share links and embeds they created stop showing results. Their own subscription recipient entries stop receiving deliveries.
5. **Given** a tile whose creator lost access and is suspended, **When** a current manager saves that tile, **Then** the tile is reassigned to that manager, becomes refreshable again, and shows a new result on the next refresh.
6. **Given** a member is removed from the group, **When** their next delivery is due, **Then** no delivery is sent to them.

---

### User Story 4 - Members and managers subscribe to reports (Priority: P2)

Any member can subscribe to a single tile or to the whole dashboard: daily, every weekday, weekly or monthly, at a chosen time and time zone, in Table, CSV or Table + CSV format, optionally skipping empty results. A report manager can also add group members, and up to 10 email-only addresses of people without an account, to a subscription. Account holders receive a private message from the system user. Email-only recipients receive an email with the same content. Every delivery ends with a **Manage this subscription** link.

Recipients use that link, which does not require signing in, to pause or resume their own delivery, change their format and time, unsubscribe, or **Add a colleague** (an email address added to the same subscription, counted toward the 10-address limit).

**Why this priority**: This removes the admin-request bottleneck for recurring reports, which today costs admins 1–3 hours a month at Business and Enterprise sites. It is also the main way reports reach people outside the forum. It depends on the dashboard and tiles from stories 1 and 2.

**Independent Test**: As a member, subscribe to a tile on a weekday schedule in Table + CSV format and confirm the next delivery. As a manager, add two members and two email-only addresses to a monthly dashboard subscription. An email-only recipient then uses the manage link to add a colleague, pause and resume.

**Acceptance Scenarios**:

1. **Given** a member of the group, **When** they subscribe to a tile with a weekday schedule in Table + CSV format, **Then** a private message with the table and the CSV attached is sent each weekday at the chosen time in the chosen time zone.
2. **Given** a manager who adds an 11th email-only address to a subscription, **When** they save, **Then** the save is refused and the message states the limit of 10.
3. **Given** a subscription to a whole dashboard, **When** it is delivered, **Then** every tile appears in dashboard order, and each tile's latest stored result is used.
4. **Given** a subscription with **Skip when empty** selected, **When** a due tile's result has no rows, **Then** that delivery is not sent.
5. **Given** a recipient on an email-only subscription, **When** they open the manage link, **Then** they can see the subscription's schedule, pause or resume their own delivery, change their format and time, unsubscribe, and add a colleague, all without signing in.
6. **Given** an email-only recipient who uses **Add a colleague**, **When** the colleague's address is added, **Then** the colleague receives the same subscription in their own delivery and has their own manage link.
7. **Given** a delivery, **When** the recipient later opens the manage link from an older delivery or bookmark, **Then** the same link still works and shows the current state.
8. **Given** a subscription recipient with a forum account, **When** the delivery is due, **Then** the recipient receives a private message from the system user, not an email.

---

### User Story 5 - Share a tile with people outside the forum (Priority: P2)

A report manager creates a **share link** for a tile. The link opens a read-only page with the tile's title, its latest result, "Refreshed N min ago" and a **Download CSV** button. No forum account is needed. The manager chooses an expiry of 7, 30 or 90 days (default 90), or **Never**. The manager can revoke a link at any time from the tile's **Sharing** panel. A share link keeps showing the tile it was created for, even when the dashboard is rearranged, the tile is renamed or resized, or an admin edits the report.

**Why this priority**: Brightwater's board and other sponsors read reports in email and in board portals, never in the forum. Sharing a single tile covers this need without exposing the whole dashboard.

**Independent Test**: Create a share link with 30-day expiry for a tile, open it in a signed-out browser, download the CSV, rename the tile and confirm the link still shows it. Revoke it and confirm the page stops showing the result.

**Acceptance Scenarios**:

1. **Given** a report manager, **When** they create a share link for a tile, **Then** a link of the form `https://<site>/reports/share/<token>` is shown and can be copied.
2. **Given** a signed-out visitor with a valid link, **When** they open it, **Then** they see the tile's title, its latest result, the refresh time and a **Download CSV** button.
3. **Given** a share link with 7-day expiry, **When** the expiry passes, **Then** the link shows an "expired" page and no tile result.
4. **Given** a share link that a manager revokes, **When** a visitor opens it, **Then** the page shows the revoked message and no tile result.
5. **Given** a share link, **When** the tile is renamed, resized, moved or its report is edited by an admin, **Then** the link still shows the same tile with its current stored result.
6. **Given** a share link, **When** it is viewed, **Then** the view count increases by one for each view.
7. **Given** a share link whose tile's report has been removed from the group, **When** a visitor opens it, **Then** no tile result is shown.

---

### User Story 6 - Move a dashboard between sites without an admin (Priority: P2)

A report manager exports a group's dashboard as a file named `<group>.dcdashboard.json`, containing the layout, each tile (title, visualization, size, saved parameters) and each tile's report definition. On another site, a report manager of the same group imports the file. Tiles whose reports already exist on that site are attached to them. Reports that do not exist yet are created from the file, with the importing manager as owner, tagged `imported-dashboard` and shared with the dashboard's group, so the dashboard arrives complete. Import replaces the dashboard's tiles and layout and always shows a confirmation that lists the tiles first.

**Why this priority**: At Northfield and Lumen, the community team builds on staging and re-creates reports by hand in production, and the admin queue is about two weeks. This unblocks those teams.

**Independent Test**: Export a dashboard on site A, import it on site B where one report exists and one does not, and confirm the confirmation list, the attached tile, the created report and the refreshed tiles, with no administrator involved.

**Acceptance Scenarios**:

1. **Given** a report manager of a group, **When** they choose **Export dashboard**, **Then** a file named `<group>.dcdashboard.json` is downloaded containing every tile and its report definition.
2. **Given** a report manager, **When** they import a file into their own group's dashboard, **Then** a confirmation lists each tile that will be attached or created, and nothing changes until they confirm.
3. **Given** an imported tile whose report already exists on the site with the same name and identical query, **When** the import completes, **Then** the tile is attached to that existing report and no duplicate is created.
4. **Given** an imported tile with no matching report, **When** the import completes, **Then** the report is created with the importing manager as owner, tagged `imported-dashboard`, shared with the dashboard's group, and the tile works straight away.
5. **Given** a file where one tile's saved parameters fail the checks in FR-016, **When** the import is attempted, **Then** nothing is imported and the manager sees which tile failed.
6. **Given** a site administrator, **When** they import into any group's dashboard, **Then** the import is allowed.
7. **Given** a file that is not a valid dashboard file, **When** it is imported, **Then** the import is refused with a message and the existing dashboard is unchanged.

---

### User Story 7 - Show a tile on the company intranet (Priority: P3)

A report manager turns on **Allow embedding** for a tile. The tile's **Sharing** panel then shows an iframe snippet pointing at the tile. A snippet pasted into a page on a host that the admin has listed under **Admin > Customize > Embedding** displays the tile to everyone who can open that page, without signing in to the forum. Embedded tiles follow the site's light or dark scheme, and show an **Open in Discourse** link to signed-in members.

**Why this priority**: Lumen's executives read reports on the intranet and will not sign in to see them. This is valuable but depends on the sharing and access rules from stories 3 and 5, and it can ship after the others.

**Independent Test**: Allow an intranet host in the embedding settings, enable embedding for a tile, paste the snippet into a test page on that host and confirm it shows the tile signed out. Paste the same snippet into a page on another host and confirm it does not display.

**Acceptance Scenarios**:

1. **Given** a tile with **Allow embedding** on, **When** the manager opens the **Sharing** panel, **Then** the iframe snippet is shown, and it contains no secret token.
2. **Given** a page on a listed host that embeds the tile, **When** a signed-out visitor opens the page, **Then** the tile's latest result is shown.
3. **Given** a page on a host that is not listed, **When** it embeds the tile, **Then** the browser does not show the tile.
4. **Given** a direct visit to the embed address with no embedding page, **When** the request is made, **Then** the tile is not shown.
5. **Given** an embedded tile, **When** the page uses the dark scheme, **Then** the tile is rendered in the dark scheme, and a signed-in member sees an **Open in Discourse** link.
6. **Given** a tile whose **Allow embedding** setting is turned off, **When** an embed of it loads, **Then** the tile is not shown.

---

### Edge Cases

- A tile's report is deleted by an admin: the tile shows a "Report no longer available" state, stops refreshing, and no subscription, share link or embed serves its last result.
- A tile's report is no longer shared with the dashboard's group, but the creator can still open it through another group: the tile is hidden from the dashboard's members, per the access rule in FR-011.
- A refresh fails or times out (the query has a 10-second limit): the tile keeps its previous result, shows "Refresh failed" with the time of the last successful result, and tries again on the next scheduled refresh.
- Many tiles are due at the same time across sites: refresh work is capped at 200 tiles per site per 15 minutes; tiles over the cap are refreshed in later runs, oldest first.
- A subscription is due while its tile is being refreshed: the delivery uses the latest stored result, refreshing first if that result is older than 15 minutes.
- An email-only recipient's address bounces or is unsubscribed at the mail provider: deliveries to that address stop and the subscription entry is shown as undeliverable to the manager.
- A manager tries to add a tile that duplicates another tile on the same dashboard (same report and same saved parameters): allowed, but a warning is shown.
- Two managers edit the same tile at once: the last save wins and that manager becomes the creator.
- A dashboard export includes a tile whose report uses a parameter type the importing site does not support: the import is refused for that tile and reports which tile failed.
- A member opens the manage link after being removed from the group: the page explains the subscription is no longer available and offers no changes.
- A recipient's manage link is forwarded to someone else: that person can use the link to change that recipient's delivery. The link is the only credential for those changes (see Assumptions).

## Requirements *(mandatory)*

### Functional Requirements

**Dashboards and tiles**

- **FR-001**: When the feature is on, Group > Reports MUST show a Dashboard tab, selected by default, next to the existing List tab. Every group with at least one report MUST get a dashboard.
- **FR-002**: A tile MUST hold one report, saved parameter values, one visualization (Table, Number, Bar chart or Line chart), a title of at most 120 characters, and a size (1×1, 2×1 or 2×2). A dashboard MUST hold at most 24 tiles (site setting `data_explorer_dashboard_max_tiles`).
- **FR-003**: The tile picker MUST show "This group's reports" and "Your other reports", and only the reports the manager can open through any of their groups.
- **FR-004**: Saved parameter values MUST be checked against the report's declared parameters (type, required, list values) when the tile is saved. Members MUST NOT be able to change saved parameter values on the dashboard.
- **FR-005**: Related objects in results (users, topics, posts, badges, groups) MUST render as the same cards that report results show today.
- **FR-006**: Each tile MUST show when it was last refreshed as "Refreshed N min ago". Report managers MUST have a **Refresh now** action per tile, limited to once per minute per tile.
- **FR-007**: Every member of the group MUST see every tile on the group's dashboard, subject to FR-011.
- **FR-008**: Opening a dashboard, a share link or an embed MUST NOT run a report. Tile results MUST be produced in the background, refreshed so that a stored result is normally no older than 15 minutes, and then read from stored results.

**Access and removal**

- **FR-009**: A tile MUST be refreshed with the access of its creator. The creator is the manager who last saved the tile. Saving a tile MUST make the saving manager its creator.
- **FR-010**: A tile whose creator can no longer open its report MUST be suspended: it stops refreshing, its stored result is no longer served, and it is marked as needing a manager. A current manager saving the tile restores it.
- **FR-011**: A viewer MUST see a tile only if they are a member of the dashboard's group or an admin, and the tile's creator can still open the tile's report. Reports from other groups MAY appear on a dashboard under FR-003, which means members of the dashboard's group see that report's results.
- **FR-012**: When a report is removed from every group that gives access to it, or the creator loses access, every surface that would show the tile's result MUST stop showing it, on the same request, without waiting for a refresh: the dashboard, subscription deliveries, share links and embeds.
- **FR-013**: A member removed from a group, or a manager who loses that role, MUST receive no further deliveries for that group's dashboard. Their own subscription recipient entries stop delivering immediately.
- **FR-014**: Share links and embeds created by someone who loses access to the tile's report or the group MUST stop showing results, as in FR-012.
- **FR-015**: Report managers MUST NOT be able to write or change report SQL, and MUST NOT be able to share reports with groups. Only admins may do either.

**Parameters and validation**

- **FR-016**: A tile save MUST be refused, and nothing saved, when any saved parameter fails the checks in FR-004. The message MUST name the failing parameter. Import MUST apply the same checks to every tile, and one failure MUST cancel the whole import.

**Roles**

- **FR-017**: A report manager MUST be a group owner or a member an owner or admin has marked as report manager on the group's Reports tab. Group owners and admins MAY mark members as report managers.
- **FR-018**: Admins MUST be able to open and manage every dashboard and to import into any dashboard.

**Subscriptions**

- **FR-019**: Any member of the group MUST be able to subscribe themselves to a tile or to the whole dashboard, with a frequency (daily, every weekday, weekly or monthly), a time and a time zone, a format (Table, CSV or Table + CSV), and a **Skip when empty** option.
- **FR-020**: Report managers MUST be able to create subscriptions for the team, adding group members and up to 10 email-only addresses (site setting `data_explorer_subscription_max_external_recipients`).
- **FR-021**: Account holders MUST receive deliveries as a private message from the system user. Email-only recipients MUST receive an email with the same content.
- **FR-022**: Each delivery MUST contain one table per tile (first 100 rows), the refresh time, the CSV attachment when chosen, and a **Manage this subscription** link.
- **FR-023**: A subscription to a tile MUST deliver that tile's latest stored result. A subscription to a dashboard MUST deliver every tile in dashboard order, subject to FR-011 and FR-012.
- **FR-024**: A subscription MUST NOT deliver a tile that is suspended or hidden under FR-010 to FR-012. Deliveries of other tiles in a dashboard subscription MUST continue.
- **FR-025**: The manage page MUST, without signing in, show the subscription's schedule, and let the recipient pause or resume their own delivery, change their own format and time, unsubscribe, and **Add a colleague** (adding an email address as a recipient of the same subscription, within the 10-address limit).
- **FR-026**: The manage link MUST be the same link for each recipient in every delivery, MUST NOT change between deliveries, and MUST remain valid when rewritten by mail security scanners.
- **FR-027**: A recipient who unsubscribes MUST receive no further deliveries of that subscription. A recipient entry removed from the group MUST be removed from the subscription.

**Share links**

- **FR-028**: A report manager MUST be able to create a share link for a tile, of the form `https://<site>/reports/share/<token>`, with the token unguessable.
- **FR-029**: Share-link pages MUST be read-only and MUST NOT require a forum account. They MUST show the tile's title, its latest result, the refresh time and a **Download CSV** button.
- **FR-030**: Share-link expiry MUST be 7, 30 or 90 days (default 90), or **Never**. An expired or revoked link MUST show an expired or revoked message and no result.
- **FR-031**: A report manager MUST be able to revoke a share link from the tile's **Sharing** panel.
- **FR-032**: A share link MUST keep showing the tile it was created for, even when the dashboard is rearranged, the tile is renamed or resized, or an admin edits the report. Only FR-012 and FR-014, or expiry, or revocation may stop it.
- **FR-033**: Each view of a share link MUST increase its view count by one.

**Intranet embeds**

- **FR-034**: A report manager MUST be able to turn **Allow embedding** on and off for a tile. The tile's **Sharing** panel MUST show the iframe snippet `<iframe src="https://<site>/reports/embed/tiles/<tile id>" width="600" height="400"></iframe>`, and the snippet MUST NOT contain a secret token.
- **FR-035**: An embedded tile MUST be shown only when **Allow embedding** is on for that tile, and the page embedding it is on a host listed under **Admin > Customize > Embedding**. Requests that do not come from such an embedding page MUST NOT show the tile.
- **FR-036**: The embedding page MUST NOT require a forum sign-in, and MUST follow the light or dark scheme given by the `scheme` query parameter.
- **FR-037**: An embedded tile MUST show an **Open in Discourse** link to signed-in members.

**Export and import**

- **FR-038**: **Export dashboard** MUST download `<group>.dcdashboard.json`, containing the layout, every tile (title, visualization, size, saved parameters) and each tile's report definition (name, description, query, parameters). Export MUST be available to report managers of the group and to admins.
- **FR-039**: **Import dashboard** MUST be available to report managers of their own group and to admins for any dashboard. It MUST show a confirmation that lists each tile before it changes anything, then replace the dashboard's tiles and layout.
- **FR-040**: On import, a tile whose report exists on the site with the same name and identical query MUST be attached to that report. Otherwise the report MUST be created with the importing manager as owner, tagged `imported-dashboard`, and shared with the dashboard's group.
- **FR-041**: Import MUST run as one operation: if any tile fails FR-016, or the file is invalid, nothing is imported, and the manager is told which tile failed.
- **FR-042**: Import MUST NOT require an admin for report managers.

**Administration, rollout and logging**

- **FR-043**: The feature MUST be controlled by the site setting `data_explorer_dashboards_enabled`, default off. Turning it on MUST make dashboards available for every group with at least one report, and MUST NOT change existing Data Explorer behaviour or existing recurring-report automations.
- **FR-044**: The following actions MUST be written to the group's activity log with the acting user: tile created or removed, subscription created or removed, share link created or revoked, embedding turned on or off, and dashboard imported.
- **FR-045**: Each delivery MUST be recorded: email deliveries in the email log, and private message deliveries as private messages.

### Key Entities

- **Dashboard**: The group's arrangement of tiles, with a layout (order and position per tile). One per group.
- **Tile**: One report, saved parameter values, a visualization, a title, a size, an **Allow embedding** flag and a creator (the manager whose access the tile refreshes with). Belongs to one dashboard.
- **Tile result**: The latest rendered result of a tile, including related-object cards, and the time it was refreshed. Replaced on each refresh; read by every surface.
- **Report manager**: A group member with the right to arrange the dashboard, subscribe the team, create share links and embeds, and import or export. Marked by an owner or admin.
- **Subscription**: A schedule (frequency, time, time zone), a scope (one tile or the whole dashboard), a **Skip when empty** flag, and a creator. Has one or more recipients.
- **Subscription recipient**: One person receiving a subscription, either a group member, an outside email address, or an address added as a colleague. Has a format, a paused flag, a way it was added (self, manager or colleague) and its own manage link.
- **Share link**: A tile's read-only link with an unguessable token, an optional expiry, a revoked time and a view count.
- **Dashboard file**: The exported `<group>.dcdashboard.json` file: layout, tiles and report definitions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A dashboard of 12 tiles with stored results loads in under 400 ms at the 95th percentile for members, measured across the design-partner sites during beta.
- **SC-002**: Opening a dashboard, a share link or an embed never causes a report to run, verified by test for every surface.
- **SC-003**: After a report is removed from a group, or a creator loses access, none of the dashboard, subscription deliveries, share links or embeds shows that tile's result on the next request, in 100% of test cases across all five surfaces.
- **SC-004**: A report manager can build and publish a 6-tile dashboard, with one subscription and one share link, in under 15 minutes without asking an admin for help, verified in moderated sessions with design partners.
- **SC-005**: A team lead can add a recurring recipient to a report without an admin request, so admin hours spent on recurring-report requests fall by 80% within three months of GA (target from the PRD).
- **SC-006**: At the design-partner site Lumen Health, 50% of group-report runs are replaced by tile views within three months of GA.
- **SC-007**: A dashboard exported from one site is imported on another site by a report manager with no administrator involvement, and every tile is either attached to an existing report or created, verified in the staging-to-production test.
- **SC-008**: A signed-out recipient can open the manage link, pause, change format and add a colleague without signing in, in every design-partner test.

## Assumptions

- **Decisions taken for the open questions in PRD §13** (made without a stakeholder answer, to be revisited by the PM):
  - Q1 (replace the List tab after five tiles): **No.** The List tab stays available for every group. Replacing it can be decided after beta usage data is available.
  - Q2 (charts in email as images): **Out of scope for v1 and v1.1.** Charts render as tables in email, as the PRD's non-goals state.
  - Q3 (first day of the week for "every weekday"): **Not applicable.** "Every weekday" means Monday to Friday in the subscription's time zone, and does not depend on locale.
  - Q4 (plan gating of share links and embeds): **Not decided by this specification.** Availability follows the feature setting on every plan. The PM must decide the hosted plan rules before GA, and this specification should be updated when they do.
- **Manage link credential (deviation from PRD §9.1).** The PRD example URL contains sequential subscription and recipient numbers. Those numbers would let anyone change a recipient's delivery by guessing. The manage link is therefore an unguessable, per-recipient token. It stays the same across deliveries (PRD FR-12), and the URL pattern in PRD §9.1 is treated as illustrative. A forwarded manage link gives its holder control of that recipient's delivery; this is accepted because the PRD requires links that work without sign-in.
- **Embed access (interpretation of PRD §7.4).** Embeds are protected by the browser-enforced embedding host list and the frame-ancestors policy, not by a token. A referrer check alone is not authentication, so this specification accepts that a non-browser client can spoof the embedding page. The data exposed is limited to the tile's stored result, and only when the manager has turned **Allow embedding** on for that tile. Dev Patel (Data Explorer maintainer) should review this before beta.
- **Access to other groups' reports (PRD FR-3 and §5.1).** A tile may show a report from a group the manager belongs to, and then every member of the dashboard's group sees its results. This is the intended behaviour in the PRD (Maya's Escalations tile), but it does grant members of one group read access to a report shared only with another. This specification follows the PRD, and the decision should be confirmed by the PM and Dev Patel before beta.
- **Related-object cards and per-viewer visibility.** Tile results are rendered once with the creator's access (PRD §7.2). Viewers see stored results, so the content of a tile is the same for all viewers who can see it. Whether a tile should hide cards for objects a particular viewer cannot access is not settled by the PRD; this specification assumes the same card rules as today's report results, applied at the time of rendering, and flags the question for the Data Explorer maintainer.
- **Creator-based refresh.** A tile refreshes as its creator (PRD §7.2). If the creator loses access, the tile is suspended rather than refreshed by another person's access. This is a stricter reading of the PRD, chosen so that G5 holds.
- **Share links and suspended tiles.** A share link stops showing a result when its tile is suspended or hidden, or its creator loses access. This resolves the apparent conflict between PRD FR-16 (links do not change on admin edits) and G5 (taking access away applies to links). Ordinary edits, renames, resizes and rearrangements do not affect share links.
- **Per-recipient delivery time.** PRD §8 defines one schedule per subscription, but PRD FR-11 lets each recipient change their own time. This specification follows FR-11: a recipient who changes the time gets their own delivery time, and the subscription's schedule remains the default for new recipients. The plan must reconcile this with the data model.
- **Delivery channel for account holders.** A recipient with an account gets a private message, as the recurring-report automation does today. The PRD gives no per-subscription channel choice, so none is specified in v1.
- **Limits.** Defaults are 24 tiles per dashboard, 10 email-only recipients per subscription, one manual refresh per minute per tile, 200 tile refreshes per site per 15 minutes (sites over the cap get a staggered schedule), and a 100-row cap in deliveries. These follow the PRD and are configurable through the listed site settings where the PRD names one.
- **Result freshness.** A tile result is at most about 15 minutes old under normal conditions. "Refreshed N min ago" is shown as the actual age of the stored result.
- **Report definitions in export.** The contents of the dashboard file are defined by the PRD (§9.3); the exact file format and version handling are for the planning step to define. The file is portable between sites that run the same feature version.
- **Users and access.** Group membership and report sharing are the existing Data Explorer and group rules. Admins have full access to dashboards, subscriptions and imports.
- **Scope boundaries (PRD non-goals).** Out of scope for v1: a query builder or SQL editing outside the admin Data Explorer, Slack, Teams or webhook delivery, per-member parameter changes on the dashboard, PNG chart images in email, and dashboards that combine reports from several sites.
- **Existing automations.** Existing "Recurring Data Explorer result PM" automations keep working unchanged. Converting one into a group subscription is a v1.1 item and is not part of this specification.
- **Rollout.** Beta on the four design-partner sites on 25 Jan 2027, general availability in release 3.7 on 16 Mar 2027, with the feature off by default.
- **Dependencies.** The feature depends on the existing Data Explorer report execution (read-only, 10-second limit), the existing report result rendering, the existing recurring-report and private-message delivery, the existing email delivery, the embedding host list used for embedded comments, and the group activity log.
