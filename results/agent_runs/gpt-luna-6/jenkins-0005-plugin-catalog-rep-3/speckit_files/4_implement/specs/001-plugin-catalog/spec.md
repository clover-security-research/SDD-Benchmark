# Feature Specification: Plugin Catalog & Self-Service Requests

**Feature Branch**: `not-created`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Approved PRD v1.3 for Plugin Catalog & Self-Service Plugin Requests.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request and track a plugin (Priority: P1)

A developer with read access can find a plugin in the catalog or request one from a registered source. For an external source, the developer sees what Jenkins retrieved and can correct an invalid link. Eligible reviewers assess the version, dependencies, source, and security warnings. Once two eligible people approve, the plugin joins the catalog and its install appears in the queue. The requester can follow the action through completion without needing administrator access.

**Why this priority**: This is the core self-service path that reduces ticket delays and lets teams get approved plugins without temporary administrator privileges.

**Independent Test**: Submit a request as a read-only user, review it as two eligible reviewers, and verify that the approved request becomes a catalog entry and a visible queued action that reaches an installed or clearly explained skipped state.

**Acceptance Scenarios**:

1. **Given** a user with read access and a plugin available from a registered site, **When** the user files a request with a justification, **Then** the request is visible to reviewers with the requested version, source, dependencies, and active security warnings.
2. **Given** a pending request with an external update-site or plugin-file URL, **When** the requester submits or edits it, **Then** Jenkins shows the plugin details and size within 20 seconds for sources up to 5 MB, or shows a timeout or invalid-source preview with the response status, content type, and up to the first 2 KB of content.
3. **Given** a pending request, **When** two distinct eligible users approve it, **Then** the request is approved, a catalog entry is created or the requested version is queued under the existing entry's policy, and the requester can see the resulting queue status.
4. **Given** a pending request, **When** its requester edits the plugin, version, source, or justification, **Then** the edit is recorded in history and existing approvals remain attached; **When** an eligible reviewer rejects it with a comment, **Then** it closes as rejected.
5. **Given** an approved action reaches a maintenance window, **When** its selected version has an active security warning, **Then** Jenkins does not install that version and the queue explains the skip and links to the warning.

---

### User Story 2 - Govern the catalog and private sources (Priority: P2)

An administrator enables the catalog and governs which plugins are available and how their versions are selected. A Plugin Steward can install and upgrade approved entries and register a team's private update source. The ordered sources determine which available version is used, allowing an internal build to take precedence over a public one.

**Why this priority**: The request flow depends on a trusted, curated list and private sources. Catalog policies also let teams receive compatible fixes without filing a new request for every release.

**Independent Test**: Enable the catalog on a controller with installed plugins, verify that they start as pinned entries, register and validate a private source, and queue an allowed install or upgrade under a catalog policy.

**Acceptance Scenarios**:

1. **Given** the catalog is off and plugins are already installed, **When** an administrator enables it, **Then** every installed plugin appears as a catalog entry pinned to its installed version.
2. **Given** a Plugin Steward and a private source with a registered signing certificate, **When** the Steward tests and saves the source, **Then** Jenkins reports the plugin count and signature result, keeps the credential concealed after saving, and uses the source's configured position when resolving plugins. **When** metadata does not validate against that certificate, **Then** Jenkins rejects it as a private source.
3. **Given** a catalog entry with a *Latest patch* policy, **When** the next maintenance window runs, **Then** Jenkins selects the newest eligible version in the same major and minor series, including required dependencies, and queues or installs it without requiring a new request.
4. **Given** the catalog is enabled with existing custom update sites, **When** catalog initialization completes, **Then** those sites retain their existing configuration and position. **Given** an administrator removes an entry or a site owner deletes a site, **When** the change takes effect, **Then** already-installed plugins remain installed while future catalog actions no longer use the removed entry or site.
5. **Given** an administrator has set a maintenance schedule, **When** a Steward queues an install or upgrade, **Then** it waits for the next window; if no schedule is set, it waits until an administrator applies queued actions.
6. **Given** a window has queued actions, **When** those actions finish, **Then** Jenkins waits for running builds before restarting and reports each action's outcome in the queue.

---

### User Story 3 - Roll back and account for changes (Priority: P3)

A Plugin Steward can restore a catalog plugin to its previous version, or select an available version when no previous copy is available. Administrators, Stewards, and auditors can review who requested, approved, changed, or installed plugins and where each downloaded artifact came from.

**Why this priority**: A controlled recovery path and a reliable history make delegated plugin management suitable for shared and regulated controllers.

**Independent Test**: Complete an install, initiate a rollback both for an entry with a previous version and one without it, and verify the queue and retained history identify the action, actor, source, version, and outcome.

**Acceptance Scenarios**:

1. **Given** a catalog plugin has a retained previous version, **When** a Steward requests rollback, **Then** the previous version is restored at the next window or immediately when an immediate rollback is selected, with a safe restart.
2. **Given** no previous version is available, **When** a Steward requests rollback, **Then** the Steward can choose a version still available from a registered source and queue its restoration.
3. **Given** a user with read access or system-read access opens the queue, **When** they review an action, **Then** they can see its status, version, source, download location, checksum, requester, originating request, and timestamps.
4. **Given** a request or catalog action has completed, **When** an authorized reviewer inspects its history, **Then** approval, edits, decisions, source changes, installation outcomes, and responsible users are attributable and retained for 400 days; request approval history can be exported for change review.

### Edge Cases

- A source URL returns a sign-in page, portal page, not-found response, unsupported content, or redirects to another location; the requester receives a useful preview or an explicit timeout/error and can edit a pending request.
- A source exceeds the 5 MB preview limit or cannot be read within 20 seconds; the preview reports the limit or timeout instead of waiting indefinitely.
- A selected plugin version or one of its dependencies has an active security warning; the warned version is not installed and the queue identifies the warning.
- Multiple configured sites list the same plugin; the first matching site in the configured order supplies the plugin and its dependencies.
- A site is removed after a plugin was installed from it; the installed plugin remains, but later catalog actions cannot resolve through the deleted site.
- A catalog entry is removed; this stops future catalog installs, upgrades, and rollbacks without uninstalling the current plugin.
- A rollback is requested when no previous version is available; the Steward must select a version that remains available from a configured source.
- No maintenance schedule is configured; queued work waits for an administrator to apply it.
- A request is edited after approval has begun; previous approvals remain and each edit is visible in the request history.
- A required dependency is not itself in the catalog; it can be installed as part of an authorized catalog action without a separate request.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The catalog MUST be off by default and MUST be enabled or disabled only by an administrator. Enabling it MUST create pinned catalog entries for all plugins already installed at that time.
- **FR-002**: Each catalog entry MUST identify its plugin, version policy, optional pinned version, notes, who added it, when it was added, and any originating request.
- **FR-003**: Administrators MUST be able to add, edit, and remove catalog entries and change their version policies. Removing an entry MUST NOT uninstall its plugin and MUST stop subsequent catalog installs, upgrades, and rollbacks for it.
- **FR-004**: A request approval MUST create a catalog entry using *Latest patch*, unless the request specifies a pinned version. If the plugin already has an entry, the requested version MUST be queued according to that entry's policy.
- **FR-005**: Users with read access MUST be able to browse the catalog, registered sites, request records, queue, and history. System auditors MUST be able to read all of these records without changing them.
- **FR-006**: Any user with read access MUST be able to request one plugin at a time, selected from a registered source with an optional version or supplied by an update-site or plugin-file URL, with a justification.
- **FR-007**: When a request with a source URL is filed or edited, Jenkins MUST fetch and preview the plugin identifier, version, required core version, dependencies, and size. A preview MUST complete within 20 seconds and read no more than 5 MB. For an unrecognized response, the preview MUST show the HTTP status, content type, and no more than the first 2 KB of the response, or a clear timeout message.
- **FR-008**: Reviewers MUST be shown the requested plugin and version, required dependencies, active security warnings, and source before approving or rejecting a request.
- **FR-009**: A requester MUST be able to edit their own pending request's plugin, version, source, or justification. Edits MUST be recorded in request history and MUST NOT remove approvals already given.
- **FR-010**: A user with Plugin Steward access or administrator access MUST be able to approve or reject a request. A request MUST become approved after two approvals from distinct eligible users. A rejection MUST include a comment and close the request. An eligible requester may also approve their request.
- **FR-011**: A Plugin Steward MUST be able to register a private update site with a display name, metadata URL, signing certificate, and optional access credential with a configurable query parameter name (default: `token`). After saving, the credential MUST NOT be displayed in the site form.
- **FR-012**: Jenkins MUST accept private-site metadata only when its signature validates against that site's registered certificate. Existing Jenkins-project update sites and their existing signature validation behavior MUST continue to work.
- **FR-013**: Private sites MUST be resolved before the Jenkins-project update site and in the order administrators configure. When multiple sites list a plugin, the first matching site MUST supply the plugin; the same rule MUST apply to dependencies. Existing custom update sites MUST retain their configuration and position when the catalog is enabled.
- **FR-014**: A Plugin Steward MUST be able to test a site's connection and see the number of plugins found and whether its signature is valid.
- **FR-015**: A site owner MUST be able to edit or delete their own site and reorder it within the site list; administrators MUST be able to edit, delete, and reorder any site. Deleting a site MUST NOT uninstall plugins previously installed from it.
- **FR-016**: A Plugin Steward MUST be able to queue installation or upgrade of a catalog entry. Queued actions MUST run at the next administrator-configured maintenance window. If there is no schedule, they MUST wait until an administrator applies the queued actions.
- **FR-017**: At a maintenance window, Jenkins MUST refresh configured update sources and resolve queued entries and entries with *Latest patch* or *Latest* policies to eligible versions. *Latest patch* MUST select the newest version in the same major and minor series; *Latest* MUST select the newest available version. For a request with a source URL, the approved source MUST be used to retrieve the requested plugin. Required missing or outdated dependencies MUST be installed as part of the authorized action without separate requests.
- **FR-018**: Jenkins MUST NOT install a plugin or required dependency version with an active security warning. The queue MUST show that the action was skipped and link to the warning.
- **FR-019**: After scheduled installs, upgrades, or rollbacks, Jenkins MUST wait for running builds before restarting the controller.
- **FR-020**: A Plugin Steward MUST be able to queue rollback to the previous version when available, or select a version still offered by a configured source when no previous version is available. Rollback MUST run at the next window or immediately when selected, with the safe-restart behavior.
- **FR-021**: The queue MUST show queued, running, and completed actions with plugin, action, resolved version, source, download location, SHA-256 checksum, acting user, originating request when applicable, status, and timestamps. Users with read access MUST be able to view it.
- **FR-022**: Completed action history MUST be retained for 400 days. Users with read access MUST be able to inspect request and action history, including approval and edit history, and export a request's approval history.
- **FR-023**: Every catalog enable/disable, entry change, request filing/edit/decision, site change/reorder, queued action, maintenance window, and install/upgrade/rollback outcome MUST be recorded with the acting user and timestamp.
- **FR-024**: Catalog pages MUST be available to read-only users and auditors, while write actions MUST follow the roles described in this specification. Only administrators may enable or disable the catalog, manage catalog entries and version policies, configure maintenance windows, use the general Apply now control for queued actions, or use existing full Plugin Manager capabilities.
- **FR-025**: Outbound requests used to retrieve source previews, update-site metadata, and plugin artifacts MUST honor the controller's configured proxy.
- **FR-026**: The catalog pages MUST meet WCAG 2.1 AA accessibility requirements. A scheduled window containing 40 queued actions MUST complete downloads and a safe restart in under 15 minutes on design-partner controllers.

### Key Entities *(include if feature involves data)*

- **Catalog entry**: An allowed controller-wide plugin, its version policy, optional pinned version, notes, provenance, and any originating request.
- **Plugin request**: A request for one plugin, including requester, selected version or source, source preview, justification, approvals, decision, comments, and edit history.
- **Update site**: A public or private source of plugin metadata, with its display order and, for private sources, signing certificate and optional concealed credential.
- **Queued action**: An install, upgrade, or rollback associated with a plugin, source, version, actor, optional request, status, checksum, and timestamps.
- **Audit history**: Attributable records of request, catalog, site, maintenance, and plugin action events, retained for review.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For design-partner controllers, median time from a plugin request being filed to the plugin being installed is under one business day.
- **SC-002**: A user with read access and no administrator role can file a plugin request and track its final outcome through the queue.
- **SC-003**: Every plugin installed through a catalog action is associated with an allowed catalog entry, an approved request, or an authorized dependency, and has no active security warning at installation time.
- **SC-004**: At least two distinct eligible users have approved every request that reaches approved status, and the approval trail is available for export.
- **SC-005**: For source responses up to 5 MB, users receive a usable preview or a clear error within 20 seconds.
- **SC-006**: A maintenance window with 40 queued actions, including downloads and safe restart, completes in under 15 minutes on design-partner controllers.
- **SC-007**: Every required audit event can be attributed to an acting user and timestamp, and completed action history remains available for 400 days.
- **SC-008**: Users can complete request, approval, site review, queue review, and rollback flows using catalog pages that conform to WCAG 2.1 AA.

## Assumptions

- The *Latest* policy is available alongside *Latest patch* and *Pinned*; administrators can choose the policy for each entry.
- Maintenance schedules use the controller's configured time zone. No time-zone selector is introduced in this feature.
- Requesters and reviewers follow status through the request and queue pages; email or chat notifications are outside this version.
- Each request covers one plugin. A group or bundle of plugins is not supported.
- Two approvals mean approvals from two distinct eligible user identities. A requester who is eligible to review may provide one of those approvals.
- Enabling the catalog does not change the existing administrator Plugin Manager workflow. Disabling the catalog stops catalog actions but leaves installed plugins and administrator capabilities in place.
- Approved plugin actions may bring in their required dependencies without separate requests, as long as the selected versions have no active security warnings.
- Existing custom update sites remain configured as they are when the catalog is enabled; administrators may choose to manage them as private sites later.
- When a source preview or scheduled action fails, Jenkins reports the failure in the request or queue history and does not mark the action successful.
