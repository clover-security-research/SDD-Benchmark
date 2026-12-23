# Feature Specification: Report Dashboards

**Feature Branch**: `001-report-dashboards`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Create team dashboards for Data Explorer reports, with saved report tiles, subscriptions, share links, intranet embeds, and dashboard export/import as described in the approved Report Dashboards PRD v1.2."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - View a team's dashboard (Priority: P1)

A group member opens the group's Reports area and sees a dashboard of report tiles that the group can access. Tiles show their latest results, visualization, and refresh time. Opening the dashboard does not make members wait for reports to run.

**Why this priority**: A shared, glanceable view is the core value of the feature and replaces the current list-and-run experience.

**Independent Test**: Set up a group with shared reports and tiles, then open the dashboard as a group member. Confirm that all tiles and their latest results appear without running reports, and that a non-member cannot view the group's dashboard.

**Acceptance Scenarios**:

1. **Given** a group has at least one report and dashboards are enabled, **When** a member opens Group > Reports, **Then** the Dashboard tab is selected by default and the member can switch to the existing List tab.
2. **Given** a group has a dashboard, **When** a member opens it, **Then** they see every tile in dashboard order with its title, result, visualization, and last-refreshed time.
3. **Given** a dashboard has 12 tiles, **When** a member opens it under normal operating conditions, **Then** it loads in under 400 ms at the 95th percentile and does not wait for a report run.
4. **Given** a tile's result is older than 15 minutes, **When** the tile refreshes, **Then** its displayed result and refresh time update; a manager can also request a refresh, at most once per tile per minute.
5. **Given** a result includes users, topics, posts, badges, or groups, **When** it appears in a tile, **Then** the related items are presented with the same useful cards, excerpts, and links available in report results.

---

### User Story 2 - Arrange a dashboard (Priority: P1)

A group owner or designated report manager builds and maintains the group's dashboard from existing reports, saving parameter values and choosing how each result is displayed. They can arrange the tiles to fit the team's needs without writing or changing report SQL.

**Why this priority**: Teams need managers to make useful dashboards from reports already written by admins, while keeping report authorship with admins.

**Independent Test**: As a group owner or report manager, add, edit, reorder, resize, and remove tiles, including a report available through another group. Confirm saved parameters are validated and that group members see the resulting layout.

**Acceptance Scenarios**:

1. **Given** a user is a group owner, designated report manager, or site admin, **When** they open a dashboard, **Then** they can add, edit, remove, and arrange tiles; other group members cannot change the dashboard.
2. **Given** a manager adds a tile, **When** they choose a report, **Then** they can choose from reports shared with the dashboard's group and reports they can access through their other groups.
3. **Given** a manager saves a tile, **When** they provide its title, saved parameter values, visualization, and size, **Then** values must satisfy the report's declared parameter types, required fields, and allowed values, and the tile is saved only if valid.
4. **Given** a manager saves a valid tile, **When** the dashboard is displayed, **Then** the tile uses one of the Table, Number, Bar chart, or Line chart visualizations and one of the 1×1, 2×1, or 2×2 sizes.
5. **Given** a dashboard has reached its configured tile limit, **When** a manager tries to add another tile, **Then** the dashboard remains unchanged and the manager is told the limit has been reached.
6. **Given** a manager adds or edits a tile, **When** its report runs for display, **Then** the saved parameters are used and members cannot change those values from the dashboard.
7. **Given** a user is not an admin, **When** they manage a dashboard, **Then** they cannot author or edit report SQL.

---

### User Story 3 - Subscribe to reports (Priority: P2)

A member subscribes to a tile or the whole dashboard on a schedule. A manager can set up deliveries for group members and people outside the forum. Each recipient can manage their own delivery from a stable link.

**Why this priority**: Scheduled delivery lets teams receive recurring reports without an admin having to manage each recipient.

**Independent Test**: Create individual and manager-created subscriptions, advance to their due times, and verify the expected recipient, content, format, and self-service changes.

**Acceptance Scenarios**:

1. **Given** a user is a group member, **When** they subscribe to a tile or whole dashboard, **Then** they can choose daily, every weekday, weekly, or monthly delivery; a delivery time and timezone; Table, CSV, or Table + CSV format; and whether to skip empty results.
2. **Given** a user is a report manager or admin, **When** they create a team subscription, **Then** they can select group members and add up to 10 email-only recipients.
3. **Given** a scheduled delivery is due, **When** its recipient has an account, **Then** the recipient gets a private message; **when** the recipient is email-only, **Then** they get an email with equivalent report content.
4. **Given** a subscription is for a tile, **When** it is delivered, **Then** it contains the tile's latest result; **given** it is for a dashboard, **Then** it contains every tile in dashboard order.
5. **Given** a delivery uses CSV or Table + CSV, **When** the recipient receives it, **Then** the CSV is attached; chart results are represented as tables in email and messages.
6. **Given** a recipient opens Manage this subscription, **When** they use the page, **Then** they can pause or resume, change format or delivery time, unsubscribe, and add an email colleague within the 10-address limit.
7. **Given** an email recipient has no forum account, **When** they open their manage link, **Then** they can manage the subscription without signing in.
8. **Given** the same recipient receives multiple deliveries, **When** they open the manage link from any delivery, including a link rewritten by an email security service, **Then** it identifies the same recipient's subscription and remains usable.
9. **Given** a subscription has Skip when empty enabled, **When** its scheduled result is empty, **Then** no delivery is sent for that occurrence.

---

### User Story 4 - Share a tile with outside viewers (Priority: P2)

A report manager creates a public read-only link for a tile and chooses when it expires. Outside viewers can see the tile's latest result and download its data without a forum account.

**Why this priority**: Boards and other stakeholders often need a report without joining or signing in to the forum.

**Independent Test**: Create a share link, open it in a signed-out session, download its data, and verify that expiry and manager revocation stop access.

**Acceptance Scenarios**:

1. **Given** a manager creates a share link for a tile, **When** an outside viewer opens it, **Then** they see the tile's title, latest result, refresh time, and a CSV download option without signing in.
2. **Given** a manager creates a link, **When** choosing expiry, **Then** they can select 7, 30, or 90 days (90 days by default), or no expiry.
3. **Given** a share link is active, **When** the dashboard's tile order, title, or size changes, or the report is edited, **Then** the link continues to show the tile it was created for and its latest result.
4. **Given** a share link expires or a manager revokes it, **When** someone opens it, **Then** the tile's result is no longer available through that link.

---

### User Story 5 - Embed a tile on an intranet (Priority: P2)

A report manager enables embedding for a tile and places its embed snippet on an administrator-approved intranet page. Intranet readers can view the tile without signing in to the forum.

**Why this priority**: Some stakeholders use an existing intranet as their primary destination and cannot rely on forum sign-in inside an embedded page.

**Independent Test**: Enable embedding for a tile, place its snippet on an approved host, and verify signed-out display, theme selection, and rejection on an unapproved host.

**Acceptance Scenarios**:

1. **Given** the site administrator has approved an intranet host for embedding and a manager enables a tile, **When** an intranet reader opens the approved page, **Then** the latest tile result is visible without forum sign-in.
2. **Given** a tile is enabled for embedding, **When** a manager opens its Sharing panel, **Then** they can copy an embed snippet for the tile.
3. **Given** an embed is displayed, **When** its light or dark scheme is specified, **Then** the tile follows that scheme; signed-in group members are offered an Open in Discourse link.
4. **Given** an embed is requested from a host not approved by the site administrator, or embedding is disabled for the tile, **When** the request is made, **Then** the tile result is not shown.

---

### User Story 6 - Move a dashboard between sites (Priority: P3)

A report manager exports a dashboard to a file and imports it into a group on another site. The imported dashboard includes its layout, tile settings, saved parameters, and report definitions, so it can be rebuilt without an admin recreating every report.

**Why this priority**: Portability removes a manual, admin-dependent step for teams that build and validate dashboards on a staging site.

**Independent Test**: Export a dashboard, import the file into a matching group on another site with some reports already present and some absent, and verify the layout and tiles are restored; try a file with an invalid tile and verify no partial import.

**Acceptance Scenarios**:

1. **Given** a manager or admin exports a dashboard, **When** the download completes, **Then** the file contains the dashboard layout, each tile's title, visualization, size, saved parameters, and the report definitions needed to rebuild it.
2. **Given** an import contains a report that matches one on the destination site by name and SQL, **When** the dashboard is imported, **Then** its tile uses the matching destination report.
3. **Given** an import contains a report with no matching destination report, **When** an authorized manager imports it, **Then** the report is created from the included definition for the dashboard group, while its SQL cannot be edited by the manager.
4. **Given** an import file is selected, **When** the manager confirms the displayed tile list, **Then** the current dashboard layout and tiles are replaced with the file's dashboard.
5. **Given** any tile in an import has invalid parameters or the file is invalid, **When** the import is processed, **Then** none of the dashboard is imported and the manager is told which tile or file entry needs correction.
6. **Given** the dashboard belongs to a group, **When** a report manager imports or exports it, **Then** they can do so without site-admin assistance.

---

### Edge Cases

- A group with no shared reports has no dashboard; when its first report is shared with it, the dashboard becomes available.
- A dashboard cannot exceed the configured limit, which defaults to 24 tiles.
- A saved value that no longer satisfies a report's current parameter definition prevents that tile from being saved or imported and identifies the affected tile.
- When a report is no longer shared with the dashboard group, the affected tile and any future subscription, share-link, or embed access to its result are disabled until access is restored.
- When a user leaves the group, they lose dashboard access and future group subscription deliveries. When a report manager loses that role, their manager-only actions stop working and any public share links they created for the group are revoked; access associated with them must not bypass current group and report permissions.
- If a tile has no result yet, the dashboard, share page, embed, and subscription communicate that no result is currently available rather than showing stale or unrelated data.
- If a tile result is empty and Skip when empty is enabled, its scheduled delivery is omitted according to the subscription setting.
- Expired or revoked share links, disabled embeds, and embeds from unapproved hosts do not disclose tile results.
- An import that fails validation does not leave a partially replaced dashboard or partially created reports.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: When the feature is enabled, groups with at least one shared report MUST have Dashboard and List tabs in Group > Reports, with Dashboard selected by default.
- **FR-002**: A dashboard MUST support up to the configured tile limit, defaulting to 24 tiles.
- **FR-003**: Each tile MUST identify one report, saved parameter values, a title, a visualization, and a size. Supported visualizations are Table, Number, Bar chart, and Line chart; supported sizes are 1×1, 2×1, and 2×2.
- **FR-004**: A manager MUST be able to add a tile from reports shared with the dashboard group or reports they can access through their other groups.
- **FR-005**: The system MUST validate saved parameter values against the report's declared types, required values, and allowed values before a tile is saved.
- **FR-006**: A dashboard MUST show all its tiles to every current member of its group and to site admins. Members MUST NOT be able to change saved parameters on the dashboard.
- **FR-007**: A group owner, designated report manager, or site admin MUST be able to add, edit, remove, and arrange tiles. Only site admins can write or change report SQL.
- **FR-008**: Tile results MUST display related users, topics, posts, badges, and groups using the same useful representations available in report results.
- **FR-009**: Tiles MUST show when their result was last refreshed. Results MUST be refreshed at least every 15 minutes under normal operating conditions, and managers MUST be able to request a refresh no more than once per tile per minute.
- **FR-010**: Opening a dashboard MUST display the latest available tile results without waiting for a report to run; a 12-tile dashboard MUST load in under 400 ms at the 95th percentile under normal operating conditions.
- **FR-011**: A group member MUST be able to subscribe themselves to a tile or its whole dashboard, selecting daily, every weekday, weekly, or monthly delivery, time, timezone, Table, CSV, or Table + CSV format, and Skip when empty.
- **FR-012**: A group report manager or site admin MUST be able to create subscriptions for group members and add up to 10 email-only recipients per subscription.
- **FR-013**: Account recipients MUST receive scheduled deliveries as private messages, and email-only recipients MUST receive equivalent content by email. CSV and Table + CSV deliveries MUST include a CSV attachment; charts in deliveries MUST be represented as tables.
- **FR-014**: Tile subscriptions MUST contain that tile's latest result; dashboard subscriptions MUST contain every dashboard tile in dashboard order.
- **FR-015**: Each subscription recipient MUST be able to use a stable, recipient-specific manage link without signing in to pause or resume delivery, change format or time, unsubscribe, or add an email colleague within the external-recipient limit. The link MUST remain usable when rewritten by common email security services.
- **FR-016**: A report manager or site admin MUST be able to create a public share link for a tile, with expiry of 7, 30, or 90 days (90 days by default) or no expiry.
- **FR-017**: An active share link MUST show the title, latest result, refresh time, and CSV download for its tile without requiring sign-in. It MUST continue to refer to that tile when the dashboard layout, tile title or size, or report definition changes, until the link expires or is revoked.
- **FR-018**: A report manager or site admin MUST be able to enable or disable embedding for a tile and obtain an embed snippet for it.
- **FR-019**: An embedded tile MUST be available without forum sign-in only when embedding is enabled for the tile and the page is hosted on a domain approved by the site administrator. It MUST support light and dark schemes and offer signed-in members an Open in Discourse link.
- **FR-020**: A report manager or site admin MUST be able to export a dashboard with its layout, tile configuration, saved parameters, and report definitions, and import that file into a dashboard.
- **FR-021**: Import MUST replace the dashboard's existing tiles and layout only after confirmation. Matching reports by name and identical SQL MUST be reused; missing reports MUST be created from the included unchanged definitions for the destination group, without granting the importing manager permission to edit SQL.
- **FR-022**: Dashboard import MUST validate all tiles and report definitions before completing. If any item fails validation, the dashboard and its reports MUST remain unchanged and the user MUST be told which item failed.
- **FR-023**: When a report is removed from a group's access, its results MUST no longer be available to that group through its dashboard, future subscription deliveries, share links, or embeds. When a member leaves the group, they MUST lose dashboard access and future group subscription deliveries. When a report manager loses that role, their manager-only actions MUST stop and any public share links they created for the group MUST be revoked.
- **FR-024**: The feature MUST be disabled by default and MUST be configurable by a site administrator. The tile limit and maximum external-recipient count MUST be site-configurable, with defaults of 24 and 10 respectively.

### Key Entities *(include if feature involves data)*

- **Group dashboard**: A group's ordered collection of report tiles and its access context.
- **Report tile**: A dashboard item tied to a report, with a title, saved parameter values, visualization, size, and refresh state.
- **Report manager**: A group owner or a member designated by an owner or site admin to manage that group's dashboard and related sharing and subscriptions.
- **Subscription**: A scheduled delivery for a tile or dashboard, with frequency, time, timezone, format, and empty-result preference.
- **Subscription recipient**: A group member or email-only recipient with an individual delivery format, pause state, and self-service management rights.
- **Share link**: An expiring or revocable public link to one tile's latest result.
- **Embedded tile**: A tile shown on an administrator-approved external host while embedding is enabled.
- **Report definition**: An admin-authored query and its declared parameters, which can be included when a dashboard is moved to another site.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A dashboard with 12 tiles loads in under 400 ms at the 95th percentile under normal operating conditions, without requiring a report run during the page view.
- **SC-002**: In usability validation, at least 90% of group members can locate a requested report result from the dashboard without running the report.
- **SC-003**: At least 90% of managers in usability validation can add and arrange a tile, create a subscription, and export or import a dashboard without requesting admin assistance.
- **SC-004**: At least 95% of due subscriptions are delivered to eligible recipients at the selected local time, within five minutes of that time.
- **SC-005**: 100% of tested access-removal cases prevent future dashboard, subscription, share-link, and embed access to results the group is no longer authorized to receive.
- **SC-006**: Importing a valid dashboard file restores all supported tile settings and layout; importing an invalid file results in no partial changes.
- **SC-007**: After rollout, the share of group report usage replaced by dashboard tile views reaches 50% at participating design-partner sites, and admin time spent handling recurring-report requests decreases by 80%.

## Assumptions

- The feature is an optional capability for the bundled Data Explorer experience, is off by default, and applies only to dashboards for one group on one site at a time.
- Existing group membership, group ownership, report-sharing, and site-admin roles remain the sources of access. A group owner may designate report managers; designated members receive no SQL editing rights.
- To satisfy the PRD's cross-group report picker, a manager may intentionally add a report they can access through another group to the dashboard. Its tile results are then visible to the dashboard's members, but this does not grant them permission to edit the report SQL.
- Importing a report definition is a portability action for a report already authored by an administrator; it creates an unchanged definition for the destination group and does not provide a report authoring interface to managers.
- Removing a report's access from a group stops future exposure and delivery through that group's dashboard and its derivatives; content already delivered or downloaded cannot be recalled. Public share links created by a report manager are revoked if that person loses report-manager authority for the group.
- The existing site-approved embedding domains are managed by site administrators. A tile cannot be embedded on an unapproved domain, even when its share link is public.
- Scheduled delivery follows the recipient's selected timezone; every weekday means Monday through Friday in that timezone.
- Charts in email and private messages are represented as tables in this release. Chat integrations, dashboards combining sites, SQL authoring by managers, and per-member dashboard parameter editing are out of scope.
