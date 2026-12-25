# Feature Specification: Plugin Catalog & Self-Service Plugin Requests

**Feature Branch**: `001-plugin-catalog` (directory name only; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Plugin Catalog & Self-Service Plugin Requests' (v1.3, approved for build)."

## Context

On a shared Jenkins controller used by many teams, only users holding Overall/Administer can install, upgrade, downgrade or roll back a plugin, add an update site, or upload a plugin file. Teams wait for an administrator (a median of 4 business days from ticket to installed plugin at one design partner), administrators hand out Overall/Administer temporarily and forget to revoke it, in-house and patched plugins are uploaded by hand on each controller, and change boards track approvals outside the tooling.

This feature adds a curated **plugin catalog** to shared controllers, a **Plugin Steward** role that can install and upgrade what the catalog allows, **private update sites** for in-house plugins, and a **request flow** in which any user can ask for a plugin, reviewers approve it, and it is installed at the next **maintenance window**. Administrators keep every capability they have today; the catalog is an additional, delegated path.

## User Scenarios & Testing *(mandatory)*

<!--
  Stories are ordered by priority. P1 stories together form the minimum viable catalog:
  an administrator-curated catalog that Stewards can install from at a maintenance window.
-->

### User Story 1 - Steward installs a catalog plugin at the maintenance window (Priority: P1)

An administrator turns on the plugin catalog. Every plugin already on the controller becomes a catalog entry pinned to its installed version. A Plugin Steward (a platform lead or studio build lead holding the Plugins/Install permission) clicks **Install** or **Upgrade** on a catalog entry. The action is queued and runs at the next maintenance window. The window refreshes update site metadata, resolves the version according to the entry's policy, installs the plugin with its required dependencies, and performs a safe restart after running builds finish. The Steward sees the queue entry move from *Queued* to *Installed*.

**Why this priority**: This is the core of the feature. It removes the need for an Overall/Administer holder to install a plugin, and it is the foundation every other story depends on.

**Independent Test**: With the catalog enabled and a Steward account, queue an install of a catalog plugin that is not yet installed, trigger the maintenance window (or click **Apply now** as an administrator), and confirm the plugin is installed, its dependencies are present, the controller restarted safely, and the queue entry reads *Installed* with the resolved version and download URL.

**Acceptance Scenarios**:

1. **Given** the catalog has just been turned on, **When** an administrator views the catalog, **Then** every plugin that was already installed appears as an entry with policy *Pinned* to its currently installed version.
2. **Given** a catalog entry for a plugin that is not installed, **When** a Steward clicks **Install** and no maintenance window is scheduled, **Then** the action is queued with status *Queued* and nothing is installed until an administrator clicks **Apply now** or a window runs.
3. **Given** a queued install, **When** the maintenance window runs, **Then** the plugin and any missing or outdated dependencies are installed, checksums are verified, and a safe restart is performed after the installs.
4. **Given** a Steward without Overall/Administer, **When** they open the catalog, **Then** they can queue installs, upgrades and rollbacks for catalog plugins but cannot add or remove catalog entries, change a version policy, change the maintenance window, or turn the catalog on or off.
5. **Given** a plugin that is not in the catalog, **When** a Steward attempts to install it through the catalog, **Then** the action is refused and the refusal is recorded in the audit log.
6. **Given** a queued action whose plugin download or checksum fails, **When** the window runs, **Then** the queue entry shows *Failed* with the reason, the other queued actions still run, and no partially installed plugin is left active.

---

### User Story 2 - Developer requests a plugin and it is approved by two reviewers (Priority: P1)

Ola, a developer, opens **Plugin Catalog → Request a plugin**, searches for `pipeline-graph-view`, picks version 3.4 and writes a justification. Two Stewards review the request on its page, which shows the plugin, the version that would be installed, its dependencies, any active security warnings and the site it comes from. Each approves. When the second approval is recorded, the request is approved: the plugin becomes a catalog entry with policy *Latest patch* (or *Pinned* if the request asked for a pinned version) and its install is queued for the next window. Ola follows the queue entry until it reads *Installed*.

**Why this priority**: This is the self-service path the PRD exists for, and the two-sign-off approval is the change-control requirement that lets teams stop tracking approvals in spreadsheets.

**Independent Test**: As a user with Overall/Read only, file a request for a plugin available on a registered site. As two different users with the Plugins/Install permission, approve it. Confirm the catalog gains an entry with the requested policy, the queue gains an install action linked to the request, and the request history shows both approvals with users and times.

**Acceptance Scenarios**:

1. **Given** a user with Overall/Read, **When** they file a request choosing a plugin from a registered site with a version, **Then** the request is saved as *PENDING* with their justification and appears in the request list.
2. **Given** a pending request with one approval, **When** a second, different user with Plugins/Install approves it, **Then** the request becomes *APPROVED*, a catalog entry is created, and an install action is queued.
3. **Given** a pending request, **When** a user with Plugins/Install or Overall/Administer rejects it with a comment, **Then** the request is closed as *REJECTED*, the comment is visible to the requester, and no catalog entry is created.
4. **Given** a request that asked for a pinned version, **When** it is approved, **Then** the catalog entry is created with policy *Pinned* to that version.
5. **Given** a catalog entry already exists for the requested plugin, **When** a request for it is approved, **Then** the requested version is queued under the existing entry's policy and the entry is not duplicated.
6. **Given** a user with only Overall/Read, **When** they view a pending request, **Then** they cannot approve or reject it.

---

### User Story 3 - Team registers a private update site for in-house plugins (Priority: P2)

Priya, a Steward at a logistics company, registers a private update site named `northwind-plugins` for her company's repository. She enters the site's address, uploads the repository's signing certificate, and provides an access token. She runs **Test connection**, which reports how many plugins the site lists and whether its signature checks out against the certificate. She then orders the site above the public Jenkins update site. When the catalog says `git`, the controller installs the internal build `5.7.0-nw3` from her company's site rather than the public `git`. When a newer internal build (`5.7.1-nw1`) is published, the next window picks it up without anyone uploading a file by hand.

**Why this priority**: Internal and patched plugins are a named pain point (9 controllers hand-patched at one partner) and are a stated goal (G5), but the catalog must exist before a private site has anywhere to deliver plugins.

**Independent Test**: Register a private site that serves a signed metadata file listing a plugin also available publicly. Confirm **Test connection** reports the plugin count and a valid signature, place the private site first, resolve the catalog entry, and confirm the installed version and download source are the private site's.

**Acceptance Scenarios**:

1. **Given** a Steward with Plugins/Install, **When** they register a site with a name, address, signing certificate and optional access token, **Then** the site is saved and listed on the Sites page.
2. **Given** a registered site, **When** **Test connection** is run, **Then** the result shows the number of plugins found and the signature result (valid, invalid, or not checked), and the site's access token is not shown.
3. **Given** a site whose metadata is not signed by its registered certificate, **When** it is tested or used at a window, **Then** its plugins are not installed and the failure is shown on the Sites page and in the audit log.
4. **Given** two sites that both list a plugin id, **When** a catalog entry for that plugin is resolved, **Then** the plugin from the site higher in the Sites page order is used.
5. **Given** a private site with an access token, **When** a plugin is downloaded from it, **Then** the download is authenticated with the token, and the token is never displayed after it is saved.
6. **Given** a Steward who registered a site, **When** they edit or delete it, **Then** the change is allowed; **When** a different Steward tries to edit it, **Then** the change is refused. Deleting a site does not uninstall plugins already installed from it.
7. **Given** an existing custom update site configured by an administrator, **When** this feature is enabled, **Then** that site keeps its current position and behaviour, and an administrator can convert it to a private site.

---

### User Story 4 - Requester pastes a vendor URL and sees what it contains (Priority: P2)

Ola needs a vendor's test-report plugin that the vendor publishes on its own portal. In the request form, Ola pastes the vendor's address, which is either an update-site metadata file or a direct plugin file link. The system fetches it and shows the plugin id, version, required Jenkins version, dependencies and size before the request is submitted. If the address does not lead to a recognisable plugin or update site (for example a sign-in page, a 404, or a portal landing page), the preview shows the HTTP status, the content type and the first 2 KB of what came back, so Ola can correct the link without asking anyone.

**Why this priority**: Malformed vendor links were the second most common reason plugin requests bounced back to requesters. Showing reviewers the real contents before approval is also what makes approvals meaningful.

**Independent Test**: File requests with (a) a valid direct plugin file link, (b) a link to a sign-in page, and (c) a link that returns 404. Confirm (a) shows the plugin's id, version, core requirement and dependencies, and (b) and (c) show the status, content type and the beginning of the response instead.

**Acceptance Scenarios**:

1. **Given** a valid direct link to a plugin file, **When** it is entered in a request, **Then** the preview shows the plugin id, version, required Jenkins version, dependencies and size within 20 seconds.
2. **Given** a link to an update-site metadata file (including the script-wrapped form some sites publish), **When** it is entered, **Then** the preview lists the plugins it offers and the requester can pick one.
3. **Given** a link that redirects to another location, **When** it is entered, **Then** the redirects are followed and the final content is previewed.
4. **Given** a link that returns an HTML sign-in page or a 404, **When** it is entered, **Then** the preview reports the HTTP status, the content type and the first 2 KB of the response, and the request cannot be submitted as a valid source until the preview succeeds.
5. **Given** a link that does not respond within 20 seconds or whose response is larger than 5 MB, **When** it is entered, **Then** the preview shows a timeout or size-limit message and reads no more than 5 MB.

---

### User Story 5 - Approved plugin stays patched without a new request (Priority: P2)

A plugin the catalog holds with policy *Latest patch* receives a bug-fix release within the same major.minor line (for example `pipeline-graph-view` 3.4.1). At the next maintenance window the controller resolves the policy to the newest version in that line and installs it, with no new request. A version with an active security warning is never installed; the queue entry shows *Skipped — security warning* with a link to the advisory.

**Why this priority**: Keeping approved plugins current (G4) and never installing known-vulnerable versions (G3) are the two reasons administrators give for keeping plugins under control today.

**Independent Test**: Hold a catalog entry on *Latest patch* at an installed version, publish (or simulate) a newer patch version on a site, run the window, and confirm the patch is installed. Then simulate a newer version with an active security warning and confirm it is skipped with the advisory link.

**Acceptance Scenarios**:

1. **Given** a catalog entry with policy *Latest patch* at 3.4.0, **When** the window runs and 3.4.1 is listed, **Then** 3.4.1 is installed and no request is needed.
2. **Given** a *Latest patch* entry, **When** the newest same-line version has an active security warning, **Then** that version is not installed, the queue shows *Skipped — security warning* with a link to the advisory, and the previously installed version stays.
3. **Given** a *Pinned* entry, **When** the window runs and a newer version exists, **Then** nothing is changed for that entry.
4. **Given** a queued install for a specific version that has an active security warning, **When** the window runs, **Then** the install is skipped with the same status and advisory link.

---

### User Story 6 - Steward rolls back a bad upgrade (Priority: P3)

After a window installs `slack 760.v1`, notifications stop working for a payments team. Their Steward clicks **Roll back** on the catalog entry. The previous version is restored at the next window. If the Steward needs it immediately, they click **Roll back now**, which restores the previous version and performs a safe restart. If no previous version is available (for example on a controller rebuilt from an image), the Steward picks any version that the plugin's site still lists.

**Why this priority**: Rollback is important for safe delegation but is needed less often than installs and approvals, and the Plugin Manager's existing downgrade path already covers the mechanics.

**Independent Test**: Install version B of a catalog plugin over version A, then roll back as a Steward. Confirm A is restored at the next window, and that **Roll back now** restores it immediately with a safe restart. Remove the previous version on disk, then confirm the Steward can choose any listed version.

**Acceptance Scenarios**:

1. **Given** a catalog plugin whose previous version is kept, **When** a Steward clicks **Roll back**, **Then** the action is queued and the previous version is restored at the next window.
2. **Given** the same situation, **When** the Steward clicks **Roll back now**, **Then** the previous version is restored and a safe restart is performed without waiting for the window.
3. **Given** no previous version is kept, **When** the Steward rolls back, **Then** they must choose a version the plugin's site lists, and the action cannot proceed without one.
4. **Given** a rollback, **When** it completes, **Then** the catalog entry and queue record show the version restored and who requested it.

---

### User Story 7 - Administrator and auditor see and control everything (Priority: P2)

An administrator reviews the access list after a plugin rollout and removes temporary Overall/Administer grants, because Stewards now handle plugin work. An auditor with Overall/SystemRead reads the catalog, requests, sites, queue, history and audit trail without being able to change them. The administrator can see every queued action, its source URL and SHA-256, who queued it and which request it came from, and can export the approval history of a request.

**Why this priority**: Visibility and attribution are what make delegation acceptable to security and compliance teams (G6) and the reason design partners would remove over-granted administrator rights.

**Independent Test**: Perform one request, approval, install and rollback. As an auditor, confirm every catalog, request, site, queue and history page is readable and that no change control is offered. As an administrator, confirm the audit trail records each action with the acting user and timestamp, and that the approval history of a request can be exported.

**Acceptance Scenarios**:

1. **Given** a user with Overall/SystemRead, **When** they open any catalog page, **Then** they can read it and see no controls that change it.
2. **Given** a completed install from a request, **When** the queue entry is viewed, **Then** it shows the plugin, resolved version, site, download URL, SHA-256, who queued it, the request it came from, status and timestamps.
3. **Given** any of the recorded events (catalog enabled or disabled, entry added/edited/removed, request filed/edited/approved/rejected, site added/edited/deleted/reordered, action queued, window started/finished, install/upgrade/rollback result), **When** it occurs, **Then** an audit record with the acting user and timestamp is written.
4. **Given** a request with approvals, **When** an exportable approval history is requested, **Then** it includes each approval's user and time, each edit, and the final decision.
5. **Given** a user with Overall/Read, **When** they query the queue, **Then** they see the same data as the Queue page, and the data is available in a machine-readable form.

---

### Edge Cases

- A Steward's approval of their own request: the requester's own approval counts as one of the two approvals (see Assumptions); a second, different approver is still required.
- The same user approves a request twice: the second approval is ignored, not counted.
- A request is edited after approvals were given: approvals are kept for justification-only edits and cleared when the plugin, version or source URL changes (see Assumptions).
- A request's source URL becomes unreachable after approval, before the window runs: the queued install is marked *Failed* with the reason and the catalog entry is kept.
- A catalog plugin is removed from the catalog while an install for it is queued: the queued action does not run and is marked *Cancelled — removed from catalog*.
- A plugin is removed from every site: an existing installed copy keeps running; upgrades and installs of it are marked *Failed — not listed on any site*.
- Two queued actions require the same dependency: the dependency is installed once.
- A window is scheduled while a previous window is still running: the new window does not start until the previous one finishes.
- The controller restarts or loses power during a window: queued actions that had not completed remain queued; actions that had completed are not repeated.
- A window has no queued actions and no *Latest patch* or *Latest* entries with newer versions: it completes without a restart.
- Running builds never stop for a safe restart; the restart waits for them to finish.
- A private site's signing certificate is replaced: its metadata is rejected until the new certificate is registered, and the change is recorded.
- A plugin file whose checksum does not match the site metadata is not installed, and the queue entry is marked *Failed — checksum mismatch*.
- A request for a plugin that is installed from a site the controller no longer lists: the request still shows the site it came from, with a warning.

## Requirements *(mandatory)*

### Functional Requirements

**Catalog**

- **FR-001**: Administrators MUST be able to turn the plugin catalog on or off from the security settings; it is off by default. Enabling it MUST be recorded in the audit log.
- **FR-002**: When the catalog is first turned on, every plugin already installed MUST become a catalog entry whose version policy is *Pinned* to its installed version.
- **FR-003**: Each catalog entry MUST hold: plugin identifier, version policy (*Pinned* to a version, *Latest patch*, or *Latest*), notes, the user who added it, when it was added, and the request it came from, if any.
- **FR-004**: Administrators MUST be able to add, edit and remove catalog entries directly. Removing an entry MUST NOT uninstall the plugin; it MUST stop further installs, upgrades and rollbacks of that plugin through the catalog.
- **FR-005**: Only a catalog plugin MAY be installed, upgraded or rolled back through the catalog. Installing a plugin that is not in the catalog through this path MUST be refused.

**Private update sites**

- **FR-006**: Users with Plugins/Install MUST be able to register a private update site with a display name, the address of its update metadata, its signing certificate (PEM), and optionally an access token and the name of the query parameter that carries it (default `token`).
- **FR-007**: The access token MUST be stored in protected form, MUST NOT be shown after it is saved, and MUST be used only when downloading or reading that site.
- **FR-008**: A private site's metadata MUST be accepted only if it is signed by the certificate registered with that site. Sites signed by the Jenkins project's certificate, including mirrors of it, MUST continue to work as they do today.
- **FR-009**: Private update sites MUST be checked before the Jenkins project's update site, in the order shown on the Sites page, which MUST allow reordering by drag.
- **FR-010**: **Test connection** on a site MUST show the number of plugins the site lists and the signature result.
- **FR-011**: The user who registered a site and administrators MUST be able to edit or delete it. Other Stewards MUST NOT edit or delete it. Deleting a site MUST NOT uninstall plugins installed from it.
- **FR-012**: Administrators MUST be able to convert an existing custom update site into a private site without changing its position in the order unless they choose to.

**Requests**

- **FR-013**: Any user with Overall/Read MUST be able to file a request, either for a plugin chosen from any registered site (with an optional version) or for a source address (update-site metadata or a direct plugin file link), together with a justification.
- **FR-014**: For a source address, the system MUST fetch it when the request is filed or edited and show a preview with the plugin identifier, version, required Jenkins version, dependencies and size.
- **FR-015**: If the source address does not yield a recognisable update site or plugin file, the preview MUST show the HTTP status, the content type and the first 2 KB of the response, and MUST NOT allow the request to be submitted as valid until a valid preview is obtained.
- **FR-016**: The request page MUST show reviewers the plugin, the version that would be installed, its dependencies, any active security warnings, and the site it comes from.
- **FR-017**: The requester MUST be able to edit a pending request's plugin, version, source address and justification. Every edit MUST appear in the request's history.
- **FR-018**: Approvals already given MUST remain on a request when only its justification is edited. Approvals MUST be cleared when the plugin, version or source address changes.
- **FR-019**: Users with Plugins/Install or Overall/Administer MUST be able to approve or reject a request. A request is *APPROVED* when it has two approvals from different users. A rejection MUST include a comment and closes the request as *REJECTED*.
- **FR-020**: When a request is approved, the requested plugin MUST become a catalog entry with policy *Latest patch*, or *Pinned* if the request asked for a pinned version. If an entry already exists for that plugin, the requested version MUST be queued under the existing entry's policy and no duplicate entry is created.

**Installs, upgrades and maintenance windows**

- **FR-021**: Users with Plugins/Install MUST be able to queue **Install**, **Upgrade** and **Roll back** actions for catalog plugins. Queued actions MUST NOT run until a maintenance window runs or an administrator clicks **Apply now**.
- **FR-022**: Administrators MUST be able to set a maintenance window as a recurring schedule, expressed in cron syntax, in the controller's time zone. By default no schedule is set, so queued actions wait for **Apply now**.
- **FR-023**: At each window the system MUST refresh every update site's metadata, resolve each queued action and each *Latest patch* or *Latest* entry to a version according to its policy, and install the plugin together with its required dependencies, using the same download, checksum and installation behaviour the Plugin Manager uses today.
- **FR-024**: A plugin that is a dependency MUST be installed without its own request or catalog entry.
- **FR-025**: A version with an active security warning MUST NOT be installed through the catalog. The queue entry MUST show *Skipped — security warning* with a link to the advisory.
- **FR-026**: After a window's installs complete, the system MUST perform a safe restart that waits for running builds to finish, as **Restart when no jobs are running** does today.
- **FR-027**: Administrators MUST be able to start the window immediately with **Apply now**, which performs the same steps as a scheduled window.

**Rollback**

- **FR-028**: Users with Plugins/Install MUST be able to roll back a catalog plugin. Rollback MUST restore the previous version kept by the Plugin Manager when one exists.
- **FR-029**: When no previous version is kept, the user MUST choose a version that the plugin's site still lists before the rollback can proceed.
- **FR-030**: Rollback MUST run at the next window, or immediately through **Roll back now**, which performs a safe restart.

**Queue and history**

- **FR-031**: The queue MUST show every queued, running and completed action with: plugin, resolved version, site, download address, SHA-256, who queued it, the request it came from, status and timestamps.
- **FR-032**: The queue MUST be visible to every user with Overall/Read and MUST be available in a machine-readable form to the same users.
- **FR-033**: Completed actions MUST be kept for 400 days.

**Permissions**

- **FR-034**: A new permission, Plugins/Install, MUST be created in a new Plugins permission group. It MUST be independent of Overall/Manage.
- **FR-035**: Permissions MUST be applied as follows: viewing the catalog, sites, queue and history requires Overall/Read; filing a request and editing one's own pending request requires Overall/Read; approving or rejecting a request requires Plugins/Install or Overall/Administer; registering a site and editing or deleting one's own site requires Plugins/Install; editing or deleting any site and reordering sites requires Overall/Administer; queuing install, upgrade or rollback of catalog plugins requires Plugins/Install; adding or removing catalog entries and changing version policy requires Overall/Administer; setting the maintenance window, clicking **Apply now**, and turning the catalog on or off requires Overall/Administer.
- **FR-036**: Overall/SystemRead MUST be able to read every catalog page and MUST NOT be offered any control that changes them.
- **FR-037**: Every action in Manage Jenkins → Plugins MUST remain available to Overall/Administer exactly as today. Nothing in this feature removes an existing capability.

**Audit and attribution**

- **FR-038**: The system MUST write an audit record, with the acting user and timestamp, for each of: catalog enabled or disabled; entry added, edited or removed; request filed, edited, approved or rejected; site added, edited, deleted or reordered; action queued; window started or finished; install, upgrade or rollback result. Audit records MUST be readable in the system log and in a dedicated audit log file.
- **FR-039**: Each download MUST be recorded in the system log at informational level with the plugin, version and source address, so that a window's activity can be followed by users with Overall/SystemRead.
- **FR-040**: The approval history of a request, including each approval's user and time, each edit, and the final decision, MUST be exportable.

**Security and network**

- **FR-041**: Every outbound request made by this feature (site metadata, plugin downloads, source-address previews) MUST use the controller's configured proxy settings.
- **FR-042**: A source-address preview MUST complete within 20 seconds or show a timeout message, and MUST read no more than 5 MB.
- **FR-043**: The catalog pages MUST use the existing Plugin Manager user interface components and MUST meet WCAG 2.1 AA.

**Rollout and configuration**

- **FR-044**: The feature MUST be off by default and MUST be enabled only by an administrator in the security settings.
- **FR-045**: Existing custom update sites MUST keep their current position and behaviour when this feature is enabled.
- **FR-046**: The existing system property that disables signature checks for all sites MUST continue to apply to all sites.
- **FR-047**: The catalog, its sites, the maintenance window and its entries MUST be configurable through configuration-as-code, in the same release.

### Key Entities *(include if feature involves data)*

- **Catalog Entry**: A plugin allowed to run on the controller. Holds the plugin identifier, version policy (*Pinned*, *Latest patch*, *Latest*), the pinned version when applicable, notes, who added it and when, and the request it came from, if any. There is at most one entry per plugin.
- **Catalog Request**: A user's ask for a plugin. Holds a sequential identifier, requester, plugin identifier, requested version, source address (if any), the preview result, justification, the list of approvals (user and time), status (*PENDING*, *APPROVED*, *REJECTED*), comments, and a history of edits and decisions.
- **Private Update Site**: A registered source of plugin metadata owned by a team. Holds a display name, metadata address, signing certificate, optional access token (protected), token parameter name, owner, creation time and position in the site order.
- **Queue Action**: A requested install, upgrade or rollback. Holds the plugin identifier, action type, resolved version, site, download address, SHA-256, who queued it, the related request, status (for example *Queued*, *Running*, *Installed*, *Skipped*, *Failed*, *Cancelled*) and timestamps.
- **Maintenance Window**: A recurring schedule, set by an administrator, at which queued actions run and entries with *Latest patch* or *Latest* policy are resolved. May be unset.
- **Audit Record**: An entry describing one attributable event, holding the acting user, the event, the affected object and the time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On design-partner controllers, the median time from a plugin request being filed to the plugin being installed is under 1 business day.
- **SC-002**: At least 90% of plugins that teams need on a shared controller are installed through the catalog without any user holding Overall/Administer taking an action on that plugin.
- **SC-003**: A maintenance window with 40 queued actions, including downloads and the safe restart, completes in under 15 minutes on design-partner controllers.
- **SC-004**: Zero plugin versions with an active security warning are installed through the catalog across all tests and design-partner controllers.
- **SC-005**: Every preview of a broken source address (sign-in page, 404, portal page) shows the HTTP status, content type and beginning of the response within 20 seconds, so that the requester can correct the link without contacting an administrator.
- **SC-006**: 100% of the events listed in FR-038 produce an audit record with the acting user and timestamp.
- **SC-007**: Design partners reduce the number of users holding Overall/Administer on their shared controllers by at least half within two quarters of rollout, measured against the count before rollout.
- **SC-008**: A requested plugin that is approved by two different reviewers appears in the install queue with its source address shown, and the request's approval history can be exported without a support ticket.
- **SC-009**: Median time from a bad upgrade being reported to the previous version being restored is under 5 minutes when **Roll back now** is used.

## Assumptions

The following decisions were made without a stakeholder answer, because no one was available to answer questions during this specification step. Each is a reasonable default taken from the PRD; reviewers should confirm or change them before planning.

- **Latest (cross-major) policy (PRD open question 1)**: The *Latest* policy exists in the data model and is available, but an administrator must explicitly enable it in the catalog settings (off by default). This satisfies Kestrel's need while keeping it hidden for Brightline's controllers by default. The default offering is *Pinned* and *Latest patch* only.
- **Maintenance window time zone (PRD open question 2)**: The window cron uses the controller's time zone only in v1. Arcadia's UTC schedule can be set by configuring the controller's time zone; per-schedule time zones are deferred.
- **Notifications (PRD open question 3)**: No email or chat notifications in v1. Requesters and Stewards follow status on the queue and request pages, and through the queue data endpoint.
- **Batch requests (PRD open question 4)**: Requests cover one plugin each in v1. A "starter kit" is filed as several requests.
- **Self-approval counts as one approval (PRD story S4)**: The requester may also approve their own request, and that approval counts as one of the two, because PRD story S4 has the requester (Tomasz) as one of the two sign-offs. Approvals must still come from two different users. This conflicts with the PRD's "approved by two reviewers" wording in G2, and Brightline's change board may require independent reviewers only; if so, that is a one-line change to FR-019 to be confirmed with that partner before general release.
- **Approvals across edits (PRD FR-13)**: Justification-only edits keep approvals. Changes to plugin, version or source address clear approvals, since the reviewers approved a specific artifact. This prevents approving one plugin version and installing another.
- **Requests without a valid preview**: A source-address request cannot be submitted until its preview succeeds. Plugin-from-a-site requests need no preview.
- **Concurrent windows**: A window that is due while another is running waits for it to finish; it does not run in parallel.
- **Download integrity**: Checksums from the site metadata for the resolved version are verified before installation, as they are today; no new signing scheme is introduced.
- **Plugin removal**: Uninstalling is out of scope for Stewards and remains an administrator action through the Plugin Manager.
- **Installation without restart**: Dynamic loading is not part of this feature; every install and rollback ends with a safe restart.
- **Scope**: Plugins remain controller-wide; per-folder or per-team plugin sets are out of scope.
- **Existing custom sites**: Administrator-configured update sites keep their position and behaviour; converting one to a private site is an explicit administrator action.
- **Retention**: Completed queue and history records are kept for 400 days, as the PRD requires; audit log retention follows the controller's log rotation.
- **Rollout**: The feature ships behind the off-by-default catalog setting in the weekly release targeted for mid-March 2027; design-partner rollout follows in April 2027 and the LTS baseline in June 2027.
- **Numbering**: Requirement identifiers are new (FR-001 to FR-047, SC-001 to SC-009) and do not match the PRD's FR-1 to FR-23. They are grouped by topic and carry the PRD's content, with permission, audit and configuration requirements gathered from the PRD's later sections. Use this spec's identifiers from here on.
- **Success-criteria targets**: Numeric targets (for example the 90% in SC-002 and the 50% in SC-007) are taken from the PRD goals or chosen as reasonable defaults where the PRD gave none; product owners should confirm them before the design-partner rollout.
- **Dependencies**: Relies on the existing update center, the Plugin Manager's installation and downgrade behaviour, the existing security warnings feed, the controller's proxy settings, and configuration-as-code support delivered in the same release train.
