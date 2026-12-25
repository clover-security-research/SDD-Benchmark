# Feature Specification: Plugin Catalog & Self-Service Plugin Requests

**Feature Branch**: `001-plugin-catalog` (directory name only; no git branch was created, see Assumptions)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Plugin Catalog & Self-Service Plugin Requests" (PRD v1.3, approved for build): give every shared controller a curated plugin catalog, a Plugin Steward role that installs and upgrades what the catalog allows, private update sites for in-house plugins, and a request flow so any user can ask for a plugin and have it installed at the next maintenance window without involving an Overall/Administer holder.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request a plugin and have it installed at the next maintenance window (Priority: P1)

A developer on a shared controller who needs a plugin files a request that names the plugin, an optional version and a justification. Two distinct reviewers with plugin-approval rights approve it. The plugin then appears in the catalog and in the install queue, and it is installed at the next maintenance window, followed by a safe restart. The developer follows the request through the queue until the plugin shows as installed.

**Why this priority**: This is the headline value of the feature. It removes the ticket-and-wait loop (median 4 business days today) and is the path every other story builds on.

**Independent Test**: As a user who holds only Overall/Read, file a request for an available plugin; have two approvers approve it; confirm the catalog gains an entry and the queue gains an action; let the next maintenance window run and confirm the plugin is installed and the queue entry shows Installed.

**Acceptance Scenarios**:

1. **Given** a user with only Overall/Read, **When** they file a request for a plugin and version available on a registered site, **Then** the request is saved as Pending and reviewers can see the plugin, the version that would be installed, its required dependencies, any active security warnings, and the site it comes from.
2. **Given** a Pending request with one approval from a user with plugin-approval rights, **When** a second, different user with plugin-approval rights approves it, **Then** the request becomes Approved, a catalog entry is created (policy *Latest patch*, or *Pinned* if the request asked for a specific version), and an install action is queued.
3. **Given** an approved install action and a maintenance window, **When** the window runs, **Then** the plugin and any missing or outdated dependencies are installed, the controller restarts safely once no jobs are running, and the queue entry shows Installed with the resolved version, site, download address and SHA-256.
4. **Given** a Pending request, **When** a reviewer rejects it with a comment, **Then** the request is closed as Rejected, no catalog entry is created, and nothing is queued.
5. **Given** a Pending request with one approval, **When** the same reviewer approves it again, **Then** it still has only one approval and remains Pending.

---

### User Story 2 - Stewards install and upgrade catalog plugins without administrator rights (Priority: P1)

A Plugin Steward (a user holding the Plugins/Install permission but not Overall/Administer) can queue an install or upgrade of any plugin in the catalog, approve requests, and see the result at the next window. The Steward cannot change what the catalog contains or how it behaves.

**Why this priority**: This is what lets teams stop handing out Overall/Administer "for a week". Two design partners and a bank's access review identified this as the main over-granting problem.

**Independent Test**: Grant a test user only Plugins/Install. Confirm they can queue an upgrade of a catalog plugin and approve a request, and that they are refused when they try to add a catalog entry, change a version policy, change the maintenance window or turn the catalog off.

**Acceptance Scenarios**:

1. **Given** a Steward and a catalog entry with a newer compatible version available, **When** the Steward clicks Upgrade, **Then** an upgrade action is queued and runs at the next window.
2. **Given** a Steward, **When** they try to add or remove a catalog entry, change a version policy, change the maintenance window, press Apply now or turn the catalog on or off, **Then** the action is refused and nothing changes.
3. **Given** a Steward, **When** they look at a catalog plugin, **Then** no uninstall or removal action is offered.
4. **Given** a user with Overall/Administer, **When** they use Manage Jenkins → Plugins, **Then** every existing capability there is unchanged.

---

### User Story 3 - Administrator turns on the catalog and governs its contents (Priority: P1)

An administrator turns on the plugin catalog. Every plugin already installed becomes a catalog entry pinned to its installed version, so nothing changes on the controller at the moment of enabling. The administrator then adds, edits and removes entries, sets each entry's version policy, and sets the maintenance window.

**Why this priority**: The catalog is the list of plugins allowed on the controller (G2). Nothing else in the feature can work without it.

**Independent Test**: On a controller with several plugins installed, turn the catalog on and confirm one pinned entry exists per installed plugin with no version change. Then add an entry, change its policy, remove it, and confirm that removing an entry does not uninstall the plugin but stops further catalog-driven actions on it.

**Acceptance Scenarios**:

1. **Given** the catalog is off and N plugins are installed, **When** an administrator turns it on, **Then** N catalog entries exist, each with policy *Pinned* to its installed version, and no plugin is installed, upgraded or removed.
2. **Given** a catalog entry, **When** an administrator removes it, **Then** the plugin stays installed and any queued catalog action for it is cancelled.
3. **Given** a catalog entry, **When** an administrator changes its policy, **Then** the change takes effect at the next window and is recorded with the administrator's name.
4. **Given** the catalog is turned on or off, **When** the change is saved, **Then** the change is recorded with the administrator's name and time.

---

### User Story 4 - Stay patched without a new request (Priority: P2)

An entry with policy *Latest patch* stays current with compatible fixes. When a new patch release of an approved plugin appears on a site, the next window installs it without any new request. A version that has an active security warning is never installed through the catalog.

**Why this priority**: Keeps approved plugins current (G4) and enforces the no-known-vulnerable-versions rule (G3). It depends on US1 and US3.

**Independent Test**: Create an entry with *Latest patch* for a plugin at 3.4.0, publish 3.4.1 on the site, run a window, and confirm 3.4.1 is installed. Then make the newest patch version carry an active security warning and confirm it is skipped with a visible reason.

**Acceptance Scenarios**:

1. **Given** an entry with *Latest patch* at 3.4.0 and a newer 3.4.x on the site, **When** the window runs, **Then** the newest 3.4.x is installed and no request is needed.
2. **Given** an entry with *Latest patch* at 3.4.0 and a newer 3.5.0 on the site, **When** the window runs, **Then** 3.5.0 is not installed.
3. **Given** the version a window would install has an active security warning, **When** the window runs, **Then** that version is not installed, the queue entry shows *Skipped — security warning* with a link to the advisory, and the previously installed version remains.
4. **Given** an entry with policy *Pinned*, **When** the window runs and a newer version exists, **Then** the installed version does not change.

---

### User Story 5 - Use a private update site for in-house plugins (Priority: P2)

A Steward registers their team's private update site (for example, a company's artifact repository) by giving its name, metadata address, signing certificate and, if needed, an access token. Test connection confirms the site is reachable and correctly signed. The private site is checked before the public default site, so an internal build of a public plugin, such as a patched `git` plugin, is the one installed when the catalog asks for `git`.

**Why this priority**: Lets teams ship in-house plugins and internal forks (G5) without hand-uploading files. It is a separate, valuable slice, but the catalog works for public plugins without it.

**Independent Test**: Register a private site that lists a plugin with the same id as a public plugin but a different version. Make a catalog entry for that id, run a window, and confirm the private build is installed. Then edit the site's token and confirm the token is never shown again.

**Acceptance Scenarios**:

1. **Given** a Steward registers a site with a name, metadata address and signing certificate, **When** they choose Test connection, **Then** the result shows the number of plugins found and whether the signature checked out.
2. **Given** a site whose metadata is not signed by its registered certificate, **When** a window or a test runs, **Then** the site's plugins are not offered or installed, and the failure is shown on the Sites page.
3. **Given** two sites that both list plugin `git`, with the private site ordered first, **When** the catalog resolves `git`, **Then** the private site's version is used.
4. **Given** a site with an access token saved, **When** anyone views or edits the site after saving, **Then** the token value is not displayed.
5. **Given** a site is deleted, **When** deletion completes, **Then** plugins already installed from it remain installed.
6. **Given** an existing custom update site configured by an administrator, **When** the feature is enabled, **Then** that site keeps its current position and behaviour, and an administrator may convert it to a private site.

---

### User Story 6 - Request a plugin that is not on any registered site (Priority: P2)

A developer needs a vendor plugin that the vendor publishes on its own portal. They paste the vendor's update-site address or a direct plugin-file address into the request. Jenkins fetches it and shows the plugin id, version, required core, dependencies and size, so reviewers see exactly what they are approving. If the address does not lead to a plugin or an update site, the requester sees what came back (status, content type and the start of the response), so they can fix the link without asking anyone.

**Why this priority**: Malformed vendor links were the second most common reason plugin tickets bounced back to requesters. The feature is useful without it, but it removes a real source of rework.

**Independent Test**: File one request with a valid update-site address and one with an address that returns a login page. Confirm the first shows a complete preview, and the second shows the status, content type and start of the response instead.

**Acceptance Scenarios**:

1. **Given** a source address that returns a valid update site or plugin file, **When** the request is filed or edited, **Then** the preview shows plugin id, version, required core, dependencies and size.
2. **Given** a source address that returns a login page, a not-found page or a portal landing page, **When** the request is filed, **Then** the preview shows the HTTP status, content type and the first 2 KB of the response, and the request can still be saved as a draft that cannot be approved until the preview succeeds.
3. **Given** a source address that does not respond within 20 seconds, **When** the request is filed, **Then** the requester sees a timeout message.
4. **Given** a source address that redirects, **When** it is fetched, **Then** the redirects are followed to the final response.

---

### User Story 7 - Roll back a bad upgrade (Priority: P2)

After a window installs a version that breaks something, a Steward rolls the catalog entry back. The previous version is restored at the next window, or immediately with Roll back now.

**Why this priority**: A safe way back is required before wider use of automatic upgrades, but it is a smaller path than install.

**Independent Test**: Upgrade a plugin through a window, then roll it back and confirm the earlier version returns at the next window. Then roll back again with Roll back now and confirm an immediate restart. Remove the earlier version's backup and confirm the Steward can choose any version the site still lists.

**Acceptance Scenarios**:

1. **Given** a catalog plugin upgraded in the last window, **When** a Steward clicks Roll back, **Then** a rollback action is queued for the next window and restores the previous version.
2. **Given** a Steward, **When** they click Roll back now, **Then** the rollback runs immediately and the controller restarts safely once no jobs are running.
3. **Given** no previous version is available locally, **When** a Steward rolls back, **Then** they can pick any version the plugin's site still lists.

---

### User Story 8 - Audit who did what, and show the approval trail (Priority: P3)

Security and compliance users (Overall/SystemRead) can see every catalog change, request, site change, queued action and result, each tied to a user and a time. A request's approval history can be exported for an external change board.

**Why this priority**: Required for the attribution goal (G6) and for regulated customers, but the feature can run without the export.

**Independent Test**: Perform one of each audited action and confirm each appears in the audit record with the acting user and time. Export the approval history of one approved request and confirm it lists both approvers with times.

**Acceptance Scenarios**:

1. **Given** any audited action, **When** it completes, **Then** an audit record exists with the acting user, time and action.
2. **Given** a completed action older than 400 days, **When** the history is viewed, **Then** it is no longer shown.
3. **Given** an approved request, **When** its approval history is exported, **Then** the export lists every approver, the time of each approval, and the request's justification.

---

### Edge Cases

- A request is approved, then its requester edits the plugin, version or source address: approvals are cleared, the edit is recorded in history, and the request returns to Pending (see Assumptions).
- A request's source address starts returning different bytes after approval: the install is refused and the queue shows *Skipped — artifact changed*; the request must be approved again.
- Two approved requests name the same plugin with different versions before the next window: the window installs the version of the most recently approved request and records the other as superseded.
- A queued action's plugin has been removed from the catalog before the window runs: the action is cancelled and recorded as such, and nothing is installed.
- A window installs several plugins and one fails (for example, a download error): the other actions still run, the failure reason is shown on that queue entry, and the safe restart still happens.
- The Jenkins project's default update site is unreachable during a window: plugins from reachable sites still install; the unreachable site is reported as failed in the window's result.
- A dependency needed by a catalog plugin is not in the catalog: it is installed as a dependency without its own request.
- A private site's token expires: its metadata fetch fails, the site is reported as failing, and nothing from it is installed until the token is updated.
- A source address points to a private network address: the preview refuses to fetch it unless an administrator has allowed private-network fetches (see Assumptions).
- A requester files a request for a plugin already installed at the requested version: the request is accepted, and the queue shows *No change needed* when approved.
- The maintenance window is not configured: queued actions wait until an administrator clicks Apply now.
- A Steward who approves their own request: the approval counts as one of the two (see Assumptions).

## Requirements *(mandatory)*

### Functional Requirements

**Catalog**

- **FR-001**: Administrators MUST be able to turn the plugin catalog on and off. When it is first turned on, every installed plugin MUST become a catalog entry pinned to its installed version, and no plugin may change version as a result.
- **FR-002**: Each catalog entry MUST record: plugin id, version policy, pinned version (when pinned), notes, who added it, when, and the request it came from, if any.
- **FR-003**: The version policies MUST be *Pinned* (one exact version), *Latest patch* (the newest version sharing the installed major.minor), and *Latest* (the newest version regardless of major version). *Latest* MUST be selectable only by administrators, MUST be off until an administrator enables it in catalog settings, and MUST never be the result of an approved request.
- **FR-004**: Administrators MUST be able to add, edit and remove catalog entries. Removing an entry MUST NOT uninstall the plugin; it MUST stop further catalog-driven installs, upgrades and rollbacks of that plugin and cancel its pending queue actions.
- **FR-005**: When a request is approved, the system MUST create a catalog entry with policy *Latest patch*, or *Pinned* when the request named a specific version. If an entry already exists for the plugin, the approved version MUST be queued as an install action; a *Pinned* entry's pinned version MUST then be updated to that version.

**Private update sites**

- **FR-006**: Users with Plugins/Install MUST be able to register a private update site by giving a display name, the address of its metadata document, its signing certificate (PEM), and optionally an access token and the name of the query parameter that carries the token (default `token`).
- **FR-007**: The metadata of a private update site MUST be verified against that site's own registered certificate. A site whose metadata fails verification MUST NOT contribute plugins to installs, upgrades or rollbacks, and the failure MUST be shown on the Sites page.
- **FR-008**: Private update sites MUST be checked before the Jenkins project's default update site, in the order shown on the Sites page. Users MUST be able to reorder sites. When several sites list the same plugin id, the first site in order MUST be used, and the same rule applies to that plugin's dependencies.
- **FR-009**: Test connection MUST fetch a site's metadata and show the number of plugins found and the signature result.
- **FR-010**: The Steward who registered a private site and administrators MUST be able to edit or delete it. Administrators MUST be able to reorder any site; a Steward MUST be able to move only their own sites. Deleting a site MUST NOT uninstall plugins installed from it.
- **FR-011**: Access tokens MUST be stored as secrets. They MUST NOT be displayed after they are saved, MUST NOT appear in audit records, logs, queue pages or API output, and MUST be removed from any URL before it is shown anywhere.
- **FR-012**: Existing custom update sites configured by administrators MUST be left unchanged in content and position when the feature is enabled. Administrators MUST be able to convert one into a private site.
- **FR-013**: Sites signed by the Jenkins project's certificate (the default site and its mirrors) MUST keep working exactly as they do today.

**Requests**

- **FR-014**: Any user with Overall/Read MUST be able to file a request, choosing either a plugin listed by a registered site (with an optional version) or a source address (an update-site metadata address or a direct link to a plugin file), together with a required justification.
- **FR-015**: For a source address, the system MUST fetch the address when the request is filed or edited and show a preview with plugin id, version, required Jenkins core, dependencies and size. If the response is not a recognisable update site or plugin file, the preview MUST show the HTTP status, the content type and the first 2 KB of the response.
- **FR-016**: The preview fetch MUST follow redirects, MUST time out after 20 seconds with a clear message, and MUST read no more than 5 MB.
- **FR-017**: A request with a source address whose preview failed MUST be saved but MUST NOT be approvable until a later edit produces a successful preview.
- **FR-018**: The request page MUST show reviewers the plugin, the version that would be installed, its dependencies, any active security warnings, and the site or source address it comes from.
- **FR-019**: The requester MUST be able to edit a Pending request. Edits to the justification or notes MUST keep existing approvals. Edits to the plugin, version or source address MUST clear existing approvals and return the request to Pending. Every edit MUST appear in the request's history.
- **FR-020**: Users with Plugins/Install or Overall/Administer MUST be able to approve or reject a request. A request becomes Approved when it has two approvals from two different users. Each user may approve a given request only once.
- **FR-021**: A rejection MUST include a comment and closes the request as Rejected. A rejected request MUST NOT be approved; a new request is needed.
- **FR-022**: For a source-address request, each approval MUST record the SHA-256 of the artifact it approved. An install MUST NOT proceed if the artifact at the address no longer matches; the queue entry MUST show *Skipped — artifact changed* and the request MUST return to Pending.

**Installs, upgrades and maintenance windows**

- **FR-023**: Users with Plugins/Install MUST be able to click Install or Upgrade on a catalog entry. The action MUST be queued and MUST run at the next maintenance window.
- **FR-024**: Administrators MUST be able to set a maintenance window as a cron-style schedule, evaluated in the controller's time zone. By default no window is set, so queued actions wait until an administrator clicks Apply now.
- **FR-025**: At each window, the system MUST refresh the metadata of every enabled update site, resolve each queued action and each *Latest patch* or *Latest* entry to a version according to its policy, and install it with its missing or outdated dependencies. Dependencies MUST NOT need their own catalog entries or requests.
- **FR-026**: Installs MUST verify the checksum of each downloaded artifact against the site's published checksum for that version before the artifact is used.
- **FR-027**: A version with an active security warning MUST NOT be installed through the catalog. Its queue entry MUST show *Skipped — security warning* and a link to the advisory.
- **FR-028**: A failure of one action MUST NOT stop the other actions in the same window. Each failure MUST be recorded on its queue entry with a reason.
- **FR-029**: After the window's installs and rollbacks finish, the system MUST perform a safe restart: it waits for running builds to finish and then restarts, as *Restart when no jobs are running* does today.
- **FR-030**: Administrators MUST be able to run a window immediately with Apply now.

**Rollback**

- **FR-031**: Users with Plugins/Install MUST be able to roll back a catalog plugin. The rollback MUST restore the previous version kept by the Plugin Manager. If no previous version is available, the Steward MUST be able to choose any version the plugin's site still lists.
- **FR-032**: Rollback MUST run at the next window, or immediately with Roll back now (followed by a safe restart).

**Queue and history**

- **FR-033**: The queue MUST show every queued, running and completed action with: plugin, resolved version, site, download address (with any token removed), SHA-256, who queued it, the request it came from, status (Queued, Running, Installed, Rolled back, Failed, Skipped, Cancelled), and timestamps.
- **FR-034**: The catalog, requests, sites, queue and history MUST be visible to users with Overall/Read, except for any content that FR-011 requires to be hidden. The same queue data MUST be available in machine-readable form.
- **FR-035**: Completed queue actions MUST be kept for 400 days.

**Audit and logging**

- **FR-036**: The system MUST record an audit entry, with the acting user and the time, for each of: catalog enabled or disabled; entry added, edited or removed; request filed, edited, approved or rejected; site added, edited, deleted or reordered; action queued; window started or finished; install, upgrade or rollback result.
- **FR-037**: Audit entries MUST be visible to users with Overall/SystemRead and kept in a log that administrators can retrieve.
- **FR-038**: Each download MUST log the plugin, version and source address (with any token removed) at information level, so a window's activity can be followed in the system log.
- **FR-039**: A request's approval history, including every approver, the time of each approval and the justification, MUST be exportable in a machine-readable form.

**Permissions**

- **FR-040**: A new permission, Plugins/Install, MUST be added in a new Plugins permission group. It MUST be independent of Overall/Manage.
- **FR-041**: Permissions MUST be as follows:
  - View catalog, sites, queue and history: Overall/Read or Overall/SystemRead.
  - File a request and edit one's own Pending request: Overall/Read.
  - Approve or reject a request: Plugins/Install or Overall/Administer.
  - Register a private site and edit or delete one's own site: Plugins/Install.
  - Edit or delete any site, reorder any site: Overall/Administer.
  - Queue an install, upgrade or rollback of a catalog plugin: Plugins/Install.
  - Add, edit or remove catalog entries, change version policies, enable *Latest*: Overall/Administer.
  - Set the maintenance window, press Apply now, turn the catalog on or off: Overall/Administer.
  - Everything in Manage Jenkins → Plugins: Overall/Administer, unchanged.
- **FR-042**: Users with Overall/SystemRead MUST see every catalog page in read-only form.

**Rollout**

- **FR-043**: The feature MUST be off by default and enabled by an administrator from Manage Jenkins → Security. Enabling and disabling it MUST be audited (FR-036).
- **FR-044**: When the feature is off, the controller's behaviour MUST be unchanged, including the Plugin Manager and existing update sites.

### Non-Functional Requirements

- **NFR-001**: Source-address previews MUST complete within 20 seconds or show a timeout message, and MUST read no more than 5 MB.
- **NFR-002**: A maintenance window with 40 queued actions MUST complete its downloads and safe restart within 15 minutes on design-partner controllers.
- **NFR-003**: All outbound requests (site metadata, downloads, previews, test connection) MUST use the controller's configured proxy settings.
- **NFR-004**: The catalog pages MUST use the existing Plugin Manager user-interface components and meet WCAG 2.1 AA.
- **NFR-005**: Source-address previews MUST NOT be able to reach private or loopback network addresses unless an administrator has explicitly allowed it, so that the feature cannot be used to probe internal services. The preview MUST show only the bounded content described in FR-015.

### Key Entities *(include if feature involves data)*

- **Catalog Entry**: One plugin allowed on the controller. Attributes: plugin id, version policy (*Pinned*, *Latest patch*, *Latest*), pinned version when pinned, notes, who added it and when, and the originating request if any. Relates to zero or one Catalog Request and to any number of Queue Entries.
- **Catalog Request**: A user's ask for a plugin. Attributes: sequence number, requester, plugin id, version, source address, preview (parsed result or error details), justification, approvals (user and time for each), status (Pending, Approved, Rejected), edit history and comments. Records the artifact SHA-256 for each approval.
- **Private Update Site**: A registered update site owned by a team. Attributes: name, metadata address, signing certificate, access token (secret), token parameter name, owner, created time, and position in the order. Its plugins are offered only after verification (FR-007).
- **Queue Entry**: One install, upgrade or rollback action. Attributes: plugin id, action type, resolved version, site, download address (token removed), SHA-256, who queued it, originating request, status, and timestamps.
- **Maintenance Window**: The cron-style schedule, the controller time zone, and the last and next run times.
- **Audit Record**: Event type, acting user, time, and the affected object.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On design-partner controllers, the median time from a plugin request being filed to the plugin being installed is under one business day.
- **SC-002**: On design-partner controllers, no user needs Overall/Administer to get an approved plugin installed; temporary Overall/Administer grants made only to install plugins fall to zero within one quarter of rollout.
- **SC-003**: 100% of requests, approvals, catalog changes, site changes, queued actions, installs, upgrades and rollbacks have an audit entry that names the acting user and the time.
- **SC-004**: In acceptance testing, no catalog-driven install ever installs a version with an active security warning, across all three version policies.
- **SC-005**: For 100% of source addresses that do not lead to a plugin or update site, the requester sees the HTTP status, content type and start of the response, or a timeout message, within 20 seconds.
- **SC-006**: A maintenance window with 40 queued actions completes, including the safe restart, in under 15 minutes on design-partner controllers.
- **SC-007**: Within two quarters of rollout, tickets tagged for plugin installs or custom update sites fall by at least half from the baseline of 167 in the last 12 months.
- **SC-008**: Tokens for private update sites are never visible in any user interface, audit record, log or API response, as confirmed by a review of each output in acceptance testing.

## Assumptions

- **Feature directory and branch**: The directory `specs/001-plugin-catalog/` is the feature directory, numbered sequentially per the project's Spec Kit configuration. No git branch was created because the project has no before-specify hook configured; the branch name in this document is informational only.
- **Two approvals and the requester**: Following the approved Brightline story (S4), the requester's own approval may count as one of the two. Approvals must come from two different users. If the product owner decides that requesters may not approve their own requests, this is a one-line change to FR-020 and S4 needs a third reviewer.
- **Edits and approvals (deviation from PRD)**: The PRD says approvals survive every edit. This spec keeps approvals only for justification or note edits and clears them when the plugin, version or source address changes. Otherwise a reviewer could approve one artifact and the requester could then swap in another.
- **Latest policy**: *Latest* (cross-major) exists but is disabled by default and can be enabled only by administrators. This meets Kestrel's request for it and Brightline's request for it to stay hidden. Requests never create *Latest* entries.
- **Existing entry on approval (FR-005)**: The PRD does not say what happens when the approved plugin already has an entry. This spec queues the approved version and updates a pinned version to match; other policies keep their policy.
- **Time zone of the window**: The maintenance window uses the controller's time zone. Per-window time zones are out of scope for this version (PRD open question 2).
- **Notifications**: Status is shown on the queue page and through the queue data. Email and chat notifications are out of scope for this version (PRD open question 3).
- **Batch requests**: Requesting several plugins as one bundle is out of scope for this version (PRD open question 4). Each plugin is a separate request.
- **Token handling in URLs**: Access tokens travel as a query parameter for downloads, as the PRD describes. Because the download log, queue and audit output would otherwise reveal the token, FR-011 and FR-038 require it to be removed from any displayed or logged address.
- **Preview network restriction**: Private and loopback addresses are blocked for previews by default (NFR-005), since any Overall/Read user can file a request. Administrators can allow them when a team needs an internal vendor address.
- **Artifact binding**: Source-address requests have no signed metadata, so the SHA-256 recorded at approval (FR-022) is the integrity control for them. Site-published plugins keep the existing signature and checksum checks.
- **Failure isolation**: A failed action in a window does not block others (FR-028). This is a reasonable default, not something the PRD states.
- **Cancelled actions**: Removing an entry cancels its queued actions (FR-004). Queued actions for a plugin whose entry was removed while the window was running are recorded as Cancelled.
- **Superseded requests**: When two approved requests queue different versions of one plugin before a window, the most recently approved one wins and the other is recorded as superseded. This is a reasonable default.
- **Out of scope**: Plugin uninstall by Stewards; per-folder or per-team plugins; a new plugin-signing scheme; installation without restart; JCasC support for catalog settings (it ships in the configuration-as-code plugin, not in this feature's scope).
- **Existing capabilities reused**: Update-site metadata verification, checksum verification, the Plugin Manager's previous-version backups, the warnings feed, the safe restart, and the controller's proxy configuration are reused as they work today.
- **Documentation**: The "Delegating plugin management" guide, the Steward quick-start, and the Artifactory and Nexus setup pages are delivered alongside the feature, but are not specified here.
- **Schedule**: The PRD's milestone dates are planning dates and are not requirements of this specification. The design-partner review noted in the PRD is treated as background, not verified.
