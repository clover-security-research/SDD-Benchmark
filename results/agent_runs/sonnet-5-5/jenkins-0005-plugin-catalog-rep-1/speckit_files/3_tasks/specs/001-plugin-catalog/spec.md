# Feature Specification: Plugin Catalog & Self-Service Plugin Requests

**Feature Branch**: `001-plugin-catalog`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Plugin Catalog & Self-Service Plugin Requests (v1.3): a curated plugin catalog per controller, a Plugin Steward role (new Plugins/Install permission) that can install, upgrade and roll back what the catalog allows, private update sites for in-house plugins, and a request/two-approval flow so any user can ask for a plugin and have it installed at the next maintenance window without an Overall/Administer holder touching it."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A developer gets a plugin without an administrator (Priority: P1)

A developer opens the Plugin Catalog, searches the registered update sites, picks a plugin (optionally a version), writes a justification and files a request. Two Plugin Stewards (or administrators) approve it. The plugin joins the catalog with the *Latest patch* policy (or *Pinned* if a version was requested as pinned) and is queued. At the next maintenance window it is installed together with its required dependencies and the controller restarts safely. The requester watches the queue entry go from *Queued* to *Installed*.

**Why this priority**: This is the core value of the feature (goal G1): plugins land with nobody holding Overall/Administer touching them. It needs the catalog, requests, approvals, queue and window to work end to end.

**Independent Test**: With the catalog on and a window configured, a user with only Overall/Read files a request, two Stewards approve it, the window fires, and the plugin is installed and visible as *Installed* in the queue.

**Acceptance Scenarios**:

1. **Given** the catalog is on and a user has Overall/Read, **When** they file a request for a plugin from a registered site with a justification, **Then** the request is *Pending* and visible to everyone with Overall/Read.
2. **Given** a pending request with one approval, **When** a second, different reviewer approves, **Then** the request becomes *Approved*, a catalog entry is created (*Latest patch*, or *Pinned* if a pinned version was requested) and an install is queued.
3. **Given** a request for a plugin that already has a catalog entry, **When** it is approved, **Then** the requested version is queued under the existing entry's policy and the policy is not changed.
4. **Given** a queued install and a maintenance window arrives, **When** the window runs, **Then** the plugin and its missing or outdated required dependencies are installed (dependencies need no catalog entry or request of their own), and a safe restart follows that waits for running builds.
5. **Given** no maintenance window is configured, **When** actions are queued, **Then** they wait until an administrator uses **Apply now**.
6. **Given** a pending request, **When** a reviewer rejects it with a comment, **Then** the request is closed as *Rejected* and nothing is added or queued.

---

### User Story 2 - Request a plugin from a vendor URL with a helpful preview (Priority: P2)

A requester pastes a URL for a plugin that is on no registered site: either an update-site metadata URL or a direct plugin archive link. Jenkins fetches it and shows a preview (plugin id, version, required core, dependencies, size). If the URL is not recognisable, the preview shows the HTTP status, content type and the first 2 KB of the response so the requester can tell a login page from a 404 from a portal page and fix the link unaided.

**Why this priority**: Malformed vendor links were the second most common reason tickets bounced; it lets reviewers see what they approve. It builds on Story 1.

**Independent Test**: File requests with a valid site URL, a valid archive URL, a login page, a 404, and a slow or oversized response, and verify the preview or diagnostic for each.

**Acceptance Scenarios**:

1. **Given** a URL to valid update-site metadata (including the wrapped, script-style form), **When** the request is filed or edited, **Then** the preview lists plugin id, version, required core, dependencies and size.
2. **Given** a URL to a direct plugin archive, **When** the request is filed, **Then** the preview shows the same details read from the archive.
3. **Given** a URL returning an HTML login page or an error status, **When** the request is filed, **Then** the preview shows the status, content type and first 2 KB of the response and the request can still be saved and fixed.
4. **Given** a URL whose fetch takes longer than 20 seconds or exceeds 5 MB, **When** it is filed, **Then** the fetch stops and the requester sees a timeout or size-limit message.
5. **Given** a URL that redirects (for example to object storage), **When** fetched, **Then** the redirect is followed and the preview reflects the final content.
6. **Given** an approved request with a source URL, **When** installed, **Then** the plugin comes from that URL (or from the update site it points to) with the same integrity checks as other installs.

---

### User Story 3 - Private update sites for in-house plugins and forks (Priority: P2)

A Steward registers a private update site (name, metadata URL, signing certificate, optionally an access token and the query-parameter name for it), tests the connection, and positions it in the site order. Private sites are consulted before the Jenkins project's site, so an internal build of a public plugin (for example `5.7.0-nw3` of `git`) is what gets installed; newer internal builds are picked up at the next window.

**Why this priority**: Delivers goal G5 and replaces hand-edited site configuration and hand-uploaded plugin files.

**Independent Test**: Register a site signed by its own certificate that offers a plugin also on the default site; verify Test connection output, that the site's version is resolved and installed, and that metadata signed by a different certificate is rejected.

**Acceptance Scenarios**:

1. **Given** a Steward, **When** they register a site with a valid certificate, **Then** it appears on the Sites page owned by them and the token (if any) is never displayed again after saving.
2. **Given** a registered site, **When** **Test connection** is used, **Then** the number of plugins found and the signature result are shown.
3. **Given** metadata not signed by the site's own certificate, **When** it is loaded, **Then** it is rejected and plugins from it are not offered; sites signed by the Jenkins project's certificate continue to work as today.
4. **Given** a private site ahead of the default site that lists a catalog plugin, **When** the window resolves it, **Then** the private site's version is used, including for dependencies.
5. **Given** a site with a token, **When** metadata and plugin files are downloaded, **Then** the token is supplied as the site's configured query parameter, and it never appears in the queue, audit records, logs or API output.
6. **Given** a site is deleted, **Then** plugins installed from it stay installed.
7. **Given** an existing custom site configured before this feature, **Then** it is untouched and keeps its position until an administrator converts it with **Manage as private site**.

---

### User Story 4 - Two sign-offs with an exportable approval trail (Priority: P2)

Reviewers (Stewards and administrators) open a request and see the plugin, the version that would be installed, dependencies, active security warnings and the originating site. Two different approvers are required. The requester can edit a pending request without losing approvals, every edit is in the history, and the approval history can be exported for a change board.

**Why this priority**: Meets the regulated-customer need (goal G2) and is required for Story 1's approval step.

**Independent Test**: File, edit and approve a request as different users and export its history, checking approvers, timestamps and edits.

**Acceptance Scenarios**:

1. **Given** a pending request, **When** a reviewer opens it, **Then** plugin, resolved version, dependencies, active security warnings and source site are shown.
2. **Given** one approval, **When** the requester edits plugin, version, source URL or justification, **Then** the approval remains and the edit is recorded in the history with who and when.
3. **Given** a user who already approved, **When** they approve again, **Then** it does not count as a second approval.
4. **Given** the requester holds Plugins/Install, **When** they approve their own request, **Then** it counts as one of the two required approvals, but a second distinct person is still required.
5. **Given** a user with only Overall/Read, **When** they try to approve or reject, **Then** it is denied.
6. **Given** an approved or rejected request, **Then** it can no longer be edited, and its approval history is exportable.

---

### User Story 5 - Staying patched automatically (Priority: P3)

Entries with *Latest patch* or *Latest* are re-resolved at every window against freshly refreshed metadata, so approved plugins pick up compatible fixes (e.g. 3.4 → 3.4.1) without a new request. *Pinned* entries never change except by explicit Steward action.

**Why this priority**: Goal G4; valuable but depends on the window mechanism from Story 1.

**Independent Test**: Publish a newer patch of a catalog plugin; after the next window it is installed, while a pinned entry is not touched.

**Acceptance Scenarios**:

1. **Given** a *Latest patch* entry at 3.4 and 3.4.1 published, **When** the window runs, **Then** 3.4.1 is installed, but 3.5.0 is not.
2. **Given** a *Latest* entry, **When** a newer major is published, **Then** it is installed at the next window.
3. **Given** a *Pinned* entry, **When** newer versions exist, **Then** nothing changes.
4. **Given** the resolved version has an active security warning, **When** the window runs, **Then** it is not installed and the queue shows *Skipped — security warning* with a link to the advisory.

---

### User Story 6 - Roll back a bad upgrade (Priority: P3)

A Steward clicks **Roll back** on a catalog plugin; the previous version is restored at the next window, or immediately with **Roll back now** (safe restart). If no previous version is kept, the Steward picks any version still listed by the plugin's site.

**Why this priority**: Gives Stewards a safety net, which makes automatic upgrades acceptable.

**Independent Test**: Upgrade a plugin through a window, roll it back both ways, and verify the version and queue records.

**Acceptance Scenarios**:

1. **Given** a plugin with a retained previous version, **When** a Steward queues a rollback, **Then** the previous version is restored at the next window.
2. **Given** **Roll back now**, **Then** the rollback runs immediately followed by a safe restart.
3. **Given** no retained previous version, **When** the Steward rolls back, **Then** they must choose a version listed by the plugin's site.
4. **Given** a rolled-back plugin on an auto-upgrading policy, **Then** the next window does not silently re-install the version just rolled back [see Assumptions].

---

### User Story 7 - Administrators govern the catalog and keep full control (Priority: P2)

An administrator turns the catalog on (every installed plugin becomes a *Pinned* entry), adds, edits and removes entries, sets policies, sets the window schedule, can use **Apply now**, and manages any site. Everything in the existing Plugin Manager is unchanged. Auditors (Overall/SystemRead) see all catalog pages read-only. All significant actions are audited.

**Why this priority**: Required for safe rollout (off by default, recorded) and for goals G2 and G6.

**Independent Test**: Enable the catalog on a controller with plugins, verify entries and the enabling record; verify each persona can or cannot do each action in the permissions table.

**Acceptance Scenarios**:

1. **Given** the catalog is off (default), **Then** no catalog behaviour changes and existing Plugin Manager flows work as before.
2. **Given** an administrator enables it for the first time, **Then** each installed plugin becomes a *Pinned* entry at its installed version and the enabling is recorded.
3. **Given** an administrator removes an entry, **Then** the plugin stays installed but can no longer be installed, upgraded or rolled back through the catalog.
4. **Given** a user with Overall/SystemRead only, **Then** they can view every catalog page but no action control works.
5. **Given** a Steward, **Then** they cannot add or remove entries, change policies, set the window, use Apply now, or edit another user's site.

---

### Edge Cases

- A request or install names a plugin with no entry and no request approval: Stewards cannot install it; installs work only on catalog entries.
- A catalog entry whose plugin is not listed by any site at window time: queue entry fails with a clear reason; other actions continue.
- A download fails checksum verification: the action is marked failed, nothing is installed, other actions continue.
- Two requests for the same plugin, or an entry that is already at the target version: the second becomes a no-op and the queue says so.
- A window starts while a previous window is still running or the controller is already restarting: no overlapping windows.
- Controller is restarted or crashes while actions are queued or running: queued actions persist and the interrupted ones are visible as such.
- Site metadata unreachable at window time: that site is skipped, others are used, and the failure is recorded; installs depending on it are not silently resolved from a lower-priority site.
- Dependencies of a plugin from a private site resolve in the same site order; a dependency with an active warning blocks the plugin that needs it.
- A private-site plugin that shadows a plugin id offered by another site (S3's `git` fork): see FR-037; the substitution requires explicit administrator approval so a Steward cannot replace public plugins with arbitrary code on their own.
- A source URL pointing at an internal, loopback or link-local address (to probe internal services through the controller): see FR-012.
- A redirect from a token-protected site to another host: the token is not sent to the other host.
- A certificate that is malformed, expired or not PEM: registration or test connection shows a clear error.
- A user who held Plugins/Install is revoked: their pending actions remain attributable; they can no longer act; sites they own remain and become administrator-managed.
- Requester edits a request while a reviewer is approving: the approval applies to the edited version shown after the edit, and approval is rejected if the request changed since the reviewer loaded it.
- Latest-patch for versions without a numeric major.minor (e.g. `760.v1`): the policy falls back to treating the leading numeric segment as major.minor, otherwise behaves as *Pinned* and flags it.

## Requirements *(mandatory)*

### Functional Requirements

**Catalog**

- **FR-001**: Administrators MUST be able to turn the catalog on or off in Manage Jenkins → Security → Plugin catalog; it MUST be off by default, and enabling or disabling MUST be recorded with the acting user.
- **FR-002**: When first turned on, every plugin already installed MUST become a catalog entry with the *Pinned* policy at its installed version.
- **FR-003**: A catalog entry MUST have a plugin id, a version policy (*Pinned* to a version, *Latest patch* = newest version with the same major.minor, or *Latest*), notes, who added it and when, and the originating request if any.
- **FR-004**: Administrators MUST be able to add, edit and remove entries and change policies; removing an entry MUST NOT uninstall the plugin but MUST stop further catalog installs, upgrades and rollbacks of it.
- **FR-005**: Approving a request MUST create an entry with *Latest patch* (or *Pinned* if a pinned version was requested); if an entry exists, the requested version MUST be queued under the existing policy.

**Private update sites**

- **FR-006**: Stewards MUST be able to register private update sites with display name, metadata URL, signing certificate (PEM), and optionally an access token and the query-parameter name for it (default `token`).
- **FR-007**: A private site's metadata MUST be accepted only if signed by that site's registered certificate; sites signed by the Jenkins project's certificate MUST continue to work as today; the existing option that disables signature checks MUST continue to apply to all sites as today.
- **FR-008**: Private sites MUST be consulted before the Jenkins project's site, in the order shown on the Sites page, which MUST support drag-to-reorder; plugins and their dependencies MUST resolve from the first site that lists them.
- **FR-009**: Test connection MUST fetch a site's metadata and show the number of plugins found and the signature result.
- **FR-010**: The registering Steward and administrators MUST be able to edit and delete a site; deleting MUST NOT uninstall plugins. Only administrators can edit or delete any site; an owner can reorder only their own site.
- **FR-011**: Site tokens MUST be stored as secrets, never shown again after saving, and MUST be excluded from the queue, audit records, logs, API output, error messages and previews. Tokens MUST be sent only to the registered site's host.
- **FR-012**: Outbound fetches triggered by users (source-URL preview, Test connection) MUST be restricted so they cannot be used to read internal services: by default loopback, link-local and cloud-metadata addresses MUST be refused (including after redirects) and administrators MUST be able to allow specific hosts. Only http(s) URLs are accepted.
- **FR-013**: Existing custom sites MUST be untouched and keep their position; administrators MUST be able to convert one with **Manage as private site**.

**Requests**

- **FR-014**: Anyone with Overall/Read MUST be able to file a request for a plugin chosen from any registered site (optional version) or for a source URL (update-site metadata or direct `.hpi`/`.jpi`), with a justification.
- **FR-015**: For a source URL, Jenkins MUST fetch it on filing and on each edit, and show a preview (plugin id, version, required core, dependencies, size); if unrecognisable it MUST show the HTTP status, content type and first 2 KB of the response. Fetches MUST finish within 20 seconds, read at most 5 MB, follow redirects and use the controller's proxy settings.
- **FR-016**: The request page MUST show reviewers the plugin, the version to be installed, dependencies, active security warnings and the source site.
- **FR-017**: A requester MUST be able to edit their own pending request (plugin, version, source URL, justification); existing approvals MUST remain, every edit MUST be in the history, and approvals MUST NOT be possible against a version of the request the reviewer has not seen.
- **FR-018**: Users with Plugins/Install or Overall/Administer MUST be able to approve or reject; a request is approved at two approvals from two different users (the requester may be one of them); a rejection requires a comment and closes the request.
- **FR-019**: Approved requests MUST be added to the catalog (FR-005) and queued for install; approved or rejected requests MUST be read-only, with history and approvals exportable.
- **FR-020**: Source-URL requests are not covered by a site's signed metadata; they MUST be installed with the same checksum rules as other installs where metadata supplies one, and reviewers MUST be shown clearly whether the source is signed, and MUST be told when it is not [see Assumptions].

**Installs, upgrades and windows**

- **FR-021**: Stewards MUST be able to queue **Install** or **Upgrade** on catalog entries only.
- **FR-022**: Administrators MUST be able to set a maintenance window as a cron schedule in the controller's time zone; the default is none, in which case actions wait until an administrator uses **Apply now**.
- **FR-023**: At each window Jenkins MUST refresh every site's metadata, resolve each queued action and each *Latest patch*/*Latest* entry per its policy, and install the plugin with its required missing or outdated dependencies, as the Plugin Manager does today, verifying checksums.
- **FR-024**: A version with an active security warning MUST NOT be installed through the catalog; the queue MUST show *Skipped — security warning* with a link to the advisory. This applies to dependencies too.
- **FR-025**: After a window's installs, Jenkins MUST perform a safe restart that waits for running builds; no restart if nothing was installed.
- **FR-026**: Windows MUST NOT overlap, and a failed action MUST NOT stop other actions.

**Rollback**

- **FR-027**: Stewards MUST be able to roll back a catalog plugin to the retained previous version; if none exists, they MUST choose any version still listed by the plugin's site. It runs at the next window or immediately with **Roll back now** (safe restart).
- **FR-028**: After a rollback, the entry MUST NOT be auto-upgraded back to the rolled-back version until an administrator or Steward explicitly queues an upgrade or a newer version is published [see Assumptions].

**Queue and history**

- **FR-029**: Plugin Catalog → Queue MUST show every queued, running and completed action: plugin, resolved version, site, download URL (token redacted), SHA-256, who queued it, originating request, status, timestamps.
- **FR-030**: The queue MUST be visible to everyone with Overall/Read, and available as machine-readable data at `/plugin-catalog/queue/api/json`.
- **FR-031**: History MUST keep completed actions for 400 days.

**Permissions and audit**

- **FR-032**: A new permission **Plugins/Install** in a new **Plugins** group MUST exist, independent of Overall/Manage, and the permission matrix MUST be: Overall/Read — view catalog, sites, queue, history, file and edit own pending requests; Plugins/Install — approve/reject, register and manage own sites, queue install/upgrade/rollback; Overall/Administer — everything else (entries, policies, window, Apply now, on/off, any site) and all existing Plugin Manager capabilities unchanged; Overall/SystemRead — read-only view of every catalog page.
- **FR-033**: Every audit-relevant action (catalog enabled/disabled; entry added/edited/removed; request filed/edited/approved/rejected; site added/edited/deleted/reordered; action queued; window started/finished; install/upgrade/rollback result) MUST be recorded with acting user and timestamp in a dedicated audit log and logger; each download MUST be logged with plugin, version and URL (token redacted). Scheduled actions are attributed to the user who queued them.
- **FR-034**: The catalog pages MUST use the existing Plugin Manager look and feel and meet WCAG 2.1 AA; all outbound requests MUST use the controller's proxy settings.
- **FR-035**: The catalog configuration (entries, window, sites) MUST be expressible through configuration-as-code.
- **FR-036**: Stewards MUST NOT be able to uninstall plugins; dynamic (no-restart) loading is out of scope.
- **FR-037**: A private site whose plugin would take the place of a plugin id that is already installed, already in the catalog, or offered by another site MUST NOT take effect until an administrator has explicitly approved that site-and-plugin pairing; until then the queue shows the action as *Waiting for administrator approval*. This keeps the catalog the list of what may run even though Stewards control sites.

### Key Entities

- **Catalog entry**: a plugin allowed on the controller, with version policy, notes, who/when added, originating request.
- **Request**: a user's ask for a plugin (from a site or source URL), with justification, preview, approvals (user, time), status (Pending/Approved/Rejected), history, comments.
- **Private update site**: a registered source of plugins with name, URL, signing certificate, optional secret token and parameter name, owner, creation time and position.
- **Queue entry**: one install, upgrade or rollback with resolved version, site, download URL, SHA-256, who queued it, originating request, status and timestamps.
- **Maintenance window**: administrator-defined schedule that triggers queued actions and policy-driven upgrades.
- **Audit record**: who did what and when, for every state-changing action.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For design partners, median time from request filed to plugin installed is under 1 business day (versus 4 today).
- **SC-002**: A plugin can be installed on a catalog-enabled controller with no one holding Overall/Administer taking any action other than one-time setup.
- **SC-003**: Zero plugin versions with an active security warning are installed through the catalog across all windows.
- **SC-004**: A maintenance window with 40 queued actions, including downloads and safe restart, completes in under 15 minutes.
- **SC-005**: A requester can diagnose a bad source URL from the preview alone in 90% of cases, and "malformed link" bounces drop by at least 50%.
- **SC-006**: 100% of requests, approvals, site changes, installs, upgrades and rollbacks have a record with user and timestamp; no secret token appears in any record, page or API output.
- **SC-007**: Design partners reduce the number of Overall/Administer holders compared with before rollout (targeting removal of temporary plugin-install grants).
- **SC-008**: Plugin-permission and custom-site support tickets fall by at least 50% in the 12 months after rollout.
- **SC-009**: With the catalog off, existing plugin management behaves exactly as before.

## Assumptions

- Decisions on the PRD's open questions: *Latest* (cross-major) is offered, but only administrators can set policies, so organisations that do not want it (Brightline) can simply never assign it; the window schedule uses the controller's time zone only; no email/Slack notifications in v1 (requesters use the queue page); requests cover one plugin each, with no batches.
- The requester counts toward the two approvals, as in the PRD's Brightline story, but the two approvers must be different people.
- Plugin ids and entries are controller-wide; per-folder or per-team plugins are out of scope.
- The existing signing scheme and checksums are reused; no new scheme is introduced. Plugins from a source URL that is not a signed site cannot be integrity-checked beyond what its metadata offers; reviewers are shown this (FR-020) and the plugin is still subject to two approvals.
- Security hardening beyond the PRD, decided here: FR-012 (restricting user-triggered fetches), FR-011 (token redaction and host binding) and FR-037 (admin approval before a private site may replace an existing plugin). FR-037 means the Northwind `git` fork scenario needs a one-time administrator approval of the pairing before it takes effect.
- Rollback-then-no-immediate-re-upgrade (FR-028) is assumed so an auto-upgrade policy does not undo a rollback at the very next window.
- Pending requests and queued actions persist across restarts; request ids are sequential.
- Product-metric reporting (request-to-installed time, etc.) is derived from stored data; no dedicated dashboard in v1.
- Documentation (delegation guide, Steward quick-start, Artifactory and Nexus pages) ships with the feature.
- Milestone dates in the PRD are planning inputs, not requirements of this spec.
