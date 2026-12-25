# Feature Specification: Plugin Catalog & Self-Service Plugin Requests

**Feature Branch**: `001-plugin-catalog`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Plugin Catalog & Self-Service Plugin Requests (PRD v1.3): a curated plugin catalog for shared controllers, a Plugin Steward role (new Plugins/Install permission) that can install, upgrade and roll back what the catalog allows, private update sites for in-house plugins, and a request flow with two-reviewer approval so any user can ask for a plugin and have it land at the next maintenance window without involving an Overall/Administer holder."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A developer requests a plugin and watches it land (Priority: P1)

A developer with only read access opens the plugin catalog, files a request for a plugin from a registered update site (optionally naming a version) with a justification, and two Plugin Stewards approve it. The plugin is added to the catalog and queued. At the next maintenance window the controller installs it (with any required dependencies) and restarts safely. The developer follows the queue entry from *Queued* to *Installed* without involving an administrator.

**Why this priority**: This is the core value of the feature (goal G1): getting a plugin onto a shared controller without anyone holding Overall/Administer touching it. It exercises the catalog, the request flow, the two-approval rule, the queue and the maintenance window end to end.

**Independent Test**: With the catalog on and a maintenance window set, file a request as a read-only user, approve it with two different Stewards, run the window, and confirm the plugin is installed, the catalog lists it, and the queue shows the full status trail.

**Acceptance Scenarios**:

1. **Given** the catalog is on and a user has only Overall/Read, **When** they file a request for `pipeline-graph-view` version 3.4 with a justification, **Then** a pending request exists, attributed to that user, visible to them and to reviewers.
2. **Given** a pending request with one approval, **When** a second, different Steward approves, **Then** the request becomes *Approved*, a catalog entry with policy *Latest patch* exists for the plugin, and a queue entry in *Queued* status exists referencing the request.
3. **Given** a queued install and a maintenance window that arrives, **When** the window runs, **Then** the plugin and its required dependencies are installed, the queue entry moves to *Installed*, and the controller performs a safe restart.
4. **Given** a request with only one approval, **When** time passes, **Then** the plugin is not added to the catalog and nothing is queued.
5. **Given** a pending request, **When** a reviewer rejects it with a comment, **Then** the request is closed as *Rejected*, nothing is added to the catalog, and the comment is visible to the requester.

---

### User Story 2 - Administrator turns the catalog on and controls policy and windows (Priority: P1)

An administrator turns the catalog on. Every plugin already installed becomes a catalog entry *Pinned* to its installed version, so nothing changes until someone acts. The administrator adds, edits and removes entries, sets each entry's version policy, sets the maintenance-window schedule, and can run the queue immediately with **Apply now**.

**Why this priority**: Nothing else works until the catalog exists, and the administrator-only controls (policy, window, on/off) are what make delegation safe.

**Independent Test**: Turn the catalog on in a controller with plugins installed and confirm one *Pinned* entry per installed plugin; add, edit and remove an entry; set a schedule; click **Apply now** with a queued action.

**Acceptance Scenarios**:

1. **Given** the catalog is off and plugins A, B, C are installed, **When** an administrator turns it on for the first time, **Then** entries for A, B and C exist, each *Pinned* to its installed version, and the enabling is recorded in the audit trail with the administrator's name.
2. **Given** the catalog is on, **When** an administrator removes an entry, **Then** the plugin stays installed but no further installs, upgrades or rollbacks for it are possible through the catalog.
3. **Given** no maintenance window schedule is set, **When** a Steward queues an install, **Then** it stays *Queued* until an administrator clicks **Apply now**.
4. **Given** the catalog is off, **When** any user visits the catalog area, **Then** no catalog actions (requests, queueing, site registration) are available and existing Plugin Manager behavior is unchanged.
5. **Given** a user with Plugins/Install but not Overall/Administer, **When** they try to add or remove an entry, change a policy, set the window, click **Apply now**, or switch the catalog on/off, **Then** the action is refused.

---

### User Story 3 - Stewards manage private update sites for in-house plugins and forks (Priority: P2)

A Steward registers a private update site (name, metadata URL, the site's signing certificate, and optionally an access token with the query-parameter name the repository expects). Private sites are consulted before the Jenkins project's update site, in the order shown on the Sites page, so an internal build of a public plugin (for example `git` `5.7.0-nw3`) is what the catalog installs. The Steward can **Test connection**, reorder their own site, and edit or delete it.

**Why this priority**: Enables goal G5 and removes the by-hand `.hpi` uploads and hand-edited update-site files that design partners rely on today. It depends on the catalog but is independently testable.

**Independent Test**: Register a site whose metadata is signed by the supplied certificate and lists a newer build of an already-cataloged plugin; confirm Test connection shows plugin count and a valid signature, and that the next window installs the private build instead of the public one.

**Acceptance Scenarios**:

1. **Given** a Steward, **When** they register a site with a valid certificate and token, **Then** the site appears on the Sites page owned by them, and the token is never displayed again.
2. **Given** a registered site, **When** the Steward clicks **Test connection**, **Then** they see the number of plugins found and whether the metadata signature validated against that site's certificate.
3. **Given** a site whose metadata is not signed by its registered certificate, **When** a refresh happens, **Then** the site's plugins are not offered and the failure is visible on the Sites page.
4. **Given** a private site listing `git` 5.7.0-nw3 ahead of the default site listing a lower version, **When** the catalog entry for `git` is resolved, **Then** the version from the private site is chosen and the queue entry shows that site and the exact download location.
5. **Given** two private sites, **When** a Steward drags their own site above another Steward's, **Then** the order changes and is recorded; **When** they try to move or edit someone else's site, **Then** it is refused unless they are an administrator.
6. **Given** a site with a token, **When** a plugin is downloaded from it, **Then** the repository receives the token, but the token does not appear in the queue, queue API output, logs, audit trail or error messages.
7. **Given** a site is deleted, **Then** plugins already installed from it remain installed.

---

### User Story 4 - Requester supplies a source URL and gets a useful preview (Priority: P2)

A requester needs a plugin that is on no registered site. They paste a vendor URL (an update-site metadata file or a direct plugin archive link). Jenkins fetches it when the request is filed or edited and shows the plugin id, version, required Jenkins core, dependencies and size. If the URL does not return something recognizable, the preview shows the HTTP status, content type and the first 2 KB of the response, so the requester can tell a login page from a 404 from a portal landing page and fix the link unaided.

**Why this priority**: Malformed vendor links are a leading reason requests bounce back; this also gives reviewers what they need to judge the request. It extends User Story 1.

**Independent Test**: File requests with (a) a valid metadata URL, (b) a valid direct archive URL, (c) a 404, (d) an HTML login page, and confirm each preview.

**Acceptance Scenarios**:

1. **Given** a URL to a valid update-site metadata file (including the wrapped legacy form), **When** the request is filed, **Then** the preview lists the plugin(s) it describes with version, required core, dependencies and size.
2. **Given** a direct plugin archive URL that redirects to object storage, **When** the request is filed, **Then** the redirect is followed and the preview shows the plugin id, version, required core and dependencies read from the archive.
3. **Given** a URL returning a 404 or an HTML page, **When** the request is filed, **Then** the preview shows status, content type and the first 2 KB of the response as plain text, and the request can still be edited.
4. **Given** a server that does not respond within 20 seconds, **Then** the preview shows a timeout message.
5. **Given** a response larger than 5 MB, **Then** no more than 5 MB is read and the preview says what could not be determined.
6. **Given** a request is edited to change its URL, **Then** a new preview replaces the old one and the change is in the request's history.

---

### User Story 5 - Two sign-offs with an exportable approval trail (Priority: P2)

Reviewers (Stewards or administrators) open a request page, see the plugin, the version that would be installed, its dependencies, any active security warnings and the originating site, and approve or reject. A request needs two approvals from different people. The requester can fix their request while it is pending without losing legitimate approvals. The complete approval history (who, when, edits, comments) can be exported for a change board.

**Why this priority**: Satisfies the change-control need (Brightline) and the "approved by two reviewers" guarantee of goal G2.

**Independent Test**: File a request, have one Steward approve, edit the justification (approval stays), then edit the plugin or version (approval is cleared), then collect two approvals and export the history.

**Acceptance Scenarios**:

1. **Given** a pending request, **When** one user attempts to approve it twice, **Then** only one approval counts.
2. **Given** a request with one approval, **When** the requester edits only the justification, **Then** the approval remains and the edit is in the history.
3. **Given** a request with approvals, **When** the requester changes the plugin, version or source URL, **Then** existing approvals are withdrawn, the history says so, and reviewers must approve again.
4. **Given** a request with a security warning on the proposed version, **Then** reviewers see the warning on the request page before approving.
5. **Given** an approved or rejected request, **Then** it can no longer be edited, approved or rejected.
6. **Given** any request, **When** an authorized viewer requests the export, **Then** they receive requester, plugin, version, source, justification, each approval with user and time, all edits, comments and final status.

---

### User Story 6 - Plugins stay patched automatically within policy (Priority: P3)

For catalog entries with policy *Latest patch* (newest version with the same major.minor) or *Latest*, each maintenance window refreshes all update-site metadata and installs the newest version the policy permits, without a new request. *Pinned* entries never move.

**Why this priority**: Goal G4. Valuable but depends on stories 1–3.

**Independent Test**: With an entry at `3.4.0` under *Latest patch* and `3.4.1` plus `3.5.0` published, run a window and confirm `3.4.1` is installed and `3.5.0` is not.

**Acceptance Scenarios**:

1. **Given** *Latest patch* at 3.4.0 and 3.4.1 published, **When** the window runs, **Then** 3.4.1 is installed, no request is needed, and the queue shows who/what triggered it (the policy).
2. **Given** only 3.5.0 is newer, **Then** nothing changes for a *Latest patch* entry.
3. **Given** a *Pinned* entry, **Then** the window never changes its version.
4. **Given** the newest permitted version has an active security warning, **Then** it is not installed and the queue entry reads *Skipped — security warning* with a link to the advisory.
5. **Given** the newest permitted version requires a newer Jenkins core than the controller runs, **Then** it is skipped with that reason.

---

### User Story 7 - Roll back a bad upgrade (Priority: P3)

A Steward rolls back a catalog plugin. The previous version kept by the controller is restored at the next window, or immediately with **Roll back now** (which performs a safe restart). If no previous version exists (for example a controller rebuilt from an image), the Steward chooses any version still listed by the plugin's site.

**Why this priority**: The safety net for automatic upgrades; important for trust but narrower in use.

**Independent Test**: Upgrade a plugin through a window, click **Roll back**, run the next window, confirm the prior version is active; repeat with **Roll back now** and with no prior version present.

**Acceptance Scenarios**:

1. **Given** a plugin with a retained previous version, **When** a Steward clicks **Roll back**, **Then** a rollback is queued and restores that version at the next window.
2. **Given** the same, **When** the Steward clicks **Roll back now**, **Then** the rollback runs immediately followed by a safe restart.
3. **Given** no retained previous version, **Then** the Steward is offered the versions the plugin's site still lists and rolls back to the one chosen.
4. **Given** the chosen target version has an active security warning, **Then** the rollback is refused with an explanation (administrators can still use the Plugin Manager).
5. **Given** a rolled-back plugin with *Latest patch* or *Latest* policy, **Then** subsequent windows do not immediately re-upgrade it (see FR-032).

---

### User Story 8 - Auditor and everyone can see what happened (Priority: P3)

Everyone with Overall/Read sees the catalog, the Sites list, the queue and history. Auditors (Overall/SystemRead) see every catalog page read-only. Every action is recorded with the acting user and time in a dedicated audit trail.

**Why this priority**: Goal G6; supports all other stories but delivers little alone.

**Independent Test**: Perform one of each action type and confirm a matching audit record with user and timestamp; view all pages as a read-only user and as a SystemRead user.

**Acceptance Scenarios**:

1. **Given** each audited action type, **When** it happens, **Then** an audit record with user and time is written.
2. **Given** a user with only SystemRead, **Then** all catalog pages are viewable and no action is available.
3. **Given** completed queue actions older than 400 days, **Then** they are no longer retained; newer ones are.
4. **Given** the queue is requested in machine-readable form at `/plugin-catalog/queue/api/json`, **Then** the same data as the queue page is returned subject to the same visibility and redaction rules.

---

### Edge Cases

- **Catalog on, request for a plugin already in the catalog**: the request's version is queued under the *existing* entry's policy; it does not change the policy. If that version is outside what the policy allows (for example higher than a *Pinned* version), the queue entry is skipped with the reason "outside policy" and the request page says so.
- **Request names a version but not "pin exactly"**: the version is the starting point (a request for 3.4 creates *Latest patch* following the 3.4 line); only an explicit "pin to this exact version" choice creates a *Pinned* entry.
- **Dependency requires upgrading a plugin that is *Pinned* in the catalog**, or a dependency version has an active security warning, or a dependency needs a newer core: the action is not performed, the queue entry fails with the specific reason, and no pinned plugin is changed silently.
- **Site unreachable or signature invalid at window time**: plugins that only that site offers are skipped with a visible reason; other actions proceed; the window still completes.
- **A site is deleted while actions referencing it are queued**: those actions fail or are re-resolved against remaining sites, with the outcome visible in the queue.
- **Two windows overlap, or Apply now is pressed while a window runs**: only one run executes at a time; the other is ignored with a message.
- **Builds are running at restart time**: the restart waits for running builds, as today's "restart when no jobs are running".
- **Nothing was installed in a window**: no restart is performed.
- **Download fails or checksum does not match**: the entry shows *Failed* with the reason; nothing partial is activated.
- **Archive downloaded from a source URL has a different plugin id or version than the request/preview says**, or its checksum differs from the one recorded when the request was approved: install is refused.
- **Source URL points at loopback, link-local or cloud-metadata addresses** (including after redirects), or uses a scheme other than http/https: the preview is refused with a message (see FR-014).
- **A site owner loses the Plugins/Install permission**: they can no longer edit or delete their site; administrators still can.
- **Two reviewers approve at the same moment, or two users queue the same plugin**: the outcome is consistent (one approval per person; one queue entry per plugin/action).
- **Plugin version string does not have a recognizable major.minor** (for example `760.v1`): *Latest patch* behaves as *Pinned* to the installed version for that plugin, and the entry page says so.
- **Catalog turned off after use**: pending requests, entries, queue and history are retained; queued actions do not run; Plugin Manager behavior is unchanged. Turning it on again does not re-pin plugins already in the catalog.
- **Token-bearing site configured with a plain http URL**: refused.

## Requirements *(mandatory)*

### Functional Requirements

**Catalog**

- **FR-001**: System MUST let administrators turn the catalog on and off from the Security section of Manage Jenkins; it MUST be off by default, and each change MUST be audited with the acting user.
- **FR-002**: On the first time the catalog is turned on, System MUST create a catalog entry for every installed plugin, with policy *Pinned* to its installed version.
- **FR-003**: A catalog entry MUST have: plugin id, version policy (*Pinned* to a version; *Latest patch* = newest version sharing the current major.minor; *Latest*), notes, who added it and when, and the originating request if any.
- **FR-004**: Administrators MUST be able to add, edit and remove entries and change their policy. Removing an entry MUST NOT uninstall the plugin; it MUST prevent further installs, upgrades and rollbacks through the catalog.
- **FR-005**: The *Latest* policy MUST be selectable only by administrators when editing an entry; no request can create or change an entry to *Latest*. (Resolves the open question on cross-major upgrades: available, but never by self-service, so organizations that dislike it simply do not use it.)
- **FR-006**: Approving a request MUST create a catalog entry with policy *Latest patch*, or *Pinned* if the requester explicitly chose to pin the exact version. If an entry exists, the requested version MUST be queued under the existing entry's policy without altering it.
- **FR-007**: The catalog MUST define which plugins Stewards may install, upgrade or roll back; Stewards MUST NOT be able to act on plugins that have no entry. The catalog does not block administrators using the existing Plugin Manager and does not uninstall or disable plugins that are outside it.

**Private update sites**

- **FR-008**: Users with Plugins/Install MUST be able to register private update sites with: display name, metadata URL, signing certificate (PEM), and optionally an access token and the query-parameter name the repository expects (default `token`).
- **FR-009**: The metadata of a private site MUST be accepted only if signed by the certificate registered for that site; sites signed by the Jenkins project's certificate (default site and mirrors) MUST keep working unchanged. The existing system-wide option to skip signature checks continues to apply to all sites as today.
- **FR-010**: Private sites MUST be consulted before the Jenkins project's update site, in the order shown on the Sites page, and a plugin id MUST resolve to the first site in that order that lists it. Dependencies MUST resolve the same way. Users can reorder via drag and drop.
- **FR-011**: **Test connection** MUST fetch a site's metadata and report the number of plugins found and the signature result, without changing site state.
- **FR-012**: The registering Steward and administrators MUST be able to edit or delete a site; administrators MAY edit, delete or reorder any site; a site's owner MAY reorder only their own site. Deleting a site MUST NOT uninstall plugins installed from it.
- **FR-013**: Access tokens MUST be stored as secrets, never displayed after saving, and never appear in the Sites page, queue page, queue API output, logs, audit records, previews or error messages (download locations shown to users MUST have the token redacted). A token MUST only be sent to the host of the site's registered metadata URL (not to other hosts named in site metadata), MUST NOT be sent over unencrypted http, and changing a site's metadata URL to a different host MUST require re-entering the token.
- **FR-014**: Administrators MUST be able to convert an existing custom update site (already configured on the controller) to a managed private site; existing custom sites that are not converted MUST be left untouched and keep their position.
- **FR-015**: When a private site becomes the first site to provide a plugin that is already in the catalog from another site, the queue entry MUST clearly show the changed source site, and the audit trail MUST record it, so source changes ("shadowing") are always visible to reviewers and auditors.

**Requests**

- **FR-016**: Any authenticated user with Overall/Read MUST be able to file a request for a plugin chosen from any registered site (optional version, optional "pin exactly") or for a source URL (update-site metadata or direct plugin archive), plus a justification. Anonymous users cannot file requests.
- **FR-017**: For a source URL, System MUST fetch it when the request is filed or edited and store a preview: plugin id, version, required core, dependencies and size. If the response is not a recognizable update site or plugin archive, the preview MUST show the HTTP status, content type and first 2 KB of the response as inert text.
- **FR-018**: Source-URL fetching MUST follow redirects (bounded in number), use the controller's configured proxy settings, finish within 20 seconds or show a timeout message, read at most 5 MB, accept only http and https, and refuse loopback, link-local and cloud-metadata addresses (also after redirects). When an archive cannot be fully inspected within the size limit, the preview MUST say which details are unverified, and the install MUST verify id and version after download (FR-031).
- **FR-019**: Previews, failure excerpts and requests MUST be visible only to the requester, users with Plugins/Install, administrators and auditors, because excerpts can contain content from internal systems.
- **FR-020**: The request page MUST show reviewers: plugin, version that would be installed, dependencies, active security warnings, and the originating site (or source URL).
- **FR-021**: The requester MUST be able to edit a pending request (plugin, version, source URL, justification). Edits to justification only MUST keep existing approvals; edits to plugin, version, pin choice or source URL MUST withdraw existing approvals. Every edit and withdrawal MUST appear in the request's history.
- **FR-022**: Users with Plugins/Install or Overall/Administer MUST be able to approve or reject requests. A request MUST become *Approved* when it has approvals from two different users; a rejection MUST require a comment and closes the request. Closed requests are immutable apart from comments.
- **FR-023**: Approved requests MUST be added to the catalog per FR-006 and their plugin queued for installation.
- **FR-024**: The full history of a request (filing, edits, approvals, withdrawals, comments, status changes, with user and time) MUST be viewable and exportable in a machine-readable and a printable form by anyone allowed to see the request.

**Installs, upgrades and maintenance windows**

- **FR-025**: Users with Plugins/Install MUST be able to queue **Install** or **Upgrade** on a catalog entry (Upgrade only when a newer version is permitted by the entry's policy). Actions run at the next maintenance window.
- **FR-026**: Administrators MUST be able to set the maintenance window as a recurring schedule in standard cron syntax, evaluated in the controller's time zone. With no schedule, queued actions wait until an administrator clicks **Apply now**.
- **FR-027**: At each window, System MUST refresh every update site's metadata, resolve every queued action and every *Latest patch* / *Latest* entry to a version per its policy using the newest version compatible with the running controller, and install it with its required dependencies as the Plugin Manager does. Dependencies that are libraries MUST NOT need their own requests or entries.
- **FR-028**: A version with an active security warning MUST NOT be installed through the catalog (including dependencies and source-URL installs); the queue entry MUST show *Skipped — security warning* with a link to the advisory. No older version is substituted automatically.
- **FR-029**: Downloaded files MUST be verified against the checksums published in the site metadata before use; for source-URL archives with no published checksum, the checksum recorded at approval time MUST match.
- **FR-030**: After a window that installed, upgraded or rolled back at least one plugin, System MUST perform a safe restart that waits for running builds. A window that changed nothing MUST NOT restart.
- **FR-031**: After download, the plugin id and version MUST match what was resolved or approved; otherwise the action fails and nothing is activated.
- **FR-032**: A plugin that was rolled back MUST NOT be re-upgraded by policy automatically until a newer version than the one rolled back from becomes available or an administrator intervenes.
- **FR-033**: Only one window run may execute at a time.

**Rollback**

- **FR-034**: Users with Plugins/Install MUST be able to roll back a catalog plugin to the previous version retained by the controller, or, where none exists, to a version chosen from those the plugin's site still lists. Rollback runs at the next window or immediately via **Roll back now**, which is followed by a safe restart.
- **FR-035**: A rollback target with an active security warning MUST be refused with an explanation.

**Queue and history**

- **FR-036**: The Queue page MUST show every queued, running and completed action: plugin, action, resolved version, site, download location (token redacted), SHA-256, who queued it (or the policy, for automatic upgrades), originating request, status with reason, and timestamps.
- **FR-037**: The queue MUST be visible to everyone with Overall/Read and also available as machine-readable data at `/plugin-catalog/queue/api/json`.
- **FR-038**: Completed actions MUST be retained for 400 days.

**Permissions, audit and compatibility**

- **FR-039**: System MUST introduce a new permission group "Plugins" with a permission "Install", independent of Overall/Manage and implied for Overall/Administer; it MUST follow the permission table: Read — view catalog, sites, queue, history, file/edit own request; Plugins/Install — approve/reject, register and manage own sites, queue install/upgrade/rollback; Administer — all others (entries, policies, window, Apply now, on/off, any site, reorder).
- **FR-040**: Overall/SystemRead MUST see every catalog page read-only.
- **FR-041**: System MUST write an audit record, with acting user and timestamp, to a dedicated audit logger and a dedicated log file in the controller's logs directory for: catalog enabled/disabled, entry added/edited/removed, request filed/edited/approved/rejected, approval withdrawn, site added/edited/deleted/reordered, action queued, window started/finished, and each install/upgrade/rollback result. User-supplied text in records MUST be sanitized against log injection.
- **FR-042**: Each download MUST log which plugin and version are being downloaded and from where (token redacted) at INFO level, as the Plugin Manager does today.
- **FR-043**: All outbound requests made by the feature MUST honor the controller's proxy settings.
- **FR-044**: All state-changing actions MUST be protected against cross-site request forgery and user-provided text MUST be escaped on display.
- **FR-045**: Existing Plugin Manager capabilities and permissions for administrators MUST remain unchanged; with the catalog off, behavior MUST be identical to today.
- **FR-046**: Catalog pages MUST reuse the existing Plugin Manager look and be accessible to WCAG 2.1 AA, including keyboard-operable site reordering.
- **FR-047**: Catalog data (entries, window, sites, requests, queue/history) MUST persist across restarts, and entries, window and sites MUST be configurable in a declarative, file-based way so they can be managed as code.

### Key Entities

- **Catalog Entry**: A plugin allowed to be managed by Stewards. Plugin id, version policy (Pinned/Latest patch/Latest), pinned version, notes, who/when added, originating request.
- **Catalog Request**: A user's ask for a plugin. Sequential id, requester, plugin id, version, pin choice, source URL, preview (parsed details or failure details), justification, approvals (user, time), status (Pending/Approved/Rejected), history, comments.
- **Private Update Site**: A registered plugin repository. Id, name, metadata URL, signing certificate, optional secret token and token parameter name, owner, created time, position in the site order.
- **Queue Entry**: A unit of work. Id, plugin id, action (Install/Upgrade/Rollback), resolved version, site, download location, SHA-256, who queued it (or policy), originating request, status (Queued/Running/Installed/Failed/Skipped plus reason), timestamps.
- **Maintenance Window**: Schedule set by administrators; each run has start/finish times and a result summary.
- **Audit Record**: Action type, acting user, timestamp, subject, outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For design-partner controllers, median time from request filed to plugin installed is under 1 business day.
- **SC-002**: A user can file a request for a plugin on a registered site in under 3 minutes without help, and 90% of source-URL requests with a problem link are corrected by the requester without contacting anyone.
- **SC-003**: After rollout, the number of people holding Overall/Administer on design-partner controllers falls, and none are granted it temporarily just to install a plugin (zero such grants in the next access review at Kestrel Bank).
- **SC-004**: Support tickets about plugin permissions or custom update sites fall by at least 50% from the prior 12-month baseline of 167.
- **SC-005**: Zero plugin versions with an active security warning are installed through the catalog across all windows in testing and production.
- **SC-006**: 100% of requests, approvals, site changes, queued actions, installs, upgrades and rollbacks have an attributable audit record.
- **SC-007**: A window with 40 queued actions completes, including downloads and safe restart, in under 15 minutes.
- **SC-008**: A source-URL preview appears or reports a timeout within 20 seconds in 100% of attempts.
- **SC-009**: Plugins under *Latest patch* policy are at the newest permitted patch within one maintenance window of its publication.
- **SC-010**: Every approved request has exactly two distinct approvers in its exported history; a change board can use the export in place of a spreadsheet.
- **SC-011**: No access token is found in any page, API response, log or audit file during security testing.
- **SC-012**: Installing or upgrading through the catalog introduces no change in existing administrator Plugin Manager workflows.

## Assumptions

- **Open questions resolved**: (1) *Latest* is offered but only administrators can set it; requests never create it (FR-005). (2) Maintenance-window schedules use the controller's time zone only; other time zones are out of scope for v1 (S1's "05:00 UTC" assumes a UTC controller). (3) Email/Slack notifications are out of scope for v1; requesters follow progress on the request and queue pages. (4) Batch requests (plugin bundles) are out of scope for v1.
- **Pin versus latest patch**: PRD story S1 (a request for a named version yields *Latest patch*) and FR-4 (pinned if the request asked for a pinned version) are reconciled by an explicit "pin to this exact version" option on the request form, defaulting off.
- **Material edits reset approvals**: the PRD keeps approvals through edits to avoid restarting for typos; this spec keeps them only for justification edits. Changing what is being approved (plugin, version, pin, URL) withdraws approvals so a reviewer cannot be led to sign off on something different from what they reviewed.
- **Requester may be a reviewer**: As in story S4, a Steward may approve their own request, counting as one of the two required distinct approvers; a user can approve only once.
- **"The catalog is the set of plugins that may run"** is interpreted as the allow-list for Steward actions (FR-007), not a runtime block on plugins installed by administrators.
- **Shadowing risk accepted**: Stewards registering a site ahead of the default site is intended behavior (the `git` fork scenario). It is mitigated by visibility (FR-015), administrator override of order and deletion, and signature verification against each site's own certificate, not by blocking.
- **Version ordering** uses the same version comparison the Plugin Manager already uses. Versions without a recognizable major.minor make *Latest patch* behave as *Pinned*.
- **Window default and Apply now**: with no schedule, only **Apply now** runs queued actions; automatic policy upgrades also only occur during a run.
- **Retention**: queue/history for 400 days; requests, entries and audit records are not auto-deleted in v1.
- **Restart**: dynamic plugin loading and Steward-initiated uninstall remain out of scope; installs always end with a safe restart.
- **Out of scope for this repository's work**: the declarative-configuration plugin integration itself, user documentation and guides, and product-metric dashboards. The feature must expose data in a form those can use (FR-047) and the audit/queue data from which the metrics derive.
- **Source-URL security**: the PRD does not address server-side request forgery, token leakage via visible download locations, or substitution between approval and install; this spec adds FR-013, FR-018, FR-019, FR-029 and FR-031 for those, as reasonable defaults for a feature that lets any logged-in user make the controller fetch URLs.
- **Dependencies**: relies on the existing update-center, plugin-manager, safe-restart and security-warning facilities, which are unchanged for administrators.
- **Target release**: first weekly in March 2027, behind the off-by-default setting.
