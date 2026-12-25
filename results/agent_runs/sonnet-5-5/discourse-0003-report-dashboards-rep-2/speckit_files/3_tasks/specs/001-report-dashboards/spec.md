# Feature Specification: Report Dashboards

**Feature Branch**: `001-report-dashboards` (no branch created by this step; the working tree is on a detached HEAD)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD v1.2 — Report Dashboards: team dashboards, subscriptions and sharing for Data Explorer reports (tiles, scheduled subscriptions by PM and email, share links, intranet embeds, dashboard export/import), shipped in the bundled Data Explorer plugin behind an off-by-default setting."

## Terminology

- **Report**: a saved Data Explorer query written by an admin and optionally shared with groups.
- **Dashboard**: one per group that has at least one report; a set of tiles plus their layout.
- **Tile**: one report + saved parameter values + visualization (Table, Number, Bar chart, Line chart) + title + size (1×1, 2×1, 2×2).
- **Report manager**: a group owner, or a group member that an owner or admin has marked as report manager. Admins have every manager ability on every dashboard.
- **Outside viewer**: someone without a forum account or not signed in.
- **Public channels**: share links, intranet embeds and email-only subscription deliveries, i.e. every way tile content reaches someone who is not a signed-in, authorized forum member.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Members glance at a team dashboard (Priority: P1)

A member opens **Group > Reports**, lands on **Dashboard** (default tab, next to **List**) and sees the group's tiles, each with its stored result and "Refreshed N min ago". Opening the dashboard never runs a report; results come from the last background refresh.

**Why this priority**: This is the core value. Everything else (subscriptions, sharing, import/export) builds on tiles that exist and display quickly.

**Independent Test**: Enable the setting, create a group with reports and a few tiles, sign in as a member, open the Dashboard tab. All tiles the member may see render with age labels, and no report execution is triggered by the page load.

**Acceptance Scenarios**:

1. **Given** the setting is on and a group has at least one report, **When** a member opens the group's Reports tab, **Then** Dashboard is the default tab and List remains available.
2. **Given** the setting is off, **When** a member opens the Reports tab, **Then** only the existing list experience is shown and no dashboard is reachable.
3. **Given** a group with no reports, **When** a member opens Reports, **Then** no dashboard is offered.
4. **Given** a dashboard with 12 tiles, **When** a member opens it, **Then** it loads in under 400 ms for 95% of views and no report is run by the view.
5. **Given** a tile whose result contains users, topics, posts, badges or groups, **When** it is displayed to a signed-in member, **Then** those objects appear as the same cards report results show today.
6. **Given** a tile that has never been refreshed, or whose last refresh failed, **When** it is displayed, **Then** it shows a clear "refreshing" or "last refresh failed" state (keeping the last good result, if any, with its true age) instead of an empty or misleading tile.

---

### User Story 2 - Report managers build and arrange the dashboard (Priority: P1)

A report manager adds tiles: picks a report (from **This group's reports** or **Your other reports**), sets saved parameter values, visualization, size and title; edits and removes tiles; arranges layout; and uses **Refresh now** (once per minute per tile). Owners and admins mark group members as report managers on the Reports tab.

**Why this priority**: Without managers building tiles there is no dashboard content.

**Independent Test**: As a group owner, add a Bar chart tile with `days = 14`, a Number tile and a Table tile, add a report from another group the owner belongs to, reorder tiles, and confirm persistence and the 24-tile cap.

**Acceptance Scenarios**:

1. **Given** a report manager, **When** they add a tile with valid parameters, **Then** the tile appears on the dashboard and its first result is produced by an immediate background refresh.
2. **Given** saved parameters that violate the report's declared parameters (wrong type, missing required value, value not in the allowed list), **When** the manager saves the tile, **Then** it is rejected with a message naming the parameter.
3. **Given** a dashboard with the maximum number of tiles (default 24), **When** a manager adds another, **Then** it is refused with an explanation.
4. **Given** an ordinary member, **When** they view the dashboard, **Then** they cannot add, edit, remove, rearrange, or change parameters on tiles, and do not see **Refresh now**.
5. **Given** a manager who also belongs to another group with reports, **When** they open the picker, **Then** it has the two sections "This group's reports" and "Your other reports" (reports they can open through any other group; admins see all).
6. **Given** a manager clicks **Refresh now** twice within one minute on the same tile, **Then** the second request is declined with a "try again shortly" message.
7. **Given** a group owner or admin, **When** they mark or unmark a member as report manager, **Then** the change takes effect immediately and is logged. A manager cannot mark other managers.

---

### User Story 3 - Taking access away works everywhere at once (Priority: P1)

When access is removed, the content stops reaching people through every channel: dashboard, subscriptions, share links, embeds and tile refreshes.

**Why this priority**: The dashboard republishes reports that may expose sensitive data. Stored results and long-lived links must not outlive the authority that created them.

**Independent Test**: For each trigger below, confirm the dashboard, a subscription delivery, a share link and an embed for the affected content all stop serving it, without waiting for any expiry.

**Acceptance Scenarios**:

1. **Given** an admin stops sharing a report with a group (or deletes the report), **When** that happens, **Then** tiles on that group's dashboard that use the report are no longer shown to members whose only access was via that group, are no longer delivered by subscriptions, and public channels for those tiles stop serving content. The tiles remain visible to managers marked as "no longer available" so they can remove them.
2. **Given** a member leaves a group, **Then** their dashboard access and their self-subscriptions to that group's tiles stop.
3. **Given** a manager leaves the group or stops being a report manager, **Then** the share links, embeds, manager-created subscriptions (including their email-only recipients) and background refreshes that depend on that manager's authority stop. Nothing is silently re-attributed to another person. Another current manager or admin can re-create them or take a tile over by editing it (which makes them its owner for refreshes).
4. **Given** content that has stopped being served on a public channel, **Then** the outside viewer sees a neutral "not available" page that reveals nothing about the tile.
5. **Given** a tile that uses a report from another group (cross-group tile), **When** a member views the dashboard, **Then** they see the tile's content only if they can themselves open that report through one of their own groups (or are admin); otherwise they see a placeholder without data. Adding a report to a dashboard does not grant group members access to it.

---

### User Story 4 - Subscriptions by PM and email (Priority: P2)

Members subscribe themselves to a tile or the whole dashboard (daily, every weekday, weekly, monthly; time and timezone; Table, CSV or Table + CSV; Skip when empty). Managers create subscriptions for the team: they add group members and up to 10 email addresses of people without an account. Account holders receive a PM from the system user; email-only recipients receive an email with the same content. Every delivery ends with a **Manage this subscription** link.

**Why this priority**: Removes the admin bottleneck for recurring reports and reaches people outside the forum.

**Independent Test**: Create a weekday 08:30 (Europe/Madrid) subscription as a member and a monthly dashboard subscription with email-only recipients as a manager; advance time; verify messages, attachments, and manage links.

**Acceptance Scenarios**:

1. **Given** a member subscribes to a tile weekdays at 08:30 Europe/Madrid as Table + CSV, **When** a weekday 08:30 in that timezone arrives, **Then** they receive one PM from the system user with the table (first 100 rows, with a note if truncated), the tile's age, and a CSV attachment; nothing is sent on weekends.
2. **Given** "Skip when empty" is set and the stored result has no rows, **Then** that tile/delivery is skipped.
3. **Given** a dashboard subscription, **Then** a delivery contains every tile the recipient is entitled to see, in dashboard order, and omits the rest.
4. **Given** the subject convention `[<site title>] <dashboard or tile title> — <date>`, **Then** every PM and email uses it and ends with "You get this because you're subscribed to …" and the manage link.
5. **Given** a manager adds more than the allowed email-only recipients (default 10 per subscription, including added colleagues), **Then** the addition is refused with the limit stated.
6. **Given** an email-only recipient, **When** the delivery is sent, **Then** it is recorded in the email log; PMs are the record for account holders.
7. **Given** a delivery is due and tile results are older than 15 minutes, **Then** those tiles are refreshed first, and if the refresh fails the delivery states the true age of the data used.
8. **Given** a subscription is deleted by its creator, a manager or an admin, **Then** no further deliveries occur and the action is logged.

---

### User Story 5 - Recipients manage their own delivery, without signing in (Priority: P2)

Each recipient has one **manage link**, identical in every delivery to them, that works without signing in and survives link rewriting by email security gateways. The page shows the schedule and lets the recipient pause/resume, change format and time, unsubscribe, or **Add a colleague** (adds an email address to the same subscription within the limit).

**Why this priority**: Board members forward reports by hand today; stable self-service links were the top complaint about the existing unsubscribe link.

**Independent Test**: Open the link from two successive deliveries (same URL), through a rewritten URL, signed out; pause, change format, add a colleague, unsubscribe. Then try variations of the link (other numbers) and confirm they reveal nothing.

**Acceptance Scenarios**:

1. **Given** two deliveries to the same recipient, **Then** both contain the identical manage link.
2. **Given** a recipient opens the link signed out, **Then** they can act on their own delivery only; they never see other recipients' addresses or can alter other recipients' delivery.
3. **Given** someone alters or guesses the link (e.g. changes numbers in it), **Then** it does not open any other recipient's page and does not confirm whether a subscription exists.
4. **Given** a recipient adds a colleague, **Then** a new recipient (colleague) is created on the same subscription with its own manage link, the count against the limit is enforced, the manager can see it, and it is logged.
5. **Given** a rewritten link (e.g. wrapped by a security gateway) that still resolves to the same address, **Then** it works.
6. **Given** a recipient whose underlying access is gone (see Story 3), **Then** the manage page still lets them unsubscribe but shows no report content.
7. **Given** manage-link requests, **Then** they are rate limited so the link cannot be brute-forced.

---

### User Story 6 - Share links for people without an account (Priority: P2)

A report manager creates a share link for a tile with expiry 7, 30, 90 days (default) or Never. The page shows the tile's title, its latest result, "Refreshed N min ago" and a **Download CSV** button. Managers list and revoke links on the tile's **Sharing** panel.

**Why this priority**: Directly serves board-portal and sponsor use cases; no sign-in.

**Independent Test**: Create a link, open it signed out, download the CSV, rearrange/rename/resize the tile and confirm it still works, let it expire and revoke another one.

**Acceptance Scenarios**:

1. **Given** a valid link, **When** anyone opens it, **Then** they see title, latest result, age and a CSV download, and the view is counted.
2. **Given** the tile is renamed, resized, moved or the dashboard rearranged, **Then** the same link continues to show that tile.
3. **Given** the report's SQL is edited by an admin, **Then** the link still points to the same tile and shows its next refreshed result.
4. **Given** an expired or revoked link, **Then** the neutral "not available" page is shown.
5. **Given** a "Never" link, **Then** it stays valid until revoked or until access is removed (Story 3, which takes precedence over "until revoked").
6. **Given** a tile that is removed from the dashboard, **Then** its links stop working.
7. **Given** the link address, **Then** it is unguessable (not derived from sequential numbers) and lookups are rate limited.

---

### User Story 7 - Intranet embeds (Priority: P3)

A report manager turns on **Allow embedding** for a tile and copies the snippet shown on its Sharing panel. A tile embedded on a page on one of the hosts already listed under **Admin > Customize > Embedding** displays to everyone who opens that page, without signing in. `?scheme=dark|light` selects the colour scheme, and signed-in members see "Open in Discourse".

**Why this priority**: High value for design partners but narrower than the rest.

**Independent Test**: Allow a host, enable embedding on a tile, load the snippet from a page on that host (works signed out), from another host (refused), and with embedding off (refused).

**Acceptance Scenarios**:

1. **Given** embedding is on for the tile and the embedding page's host is in the Embedding host list, **Then** the tile is shown without sign-in and can be framed only by those hosts.
2. **Given** embedding is off, or the referring page is not an allowed host (or missing), **Then** the tile is not shown.
3. **Given** `?scheme=dark`, **Then** the tile uses the dark scheme.
4. **Given** the viewer is signed in, **Then** an "Open in Discourse" action appears only if they are allowed to see the tile.
5. **Given** the manager turns on Allow embedding, **Then** they are first shown a clear notice that embedded content is readable by anyone who obtains the embed address and that host restrictions are enforced by browsers, not authentication, and they must confirm.
6. **Given** embedding is turned off or Story 3 applies, **Then** the embed stops immediately.

---

### User Story 8 - Export and import a dashboard (Priority: P3)

A manager downloads `<group>.dcdashboard.json` (layout, tiles, and each tile's report definition) and imports it into another site's dashboard for the same team. Import shows a confirmation listing the tiles that will be added and the tiles/links/subscriptions that will be removed, and is all-or-nothing on validation failures.

**Why this priority**: Closes the staging-to-production gap while preserving the rule that only admins author SQL.

**Independent Test**: Export from a site, import on a second site as a manager (reports already present) and as an admin (reports missing), and test invalid files.

**Acceptance Scenarios**:

1. **Given** a manager imports a file whose tiles' reports exist on this site (same name and identical SQL) and which the manager can use for tiles (same rule as the tile picker), **Then** the tiles are attached to those reports with the file's title, visualization, size, parameters and layout, with the manager as tile owner, and refreshes are queued.
2. **Given** a manager imports a file with tiles whose report does not exist on this site, **Then** no report is created. The confirmation lists those tiles as "needs an admin to import the report first" and the manager may proceed with the rest or cancel. (Only admins write SQL.)
3. **Given** an admin imports the same file, **Then** missing reports are created the way the Data Explorer admin import does, owned by the admin, tagged `imported-dashboard`, and shared with the dashboard's group.
4. **Given** any tile's parameters fail validation, **Then** nothing is imported and the failing tile is named.
5. **Given** an import, **Then** it replaces the dashboard's existing tiles and layout; the confirmation lists tiles being removed and warns when removed tiles have share links, embeds or subscriptions, which end on confirmation.
6. **Given** a file that is malformed, has an unsupported version, exceeds the tile cap, or is too large, **Then** it is rejected with a clear message and changes nothing.
7. **Given** the file's group name differs from the dashboard it is imported into, **Then** the target dashboard (the one opened) wins; the file's group name is informational.
8. **Given** an export, **Then** it contains no user data, results, recipients, tokens or links — only definitions.

---

### Edge Cases

- Last report of a group is unshared: the dashboard stays reachable to managers/admins with tiles marked unavailable; members see an empty state.
- A tile's report is deleted: tile marked unavailable; removed by manager.
- A report's declared parameters change after the tile was saved so saved values no longer validate: tile shows a "needs attention" state to managers, keeps last good result for members until the next refresh fails validation, then shows the failure state.
- Report execution errors or times out: last good result kept with true age and failure indicator; no automatic retry storm.
- More due tiles than a refresh run can handle (cap of 200 per site per 15 minutes): oldest results first; stale tiles show their true age; none silently shows "fresh".
- Subscription time falls in a DST gap/overlap: delivers once for that day, at the nearest valid time.
- Monthly subscription on the 29th–31st: sent on the last day of shorter months. Weekly: the chosen weekday.
- Duplicate email addresses in one subscription: rejected/merged; an address already a recipient cannot be added as a colleague again.
- An email-only recipient's address bounces repeatedly: handled by existing email bounce handling; the manager can see recipient status.
- Embedded tile requested with no referring page information: refused.
- Existing "Recurring Data Explorer result PM" automations: unchanged and unaffected.
- Turning the setting off: dashboards, subscriptions, links and embeds stop being served, data is kept; turning it on again restores them (subject to Story 3 checks).
- Tile results containing related objects the viewer may not see (private topics, hidden users) are never exposed to viewers who lack access to them.

## Requirements *(mandatory)*

### Functional Requirements

**Dashboards and tiles**

- **FR-001**: With `data_explorer_dashboards_enabled` on (default off), the group Reports page MUST show a Dashboard tab (default) alongside the existing List tab; a dashboard MUST exist for each group that has at least one report. With it off, behavior is unchanged.
- **FR-002**: A tile MUST consist of one report, saved parameter values, a visualization (Table, Number, Bar chart, Line chart), a title (max 120 characters) and a size (1×1, 2×1, 2×2). A dashboard MUST hold at most the configured maximum tiles (default 24, setting `data_explorer_dashboard_max_tiles`).
- **FR-003**: The add-tile picker MUST offer "This group's reports" and "Your other reports" (reports the manager can open through any other group; for admins, all reports).
- **FR-004**: Saved parameters MUST be validated against the report's declared parameters (type, required, allowed values) on save; members MUST NOT be able to change them on the dashboard.
- **FR-005**: Related objects in results MUST render as the same cards report results show today, subject to FR-029 for public channels.
- **FR-006**: Each tile MUST show the true age of its stored result ("Refreshed N min ago"). Managers MUST have **Refresh now**, limited to once per minute per tile.
- **FR-007**: Members MUST see every tile whose report they are entitled to (FR-024/FR-025); tiles they are not entitled to MUST appear without data.
- **FR-008**: Opening a dashboard, a share link or an embed MUST NOT run a report; they MUST show the last stored result.
- **FR-009**: Results MUST be refreshed in the background at least every 15 minutes, oldest first, up to 200 tiles per site per 15-minute cycle; refresh MUST use the tile owner's authority (the manager who created or last edited the tile) and the saved parameters; failures keep the last good result and mark the tile.
- **FR-010**: Editing a tile MUST make the editor the tile owner, provided the editor is a current manager/admin who can open the report.

**Subscriptions**

- **FR-011**: Any member MUST be able to subscribe themselves to a tile or the whole dashboard with frequency (daily, every weekday = Monday to Friday in the chosen timezone, weekly on a chosen day, monthly on a chosen day), time and timezone, format (Table, CSV, Table + CSV) and Skip when empty.
- **FR-012**: Report managers MUST be able to create subscriptions for group members and for up to the configured number of email-only recipients (default 10, setting `data_explorer_subscription_max_external_recipients`, counting colleagues).
- **FR-013**: Account holders MUST receive a PM from the system user; email-only recipients MUST receive an email with the same content. A tile subscription delivers that tile's latest result; a dashboard subscription delivers each entitled tile in dashboard order. Messages use the subject convention and the table (first 100 rows), age and optional CSV described in Story 4.
- **FR-014**: Each delivery MUST end with a **Manage this subscription** link that is identical in every delivery to that recipient, works without sign-in, survives link rewriting by email security tools, and contains a secret that cannot be derived or guessed from subscription or recipient counts.
- **FR-015**: The manage page MUST let the recipient pause/resume, change format and time, unsubscribe, and add a colleague; it MUST act only on that recipient's own delivery and MUST NOT disclose other recipients.
- **FR-016**: Deliveries MUST be logged (email log for email-only recipients; the PM itself for account holders).

**Share links**

- **FR-017**: Managers MUST be able to create share links for a tile with expiry 7, 30, 90 days (default) or Never, list them and revoke them on the tile's Sharing panel.
- **FR-018**: A share link page MUST show title, latest result, age and a Download CSV button without sign-in, and MUST count views.
- **FR-019**: A share link MUST keep pointing to its tile through rearranging, renaming, resizing and report edits, until it expires, is revoked, the tile is removed, or FR-023 applies.
- **FR-020**: Link tokens MUST be unguessable and public lookups rate limited; invalid, expired, revoked and suspended links MUST be indistinguishable to the outside viewer.

**Embeds**

- **FR-021**: Managers MUST be able to turn Allow embedding on or off per tile; the Sharing panel MUST show the embed snippet only while on, after the notice in Story 7 is confirmed.
- **FR-022**: An embedded tile MUST display, without sign-in, only when embedding is on for the tile and the requesting page belongs to a host in the site's existing Embedding host list; framing MUST be restricted to those hosts. It MUST support `?scheme=dark|light` and show "Open in Discourse" to signed-in members who may see the tile. Embed addresses MUST NOT contain secret link tokens.

**Revocation (G5)**

- **FR-023**: Public channels, manager-created subscriptions and background refreshes MUST depend on the creating manager's current authority: they MUST stop when that person leaves the group, stops being a manager, or loses access to the report, with no restore on regaining the role (a current manager re-creates them).
- **FR-024**: A tile's content MUST be shown to a member only while its report is shared with the dashboard's group (or, for cross-group tiles, while the member can open the report through one of their own groups) and the member is still in the group.
- **FR-025**: Subscriptions and shared content MUST be re-checked at each delivery/view so removal takes effect immediately, not at next refresh or expiry.
- **FR-026**: Reports that stop being shared with the group MUST cause the group's dashboard tiles for them to be marked unavailable to managers, with no data shown to others.

**Export / import**

- **FR-027**: Managers and admins MUST be able to export a dashboard as `<group>.dcdashboard.json` (version 1: layout, tiles with title, visualization, size, params, and each tile's report name, description, SQL and declared parameters). Exports contain definitions only.
- **FR-028**: Import MUST be available to report managers of the group and to admins, replace tiles and layout after a confirmation listing added and removed tiles, run all-or-nothing on validation failures naming the failing tile, and follow the rules in Story 8 regarding who may create reports. Imported tiles' reports are matched by identical name and SQL on the target site.

**Public content safety, permissions and logging**

- **FR-029**: Content delivered through public channels MUST NOT expose related-object details beyond what an anonymous visitor to the site could already see.
- **FR-030**: Only admins may write or change report SQL or share reports with groups. Group owners and admins may mark report managers. Permissions otherwise follow the matrix: members see the dashboard and subscribe themselves; managers and admins manage tiles, layout, subscriptions for others, share links, embedding and export/import.
- **FR-031**: Tile creation/removal/edit, subscription creation/removal, share link creation/revocation, embedding on/off, manager designation changes and dashboard import MUST be written to the group's activity log with the acting user; colleague additions MUST be traceable to the manager.
- **FR-032**: Existing recurring-report automations MUST keep working unchanged.

### Key Entities

- **Dashboard**: belongs to one group; holds ordered tiles and layout.
- **Report manager designation**: group + member + who designated them.
- **Tile**: report + saved parameters + visualization + title + size + embedding flag + owner (whose authority refreshes it); has one stored result.
- **Stored result**: latest rendered result for a tile and the time it was produced.
- **Subscription**: schedule (frequency, time, timezone), tile or whole dashboard, skip-when-empty, creator, next run.
- **Subscription recipient**: an account holder or an email-only address; format; paused state; how they were added (self, manager, colleague); owns a unique manage link.
- **Share link**: tile, secret address, creator, expiry, revocation, view count.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A dashboard of 12 tiles loads in under 400 ms for 95% of views, and 0% of views run a report.
- **SC-002**: A manager can build a dashboard with three tiles in under 5 minutes without admin help.
- **SC-003**: Within one minute of any access removal (Story 3), zero dashboard views, deliveries, share-link views or embed views serve the removed content (verified for every trigger/channel combination).
- **SC-004**: Admin time spent on recurring-report recipient requests falls by 80% on design-partner sites within one quarter of beta.
- **SC-005**: 50% of group-report runs at the largest design partner are replaced by tile views.
- **SC-006**: 100% of subscription deliveries carry a manage link that is identical across deliveries and works signed out; a tampered link never reveals another recipient's data in testing.
- **SC-007**: A manager can move a dashboard between two sites (export, import) in under 3 minutes when its reports already exist, with no admin involvement.
- **SC-008**: Tile data is never older than 30 minutes for sites within the refresh cap; stale tiles always display their true age.
- **SC-009**: Support tickets tagged "dashboard for a team", "let team leads schedule reports", "show a report on our intranet / to our board" and "copy reports from staging to production" fall by 50% in the two quarters after GA.

## Assumptions

- Target release: beta with four design-partner sites 25 Jan 2027, GA in 3.7 on 16 Mar 2027; hosted pricing/plan gating is out of scope.
- Delivered as part of the bundled Data Explorer plugin; existing report running limits (read-only, 10-second timeout) remain.
- Slack/Teams/webhooks, PNG chart images in email (charts appear as tables), per-member parameter changes, a query builder and cross-site dashboards are out of scope for v1. Converting recurring-report automations to subscriptions is a later release.
- Open questions from the PRD are decided: (1) the Dashboard tab does not replace List; both always remain; (2) no chart images in email in v1; (3) "Every weekday" is Monday–Friday in the schedule's own timezone, so recipient and creator locale do not matter; (4) share links and embeds are available on all plans in this spec.
- A group owner is always a manager. A manager who leaves the group stops being a manager.
- Group owners mark managers on the Reports tab; the designation of a manager is not transferable by managers.

### Decisions where the PRD was inconsistent or unsafe

These were resolved without stakeholder input and should be reviewed by the PRD owner:

1. **Cross-group tiles vs. "every member sees every tile" (FR-3/FR-7)**: showing a tile from another group's report to all members would give them access to data they have not been granted, contradicting "members see the reports shared with their group". Decision: tiles show data only to members who can open that report themselves (FR-007, FR-024); others see a placeholder. Public channels for such tiles rely on the manager's authority (FR-023).
2. **Refreshing "as the creator" vs. revocation (G5)**: refreshing under a departed manager's authority would keep running reports for someone who no longer has access. Decision: authority-dependent items stop when the manager's authority ends (FR-023), and are not silently re-attributed.
3. **Share links "until revoked" and "Never" vs. G5 (FR-16)**: Decision: G5 takes precedence; expiry/revocation are additional ways for a link to end, not the only ones (FR-019, FR-023). Edits to the report by an admin do change what the link shows (the tile's identity stays, content is the tile's latest result); link content is not a frozen snapshot.
4. **Manage links built from sequential numbers (§9.1)** are enumerable, and since the link works without sign-in and allows adding recipients, anyone could read-redirect report content to themselves or disrupt others. Decision: the link keeps the stable, bookmarkable, rewrite-safe properties but contains an unguessable per-recipient secret (FR-014); the manage page reveals no other recipient and no report content.
5. **Embeds without sign-in "tied to the host"**: host checks depend on browser-supplied information and browser framing rules, so they stop casual copying but are not authentication; tile addresses are numeric and guessable. Decision: keep the host-based design the PRD chose (no tokens in the snippet), but require an explicit confirmation by the manager that the tile is effectively public to anyone who obtains the address (Story 7, FR-021), restrict public related-object detail (FR-029), and make embedding immediately revocable. Stronger protection is a recommended topic for planning/security review.
6. **Import by non-admins vs. "only admins write SQL" (G3, FR-21/22)**: letting managers create reports from a file would allow any manager to run arbitrary SQL over the whole database. Decision: managers may import only into reports that already exist on the site and that they may use; missing reports require an admin to create them (the manager can still complete the rest of the import). This keeps import usable without IT when reports already exist, and conflicts with FR-22 only for brand-new reports.
7. **Import "replaces tiles"** would silently destroy share links, embeds and subscriptions of removed tiles; Decision: the confirmation lists them (FR-028).
8. **Email-only recipients who add colleagues** could expand distribution of sensitive reports beyond the manager's intent; Decision: allowed as the PRD requires but bounded by the same limit, visible to the manager, and logged (FR-015, FR-031).
9. Admin-level control over which reports may reach public channels is not in the PRD; it is not added here. Managers publishing reports that contain personal data is a known risk to be reviewed at planning.
