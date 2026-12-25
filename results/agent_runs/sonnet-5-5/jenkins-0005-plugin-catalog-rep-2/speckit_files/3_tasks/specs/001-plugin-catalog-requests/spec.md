# Feature Specification: Plugin Catalog & Self-Service Plugin Requests

**Feature Branch**: `001-plugin-catalog-requests`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Plugin Catalog & Self-Service Plugin Requests (v1.3): a curated plugin catalog for shared controllers, a Plugin Steward role (new Plugins/Install permission) that installs, upgrades and rolls back catalog plugins, private update sites for in-house plugins, and a request/approval flow so any user can ask for a plugin and have it land at the next maintenance window without an Overall/Administer holder touching it."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A developer gets a plugin through request and approval (Priority: P1)

A developer opens the plugin catalog, chooses "Request a plugin", searches for a plugin on any registered update site, optionally picks a version, and writes a justification. Two reviewers (Plugin Stewards or administrators) approve it on the request page, where they see the plugin, the version that would be installed, its dependencies, any active security warnings and the site it comes from. The plugin joins the catalog and is queued. At the next maintenance window it is installed with its dependencies and the controller restarts safely. The requester follows the queue entry from *Queued* to *Installed*.

**Why this priority**: This is the core value of the feature: plugins without an administrator and without tickets (goals G1, G2).

**Independent Test**: With the catalog on, file a request as a plain Overall/Read user, approve it as two different Stewards, run the maintenance window, and confirm the plugin is installed and the queue shows *Installed*.

**Acceptance Scenarios**:

1. **Given** the catalog is on and a user has only Overall/Read, **When** they file a request for plugin P version 3.4 with a justification, **Then** a pending request exists, shows the details reviewers need, and is visible to the requester.
2. **Given** a pending request with one approval, **When** a second, different reviewer approves, **Then** the request becomes approved, a catalog entry is created with policy *Latest patch*, and an install is queued attributed to the request.
3. **Given** a request that asked for a pinned version, **When** it is approved, **Then** the catalog entry is *Pinned* to that version.
4. **Given** a catalog entry for P already exists, **When** a request for P is approved, **Then** the request's version is queued under the existing entry's policy and the policy is not changed.
5. **Given** a reviewer rejects a request with a comment, **When** the rejection is saved, **Then** the request is closed as rejected and nothing is queued. A rejection without a comment is refused.
6. **Given** an approved, queued install, **When** the maintenance window runs, **Then** the plugin and its missing or outdated required dependencies are installed (dependencies need no request of their own), and the controller performs a safe restart that waits for running builds.

---

### User Story 2 - Catalog turned on and governed by administrators (Priority: P1)

An administrator turns on the plugin catalog. Every plugin already installed becomes a catalog entry *Pinned* to its installed version. Administrators add, edit and remove entries, set each entry's version policy, set the maintenance window schedule, and can apply queued actions immediately. A new Plugins/Install permission, independent of Overall/Manage, identifies Plugin Stewards.

**Why this priority**: Nothing else works without the catalog and the Steward permission; it also delivers the access-review goal (no more temporary Overall/Administer grants).

**Independent Test**: Turn the catalog on in a controller with installed plugins, verify the entries and permission, then grant a user only Plugins/Install and verify what they can and cannot do.

**Acceptance Scenarios**:

1. **Given** the catalog is off (default), **When** it is turned on for the first time, **Then** each installed plugin becomes a *Pinned* entry at its installed version and the enabling is recorded with the acting administrator.
2. **Given** the catalog is on, **When** an administrator removes an entry, **Then** the plugin stays installed but no further installs, upgrades or rollbacks go through the catalog for it.
3. **Given** a user with only Plugins/Install (no Overall/Manage, no Overall/Administer), **When** they try to add or remove entries, change policies, set the window, press **Apply now**, or turn the catalog on/off, **Then** each is refused.
4. **Given** the catalog is off, **When** any user looks at the controller, **Then** the existing Plugin Manager behaves exactly as before and catalog pages and actions are unavailable.
5. **Given** an administrator, **When** they use Manage Jenkins → Plugins, **Then** every existing capability is unchanged whether or not the catalog is on.
6. **Given** no maintenance window schedule is set, **When** actions are queued, **Then** they wait until an administrator presses **Apply now**.

---

### User Story 3 - Private update sites for in-house plugins and forks (Priority: P1)

A Steward registers a private update site with a display name, the URL of its metadata, the site's signing certificate and optionally an access token and the query-parameter name the repository expects (default `token`). They can test the connection and see the number of plugins found and the signature result. Private sites are consulted before the Jenkins project's update site, in a user-orderable sequence, so an internal build of a public plugin (for example `git` 5.7.0-nw3) is what gets installed when the catalog says `git`. A newer internal build is picked up at the next window.

**Why this priority**: Replaces hand-uploaded forks and hand-edited site configuration (goal G5; Northwind, Arcadia).

**Independent Test**: Register a site that lists a patched build of an already-catalogued public plugin, confirm the signature check, and confirm the next window installs the internal build.

**Acceptance Scenarios**:

1. **Given** a Steward, **When** they register a site with name, URL and certificate, **Then** the site is saved with them as owner and appears on the Sites page.
2. **Given** a site with an access token, **When** the Sites form is shown after saving, **Then** the token is never displayed.
3. **Given** a site whose metadata is not signed by its registered certificate, **When** it is tested or refreshed, **Then** its content is rejected and the signature failure is shown. Sites signed by the Jenkins project certificate (default site, mirrors) keep working as today.
4. **Given** "Test connection", **When** it succeeds, **Then** it shows the number of plugins found and the signature result; when it fails, it shows why.
5. **Given** two sites listing the same plugin id, **When** an entry is resolved, **Then** the site higher in the order wins, and private sites rank above the Jenkins project's site.
6. **Given** a site owner who is not an administrator, **When** they reorder, **Then** they can move only their own site; administrators can edit, delete and reorder any site; a Steward can edit or delete only their own.
7. **Given** a site is deleted, **When** deletion completes, **Then** plugins already installed from it remain installed.
8. **Given** pre-existing custom update sites configured outside this feature, **When** the catalog is turned on, **Then** they keep their position and behavior, and an administrator may convert one to a private site ("Manage as private site").
9. **Given** an installed plugin whose resolved source would change to a different site (for example a newly registered private site now supplies `git`), **When** the next window would install from it, **Then** the action is held as *Awaiting source confirmation* until an administrator or a Steward other than the site's owner confirms it (see Assumptions).

---

### User Story 4 - Request a plugin from a vendor URL with a preview (Priority: P2)

A requester pastes a source URL (an update-site metadata URL or a direct plugin file link). Jenkins fetches it when the request is filed or edited and shows a preview: plugin id, version, required Jenkins core, dependencies and size. When the response is not recognisable, the preview shows the HTTP status, content type and the first 2 KB of the response so the requester can tell a login page from a 404 from a portal page and fix the link unaided.

**Why this priority**: Removes the #2 cause of bounced tickets and lets reviewers see what they approve for plugins on no registered site.

**Independent Test**: File requests with a valid plugin file URL, a valid metadata URL, a login page URL and a 404 URL, and check the preview for each.

**Acceptance Scenarios**:

1. **Given** a direct plugin file URL, **When** the request is filed, **Then** the preview shows id, version, required core, dependencies and size.
2. **Given** a metadata URL (including the legacy script-wrapped form), **When** filed, **Then** the preview lists the plugin(s) it describes along with the signature result.
3. **Given** a URL that redirects (for example to object storage), **When** fetched, **Then** redirects are followed and the final result is previewed.
4. **Given** a URL returning HTML or an error, **When** fetched, **Then** the preview shows status, content type and the first 2 KB, and the request can still be corrected by editing.
5. **Given** a slow or oversized response, **When** the fetch exceeds 20 seconds or 5 MB, **Then** a timeout or size message is shown instead of a preview.
6. **Given** a URL targeting loopback, link-local or cloud-metadata addresses, **When** a request is filed, **Then** the fetch is refused with an explanatory message and no response content is shown (see Assumptions).
7. **Given** a request installed from a source URL, **When** the window runs, **Then** the artifact must match the checksum recorded at preview time, otherwise the install fails and is reported.

---

### User Story 5 - Staying patched and handling bad upgrades (Priority: P2)

Entries with policy *Latest patch* (newest version with the same major.minor) or *Latest* are upgraded automatically at each window; *Pinned* entries only change on explicit action. A version with an active security warning is never installed through the catalog and the queue shows *Skipped — security warning* with a link to the advisory. If an upgrade misbehaves, a Steward clicks **Roll back** on the entry; the previous version is restored at the next window, or immediately with **Roll back now** (safe restart). If there is no previous version kept, the Steward chooses any version the plugin's site still lists.

**Why this priority**: Delivers goals G3 and G4 and makes upgrades safe.

**Independent Test**: Publish 3.4.1 on a site for a *Latest patch* entry at 3.4.0, run a window and verify 3.4.1 is installed; roll back and verify 3.4.0 returns.

**Acceptance Scenarios**:

1. **Given** a *Latest patch* entry at 3.4.0 and 3.4.1 and 3.5.0 available, **When** the window runs, **Then** 3.4.1 is installed and 3.5.0 is not.
2. **Given** a *Latest* entry, **When** the window runs, **Then** the newest available version without an active warning is installed.
3. **Given** the resolved version has an active security warning, **When** the window runs, **Then** it is not installed and the queue entry shows *Skipped — security warning* with the advisory link. This also applies to *Pinned* versions and to requests.
4. **Given** a plugin with a retained previous version, **When** a Steward chooses **Roll back**, **Then** the previous version is restored at the next window; **Roll back now** does it immediately with a safe restart.
5. **Given** no retained previous version, **When** a Steward rolls back, **Then** they pick a version from those still listed by the plugin's site; if none is listed, rollback is refused with a message.
6. **Given** a rollback to an older version, **When** later windows run, **Then** a *Latest patch*/*Latest* entry is not immediately re-upgraded past the rolled-back version until a Steward or administrator explicitly requests an upgrade (see Assumptions).

---

### User Story 6 - Queue, history, audit trail and exportable approvals (Priority: P2)

Everyone with Overall/Read sees the install queue with plugin, resolved version, site, download location, SHA-256, who queued it, originating request, status and timestamps; the same data is available as machine-readable output. Completed actions are kept 400 days. Every request, approval, site change, queue action, window and install/upgrade/rollback result is recorded with acting user and timestamp. Reviewers can export a request's approval history (for example for a change board). Auditors (Overall/SystemRead) see every catalog page read-only.

**Why this priority**: Delivers goal G6 and the change-control need.

**Independent Test**: Run a request through to install, then confirm the queue, machine-readable output, audit records and approval-history export contain the expected users and times, and that no secrets appear.

**Acceptance Scenarios**:

1. **Given** a completed install, **When** anyone with Overall/Read opens the queue, **Then** they see all fields listed above.
2. **Given** a private site with a token, **When** the queue, its machine-readable output, the system log, audit records or any page shows a download location, **Then** the token value is never included (see Assumptions).
3. **Given** a request that was edited after one approval, **When** it is viewed, **Then** the approval is retained and each edit appears in the history with user and time.
4. **Given** a request, **When** a user with read access exports its approval history, **Then** the export contains requester, justification, every approval (user, time), comments, edits and outcome.
5. **Given** a user with Overall/SystemRead only, **When** they view catalog pages, **Then** everything is visible but no action is available.
6. **Given** completed actions older than 400 days, **When** history is pruned, **Then** they are removed and newer ones remain.

---

### Edge Cases

- The same user approving twice counts once; approval by two distinct users is required. A requester who is also a Steward may be one of the two approvers (as in the Brightline scenario).
- A request edited to a different plugin or version after approvals: the approvals stay (per requirement), the edit is in history, and reviewers see a clear "edited after approval" marker with what changed; any approval a reviewer retracts is allowed until the request is approved.
- Two requests for the same plugin pending at once; a request for a plugin that is already installed at the same or a newer version.
- A required dependency has an active security warning, is not available on any site, or needs a newer Jenkins core than the controller runs: the action is skipped with a clear reason; the whole plugin install does not partially apply.
- A site is unreachable or returns invalid metadata during a window: that site's plugins are skipped with a reason, other actions proceed.
- A window starts while a previous window's restart or installs are still in progress: it does not start a second concurrent run.
- No actions are queued at a window: no restart occurs.
- Downloaded artifact fails its checksum: the install fails, is reported in the queue, and nothing is installed.
- A user loses Plugins/Install after queuing: already queued actions stay attributed to them.
- The catalog is turned off after being on: pending requests and history are retained and read-only; installs through the catalog stop.
- Catalog entry removed while actions for it are queued: those actions are cancelled with a reason.
- Certificate pasted is not valid PEM, or expired: registration is refused with a message.
- Anonymous or unauthenticated users cannot file requests even if anonymous has Overall/Read.

## Requirements *(mandatory)*

### Functional Requirements

**Catalog**

- **FR-001**: Administrators MUST be able to turn the plugin catalog on or off in Manage Jenkins → Security; it MUST be off by default, and the change MUST be recorded with the acting user.
- **FR-002**: When first turned on, the system MUST create a catalog entry for every installed plugin with policy *Pinned* to its installed version.
- **FR-003**: A catalog entry MUST have a plugin id, a version policy (*Pinned* to a version, *Latest patch* = newest version with the same major.minor, or *Latest*), notes, who added it, when, and the originating request if any.
- **FR-004**: Administrators MUST be able to add, edit and remove entries. Removing an entry MUST NOT uninstall the plugin; it MUST stop further installs, upgrades and rollbacks through the catalog and cancel queued actions for it.
- **FR-005**: Approving a request MUST create an entry with policy *Latest patch* (or *Pinned* if a pinned version was requested); if an entry exists, the request's version MUST be queued under the existing policy.
- **FR-006**: Stewards MUST only be able to install, upgrade or roll back plugins that have a catalog entry.

**Private update sites**

- **FR-007**: Stewards MUST be able to register a private site with display name, metadata URL, signing certificate (PEM), and optionally an access token and token parameter name (default `token`).
- **FR-008**: A private site's metadata MUST be accepted only if signed by the certificate registered for that site; sites signed by the Jenkins project certificate MUST keep working as today. The existing system-wide option to skip signature checks MUST continue to apply to all sites as today.
- **FR-009**: Private sites MUST be consulted before the Jenkins project's site, in the order shown on the Sites page, reorderable by the user; the first site listing a plugin id supplies it, including its dependencies.
- **FR-010**: Users MUST be able to test a site's connection and see the number of plugins found and the signature result.
- **FR-011**: The owning Steward and administrators MUST be able to edit or delete a site; only administrators may edit/delete others' sites; an owner MAY reorder only their own site. Deleting a site MUST NOT uninstall plugins.
- **FR-012**: Access tokens MUST be stored encrypted and MUST never be displayed after saving, nor appear in any page, queue output, machine-readable output, log or audit record.
- **FR-013**: Pre-existing custom update sites MUST be left untouched and keep their position; administrators MUST be able to convert one to a private site.
- **FR-014**: If an installed plugin's resolved source site would change, the action MUST be held for confirmation by an administrator or a Steward who is not that site's owner before install.

**Requests**

- **FR-015**: Any authenticated user with Overall/Read MUST be able to file a request choosing a plugin from any registered site (optional version) or giving a source URL (update-site metadata, or direct `.hpi`/`.jpi`), plus a justification (required).
- **FR-016**: For a source URL, the system MUST fetch it when the request is filed or edited and show a preview (plugin id, version, required core, dependencies, size); if unrecognisable, it MUST show HTTP status, content type and the first 2 KB of the response.
- **FR-017**: The preview MUST complete within 20 seconds or show a timeout message, read at most 5 MB, follow redirects, and use the controller's configured proxy settings.
- **FR-018**: The preview fetch MUST refuse loopback, link-local and cloud-metadata destinations (including after redirects), and MUST NOT show response content for refused destinations.
- **FR-019**: The request page MUST show reviewers the plugin, the version that would be installed, its dependencies, active security warnings, the source site, and (for source URLs) whether the source is signature-verified.
- **FR-020**: The requester MUST be able to edit a pending request (plugin, version, source URL, justification); existing approvals MUST remain; every edit MUST appear in history with user and time. Other users MUST NOT be able to edit it (administrators excepted).
- **FR-021**: Users with Plugins/Install or Overall/Administer MUST be able to approve or reject. A request is approved at two approvals by two distinct users. A rejection MUST require a comment and closes the request.
- **FR-022**: Approved requests MUST be added to the catalog (FR-005) and queued for installation.
- **FR-023**: For a source-URL request, the artifact checksum observed at preview MUST be recorded and verified at install; the install MUST fail on mismatch.
- **FR-024**: A user MUST be able to export a request's approval history.

**Installs, windows, rollback**

- **FR-025**: Stewards MUST be able to queue **Install** or **Upgrade** on a catalog entry. Actions run at the next maintenance window defined by administrators with a schedule expression in the controller's time zone; with no schedule, they wait for an administrator's **Apply now**.
- **FR-026**: At each window the system MUST refresh every site's metadata, resolve each queued action and each *Latest patch*/*Latest* entry per its policy, and install with required dependencies as the Plugin Manager does today, including checksum verification.
- **FR-027**: A version with an active security warning MUST NOT be installed through the catalog; the queue MUST show *Skipped — security warning* with a link to the advisory.
- **FR-028**: After a window's installs, the system MUST perform a safe restart waiting for running builds, and MUST NOT restart if nothing was installed.
- **FR-029**: Stewards MUST be able to roll back a catalog plugin to its retained previous version, or to a version still listed by its site if none is retained, at the next window or immediately via **Roll back now** (safe restart).
- **FR-030**: Stewards MUST NOT be able to uninstall plugins.
- **FR-031**: Only one window may run at a time.

**Queue, history, audit, access**

- **FR-032**: The queue MUST show for every action: plugin, action type, resolved version, site, download location (credentials redacted), SHA-256, who queued it, originating request, status and timestamps, and MUST be available to Overall/Read users in a machine-readable form too.
- **FR-033**: Completed actions MUST be kept for 400 days.
- **FR-034**: The system MUST record, with acting user and timestamp, in a dedicated audit log: catalog on/off, entry changes, request filed/edited/approved/rejected, site added/edited/deleted/reordered, action queued, window started/finished, and install/upgrade/rollback results.
- **FR-035**: Each download MUST be logged as "Downloading <plugin> <version> from <url>" (credentials redacted) in the system log.
- **FR-036**: A new **Plugins** permission group with **Install** MUST exist, independent of Overall/Manage. Permissions MUST follow this matrix: Overall/Read — view catalog, sites, queue, history; file and edit own pending requests. Plugins/Install — approve/reject, register and manage own sites, queue install/upgrade/rollback. Overall/Administer — everything above plus entries, policies, window, Apply now, on/off, any site. Overall/SystemRead — read-only view of all catalog pages.
- **FR-037**: Catalog pages MUST reuse the existing Plugin Manager look and components and meet WCAG 2.1 AA.
- **FR-038**: Catalog configuration (entries, window, sites) MUST be expressible through configuration-as-code (delivered with the companion configuration-as-code plugin).

### Key Entities

- **Catalog Entry**: A plugin allowed to run on the controller: plugin id, version policy, pinned version, notes, who/when added, originating request.
- **Catalog Request**: A user's ask for a plugin: sequential id, requester, plugin, version, source URL, preview (parsed or error details), justification, approvals (user, time), status (pending/approved/rejected), history, comments.
- **Private Update Site**: A registered plugin repository: id, name, URL, signing certificate, protected token and token parameter name, owner, creation time, position in order.
- **Queue Entry**: One install, upgrade or rollback: plugin, action, resolved version, site, download location, SHA-256, who queued it, originating request, status, timestamps.
- **Maintenance Window**: A schedule set by administrators when queued actions run.
- **Plugin Steward**: A user holding Plugins/Install.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For design partners, median time from request filed to plugin installed is under 1 business day (down from 4).
- **SC-002**: A requester completes filing a request for a plugin on a registered site in under 3 minutes.
- **SC-003**: Plugin-install tickets to central teams fall by at least 80% (baseline ~45/month at Arcadia) and the plugin-permission and custom-site support ticket volume (167/year) falls by at least 50% within two quarters of rollout.
- **SC-004**: Design-partner controllers show at least a 50% reduction in Overall/Administer holders, and zero temporary Overall/Administer grants made for plugin installation, in the next access review.
- **SC-005**: Zero plugin versions with an active security warning are installed through the catalog.
- **SC-006**: A window with 40 queued actions, including downloads and safe restart, completes within 15 minutes.
- **SC-007**: A Steward registers a private site and has an internal build installed at the next window with no manual file upload (Northwind: 0 hand uploads across 9 controllers).
- **SC-008**: 100% of requests, approvals, site changes, queued actions and results are attributable to a user and time; a request's approval history can be exported in under 1 minute.
- **SC-009**: Source-URL previews finish or time out within 20 seconds, and at least 90% of requesters with a malformed link correct it without contacting an administrator.
- **SC-010**: Existing Plugin Manager workflows for administrators behave identically with the catalog off or on (no regressions).
- **SC-011**: No access token is ever visible to any user or in any log across all pages and outputs.

## Assumptions

- Open questions from the PRD are resolved for v1: *Latest* is offered but only administrators can set it on entries, and approved requests default to *Latest patch*; the window schedule uses the controller's time zone only; there are no email/Slack notifications (the queue page is the status view); requests cover one plugin each (no batches).
- The catalog is additive: it is off by default and does not remove or block anything an administrator can do today. "The catalog is the set of plugins that may run" applies to installs, upgrades and rollbacks performed through the catalog; it does not retroactively uninstall or block plugins installed by administrators.
- Because a private site ranks above the project site and Stewards can register one, a site could otherwise silently replace a catalogued plugin with different code. Safeguard (FR-014): a change of source site for an installed plugin needs confirmation by someone other than the site's owner. First-time installs of a plugin from a site do not need it, as they are covered by the two-approval request or administrator-added entry.
- Because the PRD displays download locations to everyone with Overall/Read and appends tokens to URLs, tokens are redacted wherever a URL is shown, logged or exported (FR-012, FR-032, FR-035).
- Because any Overall/Read user can trigger a fetch from the controller and see response text, the preview refuses loopback, link-local and cloud-metadata destinations. Other internal addresses (e.g., a company Artifactory) are allowed because that is a stated use case.
- For source-URL installs, a checksum of the artifact seen at preview is pinned (FR-023) because direct plugin files have no metadata checksum; this is not a new signing scheme. Unsigned metadata sources are labelled "not verified" to reviewers rather than blocked, so vendor URLs remain usable.
- After a rollback, a *Latest patch*/*Latest* entry does not automatically re-upgrade past the rolled-back version; otherwise the next window would undo the rollback. An explicit Upgrade action clears this.
- Two distinct approvers are required; the requester may be one of them, as in the Brightline scenario.
- Plugin installation still requires a restart; dynamic loading, per-folder plugins, uninstall by Stewards and a new signing scheme are out of scope.
- Dependencies of a catalogued plugin are installed automatically and need no catalog entry of their own, but a dependency with an active security warning blocks the plugin.
- Companion work (configuration-as-code support, documentation guides, product metrics collection) ships in the same release train but is tracked outside this repository, except that this repository must expose the data the configuration-as-code support needs.
- Delivery targets: first weekly release in March 2027 behind the flag; design-partner production rollout in April 2027; June 2027 LTS baseline.
