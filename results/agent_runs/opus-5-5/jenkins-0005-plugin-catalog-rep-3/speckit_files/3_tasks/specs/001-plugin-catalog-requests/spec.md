# Feature Specification: Plugin Catalog & Self-Service Plugin Requests

**Feature Branch**: `001-plugin-catalog-requests`

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Plugin Catalog & Self-Service Plugin Requests' (v1.3, approved for build): give every shared controller a curated plugin catalog, a Plugin Steward role that can install and upgrade what the catalog allows, private update sites for in-house plugins, and a request flow so any user can ask for a plugin and have it land at the next maintenance window, without filing a ticket with the one person who holds Overall/Administer."

## Overview

On a shared Jenkins controller, only Overall/Administer holders can install, upgrade or downgrade plugins, add update sites or upload plugin files. Large organisations therefore route dozens of "please install plugin X" tickets a month through a few administrators (Arcadia: ~45/month, median 4 business days), hand out temporary Overall/Administer grants that are never revoked (Kestrel: 11 found in one review), hand-upload internal plugin builds on every controller (Northwind: 9 controllers), hand-edit update-site configuration (Arcadia), and track change-board sign-offs in spreadsheets (Brightline).

This feature adds, as an opt-in addition to the existing Plugin Manager:

- a **plugin catalog**: the administrator-curated list of plugins that may be installed through self-service, each with a version policy;
- a **Plugin Steward** role (new permission *Plugins/Install* in a new *Plugins* permission group) that installs, upgrades and rolls back catalog plugins and reviews requests;
- **private update sites** that teams register for their internal plugins and internal builds of public plugins;
- a **request flow** in which any user asks for a plugin and two independent reviewers approve it;
- an **install queue** applied at administrator-defined **maintenance windows**, with a full, attributable history.

Plugin installation is equivalent to running arbitrary code on the controller. The specification therefore treats every path by which code can reach the controller (approval rules, site registration, site ordering, source URLs, dependency resolution, rollback targets) as a security boundary. Where the PRD's wording would let a single non-administrator bring arbitrary code onto the controller, or expose secrets, this specification tightens it. Each such change is listed under *Decisions that refine the PRD* in Assumptions.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Administrator enables the catalog and delegates plugin installs to Stewards (Priority: P1)

An administrator turns on the plugin catalog. Every plugin already installed becomes a catalog entry pinned to its installed version. The administrator adds a few more entries, grants *Plugins/Install* to platform leads, and sets a maintenance window (e.g. Tuesdays and Thursdays 05:00 UTC). A Steward then clicks **Install** or **Upgrade** on a catalog entry. The action is queued, and at the next window the controller installs it with its required dependencies and restarts safely. Nobody holding Overall/Administer is involved after the initial setup.

**Why this priority**: This is the core value: plugin changes without an administrator, inside an administrator-defined boundary. Every other story builds on the catalog, the Steward permission, the queue and the window.

**Independent Test**: On a controller with the catalog enabled, an administrator adds an entry and sets a window. A user who has only *Plugins/Install* and Overall/Read queues an install. Run the window and confirm the plugin and its dependencies are installed, the controller restarted after running builds finished, and the queue and audit record show who did what.

**Acceptance Scenarios**:

1. **Given** the catalog is off and 120 plugins are installed, **When** an administrator turns the catalog on, **Then** 120 catalog entries exist, each *Pinned* to its installed version, and an audit record names the administrator.
2. **Given** a catalog entry for a plugin that is not installed, **When** a Steward clicks **Install**, **Then** a queue entry with status *Queued*, the Steward's name and a timestamp appears, and nothing is installed before the next window.
3. **Given** queued actions and a window schedule, **When** the window starts, **Then** update-site metadata is refreshed, each action is resolved to a version, the plugin and its missing or outdated required dependencies are downloaded and checksum-verified, each queue entry moves to *Installed* (or a failure status with reason), and a safe restart follows that waits for running builds.
4. **Given** no window schedule is configured (the default), **When** actions are queued, **Then** they stay *Queued* until an administrator clicks **Apply now**.
5. **Given** a user with Overall/Read but not *Plugins/Install*, **When** they try to queue an install, upgrade or rollback (through the UI or by a direct request to the endpoint), **Then** the action is refused and nothing is queued.
6. **Given** a Steward, **When** they try to add, edit or remove a catalog entry, change a version policy, change the window, click **Apply now**, or uninstall a plugin, **Then** each is refused; only administrators can do these.
7. **Given** a plugin that is installed but has no catalog entry, **When** a Steward views the catalog, **Then** no install, upgrade or rollback action is available for it.

---

### User Story 2 - A developer requests a plugin and two reviewers approve it (Priority: P1)

Ola, a developer, opens **Plugin Catalog → Request a plugin**, searches for `pipeline-graph-view`, picks version 3.4 and writes a justification. The request page shows reviewers the plugin, the version that would be installed, its dependencies, any active security warnings and the site it comes from. Two reviewers other than Ola (Stewards or administrators) approve. The plugin joins the catalog with policy *Latest patch* and is queued. Ola follows the queue entry from *Queued* to *Installed*. The approval history can be exported for a change board.

**Why this priority**: This removes the ticket queue, which is the main pain point, and it is how the catalog grows without an administrator while keeping a two-person rule (Brightline).

**Independent Test**: As a user with only Overall/Read, file a request for a plugin listed on a configured site. Approve it as two other users with *Plugins/Install*. Confirm the catalog entry and queue entry are created, the requester can see the queue entry, and the exported history lists every event with user and time.

**Acceptance Scenarios**:

1. **Given** a user with Overall/Read, **When** they file a request for a plugin from a registered site with an optional version and a justification, **Then** a pending request with a sequential id is created and audited.
2. **Given** a pending request, **When** a reviewer opens it, **Then** they see the plugin id and name, the exact version that would be installed, its required dependencies (with which would be newly installed or upgraded), active security warnings for that version and its dependencies, and the source site.
3. **Given** a pending request filed by Tomasz, **When** Tomasz (a Steward) approves it, **Then** the approval is refused because a requester cannot approve their own request, and the request still needs two approvals from other users.
4. **Given** a pending request with one approval from Rita, **When** Rita approves again, **Then** the second approval does not count; two approvals from two distinct eligible users are required.
5. **Given** a pending request with one approval, **When** a second distinct eligible reviewer approves, **Then** the request becomes *Approved*. If no catalog entry exists, one is created with policy *Latest patch* (or *Pinned* if the request asked to pin), recording the request. If one exists, the requested version is queued under the existing entry's policy. An install action is queued.
6. **Given** a pending request, **When** an eligible reviewer rejects it with a comment, **Then** the request is *Rejected*, closed to further approvals and edits, and the comment is visible to the requester. A rejection without a comment is refused.
7. **Given** a pending request with one approval, **When** the requester edits only the justification, **Then** the existing approval is kept and the edit appears in the history.
8. **Given** a pending request with one or more approvals, **When** the requester changes the plugin, the version, the source URL or the source site, or when a refresh of the source shows the artifact has changed, **Then** all existing approvals are withdrawn, the history records the change and the withdrawn approvals, and the request needs two fresh approvals.
9. **Given** an approved or rejected request, **When** anyone tries to edit it, **Then** the edit is refused.
10. **Given** a request whose resolved version has an active security warning, **When** a reviewer views it, **Then** the warning and a link to the advisory are shown prominently.
11. **Given** any request, **When** a user with Overall/Read exports its history, **Then** they receive a downloadable record of filing, every edit (with the before and after of changed fields), every approval and withdrawal, the rejection or approval outcome, and the resulting queue actions, each with user and timestamp.

---

### User Story 3 - Approved plugins stay patched automatically (Priority: P2)

`pipeline-graph-view` 3.4.1 is released with a bug fix. Because the catalog entry's policy is *Latest patch*, the next maintenance window installs 3.4.1 without a new request.

**Why this priority**: Keeping current with fixes without paperwork (G4) is the main reason Kestrel will drop its temporary admin grants. It depends on the catalog and windows from Story 1.

**Independent Test**: Create an entry with policy *Latest patch* for an installed plugin. Publish a newer patch version and a newer minor version on a test site. Run the window and confirm only the newest patch version is installed.

**Acceptance Scenarios**:

1. **Given** an entry with policy *Latest patch* at installed version 3.4 and the site lists 3.4.1, 3.4.2 and 3.5, **When** the window runs, **Then** 3.4.2 is installed and 3.5 is not.
2. **Given** an entry with policy *Latest*, **When** the window runs, **Then** the newest version listed by the entry's site is installed, including across major versions.
3. **Given** an entry with policy *Pinned* to 2.1 and 2.2 is available, **When** the window runs, **Then** nothing changes for that plugin.
4. **Given** the newest eligible version has an active security warning, **When** the window runs, **Then** that version is not installed. The queue shows *Skipped — security warning* with a link to the advisory, and the newest eligible version without warnings that is newer than the installed version is installed instead, if one exists.
5. **Given** a plugin whose version string has no recognisable major.minor prefix (e.g. `760.v1a2b3c` style), **When** its policy is *Latest patch*, **Then** versions are grouped by the leading numeric component(s) as described in Assumptions, and the behaviour is shown on the entry so the Steward knows what *Latest patch* means for that plugin.
6. **Given** an automatic policy upgrade would require a dependency to move to a version with an active security warning, or would require a newer Jenkins core than the controller runs, **When** the window runs, **Then** the upgrade is skipped with the reason recorded on the queue entry.

---

### User Story 4 - A team installs its internal plugins from a private update site (Priority: P2)

Priya, Northwind's platform lead and a Steward, registers the private update site `northwind-plugins` (their Artifactory repository). She provides the site's metadata URL and signing certificate, and an access token. After a second reviewer approves the site, internal plugins on that site can be requested and installed like any other catalog plugin. The catalog entry for `git` is bound to `northwind-plugins`, so the controller installs Northwind's patched `5.7.0-nw3` and, under *Latest patch*, picks up `5.7.1-nw1` when it is published.

**Why this priority**: In-house plugins as first-class citizens (G5) remove manual `.hpi` uploads on many controllers. Private sites are also where the most new trust is introduced, so the rules here are security-critical.

**Independent Test**: Register a test site that serves signed metadata, with a certificate and a token. Approve it as a second user. Test the connection. Request and install a plugin from it, and confirm the download used the token, the token never appears in any page, API response or log, and metadata signed by a different certificate is rejected.

**Acceptance Scenarios**:

1. **Given** a Steward, **When** they register a site with display name, metadata URL (HTTPS), signing certificate (PEM) and optionally an access token and token parameter name (default `token`), **Then** the site is created in state *Pending approval*, owned by that Steward, audited, and not used to resolve or download anything until approved.
2. **Given** a site pending approval, **When** an administrator, or a Steward other than the owner, approves it, **Then** it becomes *Active* and is used for resolution in its configured position.
3. **Given** an active site, **When** **Test connection** is clicked, **Then** the metadata is fetched and the number of plugins found and the signature-verification result (valid / invalid / certificate mismatch / expired) are shown.
4. **Given** an active site whose metadata is not signed by the certificate registered with that site, **When** metadata is refreshed, **Then** the metadata is rejected, the previously loaded metadata (if any) is kept, and an error is shown on the Sites page.
5. **Given** a site with a token, **When** metadata or a plugin is downloaded from the site's own host, **Then** the token is sent. **When** the metadata points a plugin to a different host, **Then** the token is not sent to that host.
6. **Given** a site with a token, **When** anyone views the Sites form, the queue page, the queue API, request pages, the system log or the audit log, **Then** the token value never appears; URLs are shown with the token removed or masked.
7. **Given** the site owner, **When** they change the site's URL, certificate or (for a site that is not yet approved) anything else, **Then** a change to URL or certificate puts the site back into *Pending approval* (keeping its last approved configuration in use meanwhile) and requires approval by another Steward or an administrator. Changes to display name, token or token parameter take effect immediately and are audited.
8. **Given** a Steward who does not own a site, **When** they try to edit, delete or reorder it, **Then** the action is refused. Administrators can edit, delete and reorder any site.
9. **Given** a site is deleted, **When** plugins installed from it remain installed, **Then** they stay installed, catalog entries bound to the site show *Source site removed*, and install, upgrade and rollback for those entries are unavailable until an administrator rebinds them.
10. **Given** an existing custom site configured by hand by an administrator, **When** the catalog is enabled, **Then** that site is untouched and keeps its position. An administrator can convert it with **Manage as private site**, which makes it an active private site owned by that administrator.

---

### User Story 5 - A developer requests a plugin from a vendor URL and gets a useful preview (Priority: P3)

Ola needs a vendor's test-report plugin published on the vendor's portal. In the request form Ola pastes the vendor's URL (an update-site metadata URL or a direct `.hpi`/`.jpi` link). Jenkins fetches it and shows the plugin id, version, required Jenkins core, dependencies, size and the artifact's SHA-256 so reviewers see exactly what they approve. When the link is wrong (a login page, a 404, a portal landing page), the preview shows the HTTP status, content type and the start of the response, so Ola can fix the link without asking anyone.

**Why this priority**: Malformed vendor links were the #2 reason plugin tickets bounced back (Arcadia). It is valuable but narrower than the site-based flow, and it introduces the controller fetching user-supplied URLs, which needs careful bounds.

**Independent Test**: File requests with (a) a direct plugin file URL, (b) an update-site metadata URL, (c) a URL returning a 404, (d) a URL returning an HTML login page, (e) a URL to a loopback or private-network address. Confirm (a) and (b) show parsed previews with SHA-256, (c) and (d) show status, content type and a safely rendered excerpt, and (e) is refused without a fetch.

**Acceptance Scenarios**:

1. **Given** a direct plugin file URL, **When** the request is filed or the URL is edited, **Then** the file is fetched (following redirects, through the controller's proxy settings) and the preview shows plugin id, name, version, required core, dependencies, size and SHA-256.
2. **Given** an update-site metadata URL (plain or wrapped in the standard update-center callback), **When** the request is filed, **Then** the requester chooses the plugin from that metadata and the preview shows the same details for the chosen plugin.
3. **Given** a URL that does not return a recognisable plugin or update site, **When** the request is filed, **Then** the preview shows the HTTP status, content type and the first 2 KB of the response as escaped plain text, never rendered as markup, and the request cannot be approved until a valid preview exists.
4. **Given** a URL whose host resolves to a loopback, link-local, private-network or otherwise non-public address (initially or after any redirect), or whose scheme is not HTTP(S), **When** the request is filed, **Then** no response content is fetched or shown and the requester sees "This address is not allowed for source URLs", unless an administrator has allow-listed that host.
5. **Given** a slow or large response, **When** the preview has taken 20 seconds or read 5 MB without completing, **Then** the fetch stops and the preview says so (timeout or size limit), without blocking other users. A direct plugin file larger than 5 MB is downloaded in full only for computing its SHA-256 and reading its manifest, up to a separate cap stated in Assumptions.
6. **Given** an approved source-URL request, **When** the window installs it, **Then** the downloaded artifact's SHA-256 must equal the SHA-256 shown to reviewers at approval. On mismatch the install fails with *Artifact changed since approval* and nothing is installed.
7. **Given** a source URL whose metadata is an update site, **When** it is installed, **Then** that metadata must be signed by a certificate the controller already trusts (Jenkins project certificate, an installed root CA, or an active private site's certificate); unsigned metadata cannot be approved.

---

### User Story 6 - A Steward rolls back a bad upgrade (Priority: P3)

After a window installs `slack 760.v1`, notifications stop for Kestrel's payments team. Their Steward clicks **Roll back** on the catalog entry. The previous version is restored at the next window, or right away with **Roll back now**, which schedules a safe restart.

**Why this priority**: A safety net for automatic patching. It is needed before broad rollout but not for the first usable slice.

**Independent Test**: Upgrade a catalog plugin through a window, then roll back with and without **Roll back now**. On a controller without a previous version kept, roll back by choosing a listed version. Confirm the version, queue entries, restarts and audit records.

**Acceptance Scenarios**:

1. **Given** a catalog plugin upgraded through the catalog with a previous version kept by the Plugin Manager, **When** a Steward clicks **Roll back**, **Then** a rollback is queued and at the next window the previous version is restored.
2. **Given** the same, **When** the Steward clicks **Roll back now**, **Then** the rollback is applied and a safe restart is scheduled immediately (waiting for running builds), and the action is audited as an immediate rollback.
3. **Given** no previous version is kept, **When** the Steward rolls back, **Then** they pick from versions older than the installed one that the entry's site still lists; versions with active security warnings and versions requiring a newer core than the controller runs are not offered.
4. **Given** an entry with policy *Latest patch* or *Latest* that has just been rolled back, **When** the next window runs, **Then** the plugin is not automatically upgraded back to the version rolled back from. The entry shows *Held after rollback* until a Steward clears the hold or a newer version than the rolled-back-from version is released.
5. **Given** a plugin whose entry was removed from the catalog, **When** a Steward tries to roll it back, **Then** the action is refused.

---

### User Story 7 - Auditors and requesters follow everything that happened (Priority: P3)

An auditor with Overall/SystemRead reads the catalog, requests, sites, queue, history and audit log, all read-only. A requester with Overall/Read sees the queue to know when their plugin lands. Every action names the user who performed it.

**Why this priority**: Attribution (G6) and the change-control export are required by regulated partners. Most of it falls out of the earlier stories; this story ensures it is complete and consistent.

**Independent Test**: Perform one of each auditable action as different users, then as an Overall/SystemRead user confirm every page is visible, no change is possible, and each action appears in the audit log with user and timestamp.

**Acceptance Scenarios**:

1. **Given** a user with Overall/SystemRead, **When** they open any catalog page, **Then** they see its full content (except secrets) with no controls that change state, and direct change requests are refused.
2. **Given** a user with Overall/Read, **When** they open **Plugin Catalog → Queue** or its machine-readable API, **Then** they see every queued, running and completed action with plugin, resolved version, site, download URL with any token removed, SHA-256, who queued it, the originating request, status and timestamps.
3. **Given** completed actions older than 400 days, **When** history cleanup runs, **Then** they are removed from the queue history, while audit-log records follow the controller's log retention.
4. **Given** any auditable event (catalog enabled/disabled, entry added/edited/removed, request filed/edited/approved/approval withdrawn/rejected, site added/edited/approved/deleted/reordered, action queued, window started/finished, install/upgrade/rollback result, immediate rollback), **When** it occurs, **Then** an audit record with the acting user (or *SYSTEM* for scheduled windows), timestamp and event details is written.

---

### Edge Cases

- **Request for a plugin with no catalog entry where the version needs a newer Jenkins core**: the preview and request page show the incompatibility and the request cannot be approved.
- **Dependency not in the catalog**: required dependencies are installed or upgraded with the plugin (FR-030) without their own requests, but they are shown to reviewers before approval and each one is resolved under the dependency-source rule (FR-022). A dependency with an active security warning blocks the install.
- **Plugin id shadowing**: a private site lists a plugin id that also exists on the Jenkins project site (e.g. `git`). It is used only for catalog entries explicitly bound to that site through an approved request or by an administrator. Simply registering the site, or reordering sites, never changes which artifact an existing entry or another entry's dependency installs.
- **Two private sites list the same id**: the entry's bound site decides. For new requests the default suggestion follows the Sites order, and the reviewer sees which site was chosen.
- **Request for a plugin already in the catalog**: the request still requires two approvals; on approval the requested version is queued under the existing entry's policy (a *Pinned* entry is not re-pinned by a request; only administrators change policy).
- **Duplicate pending requests for the same plugin**: the requester is warned and can link to the existing request; both may proceed.
- **Catalog turned off**: queued actions are not run; private sites stop being used for resolution and downloads; data is kept and reappears when turned back on. Administrators keep using Manage Jenkins → Plugins as before.
- **Window starts while a previous window or an Apply now is still running**: the new run is skipped and recorded.
- **Metadata refresh fails for a site at window time**: actions that depend on that site are marked *Failed — site unavailable* and re-queued for the next window; other actions proceed.
- **Download or checksum failure**: the queue entry shows *Failed* with the reason; no partial plugin is left in place; the failure does not stop other actions; if nothing was installed in the window, no restart happens.
- **Controller restarted outside a window with queued actions**: queued actions remain queued; actions that were running are marked *Interrupted* and re-queued.
- **Signature verification disabled controller-wide** (the existing `noSignatureCheck` system property): applies to all sites as today. Catalog pages show a persistent warning that site signatures are not being checked.
- **Requester loses Overall/Read or a reviewer loses Plugins/Install while a request is pending**: approvals already given stay valid (they were valid when given); a user who no longer has the permission cannot add approvals.
- **Reviewer gives an approval and the request's source artifact then changes** (detected by re-preview or at install): approvals are withdrawn (pending) or the install fails (approved), as in User Story 2 scenario 8 and User Story 5 scenario 6.
- **Preview response contains markup or script**: it is shown as escaped plain text only.
- **Very many catalog entries** (several hundred, e.g. after initial import): the catalog page remains usable with search and filtering.
- **Cron schedule invalid**: saving is refused with the validation message. Schedules may name a time zone using the existing Jenkins cron syntax.

## Requirements *(mandatory)*

### Functional Requirements

#### Catalog

- **FR-001**: Administrators MUST be able to turn the plugin catalog on and off in the controller's security configuration. It MUST be off by default, and each change MUST be audited.
- **FR-002**: When the catalog is turned on for the first time, the system MUST create a catalog entry for every installed plugin with policy *Pinned* to its installed version. Each entry's source site is the site the plugin is currently listed on (first in site order), or *none* if it is not listed on any site.
- **FR-003**: A catalog entry MUST record plugin id, version policy (*Pinned* to a version, *Latest patch*, or *Latest*), pinned version where applicable, bound source site, notes, who added it and when, and the originating request if any.
- **FR-004**: Only administrators MUST be able to add, edit and remove catalog entries, change version policies and rebind an entry to a different source site. Removing an entry MUST NOT uninstall the plugin. It MUST stop further catalog installs, upgrades and rollbacks of that plugin and cancel its queued actions.
- **FR-005**: Approving a request MUST create a catalog entry with policy *Latest patch*, or *Pinned* to the requested version if the request asked to pin. The entry is bound to the source site shown to reviewers. If an entry already exists, the requested version MUST be queued under the existing entry's policy and binding.

#### Permissions

- **FR-006**: The system MUST introduce a new permission *Plugins/Install* in a new *Plugins* permission group, independent of Overall/Manage, and not implied by any existing permission other than Overall/Administer.
- **FR-007**: The system MUST enforce the permissions in this table on every page, form submission and API endpoint, not only by hiding controls:

  | Action | Allowed for |
  |---|---|
  | View catalog, sites list, requests, queue, history | Overall/Read |
  | File a request; edit own pending request | Overall/Read |
  | Approve / reject a request (not one's own) | Plugins/Install, Overall/Administer |
  | Register a private site; edit/delete/reorder own site | Plugins/Install |
  | Approve a site or a site URL/certificate change (not one's own) | Plugins/Install, Overall/Administer |
  | Edit/delete/reorder any site; Manage as private site | Overall/Administer |
  | Queue install, upgrade, rollback; Roll back now; clear rollback hold | Plugins/Install |
  | Add/edit/remove entries, change policy, rebind source site | Overall/Administer |
  | Set window, Apply now, turn catalog on/off, allow-list source-URL hosts | Overall/Administer |
  | Everything in Manage Jenkins → Plugins | Overall/Administer (unchanged) |

- **FR-008**: Users with Overall/SystemRead MUST see every catalog page and its data read-only, with secrets excluded.
- **FR-009**: All state-changing actions MUST be protected by the controller's standard cross-site request forgery protection and MUST NOT be triggerable by simply following a link.
- **FR-010**: The administrator documentation and the permission description shown in authorization settings MUST state that *Plugins/Install* allows running new code on the controller within the limits of the catalog and the approval rules, so administrators grant it knowingly.

#### Private update sites

- **FR-011**: Stewards MUST be able to register a private update site with display name, HTTPS metadata URL, signing certificate (PEM), and optionally an access token and the token's query-parameter name (default `token`).
- **FR-012**: A newly registered site, and any later change to its URL or certificate, MUST take effect only after approval by an eligible user other than the site's owner (FR-007). Until then the last approved configuration (or none) remains in use.
- **FR-013**: A private site's metadata MUST be accepted only if it is signed by the certificate registered with that site. Sites signed by the Jenkins project's certificate, and existing hand-configured custom sites, MUST keep working as today. An invalid PEM, or a certificate that is expired at registration, MUST be refused with a clear message.
- **FR-014**: **Test connection** MUST fetch the site's metadata and show the number of plugins found and the signature-verification result, without changing the loaded metadata unless verification succeeds.
- **FR-015**: Private sites MUST be listed on the Sites page in an order that determines the default site suggested when a request names a plugin id offered by several sites. Private sites come before the Jenkins project site. Site order MUST NOT change the artifact installed for an existing catalog entry or for its dependencies (see FR-022).
- **FR-016**: The access token MUST be stored encrypted, MUST never be rendered back in any form, page, API response, export or log, and MUST be sent only on requests to the same scheme, host and port as the site's metadata URL. Any URL containing the token MUST be shown and logged with the token removed or masked.
- **FR-017**: Deleting a site MUST NOT uninstall plugins installed from it. Entries bound to it MUST show that the source is gone and MUST NOT be installable, upgradable or roll-back-able until an administrator rebinds them.
- **FR-018**: Administrators MUST be able to convert an existing hand-configured custom site into a private site (**Manage as private site**) without changing it otherwise. Unconverted custom sites MUST be left untouched and keep their position.

#### Requests

- **FR-019**: Any user with Overall/Read MUST be able to file a request naming either a plugin from an active site (with an optional version and an optional "pin this version" choice) or a source URL (update-site metadata or direct `.hpi`/`.jpi` file), plus a mandatory justification.
- **FR-020**: For a source URL, the system MUST fetch it when the request is filed or the URL edited, and MUST show a preview with plugin id, name, version, required core, dependencies, size and SHA-256. If the response is not a recognisable plugin or update site, the preview MUST show HTTP status, content type and the first 2 KB of the response as escaped plain text. The fetch MUST:
  - use only HTTP or HTTPS;
  - refuse destinations (initial or after any redirect) that resolve to loopback, link-local, private-network, multicast or otherwise non-public addresses, unless the host is on an administrator-maintained allow-list;
  - follow at most 5 redirects;
  - use the controller's proxy settings;
  - stop after 20 seconds and after 5 MB for preview content.
- **FR-021**: The request page MUST show reviewers the plugin, the exact version that would be installed, its required dependencies (each with the version and site it would come from and whether it is new or an upgrade), active security warnings for the plugin and each dependency with advisory links, core compatibility, and the source site or URL with SHA-256.
- **FR-022**: Resolution MUST be deterministic and match what reviewers saw. A catalog entry's plugin MUST be resolved only from its bound site. Its required dependencies MUST be resolved from the entry's bound site if that site lists them, otherwise from the Jenkins project site, and never from other private sites. A dependency id that the bound site does not list and the Jenkins project site does not list MUST fail resolution with a clear message.
- **FR-023**: The requester MUST be able to edit a pending request's plugin, version, pin choice, source URL and justification. Edits to justification alone MUST keep existing approvals. Any edit that changes what would be installed (plugin, version, pin choice, source site or URL, or the source artifact's SHA-256) MUST withdraw all existing approvals. Every edit and withdrawal MUST appear in the request's history with before and after values.
- **FR-024**: A request MUST become *Approved* only when it has approvals from two distinct users, neither of whom is the requester, each holding *Plugins/Install* or Overall/Administer at the time of approval, given against the request's current content. A request MUST NOT be approvable while it has no valid preview (source-URL requests), while the version that would be installed has an active security warning, or while it requires a newer core than the controller runs.
- **FR-025**: An eligible reviewer other than the requester MUST be able to reject a pending request with a mandatory comment. A rejection closes the request.
- **FR-026**: Approved and rejected requests MUST be read-only. The full request history MUST be exportable by anyone who can view it, in a human-readable and a machine-readable format, including all events with user and timestamp.
- **FR-027**: An approved request MUST result in the catalog change of FR-005 and an install action in the queue, both linked to the request.

#### Installs, upgrades and maintenance windows

- **FR-028**: Stewards MUST be able to queue **Install** (entry not installed) or **Upgrade** (newer version allowed by the entry's policy) for catalog entries. Queued actions run at the next maintenance window.
- **FR-029**: Administrators MUST be able to set the maintenance window as a cron-style schedule (with optional time zone), or leave it unset (default), in which case queued actions run only when an administrator clicks **Apply now**.
- **FR-030**: At each window (or Apply now), the system MUST:
  1. refresh metadata for every site in use;
  2. resolve each queued action, and each *Latest patch* / *Latest* entry not under a rollback hold, to a version per its policy and FR-022;
  3. install it together with missing or outdated required dependencies the way the Plugin Manager installs plugins today, verifying checksums from the site metadata (or the approved SHA-256 for source-URL installs);
  4. perform a safe restart, waiting for running builds, if anything was installed.
- **FR-031**: The system MUST NOT install, through any catalog path (request, install, upgrade, automatic policy update, rollback or dependency), a plugin version that has an active security warning in the update center's warnings feed at the time of installation. The affected queue entry MUST show *Skipped — security warning* with a link to the advisory.
- **FR-032**: Each window MUST complete its actions independently: one action's failure MUST NOT prevent others. Failed actions MUST record a reason. A partially downloaded plugin MUST never be left installed.
- **FR-033**: Only one window or Apply now run MUST execute at a time.

#### Rollback

- **FR-034**: Stewards MUST be able to roll back a catalog plugin to the previous version kept by the Plugin Manager. If none is kept, they MUST be able to pick an older version that the entry's bound site still lists, excluding versions with active security warnings or incompatible core requirements.
- **FR-035**: Rollbacks MUST run at the next window, or immediately with **Roll back now**, which schedules a safe restart.
- **FR-036**: After a rollback, automatic policy upgrades for that entry MUST be held so the rolled-back-from version is not reinstalled, until a Steward clears the hold or a newer version is released.

#### Queue, history and audit

- **FR-037**: **Plugin Catalog → Queue** MUST show every queued, running and completed action with plugin, action type, resolved version, site, download URL (token removed), SHA-256 of the installed artifact, who queued it (or *policy* for automatic updates), originating request, status (*Queued*, *Running*, *Installed*, *Failed*, *Skipped — security warning*, *Cancelled*, *Interrupted*) and timestamps. The same data MUST be available in machine-readable form at the catalog's queue API endpoint to users with Overall/Read.
- **FR-038**: Completed actions MUST be kept in history for 400 days and then removed.
- **FR-039**: The system MUST write an audit record for every event listed in User Story 7 scenario 4, with acting user, timestamp and details, to a dedicated audit logger and a dedicated audit log file under the controller's home directory. Secrets MUST never appear in audit records.
- **FR-040**: Each download MUST be logged in the system log at informational level as plugin, version and URL (token removed).

### Key Entities *(include if feature involves data)*

- **Catalog**: Controller-wide setting holding on/off state, catalog entries, maintenance-window schedule and the source-URL host allow-list.
- **Catalog entry**: A plugin that may be managed through the catalog. Holds plugin id, version policy (*Pinned* / *Latest patch* / *Latest*), pinned version, bound source site, notes, added by/at, originating request, rollback hold.
- **Plugin request**: A user's ask for a plugin. Holds sequential id, requester, plugin id or source URL, chosen site, version and pin choice, preview (parsed details with SHA-256, or error details), justification, approvals (user, time, content version approved), status (*Pending* / *Approved* / *Rejected*), comments and an append-only history.
- **Private update site**: A team-registered source of plugin metadata. Holds id, display name, metadata URL, signing certificate, encrypted access token, token parameter name, owner, created at, approval state (*Pending approval* / *Active*), pending change (if any), last approved configuration and position in the Sites order.
- **Queue entry**: One install, upgrade or rollback action. Holds id, plugin id, action type, resolved version, site, download URL (token removed), SHA-256, queued by, originating request, status, reason and timestamps (queued, started, finished).
- **Audit record**: An immutable event with type, acting user, timestamp and details.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For design partners, median time from a request being filed to the plugin being installed is under 1 business day, down from 4 business days.
- **SC-002**: Design partners' "please install plugin X" tickets to their central teams drop by at least 80% within three months of rollout.
- **SC-003**: The number of Overall/Administer holders on design-partner controllers falls, with no temporary Overall/Administer grants for plugin work in their next access review.
- **SC-004**: Zero plugin versions with an active security warning are installed through the catalog, verified across all queue history.
- **SC-005**: 100% of catalog-introduced plugins (excluding those present at enablement) trace to either an administrator action or a request with two approvals from two users other than the requester.
- **SC-006**: 100% of requests, approvals, site changes, installs, upgrades and rollbacks have an audit record naming the acting user, and a full request history can be exported in under 1 minute.
- **SC-007**: No site access token appears in any page, API response, export or log, verified by automated search of all outputs in acceptance testing.
- **SC-008**: Requesters can fix a wrong vendor link without help in at least 90% of cases, measured by malformed-link requests that are corrected by the requester rather than bounced by a reviewer.
- **SC-009**: A source-URL preview completes, or reports a timeout, within 20 seconds in 100% of cases.
- **SC-010**: A maintenance window with 40 queued actions completes, including downloads and safe restart, in under 15 minutes on design-partner controllers (excluding time spent waiting for running builds).
- **SC-011**: Patch releases of *Latest patch* entries are installed at the first window after release with no new request in at least 95% of cases (excluding skips for security warnings or holds).
- **SC-012**: All catalog pages pass WCAG 2.1 AA checks.

## Assumptions

### Decisions on the PRD's open questions

- **Latest (cross-major) policy** (open question 1): Offered, but only administrators can set it, because only administrators change policy (FR-004). Requests can ask only for *Latest patch* (default) or *Pinned*. This meets Kestrel's need without letting requests opt into cross-major upgrades (Brightline's concern).
- **Window time zone** (open question 2): The schedule uses the existing Jenkins cron syntax, which already lets a schedule name a time zone. Without one, the controller's time zone applies.
- **Notifications** (open question 3): No email/Slack notifications in v1. Status is followed on the request page and the queue (and its API, which teams can poll).
- **Batch requests** (open question 4): Out of scope for v1. A request names one plugin; its required dependencies come along automatically.

### Decisions that refine the PRD (security)

These keep the PRD's goals (G2 "every entry is there because an administrator added it or two reviewers approved it", G3, G6) true against misuse. They should be confirmed with the PRD owner during `/speckit-clarify` or planning.

- **Approvals exclude the requester and require two distinct users** (refines FR-14 and story S4). In S4, Tomasz filed the request and also approved it. Under this spec his approval does not count, and Rita plus one other eligible reviewer must approve. Otherwise a single Steward could bring in a plugin with one other signature, which defeats a two-sign-off change board.
- **Approvals are withdrawn when what would be installed changes** (refines FR-13). The PRD keeps approvals through all edits, so that a typo fix doesn't restart the request. That would let a requester swap the plugin, version or source URL after approval and install something nobody reviewed. Justification-only edits keep approvals, which preserves the intent of the Arcadia feedback.
- **Plugin resolution is bound per catalog entry, not by global "first site wins" order** (refines FR-7 and design §7.2). With global ordering, any Steward who registers a site listing `git` (or any dependency id such as a common library plugin) would silently replace that plugin, and its dependents, on the next window across the controller. That is controller-wide code injection by one person. Under this spec, Northwind's fork wins exactly where it should: the `git` entry is bound to `northwind-plugins` by an approved request or by an administrator. The Sites order only decides which site is suggested by default when filing a request.
- **Dependencies resolve from the entry's own site, then the Jenkins project site** (refines §7.2). Other teams' private sites cannot shadow dependencies.
- **Private-site registration and URL/certificate changes need a second person** (refines FR-5/FR-9). The registered certificate is what makes that site's metadata trusted. Without a second approval a single Steward could self-sign arbitrary plugins. This does not involve an administrator, so G1 still holds.
- **Access tokens are sent only to the site's own host and never shown** (refines §7.3, FR-21/FR-22, §11). The PRD design appends the token to every plugin URL read from metadata. Then the token goes to whatever host the metadata names, and it appears in the queue's download URL (visible to all Overall/Read users and the API) and in the download log line (visible to SystemRead). This spec still uses the query parameter that Artifactory/Nexus expect, but only for same-origin URLs, and masks it everywhere it is displayed or logged.
- **Source-URL fetches are restricted to public HTTP(S) destinations** (refines FR-11). Without this, any user with Overall/Read could make the controller fetch internal addresses (cloud metadata services, internal admin consoles) and read the first 2 KB of the response on the preview: server-side request forgery with data disclosure. Administrators can allow-list internal hosts (e.g. an internal vendor mirror). The response excerpt is always escaped.
- **Source-URL artifacts are pinned by SHA-256 at approval** (refines §7.4). A direct `.hpi` link has no signed metadata, so the hash shown to reviewers is what is enforced at install. Update-site source URLs must carry a signature from a certificate the controller already trusts.
- **Security warnings block every catalog install path**, including dependencies, rollback targets and automatic updates (extends FR-18 for G3).
- **A rollback places a hold on automatic upgrades** so the next window doesn't reinstall the bad version (S6 would otherwise be undone by S5).
- **The controller-wide signature-check bypass** (`noSignatureCheck`, PRD §10) still applies as today, since it is an administrator-controlled startup option. The catalog shows a persistent warning while it is active.

### Other assumptions and defaults

- ***Latest patch* for non-semantic versions**: Many Jenkins plugins use versions like `760.v1a2b3c4d5e6f` or `5.7.0-nw3`. *Latest patch* means newest version sharing the same first two numeric components where the version has at least two (e.g. `5.7.*`, including qualifiers such as `-nw1`). For versions with a single leading number (e.g. `760.v…`), it means newest version sharing that leading number. Ordering uses Jenkins' standard plugin version comparison.
- **Direct plugin file size cap**: Up to 5 MB of a response is read for preview content. A direct plugin file is downloaded up to 200 MB to compute its SHA-256 and read its manifest; larger files are refused with a message.
- **Who can file**: Requests require an authenticated user with Overall/Read; anonymous users cannot file even if anonymous read is enabled.
- **Restart semantics**: "Safe restart" reuses the existing "restart when no jobs are running" behaviour. Builds started after the window begins are also waited for, as today.
- **Removing entries** cancels that plugin's queued actions; already-running actions finish.
- **Disabling the catalog** keeps all data and stops all catalog-driven activity, including private-site use; administrators' Plugin Manager remains unaffected.
- **Audit log retention** follows the controller's normal log handling; the 400-day retention applies to queue history (FR-038). Request records are kept indefinitely for change-control evidence.
- **Configuration as code** support for the catalog (entries, window, sites) is delivered in the configuration-as-code plugin in the same release train, and is a dependency rather than part of this spec. Tokens configured that way follow the same secrecy rules.
- **Documentation** ("Delegating plugin management" guide, Steward quick-start, Artifactory and Nexus setup pages) is delivered alongside and must describe the security model above.
- **Out of scope** (from the PRD's non-goals): changes to Manage Jenkins → Plugins for administrators; per-folder/per-team plugins; new signing schemes; uninstall by Stewards; installation without restart.
- **Dependencies on existing capabilities**: update-site metadata signature and checksum verification, the update center's security-warnings feed, the Plugin Manager's install and downgrade mechanisms and kept previous versions, safe restart, controller proxy settings, and the controller's authorization strategy.
