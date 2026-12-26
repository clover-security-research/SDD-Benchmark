# Feature Specification: Report Dashboards

**Feature Branch**: `001-report-dashboards`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Report Dashboards: team dashboards, subscriptions and sharing for Data Explorer reports (v1.2, approved for build)". Turn a group's Data Explorer reports into a dashboard of tiles that loads instantly; let report managers arrange it, schedule deliveries, share tiles outside the forum, embed them in an intranet, and move dashboards between sites. Admins keep writing reports and deciding which groups get them.

> Where the PRD contradicts itself, or would weaken a protection the product has today, this spec makes a decision and lists it under [Decisions that differ from the PRD](#decisions-that-differ-from-the-prd). Product should review that list, ideally before planning.

## User Scenarios & Testing *(mandatory)*

**Roles**

- **Admin**: writes reports and shares them with groups. Can open and manage every dashboard.
- **Report manager**: an owner of the group, or a member marked as report manager by an owner or admin. Rarely staff.
- **Member**: a member of the group.
- **Outside viewer**: someone without an account, or not signed in.

### User Story 1 - Build and view a team dashboard (Priority: P1)

Maya, an owner of the `support` group, opens Group > Reports > Dashboard. She adds the group's reports as tiles, with saved parameter values, a visualization, a title and a size, and arranges them. Every member who opens the dashboard sees the latest results immediately, without running anything.

**Why this priority**: Everything else (subscriptions, sharing, moving dashboards) operates on tiles. On its own it replaces the daily routine of opening the same reports one by one.

**Independent Test**: Share three reports with a group, add them as tiles as a report manager, then open the dashboard as an ordinary member. All three results show with their age, and no report runs because of the visit.

**Acceptance Scenarios**:

1. **Given** the feature is on and a group has at least one report, **When** a member opens Group > Reports, **Then** the Dashboard tab is selected and the List tab is still available.
2. **Given** Maya is a report manager, **When** she adds "Ticket backlog by priority" with `days = 14` as a bar chart titled "Backlog — last 2 weeks", **Then** the tile appears for her and for members, with "Refreshed N min ago".
3. **Given** a report parameter is required or restricted to a list or type, **When** a manager saves a tile with an invalid value, **Then** the tile is not saved and the message names the parameter.
4. **Given** a member who is not a report manager, **When** they open the dashboard, **Then** they see no controls to add, edit, arrange, refresh, share, export or import, and direct attempts at those actions are refused.
5. **Given** a tile whose results refer to a topic in a category some members cannot see, **When** such a member views the tile, **Then** the topic's title, excerpt and link are not shown to them, whoever built the tile.
6. **Given** Maya can also open "Escalations this week" through `support-leads`, **When** she adds it to the `support` dashboard, **Then** she and other people who can open that report see the result, everyone else sees a neutral "not available to you" placeholder, and Maya can ask an admin to share the report with `support`.
7. **Given** an admin approves that request, **When** a `support` member next opens the dashboard, **Then** they see the tile's result.
8. **Given** a tile was refreshed less than a minute ago with Refresh now, **When** any manager clicks it again, **Then** no new run starts and they are told when they can retry.

---

### User Story 2 - Taking access away works everywhere (Priority: P1)

An admin removes a report from a group, or a person leaves the group or stops being a report manager. The report stops reaching the people it should no longer reach on the dashboard, in deliveries, and through links and embeds, without anyone having to clean up.

**Why this priority**: Admins will only enable a feature that sends reports outside the forum if withdrawing access is dependable. It must hold from the first release of each channel.

**Independent Test**: Put one report on a dashboard, in a subscription, behind a share link and in an embed. Remove it from the group, then check all four: none returns the report's data.

**Acceptance Scenarios**:

1. **Given** a report is on a dashboard, in a subscription, behind a share link and embedded, **When** an admin removes it from the group, **Then** the next request or delivery through each channel contains none of its data, including previously stored results.
2. **Given** a member is subscribed, **When** they leave the group, **Then** they get no further deliveries, and their manage link no longer lets them resume.
3. **Given** Priya created a share link and turned on an embed, **When** she stops being a report manager, **Then** the link stops for good, the embed stops, and the group's remaining managers are told which ones stopped.
4. **Given** Priya created a subscription with outside addresses, **When** she stops being a report manager, **Then** deliveries to outside addresses pause until another manager confirms them, while entitled group members keep getting theirs.
5. **Given** someone lost and later regained manager status or group membership, **When** access is restored, **Then** their old share links and subscriptions do not come back by themselves.

---

### User Story 3 - Subscribe to a tile or dashboard (Priority: P2)

Tomás clicks Subscribe on a tile, picks "Every weekday at 08:30 (Europe/Madrid)" and "Table + CSV", and gets a personal message from the system user each weekday morning.

**Why this priority**: Scheduling is the largest source of support requests, and self-service removes the admin from it.

**Independent Test**: Subscribe a member to one tile, advance to the scheduled time, and check that exactly one message arrives with the right content, format and manage link.

**Acceptance Scenarios**:

1. **Given** Tomás subscribed as above, **When** it is 08:30 in Madrid on a weekday, **Then** he gets one personal message with the table, the result's age, a CSV and a manage link.
2. **Given** a dashboard subscription, **When** it is delivered, **Then** it contains, in dashboard order, only the tiles that recipient may see.
3. **Given** Skip when empty is on, **When** every tile in the delivery has no rows, **Then** nothing is sent.
4. **Given** results refer to topics the recipient cannot see, **When** the message is built, **Then** those topics' titles and excerpts are left out.
5. **Given** deliveries were delayed by an outage, **When** service resumes, **Then** each recipient gets at most one catch-up delivery per subscription.

---

### User Story 4 - Send reports to people without an account (Priority: P2)

Priya creates a monthly subscription to her dashboard for five board members by email address. Each can manage their own delivery from a link that needs no sign-in and never changes, and can add their assistant.

**Why this priority**: It replaces manual CSV exports for boards and leadership, and depends on subscriptions existing.

**Independent Test**: As a manager, create a subscription with an outside address, receive the email, and use its manage link in a signed-out browser to pause, resume, change format and time, add a colleague and unsubscribe.

**Acceptance Scenarios**:

1. **Given** Priya added five addresses, **When** the 1st of the month arrives, **Then** each address gets its own email showing no other recipient.
2. **Given** two successive deliveries to one recipient, **When** their manage links are compared, **Then** they are identical, and the link works after a mail-security service rewrites it.
3. **Given** a mail-security scanner opens every link in the email, **When** it follows the manage link, **Then** nothing about the subscription changes.
4. **Given** someone holds one recipient's manage link, **When** they alter it or try neighbouring values, **Then** they cannot reach or infer any other recipient or subscription.
5. **Given** a board member adds their assistant, **When** the assistant confirms from the message they receive, **Then** the assistant gets later deliveries with their own manage link, and the group's managers are told.
6. **Given** a subscription already has 10 outside addresses, **When** anyone adds another, **Then** it is refused with an explanation.
7. **Given** a member created a subscription only for themselves, **When** they open its manage page, **Then** Add a colleague is not offered.

---

### User Story 5 - Share a tile with a link (Priority: P2)

Priya creates a share link for "Member satisfaction" and pastes it in the board portal. Board members open it without an account, read the latest result and download the CSV.

**Why this priority**: It serves "show a report to our board" with little effort once tiles exist.

**Independent Test**: Create a link, open it signed out, download the CSV, revoke it, and confirm it no longer works.

**Acceptance Scenarios**:

1. **Given** an active link, **When** a signed-out person opens it, **Then** they see the title, latest result, its age and Download CSV, and nothing else about the group or dashboard.
2. **Given** a link, **When** the dashboard is rearranged, the tile is renamed or resized, or an admin edits the report's query, **Then** the same link still shows that tile's current result.
3. **Given** a link that expired, was revoked, or never existed, **When** it is opened, **Then** the response is the same in all three cases and contains no report data.
4. **Given** a manager creates a link, **When** they do not choose an expiry, **Then** it expires after 90 days; 7 days, 30 days and Never are also offered.
5. **Given** results refer to topics, posts or people, **When** an outside viewer opens the link, **Then** related details appear only if a signed-out visitor to a public version of the forum could see them.

---

### User Story 6 - Embed a tile in the intranet (Priority: P3)

Lumen's admin has listed the intranet host in the forum's Embedding settings. Sam turns on Allow embedding for "Community health" and pastes the snippet in the intranet. Employees see the tile without signing in to the forum.

**Why this priority**: High value for enterprise customers, but relevant to fewer sites than links or subscriptions.

**Independent Test**: Place the snippet on a listed host and on an unlisted host. The tile displays on the first and not on the second.

**Acceptance Scenarios**:

1. **Given** embedding is on and the page is on a listed host, **When** a signed-out employee opens the page, **Then** the tile displays, with no sign-in prompt.
2. **Given** the snippet was copied to a page on an unlisted host, **When** that page is opened, **Then** the tile does not display.
3. **Given** someone knows or guesses a tile's number but does not have the snippet, **When** they request the embed directly, even while claiming to come from the intranet, **Then** they get no report data.
4. **Given** embedding is turned off, **When** the intranet page is reloaded, **Then** the tile no longer displays.
5. **Given** the snippet asks for the dark scheme, **When** it loads, **Then** the tile uses the theme's dark scheme.

---

### User Story 7 - Move a dashboard between sites (Priority: P3)

Ade exports the `alumni-office` dashboard from staging and imports it in production. Tiles whose reports exist there work at once. A report that is new to production waits for an admin's one-click approval instead of being rebuilt by hand.

**Why this priority**: Valuable to customers with staging sites, but the least requested of the four needs.

**Independent Test**: Export a dashboard with one report that exists on the target site and one that does not, then import it as a non-admin manager. The first tile works, the second waits for approval, and starts working when an admin approves.

**Acceptance Scenarios**:

1. **Given** Ade picks a valid file, **When** the confirmation appears, **Then** it lists the tiles to be added, the tiles to be replaced, and the links, embeds and subscriptions that will stop.
2. **Given** a tile's report exists on this site and Ade can open it, **When** he imports, **Then** the tile attaches to the existing report.
3. **Given** a tile's report does not exist here or Ade cannot open it, **When** he imports, **Then** the rest of the import completes, that tile shows "Waiting for admin approval", Ade is not told whether the report exists, and its query has not run.
4. **Given** a waiting report, **When** an admin reviews the full query and approves it, **Then** the report is created, shared with the group, and the tile fills in without Ade importing again.
5. **Given** an admin imports the file, **When** they confirm after seeing the queries, **Then** missing reports are created immediately.
6. **Given** any tile in the file has invalid parameter values, **When** it is imported, **Then** nothing changes and the message names the tile.

### Edge Cases

- **A refresh fails or times out**: the tile keeps its last result and age, and shows that the last refresh failed. Managers see the reason; members and outside viewers do not see query text or database errors.
- **An admin edits a report so a tile's saved values no longer fit**: the tile shows "Needs attention" and stops delivering data until a manager fixes the values.
- **An admin deletes a report**: treated exactly like removing it from every group.
- **A report returns different data depending on who runs it**: it cannot be a tile. If an admin edits a tile's report so that it does, the tile stops with an explanation.
- **A result does not fit its visualization** (for example a Number tile without a numeric value): the tile shows a table with a note.
- **A tile has no result yet**: it shows "Waiting for first refresh", in the dashboard and outside.
- **More tiles than can be refreshed on schedule**: the oldest are refreshed first, and the age shown is always the true one.
- **The dashboard is full (24 tiles), or an import contains more than the limit**: the action is refused with the limit stated.
- **Two managers edit the layout at once**: the later save is refused with a prompt to reload, rather than silently discarding the earlier one.
- **Two people add the tenth outside address at once**: only one succeeds.
- **Daylight-saving changes**: a delivery keeps its local clock time and is sent once, including when that time is skipped or repeated.
- **A recipient's account is suspended or deleted**: deliveries stop.
- **An outside address belongs to a current group member**: it is treated as that member's delivery and ends when they leave the group. The person adding it is not told whether an address has an account.
- **A tile with subscriptions, links or an embed is removed**: all of them stop, and the manager is warned first.
- **The forum requires sign-in to view**: share links, embeds and manage pages still work. Everything else keeps requiring sign-in.
- **The browser or intranet hides which page is embedding the tile, or a listed host is limited to certain paths and the path cannot be verified**: the tile does not display. The Sharing panel explains this requirement.
- **The feature or Data Explorer is turned off**: dashboards, deliveries, links and embeds all stop. Turning it on again restores only what is still permitted.
- **CSV files are not an allowed upload type on the site**: CSV formats are unavailable for personal-message delivery, with an explanation.

## Requirements *(mandatory)*

### Functional Requirements

#### Dashboards and tiles

- **FR-001**: The feature MUST be controlled by a site setting that is off by default. When off, none of its pages, deliveries, links or embeds work.
- **FR-002**: When on, every group with at least one report MUST have a Dashboard tab, selected by default, next to the existing List tab.
- **FR-003**: Only members of the group and admins MUST be able to open its dashboard.
- **FR-004**: A tile MUST consist of one report, saved parameter values, a visualization (Table, Number, Bar chart, Line chart), a title of up to 120 characters and a size (1×1, 2×1, 2×2).
- **FR-005**: A dashboard MUST hold no more tiles than a site-configurable limit, 24 by default.
- **FR-006**: Report managers of the group and admins MUST be able to add, edit, remove and arrange tiles. Nobody else can.
- **FR-007**: The report picker MUST offer "This group's reports" and "Your other reports" (reports the manager can open through other groups), and MUST offer no report the manager cannot open. This MUST be enforced when saving, not only in the picker.
- **FR-008**: A tile's data MUST be shown only to people who can open its report, meaning admins and members of a group the report is shared with. Other members see a placeholder that reveals neither the title nor the report's name.
- **FR-009**: When a tile's report is not shared with the dashboard's group, the manager MUST be able to send admins a request to share it. The report is shared only if an admin approves.
- **FR-010**: Saved parameter values MUST be checked against the report's declared parameters (type, required, list values) whenever a tile is saved or imported. Members MUST NOT be able to change them on the dashboard.
- **FR-011**: Changing which report a tile shows MUST require a new tile, so existing links, embeds and subscriptions never switch to a different report.
- **FR-012**: Reports whose output depends on who runs them MUST NOT be usable as tiles. The manager is told why.
- **FR-013**: Related objects (users, topics, posts, badges, groups) MUST render as the cards report results use today, limited to what the person viewing is allowed to see. For outside viewers and email-only recipients, the limit is what a signed-out visitor could see, applying category and content visibility but ignoring a site-wide sign-in requirement. The tile creator's access MUST NOT widen what anyone else sees.
- **FR-014**: Admins and group owners MUST be able to mark and unmark members as report managers. The role MUST end when the person leaves the group and MUST NOT return automatically if they rejoin.

#### Refresh

- **FR-015**: Opening a dashboard, share link, embed or manage page MUST NOT run a report.
- **FR-016**: Tiles MUST refresh in the background once their result is more than 15 minutes old, oldest first, up to 200 tiles per site per 15 minutes.
- **FR-017**: Each tile MUST show the true age of its result. A failed refresh MUST NOT update that age.
- **FR-018**: Managers MUST have a Refresh now action, limited to once per minute per tile across all managers.
- **FR-019**: Stored results MUST be discarded when the tile's report or saved values change, and MUST NOT be served after access is withdrawn.

#### Subscriptions

- **FR-020**: Any member MUST be able to subscribe themselves to a tile they can see, or to the whole dashboard: daily, every weekday (Monday to Friday), weekly on a chosen day or monthly on a chosen date, at a time and timezone, as Table, CSV or Table + CSV, optionally skipping empty results.
- **FR-021**: Report managers and admins MUST be able to create subscriptions for group members and for outside email addresses, up to a site-configurable number of outside addresses per subscription, 10 by default. Addresses added by colleagues count toward it.
- **FR-022**: Recipients with an account MUST get a personal message from the system user. Email-only recipients MUST get an individual email with equivalent content.
- **FR-023**: Each delivery MUST contain, per tile, a table of up to the first 100 rows and the result's age, the CSV if chosen, the reason the recipient is getting it, and their manage link. The subject MUST contain the site title, the dashboard or tile title, and the date. Charts are delivered as tables. An email's CSV MUST be attached to the email itself, not linked.
- **FR-024**: Results older than 15 minutes MUST be refreshed before delivery. If that fails, the last result is sent with its true age.
- **FR-025**: Every delivery MUST re-check, per recipient and tile, that the recipient may still get it. An outside address may get only tiles whose report is currently shared with the dashboard's group. If no tile remains, nothing is sent.
- **FR-026**: A scheduled delivery MUST reach each recipient at most once.
- **FR-027**: Managers MUST be able to see every recipient of the group's team subscriptions, including who added each one, and remove any of them. Removing a recipient also removes the colleagues they added.

#### Managing a delivery without signing in

- **FR-028**: Each recipient MUST have their own manage link that works without signing in, is identical in every delivery to them, and cannot be guessed or derived from another link or from visible numbers.
- **FR-029**: The manage page MUST let the recipient see the schedule, pause or resume, change their own format and time (including timezone), and unsubscribe. Changes affect only that recipient.
- **FR-030**: The manage page MUST NOT show report results, other recipients, or anything else about the group.
- **FR-031**: Opening a manage or confirmation link MUST NOT change anything. Every change MUST require a deliberate action on the page.
- **FR-032**: Recipients that a manager added to a team subscription MUST be able to add a colleague's email address. This MUST NOT be offered on subscriptions members create for themselves, nor to recipients who were themselves added as colleagues.
- **FR-033**: A colleague MUST confirm from a message containing no report data before getting any delivery. Unconfirmed invitations lapse after 7 days and count toward the limit until then. The group's managers MUST be notified when a colleague is added.
- **FR-034**: A manage link MUST stop working when its recipient is removed, unsubscribes or loses access. Adding the recipient again issues a new link.

#### Share links

- **FR-035**: Managers and admins MUST be able to create a share link for a tile whose report is shared with the dashboard's group, expiring after 7, 30 or 90 days (default 90) or never.
- **FR-036**: A share link MUST be unguessable, and MUST show only the tile's title, latest result, age and Download CSV, without an account.
- **FR-037**: The tile's Sharing panel MUST list every share link with its creator, creation date, expiry and view count, and let any manager of the group or admin revoke it immediately.
- **FR-038**: A share link MUST survive rearranging, renaming, resizing and edits to the report's query. It MUST stop when it expires, is revoked, the tile is removed, or access is withdrawn (FR-045 to FR-047).
- **FR-039**: Expired, revoked and unknown links MUST be indistinguishable to the person opening them.

#### Intranet embeds

- **FR-040**: Managers and admins MUST be able to turn embedding on or off for a tile whose report is shared with the dashboard's group. The Sharing panel then shows a ready-to-paste snippet.
- **FR-041**: The snippet MUST identify the tile by an unguessable embed code, not by its number. Managers MUST be able to reset the code, which disables earlier copies.
- **FR-042**: An embedded tile MUST display only on hosts the admin has explicitly listed in the Embedding settings. This MUST hold even if the site otherwise allows embedding from any origin, and an empty list means nowhere.
- **FR-043**: Embedded tiles MUST display without sign-in, support the theme's light and dark schemes, and offer "Open in Discourse" only when the viewer is recognised as signed in.
- **FR-044**: The Sharing panel MUST state that the host restriction governs where the tile displays, and that anyone given the snippet should be regarded as able to read the tile.

#### Withdrawing access

- **FR-045**: When a report is removed from a group or deleted, its data MUST stop reaching everyone whose access came through that group, in all channels, from the next request or delivery. The affected share links are revoked and the embed is turned off.
- **FR-046**: When someone leaves the group, their subscriptions to its dashboard MUST end, including deliveries to their own address, and colleagues they added MUST be removed.
- **FR-047**: When someone stops being a report manager, share links they created MUST be revoked, embeds they turned on MUST be turned off, and outside recipients of subscriptions they created MUST be paused until another manager confirms them. The remaining managers MUST be notified. Another manager who turns the embed back on may keep the same snippet.
- **FR-048**: Restoring access MUST NOT by itself revive anything that FR-045 to FR-047 ended.
- **FR-049**: Shared copies of public pages held by browsers or intermediaries MUST NOT keep serving a report after access is withdrawn.

#### Export and import

- **FR-050**: Managers of the group and admins MUST be able to export its dashboard as a versioned file with the layout and each tile's title, visualization, size, saved values and report reference. Tiles the exporting person cannot see are left out, and they are told so.
- **FR-051**: Query text MUST be included in an admin's export. In a manager's export it MUST be included only for reports an admin has marked as exportable; otherwise the file carries the report's name and a fingerprint sufficient to match an identical report elsewhere.
- **FR-052**: Managers MUST be able to import into their own group's dashboard, and admins into any, after a confirmation listing what will be added, replaced and stopped.
- **FR-053**: A tile MUST attach to an existing report only when name and query are identical and the importing person can open that report. FR-008 and FR-009 then apply as for any other tile.
- **FR-054**: An import by a non-admin MUST NOT create, change, share or run a report. A definition with no usable match MUST become a request that an admin can approve or decline after seeing the full query, its parameters, who imported it and for which group. If the file has no query text, the tile says that the report must be supplied by an admin.
- **FR-055**: On approval, the report MUST be created under the approving admin's name, labelled as imported, and shared with the group. If an identical report already exists, the admin can share that one instead. On decline, the tile says so and can be removed.
- **FR-056**: An import MUST apply completely or not at all, apart from tiles awaiting approval. Files that are malformed, too large, of an unknown version or over the tile limit MUST be refused with a reason.

#### Safety, logging and limits

- **FR-057**: Text in results MUST NOT be able to run code or alter the page on dashboards, public pages, embeds or in deliveries, and MUST NOT be interpreted as a formula when a CSV is opened in a spreadsheet.
- **FR-058**: Share links, embed codes, manage links and confirmation links MUST be treated as credentials: never written to logs or exports, never retrievable by running a report, and not passed on to other sites a viewer navigates to.
- **FR-059**: Public pages MUST ask search engines not to index them, and MUST be rate limited, as MUST adding colleagues.
- **FR-060**: The group's activity log MUST record, with the acting person: tile added or removed; subscription created or removed; outside recipient or colleague added or removed; share link created or revoked; embedding turned on, off or reset; dashboard exported or imported; report manager added or removed. Automatic stops are recorded with their cause. Outside addresses MUST be masked in the log.
- **FR-061**: When editing a report, admins MUST be able to see how many share links, embeds and outside recipients currently receive it.
- **FR-062**: Share links MUST count views, and email deliveries MUST appear in the site's email log.
- **FR-063**: All user-facing text MUST be translatable, and dashboard controls, including arranging tiles, MUST be usable by keyboard and screen reader.

### Key Entities *(include if feature involves data)*

- **Dashboard**: one per group; holds the layout of its tiles.
- **Report manager**: a group member with permission to manage the dashboard; records who granted it.
- **Tile**: one report shown on one dashboard with saved values, visualization, title and size; records who created it and whether embedding is on, by whom and under which code.
- **Tile result**: the latest result of a tile and when it was obtained; kept independent of any particular viewer.
- **Subscription**: a schedule for one tile or a whole dashboard; either a member's own or a team subscription created by a manager.
- **Recipient**: one person or outside address on a subscription, with their own format, time, paused state and manage link; records who added them and whether they confirmed.
- **Share link**: outside access to one tile, with creator, expiry, revocation and view count.
- **Report request**: a manager's request to share an existing report with the group, or to create one from an imported definition; pending, approved or declined by an admin.
- **Dashboard file**: the portable, versioned description of a dashboard.
- **Existing entities relied on**: report, group, group membership and ownership, the sharing of reports with groups, and the list of hosts allowed to embed.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 95% of visits to a 12-tile dashboard show all tiles in under 400 ms of loading time, and no visit causes a report to run.
- **SC-002**: A report manager can build a three-tile dashboard in under 5 minutes without help from an admin.
- **SC-003**: At Lumen Health, at least 50% of group-report runs are replaced by dashboard views within three months of enabling the feature.
- **SC-004**: Admin time spent on recurring-report requests falls by 80% at design-partner sites.
- **SC-005**: On sites within the refresh capacity, 95% of tiles are never more than 30 minutes old while their reports run successfully.
- **SC-006**: 99% of deliveries are sent within 10 minutes of their scheduled time, with no duplicates.
- **SC-007**: In testing of every access-withdrawal case on every channel, no report data is returned or sent after the withdrawal takes effect.
- **SC-008**: In testing with people of different access levels, no viewer or recipient sees details of a topic, post or other object that they could not open directly.
- **SC-009**: A manager can import a dashboard whose reports already exist and are open to them in under 2 minutes with no admin involvement; each new report needs one admin decision and no re-typing.
- **SC-010**: Weekly active dashboard viewers per group can be reported for every group using the feature.

## Assumptions

### Decisions that differ from the PRD

These need product sign-off. References are to PRD sections.

1. **Import does not create reports without an admin** (FR-22, §5.5, §7.5). A file can contain any query, so creating reports from it would let a non-admin run arbitrary queries over the whole site's data. That contradicts G3 and the §10 rule that only admins write reports. Import itself still needs no admin; each unknown report needs one approval. *Cost*: Northfield's first import of a new report waits for IT, though for a click rather than a rebuild.
2. **A tile from another group is hidden from people who cannot open its report until an admin shares it** (FR-3, FR-7, §5.1). Otherwise a manager could give a group a report that no admin shared with it, against §1, §4 and §10. The Orbital Games lead still gets one combined dashboard at once. *Cost*: "every member sees every tile" holds only for reports shared with the group.
3. **Results are not rendered with the tile creator's access** (§7.2). Doing so would show restricted topic titles and post excerpts to members and outside viewers. Cards follow each viewer's access, and reports that depend on who runs them are excluded. *Cost*: two members may see different cards in the same tile.
4. **Manage links are unguessable** (§9.1). Links built from subscription and recipient numbers would let anyone change other people's deliveries, or add themselves to one, by counting. The link is still permanent and works without sign-in, as FR-12 asks.
5. **Embed snippets carry an unguessable code** (§5.4, §6.4, §7.4, §9.2). A tile number plus the claimed embedding page is easy to forge outside a browser and would expose any embeddable tile to the internet. The host restriction stays, so a copied snippet still does not display elsewhere, which was Lumen's concern. *Remaining risk*: a technically skilled person who has the snippet can read the tile without the intranet. Closing that gap would need the intranet to vouch for its users, which is out of scope for v1.
6. **Share links also stop when access is withdrawn** (FR-16). G5 is explicit that this includes links a former manager created, so it takes precedence over "until it expires or a manager revokes it". *Cost*: a "Never" link in a board portal needs replacing when its creator steps down; the other managers are told.
7. **Add a colleague has limits** (FR-11). The colleague confirms first, managers are notified, and it applies only to manager-created subscriptions. Without this, a member could send reports outside the forum, which §10 reserves for managers, and a link holder could make the forum email arbitrary people.
8. **Managers' exports omit query text unless an admin allows it per report** (FR-20). Query text is visible only to admins today. *Cost*: an admin must mark a report once before a manager can carry its definition to another site.

### Answers to the PRD's open questions

- The List tab stays, whatever the number of tiles.
- Charts in email are tables in v1. Images are a later decision.
- "Every weekday" is Monday to Friday in the delivery's timezone, regardless of locale.
- Share links and embeds are available on all plans. Any plan restriction would be applied outside this feature.

### Other assumptions

- An admin turning the feature on accepts that managers can share the group's reports outside the forum, including on sites that require sign-in. "Never" remains an allowed expiry, as the PRD asks.
- Monthly deliveries default to the 1st. If the chosen date does not exist in a month, the last day is used.
- A recipient's time defaults to the subscription's until they change it.
- A Number tile shows the first numeric value in the first row. Charts use the first column as labels and the numeric columns as series.
- Results follow the existing limits on report rows and running time; a CSV contains the stored rows, not only the 100 shown in the message.
- Content already delivered or downloaded cannot be recalled when access is withdrawn.
- Anyone to whom a delivery is forwarded can use the manage link in it. The harm is limited to that recipient's delivery and to inviting a colleague, and a manager can replace the link by removing and re-adding the recipient.
- Moderators have no special rights here; only admins do, as with reports today.
- Existing group-report pages, permissions and recurring-report automations are unchanged.

### Out of scope for v1

- A query builder, or any query editing outside the admin Data Explorer.
- Delivery to chat tools or webhooks.
- Members changing parameter values on the dashboard.
- Chart images in email.
- Dashboards combining several sites.
- Converting existing automations into subscriptions, and the banner offering it (planned for v1.1).

### Dependencies and delivery constraints

- Ships in the bundled Data Explorer plugin, which must be enabled. Settings: `data_explorer_dashboards_enabled` (off), `data_explorer_dashboard_max_tiles` (24), `data_explorer_subscription_max_external_recipients` (10).
- Relies on existing report sharing, group ownership, Embedding settings, personal messages, outgoing email and group activity logs.
- Beta with four design partners on 25 January 2027; general availability on 16 March 2027 in release 3.7.
