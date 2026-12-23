# Feature Specification: Report Dashboards

**Feature Branch**: `Not specified (specification only)`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "PRD — Report Dashboards: team dashboards, subscriptions and sharing for Data Explorer reports"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build and view a team dashboard (Priority: P1)

A report manager arranges reports already available to their group into a dashboard of titled tiles. Each tile has saved report parameters and a table, number, or chart presentation. Group members can open the dashboard and see the same arranged tiles and the time each result was refreshed, without waiting for a report to run.

**Why this priority**: A fast, shared view of a team's commonly used reports is the core value of the feature.

**Independent Test**: Enable the feature for a group with shared reports, create a dashboard with several tile types, and verify that a group member can see the results and refresh times without triggering a report run.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and a group has at least one report shared with it, **When** a group member opens Group > Reports, **Then** Dashboard is the default view and List remains available as a separate view.
2. **Given** a group owner or designated report manager is building the dashboard, **When** they add a report, set valid saved parameters, choose a visualization, title, and size, **Then** the tile appears in the dashboard and its saved values are checked against the report's declared parameters.
3. **Given** the dashboard contains tiles, **When** a group member opens it, **Then** every tile and its latest stored result are visible, related users/topics/posts/badges/groups retain the familiar report-result presentation, and opening the dashboard does not run a report.
4. **Given** a manager has access to reports through multiple groups, **When** they look for a report to add, **Then** the picker distinguishes reports available to the current group from the manager's other reports, and only reports authorized for the dashboard group can be added.
5. **Given** a manager changes tile order or layout, **When** a group member next opens the dashboard, **Then** tiles appear in that saved order and layout.
6. **Given** a tile has not refreshed recently, **When** its refresh is due or a manager requests a refresh, **Then** its displayed result and refresh time update; a manager cannot request another refresh of that tile within one minute.

---

### User Story 2 - Subscribe to reports (Priority: P1)

A group member subscribes to a tile or the full dashboard on a daily, weekday, weekly, or monthly schedule. A report manager can also set up delivery for group members and a limited number of people who do not have forum accounts. Recipients receive the latest results by private message or email and can manage their own delivery.

**Why this priority**: Scheduled delivery makes team reporting self-serve and reduces recurring admin work.

**Independent Test**: Create a tile subscription and a dashboard subscription for account and email recipients, deliver them on schedule, and verify the content, selected format, schedule, and recipient controls.

**Acceptance Scenarios**:

1. **Given** a group member is viewing a tile or dashboard, **When** they subscribe and select frequency, time, time zone, format, and whether to skip empty results, **Then** the subscription records those choices and delivers the latest tile result or all dashboard tiles in dashboard order.
2. **Given** a report manager is creating a subscription for the team, **When** they select group members and up to 10 external email recipients, **Then** those recipients are added to the scheduled delivery.
3. **Given** a delivery is due, **When** the recipient has a forum account, **Then** they receive a private message; **When** the recipient is email-only, **Then** they receive an email with the same report content. CSV is attached when requested, and chart results in a delivery are presented as tables.
4. **Given** a recipient follows Manage this subscription from any delivery, **When** they open the link, **Then** they can pause or resume, change their delivery time or format, unsubscribe, or add a colleague within the external-recipient limit, without signing in.
5. **Given** a subscription is configured to skip empty results, **When** its scheduled result is empty, **Then** no delivery is sent for that occurrence.

---

### User Story 3 - Share a tile outside the group (Priority: P2)

A report manager creates a share link for a tile and chooses whether it expires after 7, 30, or 90 days, or never. An outside viewer can open the link without a forum account, read the latest stored result, and download it as CSV. A manager can revoke the link.

**Why this priority**: Teams need to share reports with boards and other stakeholders who do not use the forum.

**Independent Test**: Create links with different expiry choices, view and download a tile as a signed-out visitor, and verify that expired or revoked links no longer show the result.

**Acceptance Scenarios**:

1. **Given** a manager has permission to manage a tile, **When** they create a share link, **Then** they can choose 7, 30, or 90 days, or no expiry, and the link displays the tile's title, latest result, refresh time, and CSV download action.
2. **Given** a share link is active, **When** the dashboard is rearranged or the tile is renamed, resized, or its source report is edited, **Then** the link continues to refer to the tile it was created for.
3. **Given** a link is expired or revoked, **When** a visitor opens it, **Then** the tile result and download are unavailable.

---

### User Story 4 - Embed a tile in an approved intranet (Priority: P2)

A report manager allows a tile to be embedded and copies an embed snippet into an intranet page. Visitors can see the tile without signing in, but the embedded tile only appears when the page is hosted on a site approved by the forum administrator. Signed-in members can follow a link back to the forum.

**Why this priority**: Some teams and executives consume reports in an intranet and cannot rely on a forum sign-in inside an embedded view.

**Independent Test**: Enable embedding for a tile, load its embed from an approved host as a signed-out visitor, and verify that it is unavailable from an unapproved host and responds to the requested light or dark scheme.

**Acceptance Scenarios**:

1. **Given** the administrator has approved an embedding host and a manager has enabled embedding for a tile, **When** an intranet page on that host displays the provided snippet, **Then** visitors can view the tile without forum authentication.
2. **Given** the same snippet is used on an unapproved host or embedding is disabled for the tile, **When** the page requests the tile, **Then** the result is not displayed.
3. **Given** an embedded tile is displayed, **When** the page requests a light or dark scheme, **Then** the tile uses that scheme and provides signed-in members with an Open in Discourse link.

---

### User Story 5 - Move a dashboard between sites (Priority: P2)

A report manager exports a group's dashboard and imports the file on another site. Existing matching reports are reused; missing reports from the export are brought in with the dashboard, so the manager does not need an administrator to recreate the dashboard manually. Importing replaces the destination dashboard only after the manager confirms the listed changes.

**Why this priority**: Teams need to move reporting setups from staging to production without waiting for an administrator to rebuild them.

**Independent Test**: Export a dashboard, import it to a site with a mix of matching and missing reports, and verify the resulting layout, tile settings, report associations, and all-or-nothing validation.

**Acceptance Scenarios**:

1. **Given** a manager can manage a group's dashboard, **When** they export it, **Then** the downloaded file includes the layout, tile titles, visualizations, sizes, saved parameters, and report definitions.
2. **Given** a destination dashboard has existing tiles, **When** a manager chooses an import file, **Then** the system lists the tiles that will be imported and asks for confirmation before replacing the dashboard.
3. **Given** the import is confirmed, **When** a report with the same name and identical definition exists on the destination site, **Then** its tile uses that report; otherwise, the report definition is imported and made available to the dashboard group without granting the manager permission to edit its SQL.
4. **Given** any imported tile has invalid saved parameters or another import validation error, **When** the import is processed, **Then** none of the dashboard changes are applied and the manager is told which tile failed.

### Edge Cases

- A group with no shared reports does not have a dashboard; when its first report is shared with the group, the dashboard becomes available.
- The tile limit is configurable and defaults to 24; attempts to exceed the limit are rejected with an explanation.
- A report's declared parameters change or become invalid after a tile was saved; the tile cannot expose stale or invalid values, and the manager receives an actionable error when editing or refreshing it.
- A manager loses group membership or management rights, or an administrator removes the source report's group access; affected users must no longer receive that report through dashboard views, scheduled deliveries, share links, or embeds. Existing access is re-evaluated before showing or delivering results.
- A recipient loses membership in the dashboard group; their group subscription stops delivering results they are no longer authorized to see.
- A tile has no result yet or its refresh fails; the dashboard shows that no current result is available and continues to identify its last successful refresh, if any.
- A scheduled delivery is due while a tile result is older than the freshness limit; the delivery uses a refreshed result or reports that a current result could not be produced, rather than silently presenting stale data as current.
- A manager imports an unsupported file version, a malformed file, or a file containing duplicate/missing tile references; the import is rejected without changing the dashboard.
- A share link has no expiry and is later revoked; revocation immediately prevents further viewing and downloading.
- A group member opens a dashboard or tile from a group they no longer belong to; access is denied.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The feature MUST be unavailable by default and MUST become available when an administrator enables it.
- **FR-002**: For a group with at least one report shared with it, the group reports area MUST provide Dashboard and List views, with Dashboard as the default when the feature is enabled.
- **FR-003**: A dashboard MUST support configurable tile limits, defaulting to 24 tiles.
- **FR-004**: A tile MUST represent one report, its saved parameter values, a title, a visualization (table, number, bar chart, or line chart), and a size (1×1, 2×1, or 2×2).
- **FR-005**: Report managers MUST be able to add, edit, remove, order, and resize tiles using reports they can access, while report eligibility MUST preserve administrator-controlled group access.
- **FR-006**: Saved parameter values MUST be validated against the source report's declared parameter types, required values, and permitted list values. Dashboard viewers MUST NOT change saved parameters from the dashboard.
- **FR-007**: Dashboard results MUST be refreshed in the background at least every 15 minutes when capacity permits, and a dashboard view MUST NOT initiate a report run.
- **FR-008**: Managers MUST be able to request a tile refresh no more than once per tile per minute. Each tile MUST show when its displayed result was last refreshed.
- **FR-009**: Tile results MUST present related users, topics, posts, badges, and groups consistently with report results.
- **FR-010**: Every current member of the dashboard group MUST be able to see every tile on that group's dashboard, subject to the report access rule in FR-005. Administrators MUST be able to view and manage every dashboard.
- **FR-011**: A group owner or administrator MUST be able to designate group members as report managers and remove that designation. Group owners and administrators MUST be able to manage the dashboard.
- **FR-012**: Any group member MUST be able to subscribe to a tile or whole dashboard with daily, weekday, weekly, or monthly frequency; a chosen time and time zone; table, CSV, or table-and-CSV format; and an option to skip empty results.
- **FR-013**: Report managers and administrators MUST be able to create subscriptions for group members and up to 10 external email recipients per subscription. The external-recipient limit MUST be configurable, with a default of 10.
- **FR-014**: Account recipients MUST receive scheduled results by private message, and email-only recipients MUST receive equivalent results by email. Deliveries MUST include the latest result for a tile subscription or every tile in dashboard order for a dashboard subscription. Requested CSV output MUST be attached; chart output in deliveries MUST be presented as a table.
- **FR-015**: Every delivery MUST include a stable, recipient-specific management link that remains the same across deliveries and works without signing in. The recipient MUST be able to pause or resume delivery, change delivery time or format, unsubscribe, and add an external email recipient within the configured limit.
- **FR-016**: A subscription MUST stop delivering any report the recipient is no longer authorized to receive because of group membership or report access changes.
- **FR-017**: Managers and administrators MUST be able to create and revoke a public share link for a tile with an expiry of 7, 30, or 90 days, or no expiry; 90 days MUST be the default.
- **FR-018**: An active share link MUST show the tile's title, latest result, refresh time, and CSV download action without requiring a forum account. Renaming, resizing, rearranging the dashboard, or editing the source report MUST NOT change which tile the link identifies.
- **FR-019**: Share links MUST stop displaying results and allowing downloads when expired, revoked, or invalidated by loss of the viewer's underlying authorization to the report.
- **FR-020**: Managers and administrators MUST be able to enable or disable embedding for a tile. An embedded tile MUST be available without forum sign-in only when embedding is enabled and the referring page is on an administrator-approved host.
- **FR-021**: Embedded tiles MUST support light and dark display schemes and provide signed-in members a way to open the tile in the forum.
- **FR-022**: Managers and administrators MUST be able to export a dashboard file containing its layout, tile settings, saved parameters, and report definitions.
- **FR-023**: Managers MUST be able to import a dashboard into their group's dashboard, and administrators MUST be able to import into any dashboard. Import MUST show the affected tiles and require confirmation before replacing existing dashboard contents.
- **FR-024**: Import MUST reuse destination reports with the same name and identical definition, and MUST include missing report definitions from the import. Imported reports MUST remain non-editable by report managers, and their availability MUST be limited to the intended dashboard group.
- **FR-025**: Import MUST be all-or-nothing: if any tile, report definition, or saved parameter fails validation, no dashboard changes may be applied and the failing tile or issue MUST be identified.
- **FR-026**: When the feature is disabled, existing report access and recurring report automations MUST continue to work as they did before the feature was enabled.

### Key Entities *(include if feature involves data)*

- **Dashboard**: A group's ordered collection of tiles and their layout.
- **Tile**: A presentation of one report using saved parameters, a title, visualization, size, and a latest result.
- **Report manager assignment**: The designation that allows a group member to arrange dashboards and manage their sharing and subscriptions.
- **Subscription**: A recurring delivery definition for one tile or a dashboard, including schedule, time zone, empty-result behavior, and recipients.
- **Subscription recipient**: An account holder or email-only recipient with an individual delivery format and controls.
- **Share link**: A revocable, optionally expiring link that identifies one tile for outside viewing.
- **Embedding permission**: A tile-level choice that allows display on administrator-approved intranet hosts.
- **Dashboard export**: A versioned file describing a dashboard's layout, tile settings, saved parameters, and source report definitions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 95% of dashboard views for dashboards with up to 12 tiles complete in under 400 ms at the 95th percentile, and none of those views waits for a report execution.
- **SC-002**: At least 95% of tiles with successful refresh capacity show a result no more than 15 minutes old.
- **SC-003**: At least 90% of first-time report managers can create and arrange a three-tile dashboard without administrator assistance.
- **SC-004**: At least 95% of scheduled deliveries are sent within 10 minutes of their configured delivery time, with the requested format and latest available results.
- **SC-005**: An unauthorized or revoked viewer is unable to retrieve report content through the dashboard, subscription, share link, or embed after an access change is applied.
- **SC-006**: Dashboard export and import reproduce all valid tiles and their order on a destination site without manual recreation, and any invalid import leaves the destination unchanged.
- **SC-007**: At least 80% fewer administrator requests to add or remove recurring report recipients are recorded among participating groups within three months of adoption.
- **SC-008**: At least 80% of participating managers and members rate dashboard setup and scheduled delivery as easy to complete in post-task feedback.

## Assumptions

- The feature is delivered within the Data Explorer area and is available only when the site-level feature setting is enabled; it is off by default.
- Dashboard and List remain separate views in v1. The Dashboard view becomes the default, regardless of tile count.
- Administrators continue to author and edit report SQL and decide which groups may access a report. A report manager may select an alternate report only when its access has already been granted to the dashboard group. An imported report definition remains non-editable by report managers and is made available only to the destination dashboard group, as described by the approved import flow.
- When a person loses group membership, report access, or report-manager status, access to dashboard content and sharing they control is re-evaluated; subscriptions, share links, and embeds cannot be used to retain access that was removed.
- External email addresses are limited to 10 per subscription. This limit applies to both manager-added recipients and recipients added through a management link.
- Weekday delivery means Monday through Friday in the recipient-selected time zone. Schedules are interpreted using each recipient's selected time zone.
- Emails and private messages show chart results as tables in v1; chart images are outside this release.
- Share links and embeds are available on any site where the feature is enabled; no plan-tier restriction is specified.
- Existing recurring report automations remain unchanged in v1. Converting existing automations into subscriptions is outside this feature's scope.
- Refreshes may be staggered when a site exceeds available refresh capacity; the displayed refresh time remains the source of truth for result freshness.
- Dashboards contain reports from the same Discourse site only.
