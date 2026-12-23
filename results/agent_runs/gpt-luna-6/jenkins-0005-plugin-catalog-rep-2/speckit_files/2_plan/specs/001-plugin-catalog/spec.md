# Feature Specification: Plugin Catalog and Self-Service Requests

**Feature Branch**: `not created (specification-only step)`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: “Plugin Catalog & Self-Service Plugin Requests” (approved build, v1.3). Give shared controllers a curated plugin catalog, delegated Plugin Steward permissions, private update sites, and a request and approval flow for installing plugins during maintenance windows.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request and install a catalog plugin (Priority: P1)

A developer with read access browses the controller's catalog and requests a listed plugin, optionally naming a version and explaining the need. Two authorized reviewers approve it. The plugin becomes a catalog entry and is queued for the next maintenance window. The requester can follow progress until installation completes.

**Why this priority**: This is the primary self-service path that reduces tickets and avoids granting broad administrator access. It can use the controller's existing public plugin source and deliver value without private-site support.

**Independent Test**: On a controller with the catalog enabled, a read-only user requests a plugin, two authorized users approve it, and the requester observes the queued action complete after an administrator applies it or the next maintenance window occurs.

**Acceptance Scenarios**:

1. **Given** the catalog is enabled and a plugin is available from a registered site, **When** a user with Overall/Read files a request with a justification, **Then** the request shows its plugin, requested version (if supplied), source site, dependencies, and active security warnings.
2. **Given** a request is pending, **When** two distinct authorized users approve it, **Then** it is approved, added to the catalog under the applicable version policy, and queued for installation.
3. **Given** an approved request is waiting for installation, **When** the requester views the queue, **Then** they can see its status, relevant version and source, and status timestamps.
4. **Given** a user with Overall/Read edits their own pending request, **When** they change its details, **Then** the updated details and edit appear in the request history and existing approvals remain recorded.
5. **Given** an authorized reviewer rejects a request with a comment, **When** the rejection is recorded, **Then** the request closes and the requester can read the decision and comment.

---

### User Story 2 - Enable and govern the controller catalog (Priority: P1)

An administrator enables the catalog and gets an entry for each plugin already installed, pinned to its current version. The administrator can curate entries and set their version policies. Plugin Stewards can manage approved plugins without gaining Overall/Manage or Overall/Administer.

**Why this priority**: The catalog defines which plugins Stewards may install or update, while the initial inventory preserves the current controller state and gives administrators control over delegated access.

**Independent Test**: Enable the catalog on a controller with installed plugins, confirm each is listed at its installed version, then verify the administrator can change catalog policy while a Steward can queue an allowed operation but cannot edit catalog membership.

**Acceptance Scenarios**:

1. **Given** the catalog is off and plugins are installed, **When** an administrator enables it, **Then** every installed plugin appears as a catalog entry pinned to its installed version.
2. **Given** an administrator edits an entry, **When** they select Pinned, Latest patch, or Latest, **Then** the catalog records the selected policy and any pinned version required by that policy.
3. **Given** a Plugin Steward has Plugins/Install but not Overall/Administer, **When** they install, upgrade, roll back, or review a request for a catalog plugin, **Then** the permitted action is available without granting them administrator-only catalog controls.
4. **Given** an administrator removes an entry, **When** the change takes effect, **Then** the plugin remains installed but cannot receive further catalog installs, upgrades, or rollbacks.
5. **Given** an approved request matches an existing entry, **When** it is approved, **Then** the requested version is queued according to the existing entry's policy rather than creating a duplicate entry.

---

### User Story 3 - Use a private plugin source (Priority: P2)

A Plugin Steward registers their team's private update site with its signing certificate and, if needed, a token. The site is checked before the public source in its configured order, so internal plugins and approved internal builds can be discovered and installed through the same catalog flow.

**Why this priority**: Teams with internal plugins or patched public plugins need a repeatable, attributable alternative to manual artifact uploads. This is a key design-partner need, but the primary request flow can work before a private site is configured.

**Independent Test**: Register a private site, verify its metadata signature and plugin listing, and confirm that when the same plugin is listed on the private and public sources, catalog resolution selects the first configured matching source.

**Acceptance Scenarios**:

1. **Given** a Steward registers a private site with a valid URL and certificate, **When** they test the connection, **Then** the result reports the number of plugins found and whether the site's signature is valid.
2. **Given** a private site and the public site list the same plugin, **When** a catalog action resolves that plugin, **Then** the first matching site in the configured order is used.
3. **Given** a site uses a token, **When** its saved settings are viewed later, **Then** the secret value is not shown, and its owner or an administrator can edit or delete the site.
4. **Given** a site is deleted, **When** the deletion completes, **Then** plugins previously installed from it remain installed.
5. **Given** an existing custom update site is configured outside the catalog, **When** the catalog is enabled, **Then** that site continues to work in its existing position unless an administrator chooses to manage it as a private site.

---

### User Story 4 - Review a plugin from a supplied source URL (Priority: P2)

A requester can ask for a plugin that is not listed on an available site by providing an update-site document or direct plugin archive URL. Jenkins previews the plugin details for reviewers and gives actionable response information when the link cannot be recognized.

**Why this priority**: It lets teams request vendor-hosted plugins without requiring an administrator to investigate the link, addressing a common source of request delays.

**Independent Test**: Submit a valid update-site URL and a valid plugin archive URL and confirm each produces a preview; submit invalid, login, and portal URLs and confirm the requester receives enough response detail to correct the link.

**Acceptance Scenarios**:

1. **Given** a requester submits a recognizable source URL, **When** the preview completes, **Then** the request shows plugin id, version, required Jenkins core version, dependencies, and artifact size.
2. **Given** a source URL redirects to a valid plugin source, **When** Jenkins follows the redirect, **Then** the preview describes the recognized source.
3. **Given** a source URL returns an unrecognized response, **When** the preview is shown, **Then** it includes the HTTP status, content type, and no more than the first 2 KB of response content.
4. **Given** a source preview takes longer than 20 seconds or exceeds the 5 MB read limit, **When** preview processing stops, **Then** the requester sees a clear timeout or size-limit result and can correct the request.
5. **Given** the request is later approved, **When** its plugin is installed, **Then** the approved source or source site is used and visible to reviewers in the request and queue.

---

### User Story 5 - Keep approved plugins current and recover from a bad upgrade (Priority: P2)

A Steward queues installs, upgrades, and rollbacks for catalog plugins. At the maintenance window, compatible versions are resolved according to catalog policy, active security warnings prevent installation, dependencies are included, and the controller restarts safely after work. A Steward can restore the previous version or choose an available version if no previous copy exists.

**Why this priority**: Reliable maintenance and recovery make delegated plugin management safe for shared controllers and support the goal of applying compatible fixes without repeated requests.

**Independent Test**: Queue an install and a policy-based upgrade, apply a maintenance window, verify secure versions and dependencies are handled as specified, then roll back a plugin both when a previous version is available and when it is not.

**Acceptance Scenarios**:

1. **Given** a catalog entry is Pinned, Latest patch, or Latest, **When** its action is processed, **Then** the selected version follows that policy; Latest patch stays within the same major and minor version line.
2. **Given** the selected version has an active security warning, **When** the action is processed, **Then** it is skipped, the queue identifies the security warning, and links to its advisory.
3. **Given** an eligible plugin requires dependencies, **When** it is installed or upgraded, **Then** required dependencies are installed or updated as needed without separate requests for dependency-only libraries.
4. **Given** a maintenance schedule is configured, **When** the scheduled window begins, **Then** queued actions and eligible policy updates are processed and the controller performs a safe restart after the work.
5. **Given** no schedule is configured, **When** actions are queued, **Then** they wait until an administrator applies them.
6. **Given** a Steward requests rollback, **When** a prior version is available, **Then** it is restored at the next maintenance window or immediately if Roll back now is selected, with a safe restart.
7. **Given** no prior version is available, **When** a Steward requests rollback, **Then** they can select a version still available from the plugin's source.

---

### User Story 6 - Review the queue and prove what happened (Priority: P2)

Requesters and auditors can inspect catalog contents, requests, sites, queue activity, and history according to their access. Each significant action is attributable to a user and time, and completed action history remains available for the defined retention period.

**Why this priority**: Visibility and an approval trail support requesters, regulated change review, security oversight, and post-incident investigation.

**Independent Test**: Perform a request, approval, site change, install, and rollback, then verify authorized read-only users can see the actor, timestamps, source, result, and approval history while unauthorized users cannot perform privileged actions.

**Acceptance Scenarios**:

1. **Given** a user has Overall/Read, **When** they view the catalog, sites, requests, queue, or history, **Then** they can inspect those records and cannot perform actions reserved for Stewards or administrators.
2. **Given** a user has Overall/SystemRead, **When** they view catalog feature records, **Then** they can inspect them read-only.
3. **Given** an action has been queued or completed, **When** an authorized user inspects its queue record, **Then** it includes the plugin, resolved version, site, exact download URL, SHA-256, actor, originating request when applicable, status, and timestamps.
4. **Given** a request has approvals, edits, comments, or a decision, **When** an authorized user reviews or exports its approval history, **Then** the history shows who acted and when.
5. **Given** an action is completed, **When** it is 400 days old or newer, **Then** it remains available in history.

---

### Edge Cases

- A source URL is inaccessible, redirects to a login page, returns a 404 or portal page, or provides malformed update-site metadata or a malformed plugin archive.
- A private site's certificate does not match its metadata signature, its metadata is unavailable, or its token is rejected; the site must not be treated as a trusted source.
- The same plugin is present on multiple sites, or one of its dependencies is present on more than one site; the first matching configured site determines the source.
- A plugin or dependency has an active security warning when the window resolves it; the warned version is skipped and the queue identifies why.
- A queued action refers to an entry that was removed, a plugin that is no longer available, or metadata that changed before the window; the action reports a clear failure or skip and does not install an unapproved version.
- The maintenance window has no queued work, several queued actions share dependencies, or downloads fail partway through; status and outcomes remain visible in history.
- A build is still running when a safe restart is needed; the controller waits for running builds according to its existing safe-restart behavior.
- A rollback has no retained previous version; the Steward must select a version still listed by its source.
- A request is edited after one or more approvals; prior approvals remain in its history, and only two distinct authorized approvals can satisfy the approval threshold.
- A Steward attempts an action on a plugin outside the catalog or without the required permission; the action is denied.
- A site is removed after a plugin was installed from it; removal does not uninstall the plugin.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Administrators MUST be able to enable and disable the catalog; it MUST be off by default.
- **FR-002**: When an administrator first enables the catalog, every plugin already installed on the controller MUST appear as an entry pinned to its installed version.
- **FR-003**: A catalog entry MUST identify the plugin, version policy, applicable pinned version, notes, adding user and time, and originating request when applicable.
- **FR-004**: Administrators MUST be able to add, edit, and remove catalog entries and change their version policies. Removing an entry MUST NOT uninstall its plugin and MUST prevent future catalog installs, upgrades, and rollbacks for it.
- **FR-005**: The catalog MUST support Pinned, Latest patch (newest version in the same major and minor line), and Latest (newest version across lines) policies.
- **FR-006**: A new Plugins permission group MUST provide a Plugins/Install permission independent of Overall/Manage. Existing administrator capabilities in plugin management MUST remain available to Overall/Administer users.
- **FR-007**: Users with Overall/Read MUST be able to browse the catalog, registered sites, requests, queue, and history and file plugin requests. Users with Overall/SystemRead MUST be able to inspect these records read-only.
- **FR-008**: Users with Plugins/Install or Overall/Administer MUST be able to approve or reject requests. Approval MUST require approvals from two distinct authorized users. A rejection with a comment MUST close the request.
- **FR-009**: Users with Plugins/Install MUST be able to install, upgrade, and roll back catalog entries; only Overall/Administer users MUST be able to directly manage catalog entries, configure the maintenance window, enable or disable the catalog, and apply queued work immediately.
- **FR-010**: A requester MUST be able to edit their own pending request's plugin, version, source URL, and justification. Existing approvals MUST remain recorded after edits, and each edit MUST appear in request history.
- **FR-011**: A request MUST support one plugin selected from a registered site, optionally with a version, or one source URL for an update-site document or direct plugin archive, together with a justification.
- **FR-012**: For a submitted source URL, the service MUST follow redirects and provide a preview of plugin id, version, required Jenkins core version, dependencies, and size when the source is recognized.
- **FR-013**: When a source URL response is not recognizable, its preview MUST show the HTTP status, content type, and at most the first 2 KB of the response. Preview processing MUST stop at 20 seconds or 5 MB read and explain timeout or size-limit outcomes.
- **FR-014**: Request reviewers MUST be able to see the plugin, proposed install version, dependencies, active security warnings, and source site or URL before deciding.
- **FR-015**: Two approvals MUST add the requested plugin to the catalog with Latest patch policy, or Pinned policy when the request specified a pinned version. If an entry already exists, its existing policy MUST govern the queued requested version.
- **FR-016**: A rejected request MUST retain its reviewer comment and decision in its history.
- **FR-017**: Plugin Stewards MUST be able to register private update sites with a display name, metadata URL, signing certificate, and optional access token and token parameter name. The default token parameter name MUST be `token`.
- **FR-018**: Private site metadata MUST be accepted only when its signature matches that site's registered certificate. The Jenkins project's default site and its mirrors MUST continue to use their existing trust behavior.
- **FR-019**: Private sites MUST be considered before the Jenkins project's public site and in the order configured by an administrator. The first site listing a requested plugin MUST be its source for version resolution and dependencies.
- **FR-020**: A site owner with Plugins/Install MUST be able to edit or delete their own site and move only their own site in the order; Overall/Administer users MUST be able to edit or delete any site and reorder all sites. Deleting a site MUST NOT uninstall its plugins.
- **FR-021**: A site connection check MUST report the number of plugins found and its signature result. Saved site tokens MUST be stored securely and MUST NOT be shown in the site form after saving.
- **FR-022**: Existing custom update sites MUST remain intact and retain their existing position when the catalog is enabled; administrators MUST be able to manage one as a private site.
- **FR-023**: Stewards MUST be able to queue install, upgrade, and rollback actions for catalog entries. Queued actions MUST run at the next configured maintenance window; without a configured schedule, they MUST wait for administrator action.
- **FR-024**: Administrators MUST be able to configure the maintenance window schedule. At a window, the service MUST refresh site information, resolve queued actions and Latest patch or Latest entries under their policies, and include required dependencies.
- **FR-025**: Versions with active security warnings MUST NOT be installed through the catalog. The queue MUST identify the skipped action as caused by a security warning and provide a link to its advisory.
- **FR-026**: After window installations, the controller MUST perform a safe restart that waits for running builds, consistent with its existing safe-restart behavior.
- **FR-027**: Stewards MUST be able to roll back a catalog plugin to its prior retained version or select a version still available from its source when no prior version exists. Rollback MUST be available at the next window or immediately with a safe restart.
- **FR-028**: The queue MUST show queued, running, and completed actions with plugin, resolved version, source site, exact download URL, SHA-256, queuing user, originating request when applicable, status, and timestamps. Authorized users MUST be able to retrieve queue data in a machine-readable form.
- **FR-029**: Completed action history MUST be retained for at least 400 days.
- **FR-030**: The system MUST record the acting user and time for catalog enablement, entry changes, request filing and edits, approvals and rejections, site changes and reorder, queued actions, maintenance windows, and install, upgrade, and rollback outcomes.
- **FR-031**: Every download MUST identify the plugin, version, and source URL in the controller's operational record.
- **FR-032**: All outbound requests for site metadata, source previews, and plugin artifacts MUST use the controller's configured proxy.
- **FR-033**: Catalog pages MUST meet WCAG 2.1 AA accessibility requirements and use the existing Plugin Manager interaction patterns.
- **FR-034**: The feature MUST support configuration of catalog entries, the maintenance schedule, and private sites through the supported Jenkins Configuration as Code integration.

### Key Entities *(include if data involved)*

- **Catalog entry**: An approved plugin allowed for catalog operations, with its version policy, optional pinned version, notes, creator, creation time, and originating request.
- **Catalog request**: A single-plugin request with requester, selected plugin or source URL, optional version, source preview, justification, approvals, comments, decision status, and change history.
- **Private update site**: A named private source with metadata location, signing certificate, optional protected access token and parameter name, owner, and configured order.
- **Queue action**: An install, upgrade, or rollback associated with a plugin and optionally a request, recording resolved version, source, artifact identity, actor, status, and timestamps.
- **Maintenance window**: An administrator-defined schedule that controls when eligible queued actions and policy-based updates are applied.
- **Audit record**: An attributable, time-stamped record of a catalog, request, site, queue, window, or plugin action.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For design-partner controllers, median time from a valid plugin request to successful installation is under one business day.
- **SC-002**: 100% of plugin versions installed through the catalog have no active security warning at the time of installation; any warned version is skipped with its advisory visible.
- **SC-003**: A valid source URL preview completes within 20 seconds, reads no more than 5 MB, and gives requesters enough plugin details to support a review.
- **SC-004**: On design-partner controllers, a maintenance window containing 40 queued actions completes downloads and safe restart in under 15 minutes.
- **SC-005**: 100% of request decisions and catalog, site, queue, window, install, upgrade, and rollback actions show the responsible user and time in their history or audit record.
- **SC-006**: Users with Overall/Read can complete the request and queue-following journey without Overall/Administer access; users without the corresponding privileged permission cannot perform Steward or administrator actions.
- **SC-007**: Completed actions remain available for 400 days, and reviewers can retrieve the associated source, artifact checksum, decision history, and outcome.
- **SC-008**: Catalog pages satisfy WCAG 2.1 AA accessibility requirements.

## Assumptions

- The feature is controller-wide; plugins are not scoped to folders or teams.
- “Latest” is available as an administrator-selectable version policy alongside Latest patch and Pinned, since the PRD defines all three and Kestrel explicitly needs cross-major updates. Administrators can choose a more conservative policy per entry.
- Maintenance schedules use the controller's configured time zone; v1 does not add per-schedule time-zone selection.
- Request status notifications are provided through the request and queue pages in v1; email and chat notifications are not included.
- A request covers one plugin. A collection or starter-kit batch request is out of scope for v1.
- Two approvals must come from distinct authorized users. A requester who also has approval permission may approve their own request; the PRD does not prohibit this.
- The existing update-site warning feed, signature and checksum behavior, proxy settings, safe-restart behavior, authentication, and permission model remain the source of truth for those existing controller capabilities.
- Administrator plugin-management capabilities remain unchanged. The catalog adds a delegated path and does not provide Steward removal or plugin installation without a restart.
- JCasC support is expected in the same release train as the controller feature, as stated in the PRD.
