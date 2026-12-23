# Feature Specification: Plugin Catalog and Self-Service Requests

**Feature Branch**: `001-plugin-catalog`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Build the approved PRD feature for a curated controller-wide plugin catalog, delegated Plugin Steward access, private update sites, self-service requests with two approvals, scheduled installation and maintenance, rollback, and an auditable queue.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request and receive a plugin (Priority: P1)

A developer with read access finds an available plugin or submits a source URL, explains the need, and tracks the request. Two distinct eligible reviewers approve it. The approved plugin enters the catalog and install queue, and the requester can follow its status through installation.

**Why this priority**: This is the primary self-service path that reduces ticket wait time and dependence on administrator intervention.

**Independent Test**: Submit a request for a plugin on an available site, approve it with two eligible users, and confirm the catalog, queue, and request status show the approved plugin and its installation outcome.

**Acceptance Scenarios**:

1. **Given** a user has read access and a plugin catalog is enabled, **When** they submit a request with a plugin, optional version, and justification, **Then** the request is pending and visible to reviewers and the requester.
2. **Given** a request names a source URL, **When** the requester submits or edits it, **Then** the request displays the plugin identity, version, required controller version, dependencies, and size when the source is recognized.
3. **Given** a source URL is not a recognized plugin or update site, **When** its preview completes, **Then** the requester sees the response status, content type, and a limited excerpt so they can correct the URL.
4. **Given** a request has fewer than two approvals, **When** an eligible reviewer approves it, **Then** it remains pending; **When** a second distinct eligible user approves it, **Then** it is approved, creates or updates the corresponding catalog entry, and queues the plugin.
5. **Given** a request is pending, **When** its requester edits it, **Then** the edited details and each edit are recorded in its history, and previous approvals remain attached to the request.
6. **Given** a reviewer rejects a request with a comment, **When** the rejection is submitted, **Then** the request closes as rejected and the comment is retained.

---

### User Story 2 - Manage approved plugins without administrator access (Priority: P1)

A Plugin Steward can install, upgrade, and roll back catalog plugins within the administrator's version policies. Actions wait for the next configured maintenance window, or an administrator can apply queued work immediately. The controller restarts safely after changes.

**Why this priority**: Delegated plugin operations address over-granting of administrator access while allowing teams to obtain and maintain approved tools.

**Independent Test**: With a catalog entry and Steward access, queue an install or upgrade, run a maintenance window, and verify the resolved version, dependencies, security-warning handling, completion status, and safe restart behavior.

**Acceptance Scenarios**:

1. **Given** a user has Plugin Steward permission and a plugin is in the catalog, **When** they queue an install or upgrade, **Then** the action appears in the shared queue with its requester and status.
2. **Given** the catalog has a configured maintenance schedule, **When** the next window begins, **Then** eligible queued actions and catalog entries set to automatic updates resolve to versions allowed by their policies and install required dependencies.
3. **Given** the resolved version has an active security warning, **When** the maintenance window processes it, **Then** that version is not installed and the queue identifies the skipped action and links to the warning.
4. **Given** a plugin has a prior version available for rollback, **When** a Steward queues rollback, **Then** the previous version is restored at the next window; the Steward may instead choose rollback now, which follows safe restart behavior.
5. **Given** no maintenance schedule is configured, **When** work is queued, **Then** it waits until an administrator applies it.
6. **Given** a maintenance window is applying plugin changes, **When** jobs are running, **Then** the controller waits for running jobs to finish before restarting.

---

### User Story 3 - Curate the catalog (Priority: P1)

An administrator enables the catalog, manages which plugins are eligible, sets version policies and maintenance timing, and retains the existing administrator plugin-management capabilities. When first enabled, already-installed plugins appear as pinned catalog entries.

**Why this priority**: A clear administrator-controlled catalog defines the boundary within which delegated work is allowed.

**Independent Test**: Enable the catalog on a controller with installed plugins, verify initial pinned entries, then add, edit, and remove entries and confirm removal does not uninstall a plugin.

**Acceptance Scenarios**:

1. **Given** the catalog is off, **When** an administrator enables it, **Then** it becomes available and each already-installed plugin is listed pinned to its installed version.
2. **Given** the catalog is enabled, **When** an administrator adds or edits an entry, **Then** the entry records its plugin, version policy, notes, creator, and originating request when applicable.
3. **Given** a catalog entry is removed, **When** a user views installed plugins, **Then** the plugin remains installed but no new catalog installs, upgrades, or rollbacks can be queued for it.
4. **Given** an administrator sets a maintenance schedule, **When** its next scheduled time arrives, **Then** the catalog processes eligible actions in that window.
5. **Given** a user has Overall/Administer, **When** they use existing plugin-management controls, **Then** their existing plugin capabilities remain available regardless of catalog state.

---

### User Story 4 - Register and use a private update site (Priority: P2)

A Plugin Steward registers a team's private site with its signing certificate and optional access token. The site is checked for valid metadata and can be ordered ahead of public sites so an internal plugin or fork takes precedence. Credentials remain private.

**Why this priority**: Private repositories let organizations manage internal plugins and patched public plugins through the same catalog flow.

**Independent Test**: Register a private site, verify its connection and signature, place it before the public site, and confirm catalog resolution selects its matching plugin version.

**Acceptance Scenarios**:

1. **Given** a Steward registers a private site with a URL and certificate, **When** they test the connection, **Then** the result reports whether the metadata signature is valid and how many plugins were found.
2. **Given** a private site and the public site list the same plugin, **When** the private site is ordered first, **Then** the private site's version is selected for catalog resolution and dependencies.
3. **Given** a registered site's metadata is signed by a different certificate, **When** Jenkins checks that site, **Then** its metadata is rejected as untrusted.
4. **Given** a site has an access token, **When** the site is viewed or edited after saving, **Then** the token is not displayed in clear text.
5. **Given** a Steward owns a site, **When** they edit or delete it, **Then** the action is permitted; deleting the site does not uninstall plugins already installed from it.

---

### User Story 5 - Review queue and audit history (Priority: P2)

Requesters, Stewards, administrators, and read-only auditors can see the catalog activity appropriate to their access. Reviewers can inspect version, dependencies, warnings, source site, and approval history before deciding.

**Why this priority**: Shared visibility and attribution support request follow-up, change control, and access reviews.

**Independent Test**: View a request, its review data, queue actions, site details, and completed history as each access role; verify read-only roles cannot make changes and completed activity remains available for the retention period.

**Acceptance Scenarios**:

1. **Given** a request is awaiting review, **When** an eligible reviewer opens it, **Then** they see the candidate version, dependencies, active warnings, and source site before approving or rejecting.
2. **Given** a user has read access, **When** they open the queue, **Then** they can see queued, running, and completed actions with plugin, resolved version, site, download source, checksum, actor, related request, status, and timestamps.
3. **Given** an auditor has Overall/SystemRead, **When** they browse catalog pages, **Then** they can inspect catalog, requests, sites, queue, and history without changing them.
4. **Given** a request, site, catalog entry, or install action changes, **When** an authorized user performs the action, **Then** the acting user and time are recorded with the change.
5. **Given** an action is completed, **When** 400 days have not elapsed, **Then** its history remains available to authorized readers.

### Edge Cases

- The catalog is disabled or a plugin has no catalog entry: only existing administrator capabilities can manage plugin changes; Steward catalog actions are unavailable.
- A preview URL redirects to an unrecognized page, returns an error, exceeds the time limit, or exceeds the read limit: show a useful failure or bounded response details and do not treat it as a valid plugin preview.
- A site's metadata is unavailable, invalidly signed, or lists no plugins: report the connection result and do not use untrusted metadata for catalog resolution.
- Two sites list the same plugin: resolve according to the displayed site order, with private sites ahead of the Jenkins project site by default.
- A queued action cannot resolve a compatible version, has an active warning, or lacks a required dependency: report the action as failed or skipped with an explanation; do not install a version with an active warning.
- A plugin has no saved prior version for rollback: allow the Steward to select a version still offered by that plugin's site.
- A request is edited after approval: retain the existing approvals and record the edit in history, as required by the PRD.
- A site is removed while a plugin installed from it remains on the controller: retain the installed plugin; future resolution uses remaining sites.
- More than one approval is submitted by the same user: count that user's approval only once toward the two-approval threshold.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Administrators MUST be able to enable and disable the controller-wide plugin catalog. It MUST be off by default.
- **FR-002**: On first enablement, the catalog MUST create an entry for every installed plugin, pinned to its installed version.
- **FR-003**: Each catalog entry MUST identify the plugin, version policy, optional pinned version, notes, creator, creation time, and originating request when one exists. Supported policies MUST be Pinned, Latest patch (newest compatible release in the same major and minor line), and Latest.
- **FR-004**: Administrators MUST be able to add, edit, and remove catalog entries and set the maintenance schedule. Removing an entry MUST NOT uninstall its plugin.
- **FR-005**: Approving a request MUST create a catalog entry using Latest patch by default or Pinned when the request asks for a pinned version. If an entry already exists, the requested version MUST be queued under that entry's existing policy.
- **FR-006**: Plugin Stewards MUST be able to register private update sites with a display name, metadata URL, signing certificate, and optional access token and token parameter name.
- **FR-007**: Site metadata MUST be accepted only when signed by the certificate registered for that site. Existing public Jenkins update-site verification MUST continue to work.
- **FR-008**: Private sites MUST be considered before the public Jenkins site, in the order shown to users. Administrators MUST be able to reorder all sites; a site owner MUST be able to move their own site within the permitted order.
- **FR-009**: Users MUST be able to test a site's connection and see the number of plugins found and whether its signature is valid.
- **FR-010**: A site's owner and administrators MUST be able to edit or delete that site. Deleting a site MUST NOT uninstall plugins previously installed from it. Saved access tokens MUST be hidden from subsequent views.
- **FR-011**: Any user with Overall/Read MUST be able to request a plugin from an available site, optionally specify a version, or submit an update-site or direct plugin-archive URL, with a justification.
- **FR-012**: Jenkins MUST preview a submitted source URL within 20 seconds, read no more than 5 MB, and follow redirects. A recognized source MUST show plugin identity, version, required controller version, dependencies, and size. An unrecognized response MUST show its HTTP status, content type, and no more than the first 2 KB of response content; a timeout MUST be identified as such.
- **FR-013**: A request MUST show reviewers the proposed plugin and version, dependencies, active security warnings, and source site or URL.
- **FR-014**: A requester MUST be able to edit their own pending request's plugin, version, source URL, and justification. Edits and their times MUST be retained in request history, and existing approvals MUST remain attached.
- **FR-015**: Users with Plugins/Install or Overall/Administer MUST be able to approve or reject a request. Approval MUST require two distinct eligible users. A rejection with a comment MUST close the request as rejected.
- **FR-016**: Once approved, a request MUST enter the catalog and install queue. Library plugins required as dependencies MUST NOT require separate requests.
- **FR-017**: Plugin Stewards MUST be able to queue install, upgrade, and rollback actions only for catalog plugins.
- **FR-018**: Queued actions MUST run at the next administrator-configured maintenance window. With no schedule, queued actions MUST wait for an administrator to apply them immediately. The schedule MUST support cron syntax and default to none.
- **FR-019**: At each maintenance window, Jenkins MUST refresh available site information, resolve queued actions and automatic-update entries according to their version policies, and install required dependencies.
- **FR-020**: A plugin version with an active security warning MUST NOT be installed. The queue MUST identify the skipped action and provide a link to the warning.
- **FR-021**: After installation or rollback work, Jenkins MUST wait for running jobs to finish before restarting the controller.
- **FR-022**: Plugin Stewards MUST be able to roll back a catalog plugin at the next window or immediately. Rollback MUST restore the prior available version when one is retained; otherwise it MUST allow selection of a version still listed by the plugin's site.
- **FR-023**: Users with Overall/Read MUST be able to view queued, running, and completed actions, including plugin, resolved version, source site, exact download source, checksum, actor, related request, status, and timestamps.
- **FR-024**: Completed action history MUST be retained for 400 days. Requests, approvals, edits, catalog changes, site changes, queued actions, maintenance windows, and action results MUST record the acting user and time.
- **FR-025**: Overall/SystemRead users MUST be able to view all catalog, request, site, queue, and history information without modifying it.
- **FR-026**: Overall/Administer MUST remain the permission required for existing Plugin Manager capabilities, including uninstalling plugins and managing plugins outside the catalog. Plugins/Install MUST be a separate permission and MUST NOT imply Overall/Manage.
- **FR-027**: Catalog pages MUST meet WCAG 2.1 AA accessibility expectations and remain usable alongside the existing Plugin Manager experience.
- **FR-028**: A maintenance window processing 40 queued actions MUST complete downloads and safe restart within 15 minutes on the target shared controllers.

### Key Entities *(include if feature involves data)*

- **Catalog entry**: A controller-wide allowance for a plugin, including its version policy, optional pinned version, notes, creator, date added, and source request.
- **Catalog request**: A request for a plugin or source, with requester, justification, preview, requested version, approval or rejection state, comments, and edit/review history.
- **Private update site**: A named source of plugin metadata and downloads with a trust certificate, optional access credential, owner, and ordering relative to other sites.
- **Queue action**: An install, upgrade, or rollback operation with its selected version, source, checksum, requester, related request, status, and timestamps.
- **Maintenance window**: The administrator-defined schedule that determines when queued plugin changes are applied.
- **Security warning**: An active advisory associated with a plugin version that reviewers can inspect and that prevents that version from being installed.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For design-partner controllers, median time from a valid plugin request to installation is under one business day.
- **SC-002**: 100% of catalog-enabled controllers initially list all already-installed plugins as pinned entries.
- **SC-003**: 100% of plugin versions with active security warnings are prevented from installation through the catalog.
- **SC-004**: At least 95% of valid source previews finish within 20 seconds, while respecting the 5 MB read limit; timeouts are clearly reported.
- **SC-005**: A maintenance window with 40 queued actions completes downloads and safe restart within 15 minutes on target controllers.
- **SC-006**: 100% of completed catalog actions remain viewable for 400 days with actor, time, version, source, and outcome recorded.
- **SC-007**: In usability review, requesters can determine the state and outcome of their request from the catalog queue without contacting an administrator.
- **SC-008**: Users with Plugin Steward permission can perform catalog operations without receiving Overall/Administer or Overall/Manage permission.

## Assumptions

- The feature ships disabled by default; an administrator explicitly enables it per controller.
- The three version policies in the PRD, including cross-major Latest, are offered. Administrators can choose the policy appropriate for their controller.
- Maintenance schedules use the controller's configured time zone; separate per-schedule time zones are not part of this release.
- The queue page is the v1 mechanism for following status; email and chat notifications are not included.
- A request covers one plugin. Multi-plugin bundles are not included in this release.
- Two approvals must come from distinct eligible users. A requester's approval may count when they are eligible, consistent with the Brightline example, but no user can contribute more than one approval to a request.
- Request edits preserve existing approvals, as specified in the PRD, including edits to plugin or version details.
- A rollback immediate action still waits for running jobs to finish before restarting.
- Existing custom update sites remain available with their current behavior. Registering a private site does not change or remove existing site configuration unless an administrator explicitly converts it.
- Existing Overall/Administer Plugin Manager functionality remains unchanged; catalog removal does not uninstall software.
- Catalog downloads use the controller's existing outbound proxy configuration and the established update-site signature and checksum trust model.
