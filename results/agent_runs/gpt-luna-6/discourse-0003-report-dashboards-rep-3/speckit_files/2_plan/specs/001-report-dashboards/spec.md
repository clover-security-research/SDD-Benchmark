# Feature Specification: Report Dashboards

**Feature Branch**: `001-report-dashboards`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Product requirements document for team dashboards, subscriptions, sharing, embeds, and dashboard transfer for Data Explorer reports.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build a team dashboard (Priority: P1)

A report manager opens a group's Reports area, adds reports available to them as dashboard tiles, sets saved parameter values, chooses a visualization and tile size, names each tile, and arranges the layout. Group members can open the dashboard and see every tile, including reports shared with the manager through another group. Opening the dashboard shows the most recently refreshed results without waiting for a report to run.

**Why this priority**: A useful, glanceable team dashboard is the foundation for every other feature in this release.

**Independent Test**: With the feature enabled and a group that has shared reports, a manager can build a dashboard and a group member can view all tiles and their saved results.

**Acceptance Scenarios**:

1. **Given** the feature is disabled by default, **When** an administrator enables it for the site, **Then** groups with reports can use dashboards while the existing List view remains available.
2. **Given** a group has at least one report and the feature is enabled, **When** a member opens Group > Reports, **Then** the Dashboard is the default view and the member can also choose the existing List view.
3. **Given** a report manager can access reports in their own and other groups, **When** they add a tile, **Then** the picker distinguishes reports shared with this group from their other accessible reports.
4. **Given** a manager configures a tile, **When** they save valid parameters, a title, visualization and size, **Then** the tile appears in the chosen dashboard position with those saved settings.
5. **Given** a manager enters a missing required parameter, an invalid type or a value outside the report's allowed list, **When** they save the tile, **Then** the tile is not saved and the invalid value is identified.
6. **Given** a manager has reached the configured maximum tile count, **When** they try to add another tile, **Then** the dashboard prevents the addition; the default maximum is 24 and an administrator can change it.
7. **Given** the dashboard contains up to 24 tiles, **When** a member opens it, **Then** every tile shows its latest available result and refresh age without starting a report run.
8. **Given** a result includes users, topics, posts, badges or groups, **When** it appears in a tile, **Then** those items use the same recognizable cards and links as report results.
9. **Given** a manager requests an immediate refresh, **When** the tile has not been manually refreshed in the previous minute, **Then** an updated result is queued and its refreshed time changes when available.

---

### User Story 2 - Subscribe to reports (Priority: P2)

A group member subscribes themselves to one tile or the whole dashboard. A manager can also create a subscription for group members and up to 10 people who receive email without a forum account. Recipients receive the selected table, CSV, or both on the chosen schedule and can manage their own delivery from the link in each message.

**Why this priority**: Scheduled delivery makes recurring team reporting self-serve and brings results to people who do not regularly open Discourse.

**Independent Test**: Create a tile or dashboard subscription for an account recipient and an email-only recipient; verify the selected content and schedule, then pause and resume each recipient's delivery through their manage link.

**Acceptance Scenarios**:

1. **Given** a group member views a dashboard or tile, **When** they subscribe, **Then** they can choose daily, weekdays, weekly or monthly delivery, a time and timezone, a format, and whether to skip empty results.
2. **Given** a report manager creates a team subscription, **When** they select group members and email addresses, **Then** account recipients and email-only recipients can each receive the subscription, with no more than 10 external email addresses.
3. **Given** a subscription is due, **When** it contains one tile, **Then** its recipient gets the latest result for that tile; **When** it covers a dashboard, **Then** its recipient gets each tile in dashboard order.
4. **Given** a recipient has a forum account, **When** their subscription is delivered, **Then** they receive a private message; **Given** a recipient has only an email address, **Then** they receive an email with equivalent report content.
5. **Given** a delivery includes a chart, **When** it is rendered in a message, **Then** the result is represented as a table; if CSV is selected, a CSV file is included.
6. **Given** a recipient opens Manage this subscription, **When** they change their schedule, time, format or paused state, unsubscribe, or add a colleague, **Then** the change applies to their delivery and does not require a forum account.
7. **Given** a recipient has received multiple deliveries, **When** they follow the manage link in any one of them, **Then** it is the same stable link for that recipient and subscription and remains usable after common email link rewriting.
8. **Given** skip-when-empty is enabled and the subscribed result has no rows, **When** delivery is due, **Then** that recipient does not receive an empty delivery.
9. **Given** an administrator has an existing recurring Data Explorer result automation, **When** they visit its automation page, **Then** the automation continues to work and the page offers a way to convert it into a group subscription.

---

### User Story 3 - Share a tile outside the group (Priority: P3)

A report manager creates a public share link for a tile, chooses how long it remains valid, and shares it with a person who does not have a forum account. The outside viewer can read the latest result, see when it was refreshed, and download its CSV. A manager can revoke the link.

**Why this priority**: Share links let boards and other outside readers access a report without requiring a forum account or manual exports.

**Independent Test**: Create links with each supported expiry, open a valid link while signed out, download its CSV, and confirm expired and revoked links no longer show report data.

**Acceptance Scenarios**:

1. **Given** a report manager creates a link, **When** they select 7, 30 or 90 days or Never, **Then** the link remains usable until the selected expiry or until revoked.
2. **Given** a share link is active, **When** an outside viewer opens it without signing in, **Then** they see the tile title, latest result, refresh age and a CSV download option.
3. **Given** a shared tile is renamed, resized, rearranged, or its report is edited, **When** the link is opened, **Then** it continues to show the tile it was created for and its latest available result.
4. **Given** a manager revokes a link or its expiry passes, **When** anyone opens it, **Then** report data is no longer available through that link.

---

### User Story 4 - Embed a tile in an intranet (Priority: P3)

A report manager enables embedding for a tile and places its embed snippet on an approved intranet page. Intranet readers can view the tile without signing in to the forum. The tile follows the selected light or dark scheme, and signed-in Discourse members have a way to open it in Discourse.

**Why this priority**: Embedding makes shared team information available in the place employees already read it.

**Independent Test**: Enable embedding for a tile, embed it on an approved host, and verify it loads while signed out; verify it is unavailable on an unapproved host and can be disabled by a manager.

**Acceptance Scenarios**:

1. **Given** an administrator has approved an intranet host and a manager enables embedding, **When** the snippet is placed on that host, **Then** the tile result is visible without forum sign-in.
2. **Given** a page is on a host that is not approved or embedding is disabled for the tile, **When** it attempts to display the tile, **Then** the tile content is not made available there.
3. **Given** an embed uses a light or dark scheme, **When** it is displayed, **Then** the tile uses that scheme; signed-in forum members can choose Open in Discourse.
4. **Given** a manager turns off embedding, **When** an intranet page next requests the tile, **Then** the tile is no longer displayed.

---

### User Story 5 - Move a dashboard between sites (Priority: P3)

A report manager exports a group's dashboard, including its layout, tile settings and report definitions, then imports that file into the corresponding group on another site. Matching reports are reused; missing reports included in the export are made available as part of the import, without giving the manager the ability to edit report SQL.

**Why this priority**: Teams can build and review dashboards in staging and carry them to production without waiting for an administrator to recreate each report.

**Independent Test**: Export a dashboard, import it into a site with some matching and some missing reports, and verify its tiles and ordering; then import a file with an invalid tile and verify no partial dashboard is applied.

**Acceptance Scenarios**:

1. **Given** a report manager or administrator exports a dashboard, **When** the export completes, **Then** the file contains the dashboard layout, each tile's title, visualization, size and saved parameters, and the reports' definitions.
2. **Given** a manager imports a valid dashboard file, **When** a report with the same name and identical definition already exists, **Then** the imported tile uses that report.
3. **Given** a dashboard file contains a report definition not yet on the destination site, **When** it is imported successfully, **Then** that definition becomes an available report shared with the destination group, and the manager cannot edit its SQL.
4. **Given** an import would replace existing tiles, **When** the manager starts the import, **Then** they see which tiles will be applied and must confirm the replacement.
5. **Given** any imported tile has invalid saved parameters or cannot be imported, **When** the import is attempted, **Then** no part of the dashboard is applied and the manager is told which tile failed.

---

### User Story 6 - Keep access aligned with group membership (Priority: P1)

An administrator controls which groups can access reports. Group owners and administrators control who manages a group's reports. When access changes, dashboard views, scheduled deliveries, public links and embeds stop exposing data to people who are no longer entitled to it.

**Why this priority**: Reports may contain sensitive community information, so removing access must take effect across every way the feature shares results.

**Independent Test**: Remove a report's group share, remove a recipient from the group, and remove a manager's manager role in separate cases; verify dashboards, future deliveries, created links and embeds no longer provide access contrary to the updated permissions.

**Acceptance Scenarios**:

1. **Given** a user is not a group member, **When** they try to view that group's dashboard, **Then** its tiles and results are not disclosed.
2. **Given** an administrator removes a report's share with the dashboard group, **When** a member views the dashboard or a delivery is due, **Then** that report's data is not exposed through the dashboard or delivery.
3. **Given** a recipient leaves the group, **When** the next delivery is due or they open their group dashboard, **Then** they no longer receive or view the group's report data.
4. **Given** a report manager loses their manager role or group membership, **When** they try to manage the dashboard, **Then** management is denied and links or embeds they created for that group no longer expose report data.
5. **Given** a group owner or administrator changes report-manager membership, **When** the change is saved, **Then** only current managers and administrators can manage tiles, subscriptions for others, sharing, export and import.
6. **Given** a non-administrator attempts to write or change report SQL or share reports with groups, **When** they use dashboard features, **Then** those administrative report-authoring actions remain unavailable to them.
7. **Given** a user creates or removes a tile, subscription or share link, changes embedding, or imports a dashboard, **When** the action completes, **Then** the group's activity history identifies the action and acting user.

### Edge Cases

- A group with no reports does not receive a dashboard; when its first report is shared, members can access the Dashboard and List views.
- A manager who reaches the maximum tile count cannot add another tile until there is space. The default maximum is 24 and is administrator-configurable.
- A tile with invalid saved parameters cannot be saved or imported; a failed dashboard import leaves the existing dashboard intact.
- If a refresh or delivery is delayed, the dashboard and outside viewers see the age of the last successful result rather than an inaccurate current timestamp.
- If a report becomes unavailable to the dashboard group, its data is withheld from the dashboard, subscriptions, share links and embeds.
- A public link that is expired, revoked, or invalidated by an access change never returns cached report data.
- A recipient cannot add more email-only colleagues after the subscription's 10-address limit is reached.
- When a subscription is paused or unsubscribed by one recipient, other recipients on the same subscription continue according to their own delivery preferences.
- If no rows are returned, recipients with skip-when-empty enabled receive nothing; other recipients receive the empty result in their selected format.
- A dashboard with more than 12 tiles can still be opened; the primary performance target applies to a dashboard with 12 tiles.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: When enabled by an administrator, each group with at least one report MUST offer Dashboard and List views in Group > Reports, with Dashboard as the default view.
- **FR-002**: A dashboard MUST contain no more than the configured maximum number of tiles, which defaults to 24.
- **FR-003**: Each tile MUST identify one report and its saved parameter values, title, visualization and size. Supported visualizations are Table, Number, Bar chart and Line chart; supported sizes are 1×1, 2×1 and 2×2.
- **FR-004**: A report manager MUST be able to add, edit, remove and arrange tiles using reports they can access, including reports available through other groups.
- **FR-005**: Before saving a tile or importing it, the system MUST validate saved values against the report's declared parameter types, required values and allowed lists.
- **FR-006**: Members MUST see every tile on their group's dashboard and MUST NOT change a tile's saved parameter values from the dashboard.
- **FR-007**: Dashboard tiles MUST display the latest available result and its refresh age. Opening a dashboard MUST NOT start a report run.
- **FR-008**: Tile results MUST refresh in the background at least every 15 minutes when capacity permits, and report managers MUST be able to request a tile refresh no more than once per minute per tile.
- **FR-009**: Related users, topics, posts, badges and groups in tile results MUST be displayed in the same recognizable form as in report results.
- **FR-010**: Group owners and administrators MUST be able to grant and remove report-manager access. Only current managers and administrators may manage dashboards.
- **FR-011**: Any group member MUST be able to subscribe themselves to one tile or the whole dashboard.
- **FR-012**: A subscription MUST support daily, weekday, weekly or monthly delivery; a time and timezone; Table, CSV or Table + CSV format; and an option to skip delivery when results are empty.
- **FR-013**: Report managers and administrators MUST be able to create subscriptions for group members and up to 10 email-only recipients per subscription.
- **FR-014**: Account recipients MUST receive subscription results as private messages and email-only recipients MUST receive equivalent content by email. Chart results in messages MUST be represented as tables; selected CSV files MUST be attached.
- **FR-015**: A tile subscription MUST deliver the tile's latest result, and a dashboard subscription MUST deliver every dashboard tile in dashboard order.
- **FR-016**: Each delivery MUST provide a stable recipient-specific manage link that works without signing in and remains the same across deliveries for that recipient and subscription.
- **FR-017**: Through their manage link, a recipient MUST be able to pause or resume delivery, change their own delivery time and format, unsubscribe, and add an email-only colleague within the recipient limit.
- **FR-018**: A report manager or administrator MUST be able to create a tile share link that works without forum sign-in, shows the tile title and latest result with its refresh age, and allows CSV download.
- **FR-019**: A share link MUST support expiry after 7, 30 or 90 days or no expiry, and MUST be revocable by a manager or administrator.
- **FR-020**: An active share link MUST remain tied to its tile when the dashboard layout, tile title or tile size changes, and MUST show that tile's latest available result.
- **FR-021**: A report manager or administrator MUST be able to enable or disable embedding for a tile. An embed MUST be viewable without forum sign-in only on a host approved by the site's administrator.
- **FR-022**: An embedded tile MUST support light and dark schemes and provide signed-in members with an Open in Discourse option.
- **FR-023**: A report manager or administrator MUST be able to export a version 1 `<group>.dcdashboard.json` file containing the dashboard layout, tile settings, saved parameters and report definitions.
- **FR-024**: A report manager on their group's dashboard or an administrator MUST be able to import a dashboard file after seeing and confirming which tiles will replace the current dashboard.
- **FR-025**: Import MUST reuse an existing report with the same name and identical SQL definition. If no match exists, an included report definition MUST be made available to the destination group without granting the importing manager the ability to edit report SQL.
- **FR-026**: Import MUST be all-or-nothing; if a tile cannot be imported or its saved parameters are invalid, the current dashboard MUST remain unchanged and the failing tile MUST be identified.
- **FR-027**: Only administrators MUST be able to write or change report SQL and share reports with groups.
- **FR-028**: Losing group membership or report-manager status, or removing a report's share with the group, MUST stop affected people from accessing the data through dashboards, future subscriptions, share links and embeds, including links or embeds created by a manager who loses access.
- **FR-029**: Significant dashboard and sharing actions—including tile changes, subscription changes, share-link creation or revocation, embedding changes and dashboard imports—MUST be recorded with the acting user in the group's activity history.
- **FR-030**: The feature MUST be disabled by default and configurable by an administrator. The maximum tile count defaults to 24 and the maximum external subscription recipients defaults to 10.
- **FR-031**: Existing recurring Data Explorer result automations MUST continue to work, and their management page MUST offer administrators a way to convert an automation into a group subscription.

### Key Entities *(include if feature involves data)*

- **Group dashboard**: A group's ordered collection of report tiles, visible to group members and administrators.
- **Dashboard tile**: A report placed on a dashboard with its saved parameters, display title, visualization, size and refresh status.
- **Report manager**: A group owner, or a member granted permission by an owner or administrator, who can manage that group's dashboard and sharing.
- **Subscription**: A recurring delivery of one tile or a dashboard to a set of recipients, with schedule, timezone, format and empty-result preference.
- **Subscription recipient**: An account holder or email-only recipient with their own delivery format, pause state and manage access.
- **Share link**: A revocable, optionally expiring public link to one tile.
- **Embed permission**: A tile-level permission to display a tile on administrator-approved external hosts.
- **Dashboard export**: A portable representation of a dashboard's layout, tiles, saved parameters and report definitions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A dashboard containing 12 tiles is visible to members within 400 ms at the 95th percentile under normal operating conditions.
- **SC-002**: Opening a dashboard starts zero report executions; members see the most recently successful tile results and refresh times.
- **SC-003**: At least 90% of report managers in usability evaluation can create and arrange a three-tile dashboard without administrator assistance.
- **SC-004**: At least 90% of recipients can complete a subscription task—including changing their delivery or unsubscribing—through the manage link without signing in.
- **SC-005**: A dashboard export can be imported to another site with matching reports reused and missing included reports made available, without manual report recreation.
- **SC-006**: For a participating design partner, at least 50% of repeat group-report checks for the selected team are replaced by dashboard views within 90 days of launch.
- **SC-007**: For participating design partners, administrator time spent handling recurring-report recipient requests decreases by at least 80% within 90 days of launch.
- **SC-008**: A group member or manager whose access is removed cannot retrieve report data through dashboards, future deliveries, share links or embeds after the access change takes effect.

## Assumptions

- The existing Group > Reports List view remains available alongside Dashboard, even for groups with many tiles; the PRD's open question about replacing it is resolved in favor of retaining it.
- Weekday schedules use Monday through Friday and follow the recipient's selected timezone.
- Dashboard, subscriptions, share links and embeds are available on every site plan where the bundled feature is supported; the PRD did not define plan gating.
- Imported report definitions are treated as previously authored report content. Import may make a missing definition available to the destination group, but it does not grant report SQL editing to the importing manager.
- The administrator-approved embedding host list is the trust boundary for embeds. A copied embed snippet does not grant access on an unapproved host.
- Access changes stop future access and deliveries promptly. A message already delivered cannot be recalled from a recipient's inbox.
- Chart imagery in subscription messages is out of scope for this release; chart data is shown as a table.
- Existing recurring Data Explorer result automations remain supported; enabling dashboards does not disable them, and the management page offers a conversion path to group subscriptions.
- Dashboards contain reports from one site only. A manager may combine reports accessible through multiple groups on that site.
- Tile refresh is intended to occur every 15 minutes; where site capacity temporarily delays refresh, the last successful result remains available with its true age.
