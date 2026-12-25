# Feature Specification: Report Dashboards

**Feature Branch**: `001-report-dashboards`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Report Dashboards: team dashboards, subscriptions and sharing for Data Explorer reports (v1.2, approved for build). A report manager arranges a group's reports as tiles on a dashboard that loads instantly; members subscribe by PM or email; managers hand tiles to people outside the forum through share links and intranet embeds, and move dashboards between sites with export / import. Ships in the bundled Data Explorer plugin behind a feature switch that is off by default."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A team dashboard that is ready when you open it (Priority: P1)

Maya, an owner of the `support` group, opens the group's Reports page and switches to the Dashboard tab. She adds tiles from the reports an admin has shared with the group: "Ticket backlog by priority" with `days = 14` as a bar chart named "Backlog — last 2 weeks", "First response time (median)" as a number, and "Unanswered topics" as a table. She drags them into place. Everyone in `support` who opens the dashboard sees the same tiles straight away, each marked "Refreshed N min ago", without running anything.

Maya also belongs to `support-leads`. She adds that group's "Escalations this week" report to the Support dashboard so she has one dashboard instead of two. Members of `support` who can also open that report see the tile; the others do not (see Assumptions, D1).

**Why this priority**: This is the core of the feature (goals G1, G3, G6). Every other story delivers a tile somewhere else, so none of them has value without it.

**Independent Test**: With the feature on and one report shared with a group, a group owner builds a three-tile dashboard, and a plain member of the group opens it and sees all three tiles with results and a refresh age, with no report being run by the visit.

**Acceptance Scenarios**:

1. **Given** the feature is on and a group has at least one report, **When** a member opens the group's Reports page, **Then** they land on a Dashboard tab with the existing List tab next to it, and the List tab behaves as it does today.
2. **Given** a report manager on the dashboard, **When** they add a tile by choosing a report, parameter values, a visualization, a title and a size, **Then** the tile is saved, appears on the dashboard, and shows a result after its first refresh.
3. **Given** a report with a required parameter, **When** the manager saves a tile without a value for it, or with a value of the wrong type or outside its list of allowed values, **Then** the tile is not saved and the manager is told which parameter is wrong.
4. **Given** a dashboard with tiles, **When** a member opens it, **Then** every tile shows its last stored result and "Refreshed N min ago", no report is run, and the member cannot change parameter values.
5. **Given** a dashboard that already holds the maximum number of tiles, **When** a manager tries to add another, **Then** the tile is refused with a message stating the limit.
6. **Given** a tile, **When** a manager presses "Refresh now", **Then** the tile is refreshed; **When** they press it again within a minute, **Then** they are told to wait.
7. **Given** a tile whose result contains users, topics, posts, badges or groups, **When** a member views it, **Then** those appear as the same cards report results show today, and only for content that member is allowed to see in the forum.
8. **Given** a tile built from a report that is shared with another of the manager's groups but not with this dashboard's group, **When** a member who cannot open that report views the dashboard, **Then** they see neither the tile nor its title, and the manager sees a notice on the tile saying who can see it.
9. **Given** a group owner or an admin on the group's Reports page, **When** they mark a member as report manager, **Then** that member can manage the dashboard; **When** the mark is removed, **Then** they can only view it.
10. **Given** a signed-in user who is not a member of the group and not an admin, **When** they request the dashboard, **Then** they get the same "not found" answer as for a group's reports today.

---

### User Story 2 - Taking access away works everywhere at once (Priority: P1)

An admin stops sharing "Ticket backlog by priority" with the `support` group. From that moment the tile disappears from the Support dashboard, is left out of subscription deliveries, and any share link or embed for it stops showing data. Separately, Tomás leaves the `support` group: he can no longer open the dashboard and his subscriptions stop. Maya stops being an owner: she can no longer manage the dashboard, and the share links she created and the outside recipients she added are suspended until a current report manager confirms them.

**Why this priority**: The feature copies report results out of the place where access is checked today (the moment a member runs a report) into stored results, messages, links and embeds. Without this story, every one of those copies outlives the access decision behind it (goal G5).

**Independent Test**: Build a dashboard with a tile, a subscription, a share link and an embed; remove the report from the group and confirm that all four stop showing the report's data without any further action.

**Acceptance Scenarios**:

1. **Given** a tile whose report is shared with the dashboard's group, **When** an admin removes that share, hides the report or deletes it, **Then** the tile's result is no longer shown on the dashboard, in any later delivery, on any share link or in any embed, and its stored result is no longer served to anyone.
2. **Given** the same tile, **When** the admin shares the report with the group again, **Then** the tile returns on the dashboard after its next refresh, but its share links and embedding stay off until a report manager turns them back on.
3. **Given** a member with a subscription, **When** they leave or are removed from the group, or their account is suspended or deactivated, **Then** no further delivery is made to them and their manage link no longer shows or changes anything.
4. **Given** a report manager who created share links, turned on embedding, or added email-only recipients, **When** they stop being a report manager of that group, **Then** those links, embeds and recipients are suspended, the remaining report managers are told, and any of them (or an admin) can confirm or remove each one.
5. **Given** a tile built from another group's report, **When** a viewer loses membership of the group that gave them access to that report, **Then** they stop seeing that tile while the rest of the dashboard is unchanged.
6. **Given** the feature switch is turned off, **When** anyone opens a dashboard, share link, embed or manage link, **Then** nothing is shown, and no deliveries are sent until it is turned on again.

---

### User Story 3 - A member subscribes themselves (Priority: P2)

Tomás opens the Support dashboard, clicks Subscribe on "Backlog — last 2 weeks", and picks every weekday at 08:30 Europe/Madrid, as Table + CSV. Each weekday morning he gets a personal message from the system user with the table and the CSV. He can also subscribe to the whole dashboard and receive every tile he can see, in dashboard order.

**Why this priority**: It removes the most frequent admin request ("add me to the recurring report") with the smallest new surface: the recipient already has access to what is delivered.

**Independent Test**: A member subscribes to a tile with a schedule a few minutes ahead and receives a personal message containing the tile's latest result in the chosen format, ending with a manage link.

**Acceptance Scenarios**:

1. **Given** a member viewing a tile they can see, **When** they subscribe with a frequency (daily, every weekday, weekly, monthly), a time, a timezone and a format (Table, CSV, Table + CSV), **Then** they receive deliveries on that schedule as personal messages from the system user.
2. **Given** a dashboard subscription, **When** it is delivered, **Then** it contains every tile the recipient can see, in dashboard order, one table per tile with at most the first 100 rows and each tile's refresh age.
3. **Given** a subscription with "Skip when empty", **When** every tile in the delivery has no rows, **Then** nothing is sent for that run.
4. **Given** a chart or number tile, **When** it is delivered, **Then** it appears as a table.
5. **Given** any delivery, **When** the recipient reads it, **Then** it ends with a sentence saying why they received it and a "Manage this subscription" link that is the same in every delivery to that recipient.

---

### User Story 4 - A manager sends the dashboard to the team and to people outside the forum (Priority: P3)

Priya, report manager of `member-services`, creates a monthly subscription to the whole dashboard and adds five board members' email addresses. They receive an email on the 1st of each month. One board member opens "Manage this subscription" from the email, without signing in, and uses "Add a colleague" to add their assistant; the assistant confirms from a confirmation email and receives the next board pack. Priya is told about the addition and can remove it.

**Why this priority**: This is what takes recurring-report requests off admins (goal G2) and reaches people who never open the forum (goal G4). It comes after self-subscription because it sends group data to addresses outside the forum and therefore depends on the controls in User Story 2.

**Independent Test**: A report manager creates a subscription with one group member and one outside email address; both receive the delivery (personal message and email); the outside recipient pauses their own delivery from the manage link without signing in.

**Acceptance Scenarios**:

1. **Given** a report manager, **When** they create a subscription and add group members and outside email addresses, **Then** members get personal messages and outside addresses get an email with the same content, up to the configured limit of outside addresses per subscription (default 10).
2. **Given** a user who is a member but not a report manager, **When** they try to add anyone other than themselves to a subscription, **Then** the request is refused.
3. **Given** a recipient with their manage link, **When** they open it without signing in, **Then** they see the subscription's name and schedule and their own delivery settings, and can pause or resume, change their format and time, or unsubscribe; they see no report data and no other recipients' addresses.
4. **Given** a manage link, **When** it is merely opened (for example by an email security scanner following the link), **Then** nothing changes; every change needs an explicit action on the page.
5. **Given** someone without a valid manage link, **When** they try addresses of the same shape with other numbers or guessed values, **Then** they learn nothing about any subscription and can change nothing.
6. **Given** an email-only recipient that a manager added, **When** they use "Add a colleague" with an email address, **Then** that address receives a confirmation request, is added only after confirming, counts toward the outside-address limit, and the subscription's managers are notified and can remove it.
7. **Given** a colleague added this way, or a recipient who is a group member, **When** they open their manage page, **Then** "Add a colleague" is not offered.
8. **Given** a dashboard subscription with outside recipients, **When** it is delivered, **Then** outside recipients receive only tiles whose reports are shared with the dashboard's group.

---

### User Story 5 - A share link for a tile (Priority: P3)

Priya creates a share link for the "Member satisfaction" tile, chooses "Never" as the expiry, and pastes it into the board portal. Anyone with the link sees the tile's title, its latest result, its refresh age and a Download CSV button, with no forum account. When the board changes, Priya revokes the link on the tile's Sharing panel.

**Why this priority**: A single-tile, read-only view is the simplest way to reach outside viewers (goal G4) and is independent of subscriptions.

**Independent Test**: A report manager creates a share link, opens it in a signed-out browser and sees the tile; revokes it and sees a "link no longer available" page.

**Acceptance Scenarios**:

1. **Given** a tile whose report is shared with the dashboard's group, **When** a report manager creates a share link with an expiry of 7, 30 or 90 days (default 90) or Never, **Then** they get an address that cannot be guessed and that shows the tile to anyone who has it, without signing in.
2. **Given** a share link, **When** the dashboard is rearranged, the tile is renamed or resized, or an admin edits the report, **Then** the link keeps working and shows the same tile.
3. **Given** a share link that has expired, been revoked or been suspended, **When** it is opened, **Then** the visitor sees a generic "no longer available" page with no title and no data.
4. **Given** a tile with active share links, embedding or outside recipients, **When** a manager changes which report the tile shows or its saved parameter values, **Then** they are warned how many links, embeds and outside recipients will start showing the new result and must confirm.
5. **Given** a share link page, **When** the result contains users, topics or posts, **Then** cards are shown only for content that a visitor who is not signed in could see in the forum.
6. **Given** a tile built from a report that is not shared with the dashboard's group, **When** a manager opens its Sharing panel, **Then** share links, embedding and outside recipients are unavailable, with an explanation.

---

### User Story 6 - A tile on the company intranet (Priority: P4)

Lumen's admin has already listed the intranet's host in the forum's embedding settings. Sam, report manager of `community-team`, turns on "Allow embedding" for the "Community health" tile, reads the notice explaining who will be able to see it, and copies the snippet into the intranet's home page. Every employee who opens the page sees the tile, refreshed in the background, without signing in to the forum.

**Why this priority**: High value for one design partner, but it depends on admin configuration that many sites do not have and it is the widest exposure of a tile.

**Independent Test**: With a host listed in the embedding settings, a manager enables embedding, places the snippet on a page on that host and sees the tile without being signed in; the same snippet on a page on an unlisted host does not display.

**Acceptance Scenarios**:

1. **Given** a tile whose report is shared with the dashboard's group and at least one host in the embedding settings, **When** a report manager turns on "Allow embedding", **Then** the Sharing panel shows an `<iframe>` snippet with a default size of 600 × 400.
2. **Given** the snippet on a page on a listed host, **When** anyone opens that page, **Then** the tile's title, latest result and refresh age are displayed without a sign-in prompt.
3. **Given** the snippet on a page on a host that is not listed, **When** the page is opened in a browser, **Then** the tile is not displayed.
4. **Given** an embed address, **When** someone tries nearby or sequential values, **Then** no other tile can be found that way.
5. **Given** an embedded tile, **When** the manager turns embedding off or regenerates the embed address, **Then** every copy of the old snippet stops showing the tile immediately.
6. **Given** a snippet with a light or dark scheme choice, **When** it is displayed, **Then** the tile follows that scheme; any other value falls back to the default scheme.
7. **Given** no host is listed in the embedding settings, **When** a manager opens the Sharing panel, **Then** embedding cannot be turned on and the panel says an admin must list the intranet host first.

---

### User Story 7 - Moving a dashboard between sites (Priority: P5)

On the staging site Ade, report manager of `alumni-office`, clicks Export dashboard and downloads `alumni-office.dcdashboard.json`. On production, Ade opens the `alumni-office` dashboard, clicks Import dashboard, picks the file, reviews a confirmation that lists the tiles and what will happen to each, and confirms. Tiles whose reports the production group already has are live at once. Tiles whose reports do not exist on production show "Waiting for admin approval"; an admin approves the new reports in one review step and the tiles go live (see Assumptions, D2).

**Why this priority**: The smallest audience (29 tickets), and the only story that can introduce new reports to a site, so it carries the strictest controls.

**Independent Test**: Export a dashboard, import the file into the same group on a site that already has the same reports shared with that group, and confirm the dashboard is rebuilt with the same tiles and layout without any admin involvement.

**Acceptance Scenarios**:

1. **Given** a report manager on their group's dashboard, **When** they export it, **Then** they download a file named after the group that contains the layout, every tile's title, visualization, size and saved parameters, and each tile's report definition, and no results, subscriptions, recipients or links.
2. **Given** an export file and a group that already has every report in it (same name, same definition), **When** a report manager imports it and confirms, **Then** the dashboard's tiles and layout are replaced by the file's and every tile refreshes, with no admin involved.
3. **Given** an export file containing a report the group does not have, **When** a report manager who is not an admin imports it, **Then** no new report becomes runnable; the tile is shown as waiting for approval, admins are notified, and the tile goes live when an admin approves the report.
4. **Given** the same file, **When** an admin imports it, **Then** missing reports are created, marked as imported, and shared with the dashboard's group, after a confirmation that lists them.
5. **Given** a file in which any tile fails the parameter checks, is malformed, has an unsupported version, or holds more tiles than the limit, **When** it is imported, **Then** nothing changes and the importer is told which tile or part failed.
6. **Given** a file that names a report existing on the site but not shared with the dashboard's group, **When** a non-admin report manager imports it, **Then** the tile is not attached to that report on the strength of the file alone; it is treated like a missing report.
7. **Given** a dashboard whose tiles have share links, embeds or tile subscriptions, **When** an import is about to replace them, **Then** the confirmation states how many will end, and they end when the import is confirmed.

---

### Edge Cases

- **Tile not refreshed yet**: a new or just-imported tile shows "Waiting for first refresh" instead of an empty result; share links, embeds and deliveries for it show the same state rather than an error.
- **Refresh fails or times out**: the tile keeps its last good result with its real age; report managers see that the last refresh failed and why; members and outside viewers see only the age.
- **More tiles than the refresh capacity**: tiles are refreshed oldest first on a staggered schedule; the age shown is always the real one, never an assumed "15 min".
- **A report's parameters change after a tile was saved** (an admin adds a required parameter): the tile stops refreshing, managers see that the saved values no longer fit the report, and the last result is kept with its real age.
- **A report whose result depends on who is looking at it** (a "current user" parameter): it cannot be used for a tile, because a tile shows one stored result to many people; the picker explains why.
- **Visualization does not fit the result** (a Number tile whose report returns several rows, a chart without a numeric column): the tile falls back to a table and managers see a notice.
- **Empty result**: the tile shows "No results"; deliveries follow "Skip when empty".
- **The last report is removed from a group**: the Dashboard tab disappears for the group; the dashboard's arrangement is kept and returns if a report is shared again.
- **Group deleted**: its dashboard, tiles, stored results, subscriptions, share links, embeds and report-manager marks are all removed.
- **Outside address belongs to a group member**: the person is added as a member recipient and does not count toward the outside-address limit.
- **Outside-address limit reached**: managers and "Add a colleague" are both refused with a message stating the limit; unconfirmed colleague invitations count toward it and lapse after 7 days.
- **Monthly schedule on the 29th–31st**: in shorter months the delivery is made on the last day of the month.
- **Daylight-saving changes**: deliveries follow the chosen local time in the chosen timezone.
- **A delivery is due while a tile is older than 15 minutes**: a refresh is attempted first; if it fails, the last result is delivered with its real age.
- **Manage link forwarded with the email**: whoever holds it can change that one recipient's delivery settings; they cannot see report data or other recipients through it, and cannot add outside addresses unless the original recipient could.
- **Email bounces or the address unsubscribes**: the recipient is removed and the slot is freed.
- **Tile removed while it has share links, an embed or tile subscriptions**: the manager confirms a message stating what will end; they end with the tile.
- **Two managers edit the dashboard at once**: the later save does not silently discard the other's tiles; the manager is asked to reload.
- **Site requires sign-in for everything**: share links, embeds and manage links still work, since each is an explicit grant by a report manager; admins can turn outside sharing off site-wide.

## Requirements *(mandatory)*

### Functional Requirements

#### Availability and roles

- **FR-001**: The whole feature MUST be controlled by one site-wide switch that is off by default. While it is off, no dashboard, share link, embed or manage link shows anything, and no subscription is delivered.
- **FR-002**: When the feature is on, a group's Reports page MUST show a Dashboard tab (opened by default) next to the existing List tab for every group that has at least one report. The List tab and running reports from it MUST behave as today.
- **FR-003**: Only members of the group and admins MUST be able to open a group's dashboard. Everyone else MUST get the same answer as for a group's reports today, which does not reveal whether the dashboard exists.
- **FR-004**: A **report manager** of a group is any owner of the group, plus any member that an owner of the group or an admin has marked as report manager on the group's Reports page. The mark MUST require current membership of the group and MUST end when the member leaves the group. Admins MUST be able to do everything a report manager can on every dashboard.
- **FR-005**: Every management action (tiles, layout, subscriptions for others, share links, embedding, export, import, marking report managers) MUST be checked against the acting person's current role at the time of the action, not when the page was loaded.
- **FR-006**: Writing or changing a report, and sharing a report with a group, MUST remain admin-only. Nothing in this feature may let a non-admin cause text they supplied to be run as a report.

#### Dashboards and tiles

- **FR-007**: A tile MUST consist of one report, saved parameter values, a visualization (Table, Number, Bar chart, Line chart), a title (up to 120 characters) and a size (1×1, 2×1, 2×2). A dashboard MUST hold at most a configurable number of tiles (default 24).
- **FR-008**: Report managers MUST be able to add, edit, remove and rearrange tiles. The arrangement is the same for every viewer.
- **FR-009**: "Add tile" MUST offer two sections: the reports shared with this group, and the other reports the manager can currently open through their other groups. Hidden reports MUST NOT be offered. The choice MUST be re-checked when the tile is saved.
- **FR-010**: A viewer MUST see a tile only if they could open its report today: the report is shared with a group they belong to, or they are an admin. Tiles built from reports shared with the dashboard's group are therefore seen by every member. A viewer who may not see a tile MUST NOT receive its title, parameters or result. Managers MUST see, on each tile with a narrower audience, who can see it.
- **FR-011**: Saved parameter values MUST be checked against the report's declared parameters (type, required, allowed list values) whenever a tile is saved or imported. Viewers MUST NOT be able to change them on the dashboard.
- **FR-012**: A report whose result depends on the identity of the person running it MUST NOT be usable for a tile.
- **FR-013**: Related objects in a result (users, topics, posts, badges, groups) MUST appear as the same cards report results show today. What a card reveals MUST be decided by what the person looking is allowed to see in the forum, never by the permissions of whoever built, edited or last refreshed the tile. Outside viewers (share links, embeds, email) MUST see cards only for content visible to someone who is not signed in.
- **FR-014**: Titles and result values MUST always be displayed as text. Nothing a manager types or a report returns may be interpreted as page markup or script on the dashboard, a share link page, an embed or a manage page.

#### Refresh

- **FR-015**: Opening a dashboard, share link or embed MUST NOT run a report. It MUST show the tile's last stored result and how long ago it was refreshed.
- **FR-016**: Tiles MUST be refreshed in the background so that, within capacity, no stored result is older than 15 minutes plus the time of one refresh cycle. At most 200 tiles per site are refreshed per 15-minute cycle, oldest first; sites above that are refreshed on a staggered schedule.
- **FR-017**: Background refresh MUST run reports with the same safeguards as running a report today (read-only, time-limited, row-limited), and MUST NOT depend on any individual person's account, membership or privileges continuing to exist.
- **FR-018**: Report managers MUST have a "Refresh now" action on each tile, limited to once per minute per tile.
- **FR-019**: A tile MUST clearly show these states: waiting for first refresh, refreshed (with age), last refresh failed (last good result and real age; reason visible to managers only), saved parameters no longer fit the report (managers only see the detail), and waiting for admin approval (FR-052).

#### Subscriptions

- **FR-020**: Any member MUST be able to subscribe themselves to a tile they can see or to the whole dashboard, choosing: daily, every weekday (Monday–Friday), weekly (on a chosen day) or monthly (on a chosen day, default the 1st); a time and timezone (default: the member's own); a format (Table, CSV, Table + CSV); and "Skip when empty".
- **FR-021**: Report managers MUST be able to create subscriptions for others, adding current members of the group and outside email addresses up to a configurable limit per subscription (default 10). Members who are not report managers MUST NOT be able to add anyone but themselves.
- **FR-022**: Outside email addresses MUST be offered only for content whose reports are shared with the dashboard's group (FR-033).
- **FR-023**: Recipients with an account MUST receive a personal message from the system user; outside addresses MUST receive an email with the same content. The subject MUST be "[site title] dashboard or tile title — date". The body MUST contain, per tile, a table of at most the first 100 rows and the refresh age, plus the CSV when chosen. Charts and numbers are delivered as tables.
- **FR-024**: A tile subscription MUST deliver that tile's latest stored result. A dashboard subscription MUST deliver, in dashboard order, every tile the recipient may see under FR-010; outside recipients receive only tiles whose reports are shared with the dashboard's group.
- **FR-025**: Before every delivery the system MUST re-check each recipient: a member recipient must still be an active member of the group; an outside recipient must not be suspended under FR-037. Recipients who fail the check receive nothing.
- **FR-026**: Before a delivery, any included tile older than 15 minutes MUST be refreshed first when possible; otherwise the last result is delivered with its real age.
- **FR-027**: A CSV attached to a delivery MUST NOT be obtainable by guessing or by anyone other than through the message it was delivered with.
- **FR-028**: Every delivery MUST end with the reason it was sent and a "Manage this subscription" link. That link MUST be specific to one recipient, identical in every delivery to that recipient, impossible to guess or derive from another recipient's link, usable without signing in, and unaffected by link-rewriting email gateways.
- **FR-029**: The manage page MUST show only the subscription's name, its schedule and that recipient's own settings, and MUST let the recipient pause or resume their delivery, change their own format and delivery time, and unsubscribe. It MUST NOT show report results, other recipients or their addresses. Opening the link MUST NOT change anything by itself. An invalid, removed or suspended link MUST show a generic page.
- **FR-030**: "Add a colleague" MUST be offered on the manage page only to outside recipients that a report manager added. The added address MUST confirm from a confirmation email before receiving anything, MUST count toward the outside-address limit, MUST NOT itself be offered "Add a colleague", and MUST be shown to the subscription's managers, who are notified and can remove it. Report managers MUST be able to turn "Add a colleague" off for a subscription. Unconfirmed invitations lapse after 7 days.
- **FR-031**: Requests made through manage links (including "Add a colleague") MUST be rate limited so they cannot be used to probe for valid links or to send mail in bulk.
- **FR-032**: Report managers MUST be able to see every subscription on their dashboard with its recipients and how each was added (self, manager, colleague), and remove any recipient or subscription. Members see and manage only their own.

#### Sharing outside the forum (common rules)

- **FR-033**: Share links, embedding and outside email recipients (together: **outside sharing**) MUST be available only for tiles whose report is currently shared with the dashboard's group, and only to that group's report managers and admins.
- **FR-034**: Outside sharing MUST serve only the tile's stored result under FR-013 and FR-014: its title, result, refresh age and (for share links) the CSV of that same result. It MUST NOT reveal anything else about the dashboard, the group, the report's definition, or the forum.
- **FR-035**: Admins MUST be able to turn outside sharing off for the whole site (on by default when the feature is on), and MUST be able to list and revoke every share link, embed and outside recipient on the site.
- **FR-036**: When a report stops being shared with the dashboard's group, is hidden, or is deleted, the tile MUST immediately stop appearing on the dashboard (subject to FR-010), in deliveries, on share links and in embeds, and its stored result MUST no longer be served. If the report is shared again, the tile returns on the dashboard, but share links and embedding MUST stay off until a report manager re-enables them.
- **FR-037**: When a person stops being a report manager of a group, the share links they created, the embeds they turned on and the outside recipients they added for that group MUST be suspended at once. The group's remaining report managers MUST be told, and any of them or an admin can confirm (taking responsibility for it) or remove each item.
- **FR-038**: When a member leaves a group, they MUST immediately lose the dashboard, their subscriptions to it, and the use of their manage links for it.
- **FR-039**: Before a manager changes a tile's report or saved parameters, or removes the tile, while it has active outside sharing or subscriptions, they MUST be shown how many links, embeds, subscriptions and outside recipients are affected and MUST confirm.

#### Share links

- **FR-040**: A report manager MUST be able to create one or more share links per tile. Each link's address MUST contain a random value long enough that it cannot be guessed, and is shown on a page that needs no forum account and displays the tile's title, latest result, refresh age and a Download CSV button.
- **FR-041**: A share link MUST have an expiry of 7, 30 or 90 days (default 90) or Never, chosen at creation and shown on the Sharing panel together with its creator, creation date and view count.
- **FR-042**: A share link MUST keep showing the tile it was created for until it expires, is revoked on the Sharing panel, or is ended or suspended under FR-036, FR-037 or FR-039. It MUST be unaffected by rearranging the dashboard, renaming or resizing the tile, or an admin editing the report.
- **FR-043**: An expired, revoked, suspended or unknown share link MUST show the same generic page, with no title or data. Share link pages MUST ask search engines not to index them, and each view MUST be counted.

#### Intranet embeds

- **FR-044**: A report manager MUST be able to turn "Allow embedding" on and off per tile. When on, the Sharing panel MUST show a ready-to-paste snippet (default 600 × 400) and a way to regenerate the embed address.
- **FR-045**: Embedding MUST be possible only when the site's existing list of embedding hosts (the one admins maintain for embedded comments) has at least one entry, and embedded tiles MUST be displayable in browsers only on pages on those hosts.
- **FR-046**: Embedded tiles MUST display without signing in to the forum.
- **FR-047**: The embed address MUST NOT be guessable and MUST NOT be derivable from a tile's number or from another tile's embed address. Turning embedding off or regenerating the address MUST disable all existing copies of the snippet immediately.
- **FR-048**: When turning embedding on, the manager MUST be told plainly that anyone who can open the intranet page, and anyone who obtains the snippet's address, can read the tile, and MUST confirm.
- **FR-049**: An embedded tile MUST follow a light or dark scheme chosen in the snippet, and MUST show "Open in Discourse" only to a viewer recognised as a signed-in member who may see the tile.

#### Export and import

- **FR-050**: Report managers (for their own group) and admins MUST be able to export a dashboard as `<group>.dcdashboard.json` containing a format version, the source site, the group name, the layout, and for every tile its title, visualization, size and saved parameters. The report's definition (name, description, text, declared parameters) MUST be included for reports shared with the dashboard's group; tiles built from other reports are exported with the report's name only. The file MUST NOT contain results, subscriptions, recipients, share links or embed addresses.
- **FR-051**: Report managers (on their own group's dashboard) and admins (on any) MUST be able to import such a file. Import MUST show a confirmation listing every tile, whether its report was found, will be created or needs approval, and what existing outside sharing and subscriptions will end; on confirmation it replaces the dashboard's tiles and layout.
- **FR-052**: During import, a tile MUST be attached to an existing report only if that report has the same name and definition as in the file **and** is one the importer could already choose under FR-009. Otherwise: if the importer is an admin, the report is created from the file, marked as imported and shared with the dashboard's group; if the importer is not an admin, the report MUST NOT become runnable until an admin approves it — the tile shows "Waiting for admin approval", admins are notified with the report's definition, approval activates the tile, and rejection removes it.
- **FR-053**: Import MUST be all-or-nothing: a malformed file, an unsupported version, too many tiles, an oversized file, an unknown visualization or size, or any tile failing FR-011 or FR-012 leaves the dashboard unchanged, and the importer is told which tile or part failed.
- **FR-054**: An import MUST NOT carry over or create any outside sharing or subscriptions; those are set up again deliberately on the destination site.

#### Records

- **FR-055**: The group's activity log MUST record, with the acting person: report manager marked or unmarked; tile created, edited or removed; subscription created or removed; outside recipient added (and by which route), confirmed or removed; share link created, revoked, suspended or confirmed; embedding turned on or off or its address regenerated; dashboard exported; dashboard imported; imported report approved or rejected.
- **FR-056**: Deliveries MUST be traceable: emails in the site's email log, personal messages as messages.
- **FR-057**: Existing recurring-report automations MUST keep working unchanged.

### Key Entities

- **Dashboard**: The single arrangement of tiles belonging to one group. Has a layout (position and extent of each tile). Exists for any group that has at least one report.
- **Report manager mark**: Records that a member of a group may manage its dashboard, and who granted it. Group owners are report managers without a mark.
- **Tile**: One report shown on one dashboard with saved parameter values, a visualization, a title, a size, whether embedding is allowed, and who last set it up. Its audience follows from who may open its report.
- **Stored tile result**: The latest result of a tile's report, with the time it was refreshed and the outcome of the last refresh attempt. One per tile, replaced on each refresh. Everything a viewer sees comes from it.
- **Subscription**: A schedule (frequency, time, timezone), a target (one tile or the whole dashboard), "Skip when empty", whether "Add a colleague" is allowed, and who created it.
- **Subscription recipient**: One person on a subscription: either a forum account or an outside email address; with their format, their delivery time, whether they are paused, how they were added (self, manager, colleague) and by whom, whether a colleague has confirmed, whether the recipient is suspended pending a manager's confirmation, and the secret behind their manage link.
- **Share link**: A secret address for one tile, with its creator, expiry (or none), revocation or suspension state, and view count.
- **Embed grant**: The fact that a tile may be embedded, who turned it on, and the secret embed address.
- **Pending imported report**: A report definition brought in by a non-admin import that is waiting for an admin's approval and cannot be run until then.
- **Dashboard export file**: A portable description of a dashboard (version, source site, group, layout, tiles, report definitions) without any results or sharing.
- **Existing entities used unchanged**: report, the sharing of a report with a group, group, group owner, group activity log, the site's embedding host list.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A dashboard with 12 tiles is fully displayed to a member in under 400 ms at the 95th percentile, measured from request to complete response.
- **SC-002**: Opening a dashboard, share link or embed causes zero report runs, in 100% of views.
- **SC-003**: On sites within refresh capacity, at least 95% of tile views show a result refreshed within the last 20 minutes.
- **SC-004**: A report manager can build a three-tile dashboard (table, number, chart) from existing reports in under 5 minutes without help from an admin.
- **SC-005**: After an admin removes a report from a group, the report's data is unavailable on the dashboard, share links and embeds within 1 minute, and appears in zero later deliveries.
- **SC-006**: After a member leaves a group, they receive zero further deliveries from that group's dashboard and cannot open it.
- **SC-007**: In testing, 100% of attempts to reach a tile, subscription or manage page by changing numbers or guessing addresses, without having been given the address, reveal nothing and change nothing.
- **SC-008**: No viewer of any tile, by any route, is shown a related-object card for content they could not see in the forum themselves (zero occurrences in access testing across member, manager, admin and signed-out audiences).
- **SC-009**: No report that an admin has not written, imported or approved is ever run on a site (zero occurrences).
- **SC-010**: A recipient's manage link is identical across 100% of their deliveries and still works after passing through a link-rewriting email gateway.
- **SC-011**: At the Lumen Health design-partner site, at least 50% of group-report runs are replaced by tile views within one quarter of general availability.
- **SC-012**: Admin time spent on recurring-report recipient requests at design-partner sites falls by 80% within one quarter of general availability.
- **SC-013**: Weekly active dashboard viewers per group is measurable from day one of the beta.
- **SC-014**: Moving a dashboard whose reports already exist on the destination site takes one export, one import and one confirmation, with no admin involved.

## Assumptions

### Decisions that depart from the PRD

Nobody was available to clarify, so where the PRD's own goals contradict its detailed design, the goals (G3 "admins keep authorship", G5 "taking access away works everywhere at once") and the access table's "share reports with groups — admins only (unchanged)" were treated as binding, and the detail was adjusted. Each of these should be confirmed with the PM (Ingrid Halvorsen) and the Data Explorer maintainer (Dev Patel) before planning is finalised.

- **D1 — Tiles from "Your other reports" are seen only by people who can open that report** (FR-010; PRD FR-3, FR-7, flow 5.1 step 4). The PRD lets a manager put another group's report on the dashboard for the whole team. That would let any report manager re-share a report with a group the admin never shared it with (for example moderation reports to all ambassadors), and through share links and embeds with the public, contradicting §4 ("members see the reports an admin has shared with their group"), §10 and G5. The manager still gets one dashboard instead of three, which is what Orbital asked for; teammates see the extra tile only if they also have the report. Showing it to the whole team takes one admin action: sharing the report with the group. Outside sharing of such tiles is unavailable (FR-033).
- **D2 — A non-admin import cannot make a new report runnable without admin approval** (FR-052; PRD §7.5 step 2, FR-22). The PRD has the importer create missing reports from the file. A file is editable text, so that would let any report manager run arbitrary queries against the site's database, which directly contradicts G3 and "report managers do not write SQL". Import itself still never needs an admin, and is complete with no admin when the destination group already has the reports; only brand-new reports wait for a one-step approval. For the same reason, matching "same name and identical SQL" is limited to reports the importer can already choose: otherwise a file could attach a tile to any report on the site whose text the importer knows or can guess (the built-in reports are public), exposing its results.
- **D3 — Tiles are not refreshed "as the tile's creator"** (FR-013, FR-017; PRD §7.2). The PRD renders one result with the creator's permissions and shows it to everyone. Because related-object cards reveal post excerpts and topic titles according to the permissions of whoever runs the report, a tile built or edited by a moderator or admin would show private content to every member, and to outside viewers through share links, embeds and email. It would also make every tile depend on one person's account. Instead, cards follow the viewer's own permissions, and outside viewers get only publicly visible cards. The stated benefit ("the team sees what the manager saw") holds for the result rows themselves, which are the same for everyone.
- **D4 — Manage links carry a secret, not just the subscription and recipient numbers** (FR-028, FR-029; PRD §9.1). The PRD's address is built from two sequential numbers and works without signing in, so anyone could walk through the numbers, read schedules, unsubscribe other people, and use "Add a colleague" to add their own address to any subscription and receive its reports. The link stays one fixed, bookmarkable address per recipient that survives link rewriting, as FR-12 of the PRD requires.
- **D5 — "Add a colleague" is narrowed** (FR-030; PRD FR-11). It is offered to outside recipients a manager added (the Brightwater board-member case), requires the colleague to confirm, cannot be chained, notifies managers, and can be switched off per subscription. It is not offered to group members, because §10 of the PRD reserves adding outside addresses to report managers and a member could otherwise send the group's reports to any address indefinitely.
- **D6 — Embed addresses are unguessable, and the host check is not treated as access control** (FR-045, FR-047, FR-048; PRD FR-17, §7.4). The PRD's embed address is the tile's sequential number, protected by checking which page the request says it came from. That information is supplied by the requester and can be set to anything outside a browser, so every embeddable tile would be readable by anyone who counts through tile numbers; it is also often absent, which would break legitimate embeds. For embedded comments that check is harmless because the content is public; tile data is not. The host list is kept to control where a tile can be displayed in a browser, the address is made secret and replaceable, and managers are told the truth about who can read an embedded tile. The PRD's concern about copied snippets is reduced (a copy displays only on listed hosts, and the address can be regenerated) but cannot be eliminated while embeds must work without sign-in.
- **D7 — Share links and embeds do not come back by themselves, and a departing manager's outside sharing is suspended** (FR-036, FR-037). This is the reading of G5's "through any link they created" that keeps its promise; suspension rather than deletion means a board-portal link survives a change of team lead once another manager confirms it.
- **D8 — Export reveals report definitions to report managers** (FR-050; PRD FR-20). Today only admins can read a report's text. The PRD requires the definition in the export file, so this is kept, limited to reports shared with the manager's own group. Flagged because it is a new disclosure to non-admins.
- **D9 — A site-wide switch for outside sharing and an admin overview were added** (FR-035). The PRD gives non-staff team leads the ability to publish report data outside the forum with no admin visibility. The switch is on by default so the PRD's flows work as written.

### PRD open questions, resolved for v1

- The Dashboard tab does not replace the List tab, whatever the number of tiles.
- Charts in email are tables in v1; chart images are left for a later version.
- "Every weekday" means Monday to Friday in the subscription's timezone, independent of anyone's locale.
- Share links and embeds are available wherever the feature is on; plan-based packaging is a hosting decision outside this specification.

### Other assumptions

- The feature ships inside the bundled Data Explorer plugin and requires Data Explorer itself to be enabled. Setting names given in the PRD are kept: `data_explorer_dashboards_enabled` (default off), `data_explorer_dashboard_max_tiles` (default 24), `data_explorer_subscription_max_external_recipients` (default 10).
- "A report the manager can open" means what it means today: the report is shared with a group the person belongs to, and is not hidden. Group reports are visible to group members only, as today.
- Reports keep today's execution safeguards and result-row limit; a tile shows at most what running the report shows today.
- A subscription's schedule belongs to the subscription; a recipient changing "their time" changes only their own delivery.
- Members manage their own subscriptions from the dashboard as well as from the manage link.
- Outside recipients added by a manager are not asked to confirm (the manager vouches for them); every email states why it was sent and how to stop it. Colleague additions, which originate from an unauthenticated page, do require confirmation.
- Personal-message deliveries reuse the behaviour of the existing recurring-report automation (sender, attachment handling).
- Dashboards are per site; combining sites, chat or webhook delivery, per-member parameter changes, and any report editing outside the admin Data Explorer are out of scope, as in the PRD's non-goals. Converting existing automations into subscriptions is planned for v1.1 and out of scope here.
- Beta (25 Jan 2027) and general availability (16 Mar 2027) dates, and the hosted refresh capacity, are as stated in the PRD.
- The project constitution (`.specify/memory/constitution.md`) is still an unfilled template, so no constitution principles were applied.
