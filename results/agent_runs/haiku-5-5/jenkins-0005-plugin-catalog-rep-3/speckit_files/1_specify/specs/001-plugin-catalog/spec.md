# Feature Specification: Plugin Catalog & Self-Service Plugin Requests

**Feature Branch**: `001-plugin-catalog` (directory name; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) — Plugin Catalog & Self-Service Plugin Requests (v1.3)."

## Overview

On a shared Jenkins controller, a user who needs a plugin today has to ask someone who holds Overall/Administer, who then installs it at the next restart. This feature gives a shared controller:

- a **plugin catalog**: the curated set of plugins allowed to run on the controller;
- a **Plugin Steward** role (new permission Plugins/Install) that can install, upgrade and roll back catalog plugins and approve requests without holding Overall/Administer;
- **private update sites** for in-house plugins and internal builds of public plugins;
- a **request flow** in which any user with Overall/Read can ask for a plugin, two reviewers approve it, and it is installed at the next **maintenance window**;
- a **queue and history** that show every action, its source and its requester, for audit.

Administrators keep every capability they have today in Manage Jenkins → Plugins. The catalog is an additional path, not a replacement.

## Terms

- **Catalog**: the set of plugins that may be installed, upgraded or rolled back through this feature on a controller.
- **Catalog entry**: one plugin in the catalog, with a version policy.
- **Version policy**: how the version to install is chosen. *Pinned* = one specific version. *Latest patch* = the newest version that shares the major and minor version of the pinned or currently installed version. *Latest* = the newest version, regardless of major or minor.
- **Private update site**: an update site registered on the controller by a Steward, signed with its own certificate, optionally protected by an access token.
- **Source URL**: a link, supplied by a requester, to either an update-site metadata file or a single plugin archive.
- **Maintenance window**: a schedule set by an administrator. Queued actions run when the window starts.
- **Queue**: the list of queued, running and completed catalog actions (install, upgrade, rollback).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request a plugin and get it approved (Priority: P1)

A developer (any user with Overall/Read) asks for a plugin that is not yet on the controller. Two Plugin Stewards review the request, see what would be installed, and approve it. Approval adds the plugin to the catalog and queues it for installation.

**Why this priority**: This is the core of the feature. Without requests and approvals there is no self-service path, and the two-approval rule is what keeps the catalog as the list of approved software (G2) and satisfies change-control needs (G6).

**Independent Test**: As a user with Overall/Read only, file a request for a plugin available on a registered site, then have two different Stewards approve it. Verify a catalog entry exists with the expected policy and a queue entry exists.

**Acceptance Scenarios**:

1. **Given** a requester with Overall/Read only and a plugin available on a registered site, **When** they file a request with a plugin, an optional version and a justification, **Then** the request is saved with status *Pending* and appears to reviewers.
2. **Given** a pending request with one approval from a Steward, **When** a second, different Steward approves it, **Then** the request status becomes *Approved*, a catalog entry is created with policy *Latest patch* (or *Pinned* if a version was requested as pinned), and an install action is queued.
3. **Given** a pending request, **When** a reviewer rejects it with a comment, **Then** the request is closed as *Rejected*, the comment is shown on the request, and no catalog entry or queue action is created.
4. **Given** a pending request, **When** the requester tries to approve their own request, **Then** the approval is not counted.
5. **Given** a request already approved for a plugin that already has a catalog entry, **When** the request is approved, **Then** the entry's policy is unchanged and the requested version is queued as an install or upgrade.

---

### User Story 2 - Approved and upgraded plugins land at the maintenance window (Priority: P1)

A Steward queues an install or upgrade of a catalog plugin. At the next maintenance window the controller refreshes its update sites, resolves each queued action and each *Latest patch* / *Latest* entry to a version, skips any version with an active security warning, installs the plugins with their required dependencies, and restarts safely. The requester watches the queue entry move from *Queued* to *Installed*.

**Why this priority**: This delivers the outcome users asked for (plugin installed without an administrator and without an ad hoc restart) and enforces the security rule (G3) and patch rule (G4).

**Independent Test**: With a catalog entry and a queued install, set a window a few minutes ahead, wait for it to start, and verify the plugin is installed, dependencies are present, the controller restarts only after running builds finish, and the queue shows *Installed* with the resolved version and download URL.

**Acceptance Scenarios**:

1. **Given** a queued install of a catalog plugin and no maintenance window set, **When** no administrator has clicked **Apply now**, **Then** the action remains *Queued* and nothing is installed.
2. **Given** a queued install and a window that starts, **When** the window runs, **Then** the plugin is installed with its missing or outdated dependencies, checksums are verified, and a safe restart is performed after the installs.
3. **Given** a catalog entry with policy *Latest patch* on version 3.4 and a new version 3.4.1 published on its site, **When** the next window runs, **Then** 3.4.1 is installed without any new request.
4. **Given** the newest version on a site has an active security warning, **When** the window runs, **Then** that version is not installed, the queue entry shows *Skipped — security warning*, and the entry links to the advisory.
5. **Given** a dependency of a queued plugin is already installed at a compatible version, **When** the window runs, **Then** the dependency is not reinstalled and does not need its own request.
6. **Given** a window with 40 queued actions, **When** it runs on a design-partner controller, **Then** downloads and the safe restart complete in under 15 minutes.
7. **Given** an administrator who clicks **Apply now**, **When** the click is made, **Then** queued actions run immediately with the same behaviour as a scheduled window.

---

### User Story 3 - Administrator enables and manages the catalog (Priority: P1)

An administrator turns the catalog on, which turns every already-installed plugin into a catalog entry pinned to its current version. The administrator can add, edit and remove entries, set each entry's version policy, and set the maintenance window. Removing an entry does not uninstall the plugin.

**Why this priority**: Nothing else works until the catalog exists and an administrator controls it. The catalog is the list that G2 depends on.

**Independent Test**: On a controller with several plugins installed, turn the catalog on and verify one pinned entry exists per installed plugin. Add an entry, change its policy, remove an entry, and verify the installed plugin remains installed.

**Acceptance Scenarios**:

1. **Given** the catalog is off, **When** an administrator turns it on, **Then** every installed plugin becomes a catalog entry with policy *Pinned* to its installed version, and the action is recorded in the audit log.
2. **Given** the catalog is on, **When** an administrator removes an entry, **Then** the plugin stays installed, and no further catalog installs, upgrades or rollbacks are made for it.
3. **Given** a user with Plugins/Install but not Overall/Administer, **When** they try to add an entry, change a policy, set the maintenance window or click **Apply now**, **Then** the action is refused.
4. **Given** an administrator, **When** they use Manage Jenkins → Plugins, **Then** every existing capability (install, upgrade, downgrade, add update site, upload `.hpi`) works as before.

---

### User Story 4 - Teams register private update sites for in-house plugins (Priority: P2)

A Steward registers their team's private update site (for example, a company Artifactory repository), supplies its signing certificate and, if needed, an access token. Private sites are checked before the default Jenkins site, so an internal build of a public plugin (such as a patched `git` plugin) is installed in place of the public one. When the team publishes a new internal version, it is picked up at the next window.

**Why this priority**: It unlocks in-house plugins (G5) and removes the manual upload of `.hpi` files, but a controller can deliver value through the public site first.

**Independent Test**: Register a private site with a test certificate and metadata that lists a plugin also listed on the default site. Test connection, reorder so the private site is first, queue an install of that plugin, and verify the private build is installed and its download URL points to the private site.

**Acceptance Scenarios**:

1. **Given** a Steward with Plugins/Install, **When** they register a site with name, metadata URL, PEM certificate and token, **Then** the site is saved, the token is stored as a secret, and the token is never shown again on the form.
2. **Given** a registered site, **When** a Steward clicks **Test connection**, **Then** the result shows the number of plugins found and whether the metadata signature matched the site's certificate.
3. **Given** a site whose metadata is not signed by its registered certificate, **When** metadata is refreshed, **Then** the site's metadata is rejected, the failure is shown on the Sites page, and no plugin from that site is installed.
4. **Given** two sites that both list a plugin, **When** the catalog resolves the plugin, **Then** the site higher in the Sites page order wins.
5. **Given** a Steward who registered a site, **When** they edit or delete it, **Then** the change is saved and audited; deleting a site leaves installed plugins in place.
6. **Given** a Steward who did not register a site, **When** they try to edit it or move it, **Then** the action is refused; administrators can still do both.

---

### User Story 5 - Requesters check a source URL and fix a pending request (Priority: P2)

A requester has a link to a vendor's plugin (an update-site file or a direct plugin archive) that is not on any registered site. When they file the request, the system fetches the link and shows the plugin name, version, required Jenkins core, dependencies and size, so reviewers see what they are approving. If the link returns something else (a login page, a 404, a portal home page), the preview shows the HTTP status, content type and the first 2 KB of the response so the requester can fix the link. Requesters can edit a pending request; the justification can be corrected without losing approvals already given.

**Why this priority**: It removes the most common reason plugin requests bounce back (malformed vendor links) and is required for the vendor-plugin case (S2), but it is less central than the approval flow itself.

**Independent Test**: File a request with a valid update-site URL, confirm the preview, then file another with a URL returning a 404 page and confirm the preview shows the status and content. Approve a request with two approvals, edit only the justification, and confirm both approvals remain.

**Acceptance Scenarios**:

1. **Given** a source URL to a valid update-site file, **When** the request is filed, **Then** the preview shows plugin id, version, required core, dependencies and size.
2. **Given** a source URL to a valid plugin archive, **When** the request is filed, **Then** the preview shows the plugin's identity and version taken from the archive's manifest.
3. **Given** a source URL that returns a login page or a 404, **When** the request is filed, **Then** the request is not blocked; the preview shows the HTTP status, content type and the first 2 KB of the response, and the request is marked *Preview failed*.
4. **Given** a source URL that redirects, **When** it is fetched, **Then** redirects are followed and the preview reflects the final response.
5. **Given** a source URL whose response takes more than 20 seconds or exceeds 5 MB, **When** it is fetched, **Then** the preview stops and shows a timeout or size-limit message.
6. **Given** a pending request with two approvals, **When** the requester edits only the justification, **Then** both approvals remain and the edit appears in the request history.
7. **Given** a pending request with two approvals, **When** the requester changes the plugin, version or source URL, **Then** existing approvals are cleared, reviewers are asked to approve again, and the edit appears in the history.

---

### User Story 6 - Roll back a bad upgrade (Priority: P2)

After a window installs a new version of a catalog plugin and it breaks something (for example, notifications stop working), a Steward clicks **Roll back** on the catalog entry. The previous version is restored at the next window, or immediately with **Roll back now**.

**Why this priority**: It limits the damage of automatic patching (G4) and is needed before the automatic policies are trusted in production, but rollback is used less often than installs.

**Independent Test**: Upgrade a catalog plugin, then roll it back with **Roll back**, and verify the next window restores the previous version. Repeat with **Roll back now** and verify it runs immediately with a safe restart.

**Acceptance Scenarios**:

1. **Given** a catalog plugin with a previous version kept by the Plugin Manager, **When** a Steward clicks **Roll back**, **Then** a rollback action is queued for the next window and restores that version.
2. **Given** the same case, **When** a Steward clicks **Roll back now**, **Then** the rollback runs immediately and is followed by a safe restart.
3. **Given** a catalog plugin with no previous version kept (for example after a controller is rebuilt from an image), **When** a Steward chooses a rollback, **Then** the Steward picks from the versions the plugin's site still lists and the chosen version is installed.
4. **Given** a rollback is queued, **When** an administrator removes the entry before the window, **Then** the queued rollback does not run.

---

### User Story 7 - Anyone can see what was installed, from where and by whom (Priority: P2)

Requesters, reviewers and auditors can open the Queue to see every queued, running and completed action with its plugin, resolved version, site, exact download URL, SHA-256, who queued it, the request it came from, status and timestamps. Completed actions stay visible for 400 days. The same data is available in a machine-readable form.

**Why this priority**: It is how requesters learn their plugin has landed without filing a ticket, and it is how security and compliance verify provenance (G6). It is essential for production but can follow the core flow.

**Independent Test**: Run one install and one rollback, then open the Queue as a user with Overall/Read and as a user with Overall/SystemRead, confirm all fields are present and identical in the machine-readable form, and confirm the audit log records each action with actor and timestamp.

**Acceptance Scenarios**:

1. **Given** a queued, running or completed action, **When** any user with Overall/Read opens the Queue, **Then** the action shows plugin, resolved version, site, download URL, SHA-256, requester, related request, status and timestamps.
2. **Given** a user with Overall/SystemRead, **When** they open any catalog page, **Then** they can read everything and cannot change anything.
3. **Given** a completed action older than 400 days, **When** the history is viewed, **Then** that action is no longer shown.
4. **Given** any catalog change (entry added, edited, removed; request filed, edited, approved, rejected; site added, edited, deleted, reordered; action queued; window started or finished; install, upgrade or rollback result), **When** it happens, **Then** an audit record is written with the acting user and timestamp.

---

### Edge Cases

- A request is approved while the plugin is already installed at a newer version: the approval queues an action only if the requested version is different from the installed one; otherwise the request is closed as *Already installed* and the catalog entry is still created.
- A requested plugin id does not exist on any registered site and the source URL is empty: the request cannot be filed until a plugin is chosen or a source URL is given.
- Two requests approved for the same plugin before a window: only one install action is run for the highest-precedence version requested; the other is shown as *Superseded* in the queue.
- A version's version string does not follow the major.minor.patch pattern (for example `760.v1` or `5.7.0-nw3`): *Latest patch* can only be resolved when a major and minor component can be read. Otherwise the entry behaves as *Pinned* and is flagged on the Catalog page as "Policy cannot be resolved".
- A site is unreachable during a window: the window continues with the other sites; actions that depend only on the unreachable site show *Failed — site unreachable* and are retried at the next window.
- A download's checksum does not match the value in the site metadata: the install is not applied, the queue entry shows *Failed — checksum mismatch*, and the previously installed version stays in place.
- A window starts while a build is running: the installs still run, and the restart waits for running builds to finish.
- A Steward who holds Plugins/Install is also the requester of a request: their own approval does not count toward the two approvals.
- A source URL points to a page that serves a valid update-site file but for a different plugin than the one named in the request: the preview shows the plugin actually found, and the reviewer sees the mismatch before approving.
- A source URL points to an internal address the controller can reach but the requester cannot: the response content is shown to the requester only up to the first 2 KB and only as described in User Story 5; administrators can restrict the hosts source URLs may use.
- A private site's token expires: its metadata cannot be read, the site shows *Authentication failed*, and no downloads from it are attempted.
- The catalog is turned off after entries exist: entries are kept but no install, upgrade or rollback is run through the catalog until it is turned back on; queued actions remain queued.
- Two administrators change the same catalog entry at the same time: the second save is refused with a message that the entry changed, and the administrator reloads it.

## Requirements *(mandatory)*

### Functional Requirements

**Catalog**

- **FR-001**: Administrators MUST be able to turn the plugin catalog on and off. When it is first turned on, every plugin already installed MUST become a catalog entry with policy *Pinned* to its installed version.
- **FR-002**: Each catalog entry MUST record: plugin identifier, version policy (*Pinned* with a version, *Latest patch*, or *Latest*), notes, who added it, when it was added, and the request it came from, if any.
- **FR-003**: Administrators MUST be able to add, edit and remove catalog entries directly. Removing an entry MUST NOT uninstall the plugin; it MUST stop further catalog installs, upgrades and rollbacks of that plugin.
- **FR-004**: The *Latest* policy MUST be selectable only by administrators. Plugin Stewards MUST NOT be able to select it, and it MUST NOT appear as an option in Steward-facing forms.
- **FR-005**: Approving a request MUST create a catalog entry with policy *Latest patch*, or *Pinned* when the request asked for a specific version to be pinned. If an entry already exists, the entry's policy MUST NOT change; the requested version MUST be queued as an install or upgrade.

**Private update sites**

- **FR-006**: Plugin Stewards MUST be able to register a private update site with: display name, URL of its update-site metadata file, its signing certificate (PEM), and optionally an access token and the name of the query parameter that carries it (default `token`).
- **FR-007**: A private site's metadata MUST be accepted only if it is signed by the certificate registered with that site. Sites signed by the Jenkins project's certificate (the default site and its mirrors) MUST keep working as they do today.
- **FR-008**: Private update sites MUST be checked before the Jenkins project's default site, in the order shown on the Sites page. The order MUST be changeable by drag-and-drop or an equivalent control.
- **FR-009**: **Test connection** on a site MUST fetch its metadata and show the number of plugins found and the result of the signature check.
- **FR-010**: The Steward who registered a site, and administrators, MUST be able to edit or delete it. Deleting a site MUST NOT uninstall plugins that were installed from it.
- **FR-011**: The access token MUST be stored as a secret, MUST NOT be shown after it is saved, and MUST NOT appear in any page, export or log.
- **FR-012**: Existing custom update sites configured outside this feature MUST keep working and keep their current position; administrators MUST be able to convert one into a private site.

**Requests**

- **FR-013**: Any user with Overall/Read MUST be able to file a request, either for a plugin chosen from any registered site (with an optional version) or for a source URL, together with a justification.
- **FR-014**: For a source URL, the system MUST fetch the URL when a request is filed or edited and show a preview with: plugin identifier, version, required Jenkins core, dependencies and size.
- **FR-015**: If the source URL does not return a recognisable update-site file or plugin archive, the request MUST still be saved, and the preview MUST show the HTTP status, the content type and the first 2 KB of the response.
- **FR-016**: Source URL fetches MUST follow redirects, MUST complete within 20 seconds or show a timeout message, and MUST read no more than 5 MB. Only `http` and `https` URLs are accepted.
- **FR-017**: The request page MUST show reviewers the plugin, the version that would be installed, its dependencies, any active security warnings for that version, and the site it comes from.
- **FR-018**: A requester MUST be able to edit a pending request's plugin, version, source URL and justification. Every edit MUST appear in the request's history.
- **FR-019**: Editing only the justification MUST keep all approvals already given. Editing the plugin, version or source URL MUST clear existing approvals, and the request MUST return to *Pending* for re-review. (Decision recorded in Assumptions.)
- **FR-020**: Users with Plugins/Install or Overall/Administer MUST be able to approve or reject a request. A request is *Approved* when it has two approvals from two different users, neither of whom is the requester.
- **FR-021**: A rejection MUST include a comment. A rejected request is closed and MUST NOT be reopened; the requester files a new one.
- **FR-022**: On approval, the system MUST apply FR-005 and queue the install or upgrade for the next maintenance window.

**Installs, upgrades and maintenance windows**

- **FR-023**: Plugin Stewards MUST be able to queue an install or an upgrade of any catalog plugin. Queued actions MUST run at the next maintenance window.
- **FR-024**: Administrators MUST be able to set a maintenance window as a recurring schedule written in standard five-field cron syntax, interpreted in the controller's time zone. By default no window is set, so queued actions wait until an administrator clicks **Apply now**.
- **FR-025**: At each window the system MUST refresh the metadata of every update site, resolve each queued action and each *Latest patch* and *Latest* entry to a version under its policy, and install each resolved plugin together with its required dependencies that are missing or outdated.
- **FR-026**: Dependencies that are installed as part of a plugin MUST NOT need their own catalog entry or request.
- **FR-027**: A version with an active security warning MUST NOT be installed through the catalog. Its queue entry MUST show *Skipped — security warning* with a link to the advisory.
- **FR-028**: Each downloaded plugin MUST be verified against the checksum published in its site's metadata. A mismatch MUST stop that install, leave the existing version in place, and show *Failed — checksum mismatch*.
- **FR-029**: After a window's installs and rollbacks finish, the controller MUST restart safely: it MUST wait for running builds to finish, as **Restart when no jobs are running** does today.
- **FR-030**: Administrators MUST be able to start a window immediately with **Apply now**, with the same behaviour as a scheduled window.
- **FR-031**: Each download MUST be logged at INFO level with the plugin, version and URL, so a window can be followed in the system log.

**Rollback**

- **FR-032**: Plugin Stewards MUST be able to roll back a catalog plugin. If the Plugin Manager holds the previous version, rollback MUST restore it. If not, the Steward MUST be able to choose any version that the plugin's site still lists.
- **FR-033**: Rollback MUST run at the next maintenance window, or immediately with **Roll back now**, which MUST be followed by a safe restart.

**Queue, history and audit**

- **FR-034**: The Queue MUST show every queued, running and completed action with: plugin, resolved version, site, exact download URL, SHA-256, who queued it, the request it came from, status and timestamps.
- **FR-035**: The Queue MUST be visible to every user with Overall/Read, and the same data MUST be available in a machine-readable form at the same catalog address.
- **FR-036**: Completed actions MUST remain in the history for 400 days.
- **FR-037**: Every catalog change MUST be recorded in an audit log with the acting user and timestamp: catalog enabled or disabled; entry added, edited or removed; request filed, edited, approved or rejected; site added, edited, deleted or reordered; action queued; window started or finished; install, upgrade or rollback result.

**Permissions and compatibility**

- **FR-038**: The system MUST add a new permission, Plugins/Install, in a new Plugins permission group. It MUST be independent of Overall/Manage.
- **FR-039**: Permissions MUST follow the matrix below.

  | Action | Allowed for |
  |---|---|
  | View catalog, Sites list, Queue, history | Overall/Read |
  | File a request; edit own pending request | Overall/Read |
  | Approve or reject a request | Plugins/Install, Overall/Administer |
  | Register a private site; edit or delete own site | Plugins/Install |
  | Edit or delete any site; reorder sites | Overall/Administer (a Steward may move only their own site) |
  | Queue install, upgrade or rollback of a catalog plugin | Plugins/Install |
  | Add or remove entries; change version policy | Overall/Administer |
  | Set maintenance window; **Apply now**; turn the catalog on or off | Overall/Administer |
  | Everything in Manage Jenkins → Plugins | Overall/Administer (unchanged) |
  | Read every catalog page (read-only) | Overall/SystemRead |

- **FR-040**: Users with Overall/SystemRead MUST be able to read every catalog page and MUST NOT be able to change anything on them.
- **FR-041**: Administrators MUST keep every existing Plugin Manager capability. Nothing in this feature MUST change how Manage Jenkins → Plugins behaves.
- **FR-042**: The catalog MUST ship turned off by default. Turning it on MUST be an administrator action and MUST be audited.
- **FR-043**: The existing system property that disables signature checking for update sites MUST continue to apply to all sites, as it does today.
- **FR-044**: All outbound requests made by this feature (metadata refresh, source URL preview, plugin downloads, Test connection) MUST use the controller's configured proxy settings.

**Non-functional requirements**

- **FR-045**: All catalog pages MUST work with the existing Plugin Manager UI components and MUST meet WCAG 2.1 AA.
- **FR-046**: Each catalog page MUST be usable with keyboard only, and status (for example *Skipped — security warning*) MUST be conveyed by text, not colour alone.

### Key Entities *(include if feature involves data)*

- **Catalog Entry**: One plugin allowed on the controller. Attributes: plugin identifier, version policy (*Pinned*, *Latest patch*, *Latest*), pinned version (when *Pinned*), notes, who added it, when, originating request (optional). Relationship: refers to one plugin; may originate from one Catalog Request.
- **Catalog Request**: A user's ask for a plugin. Attributes: sequential identifier, requester, plugin identifier, requested version (optional), source URL (optional), preview result (parsed details or error details), justification, approvals (each: approving user and time), status (*Pending*, *Approved*, *Rejected*), comments, history of edits. Relationship: produces at most one Catalog Entry on approval.
- **Private Update Site**: An update site registered for a team. Attributes: identifier, display name, metadata URL, signing certificate, access token (secret, optional), token parameter name, owner, created time, position in order. Relationship: supplies plugins to the catalog; a plugin installed from it remains installed if the site is deleted.
- **Queue Entry**: One catalog action. Attributes: identifier, plugin identifier, action (*Install*, *Upgrade*, *Rollback*), resolved version, site, download URL, SHA-256, who queued it, originating request (optional), status (*Queued*, *Running*, *Installed*, *Skipped — security warning*, *Failed — …*, *Superseded*, *Completed*), timestamps.
- **Audit Record**: One logged event. Attributes: acting user, time, event type, subject (entry, request, site, action or window), outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On design-partner controllers, the median time from a plugin request being filed to the plugin being installed is under 1 business day (PRD G1).
- **SC-002**: On design-partner controllers, the number of users holding Overall/Administer whose only reason for holding it is plugin installation falls to zero within one quarter of rollout (PRD G1, Kestrel Bank access-review finding).
- **SC-003**: 100% of plugin installs, upgrades and rollbacks made through the catalog are for versions without an active security warning at the time of the window (PRD G3). Any version with a warning is shown as *Skipped — security warning*.
- **SC-004**: 100% of catalog changes listed in FR-037 produce an audit record naming the acting user and the time.
- **SC-005**: For 95% of source URLs, the requester sees either the plugin preview or the error details within 20 seconds of filing; the remaining 5% see a timeout message within 20 seconds.
- **SC-006**: A maintenance window with 40 queued actions completes downloads and the safe restart in under 15 minutes on design-partner controllers.
- **SC-007**: Requests that need no change after review are approved within 2 business days in 90% of cases on design-partner controllers, using only Steward approvals.
- **SC-008**: A requester can find out, from the Queue page alone, whether their plugin is queued, installed, skipped or failed, without contacting an administrator, in 95% of attempts in usability sessions.
- **SC-009**: A rollback requested with **Roll back now** completes, including the safe restart, without an administrator's involvement.
- **SC-010**: Accessibility checks against WCAG 2.1 AA report no failing criteria on the catalog pages.

## Assumptions

Decisions made in place of clarification questions (no one was available to answer). Each is a reasonable default taken from the PRD and industry practice; each can be changed without changing the rest of this specification.

- **Open question 1 — *Latest* (cross-major) policy**: *Latest* is offered, but only to administrators (FR-004). Kestrel's need is met; Stewards and requesters never see it, which satisfies Brightline's request to hide it from routine use.
- **Open question 2 — time zones**: The maintenance-window schedule uses the controller's time zone (FR-024). Per-window time zones are out of scope for v1.
- **Open question 3 — notifications**: No email or chat notifications in v1. Requesters follow status on the Queue page (US7, SC-008). Notifications may be added later.
- **Open question 4 — batch requests**: A request covers one plugin. A "starter kit" batch is out of scope for v1; a batch can be filed as several requests.
- **Approval independence**: The requester cannot count their own approval, and the two approvals must come from different users. This is needed for the two-sign-off change control in S4 to mean anything.
- **Approvals and edits (deviation from the PRD)**: The PRD says approvals survive all edits. This specification keeps approvals through justification-only edits (FR-019), but clears them when the plugin, version or source URL changes, because those fields decide what gets installed and the reviewers approved something different. This is a security decision and is noted for the Product Manager to confirm.
- **Rejected requests** are closed and cannot be reopened (FR-021). A requester files a new request instead, which keeps the audit trail clear.
- **Source URL access**: Only `http` and `https` are accepted. Because the preview shows part of the response to the requester, administrators can restrict the hosts that source URLs may use (an allow-list). With no allow-list configured, any host reachable from the controller is accepted, which matches how the controller reaches its update sites today. The allow-list setting is part of administrator configuration and is covered by the Administrator role.
- **Version resolution**: *Latest patch* and *Latest* are resolved from the version strings published in site metadata. Where a version string does not expose a major and minor component, the entry behaves as *Pinned* and is flagged (see Edge Cases).
- **Dependencies**: Dependencies are resolved the same way as plugin versions, from the same sites in the same order (PRD §7.2). A dependency that is already installed and compatible is not reinstalled.
- **Plugin signing**: No new signing scheme. Existing update-site metadata signatures and checksums are used as they are today (PRD Non-goals).
- **Out of scope**: Uninstalling plugins as a Steward; per-folder or per-team plugins; installing plugins without a restart; changing how administrators use Manage Jenkins → Plugins.
- **Out of scope for this specification**: Configuration-as-code support (PRD §10) is delivered in a separate plugin and is not covered here.
- **Out of scope for this specification**: The Steward quick-start, "Delegating plugin management" guide and Artifactory and Nexus setup pages are documentation deliverables, not behaviour.
- **Dependency on existing capabilities**: The feature reuses the update center's existing download, checksum verification, `.bak` handling, downgrade and safe-restart behaviour, and the existing security warnings feed.
- **Retention**: Completed queue and history entries are kept for 400 days (FR-036); audit records follow the same retention unless the controller's own log policy is stricter.
- **Rollout**: The feature ships behind a catalog setting that is off by default (FR-042). Design-partner production rollout follows the milestones in the PRD; this specification does not set dates.
