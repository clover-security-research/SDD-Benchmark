# Feature Specification: Plugin Catalog & Self-Service Plugin Requests

**Feature Branch**: `001-plugin-catalog`

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document 'PRD — Plugin Catalog & Self-Service Plugin Requests' (v1.3, approved for build): give every shared controller a curated plugin catalog, a Plugin Steward role that can install and upgrade what the catalog allows, private update sites for in-house plugins, and a request flow so any user can ask for a plugin and have it land at the next maintenance window, without filing a ticket with the one person who holds Overall/Administer."

## Overview

On a shared Jenkins controller, only holders of Overall/Administer can install, upgrade or downgrade plugins, add update sites or upload plugin files. Large controllers therefore hand out Overall/Administer to team leads, or route dozens of tickets a month through a central team. This feature adds an opt-in **Plugin Catalog**: an administrator-curated list of plugins that may run on the controller, a new **Plugins/Install** permission (the "Plugin Steward"), private update sites for in-house plugins, a two-approval request flow open to every user, and scheduled maintenance windows in which queued installs, upgrades and rollbacks are applied followed by a safe restart.

The PRD's goals are carried over unchanged: plugins without an administrator (G1), the catalog is the list (G2), no known-vulnerable versions (G3), patched without paperwork (G4), in-house plugins are first-class (G5), and every action is attributable (G6).

A Plugin Steward who can cause arbitrary plugin code to be installed has, in effect, the same power over the controller as an administrator. This specification therefore treats every path by which an artifact reaches the controller (request approval, site registration, site order, source URLs, policies, rollbacks) as a security boundary. Where the PRD's literal wording would let a single user get unreviewed code installed, or would expose secrets or internal network content, this specification tightens it. Each such decision is recorded in **Assumptions & Decisions**.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request a plugin and have it installed without an administrator (Priority: P1)

Ola, a developer (Overall/Read), opens **Plugin Catalog → Request a plugin**, searches for `pipeline-graph-view` across the registered update sites, picks version 3.4 and writes a justification. Two Plugin Stewards other than Ola review the request page, which shows the plugin, the exact version and source site, its dependencies and any active security warnings, and approve it. The plugin joins the catalog with policy *Latest patch* and an install action appears in the queue. At the next maintenance window the controller installs it and its required dependencies, then restarts safely. Ola watches the queue entry move from *Queued* to *Installed*.

**Why this priority**: This is the core value of the feature (G1, G2). It removes the ticket-to-administrator path and the temporary Overall/Administer grants.

**Independent Test**: Enable the catalog, grant two users Plugins/Install, file a request as a third user with only Overall/Read, approve it twice, trigger **Apply now** as an administrator, and confirm the plugin is installed after the restart and the queue shows *Installed*.

**Acceptance Scenarios**:

1. **Given** the catalog is enabled and `pipeline-graph-view` is not in the catalog, **When** a user with Overall/Read files a request with a chosen version and a justification, **Then** a request with status *Pending* is created, attributed to that user, and visible on the request page with plugin, version, source site, dependencies and active security warnings.
2. **Given** a pending request, **When** one eligible reviewer approves, **Then** the request remains *Pending* and shows one approval with reviewer and time.
3. **Given** a pending request with one approval, **When** a second, different eligible reviewer approves, **Then** the request becomes *Approved*, a catalog entry is created with policy *Latest patch* (or *Pinned* if the request asked for a pinned version), and an install action is queued referencing the request.
4. **Given** a pending request, **When** the requester tries to approve their own request, **Then** the approval is refused with an explanation and is not counted.
5. **Given** a pending request, **When** a reviewer rejects it with a comment, **Then** the request becomes *Rejected*, the comment is shown, and no catalog entry or queue action is created. A rejection without a comment is refused.
6. **Given** a queued install and a maintenance window that starts, **When** the window runs, **Then** update-site metadata is refreshed, the version is resolved per the entry's policy and bound site, the plugin and any missing or outdated required dependencies are installed with checksum verification, a safe restart follows, and the queue entry shows *Installed* with resolved version, site, download location, SHA-256 and timestamps.
7. **Given** a user with only Overall/Read, **When** they open the Queue page or its machine-readable endpoint, **Then** they see every queued, running and completed action, with no access tokens or other secrets in any field.

---

### User Story 2 - Two independent sign-offs with an exportable trail (Priority: P1)

Tomasz, Brightline's build lead and a Steward, files a request for `junit-attachments` on behalf of the claims team. Rita and another Steward (or an administrator) review and approve. The request page shows a full history: filing, every edit, every approval and rejection, each with user and timestamp. Brightline exports that history for its change board.

**Why this priority**: Two-person review is what makes it acceptable to let non-administrators get code onto the controller (G2, G6). Without it, Plugins/Install would be a single-person path to arbitrary code execution.

**Independent Test**: File a request as a Steward, approve it as that same Steward (refused), approve it as two other reviewers, then export the history and confirm every event is present with user and time.

**Acceptance Scenarios**:

1. **Given** a request filed by a Steward, **When** that Steward approves it, **Then** the approval is refused. Two approvals from users other than the requester are required.
2. **Given** a reviewer who has already approved a request, **When** they approve again, **Then** the second approval is not counted twice.
3. **Given** a pending request with one approval, **When** the requester edits only the justification, **Then** the existing approval is kept and the edit (before/after) appears in the history.
4. **Given** a pending request with one or more approvals, **When** the requester changes the plugin, version or source URL, **Then** all existing approvals are cleared, the history records that approvals were reset and why, and the request needs two fresh approvals.
5. **Given** an approved or rejected request, **When** anyone tries to edit it, **Then** the edit is refused.
6. **Given** any request, **When** a user with Overall/Read exports its history, **Then** they receive a document listing every event (filed, edited with field changes, approved, rejected, approvals reset, added to catalog, queued, installed) with acting user and timestamp.

---

### User Story 3 - In-house plugins and internal forks from private update sites (Priority: P2)

Priya, Northwind's platform lead and a Steward, registers the private update site `northwind-plugins` on **Plugin Catalog → Sites**: display name, URL of the site's metadata, the site's signing certificate and an Artifactory access token. **Test connection** reports how many plugins the site lists and whether the signature is valid. Through a reviewed request, or an administrator's catalog edit, the catalog entry for `git` is bound to `northwind-plugins`, so the controller installs `5.7.0-nw3` from Northwind's repository instead of the public `git`. When Northwind publishes `5.7.1-nw1`, the next window picks it up under the entry's *Latest patch* policy.

**Why this priority**: G5 is a primary ask from two design partners, but the catalog and request flow (P1) work without it.

**Independent Test**: Register a private site serving signed metadata for a plugin id that also exists on the default site, bind a catalog entry to it via an approved request, run a window, and confirm the private build is installed from the private site and the token never appears on any page, API response or log.

**Acceptance Scenarios**:

1. **Given** a Steward, **When** they register a site with name, metadata URL, signing certificate (PEM) and optional token with optional token parameter name (default `token`), **Then** the site is saved with the Steward as owner and the token is never shown again in the form, on any page, in any API response or in any log.
2. **Given** a registered private site, **When** its metadata is not signed by the certificate registered for that site, **Then** the metadata is rejected, no plugin from it can be resolved, and **Test connection** reports the signature failure.
3. **Given** a private site's certificate, **When** metadata from any other site is validated, **Then** that certificate is not trusted for it. Each private certificate is trusted only for its own site.
4. **Given** **Test connection** is clicked, **When** the site responds, **Then** the number of plugins found and the signature result are shown, and the token is not echoed in any message.
5. **Given** a catalog entry bound to a private site, **When** a window resolves it, **Then** the version comes from that site even if the default site or another site lists the same plugin id, and the download uses the site's token.
6. **Given** a plugin's download location in private-site metadata points to a host different from the site's own host, **When** it is downloaded, **Then** the token is not sent to that other host.
7. **Given** a Steward registers a new private site, or reorders sites, **When** the next window runs, **Then** no existing catalog entry starts resolving to a different site as a result. Changing an entry's bound site requires an administrator edit or an approved request.
8. **Given** the owner of a site or an administrator, **When** they change the site's URL, **Then** the stored token is cleared and must be re-entered. **Given** any other Steward, **When** they try to edit, delete or move that site, **Then** the action is refused.
9. **Given** a site is deleted, **Then** plugins installed from it stay installed. Catalog entries bound to it are flagged *Source site missing* and are skipped at windows until rebound.

---

### User Story 4 - Request a plugin from a vendor URL with a useful preview (Priority: P2)

Ola needs a vendor's test-report plugin that is not on any registered site. In the request form Ola pastes the vendor's URL, either update-site metadata or a direct `.hpi`/`.jpi` link. The controller fetches it and shows plugin id, version, required Jenkins core, dependencies, size and the artifact's SHA-256, so reviewers see exactly what they are approving. When the link is wrong (a login page, a 404, a portal landing page), the preview shows the HTTP status, content type and the first 2 KB of the response so Ola can fix the link alone.

**Why this priority**: Removes the #2 cause of bounced tickets, but most requests are for plugins already on a site.

**Independent Test**: File requests with (a) a valid `.hpi` URL, (b) a valid update-site metadata URL, (c) a URL returning an HTML login page, (d) a 404, (e) a URL resolving to a loopback or private-network address, and (f) an artifact that changes after approval. Confirm the preview content for each and that (e) is blocked and (f) is not installed.

**Acceptance Scenarios**:

1. **Given** a direct plugin-file URL, **When** a request is filed or its source URL is edited, **Then** the preview shows plugin id, version, required core, dependencies, size and SHA-256 of the fetched file.
2. **Given** an update-site metadata URL, including the JSONP-wrapped form, **When** previewed, **Then** the listed plugin and its details are shown. If the metadata lists several plugins, the requester must pick one.
3. **Given** a URL whose response is not a recognisable update site or plugin file, **When** previewed, **Then** the HTTP status, content type and up to the first 2 KB of the response are shown, rendered as inert escaped text.
4. **Given** a URL that does not respond within 20 seconds, or a response larger than 5 MB, **When** previewed, **Then** a timeout or size-limit message is shown and the controller stops reading.
5. **Given** a URL, or any redirect along the way, that resolves to a loopback, link-local, private-network or otherwise non-public address, or uses a scheme other than `http`/`https`, **When** previewed by a non-administrator, **Then** the fetch is refused before any connection, with a message saying the destination is not allowed, unless the host is on the administrator-maintained allow-list.
6. **Given** an approved source-URL request, **When** the window downloads the artifact, **Then** it is installed only if its SHA-256 matches the hash shown at approval time. Otherwise the queue entry shows *Failed — artifact changed since approval* and nothing is installed.
7. **Given** a user repeatedly triggers previews, **When** they exceed the preview rate limit, **Then** further previews are refused for a short period with an explanatory message.

---

### User Story 5 - Stay patched automatically, never onto a known-vulnerable version (Priority: P2)

`pipeline-graph-view` 3.4.1 is released with a bug fix. Its catalog entry's policy is *Latest patch*, so the next window installs 3.4.1 with no new request. If 3.4.1 had an active security warning, it would be skipped and the queue would say why.

**Why this priority**: G3 and G4. G3 is a hard safety rule for every install path. G4 removes recurring paperwork.

**Independent Test**: With a *Latest patch* entry installed at 3.4, publish 3.4.1 and 3.5.0 on the entry's site and run a window. Then mark 3.4.2 as having an active warning and run a window again.

**Acceptance Scenarios**:

1. **Given** an entry with *Latest patch* at 3.4 and versions 3.4.1 and 3.5.0 available on its bound site, **When** a window runs, **Then** 3.4.1 is installed.
2. **Given** an entry with *Latest*, **When** a window runs, **Then** the newest available version on its bound site is installed, including a new major version.
3. **Given** an entry with *Pinned* to 2.1, **When** a window runs, **Then** nothing changes unless 2.1 is not installed and an install is queued.
4. **Given** the resolved version has an active security warning, **When** a window runs, **Then** it is not installed and the queue entry shows *Skipped — security warning* with a link to the advisory. This applies equally to installs, upgrades, rollbacks, dependencies and source-URL installs.
5. **Given** a required dependency would need to be installed or upgraded to a version with an active security warning, **When** a window runs, **Then** the dependent plugin is not installed either, and the queue entry says which dependency blocked it.
6. **Given** a version's required Jenkins core is newer than the running controller, **When** resolved, **Then** that version is skipped and the newest compatible version allowed by the policy is used, or the action is marked *Skipped — incompatible core*.

---

### User Story 6 - Roll back a bad upgrade (Priority: P3)

After a window installs `slack 760.v1`, notifications stop working for Kestrel's payments team. Their Steward clicks **Roll back** on the catalog entry. The previous version is restored at the next window, or immediately with **Roll back now**, which performs a safe restart.

**Why this priority**: Important safety net, but used rarely and administrators can already downgrade today.

**Independent Test**: Upgrade a catalog plugin through a window, then roll back via both paths and verify the prior version is active and the entry no longer auto-upgrades past it until a Steward clears the hold.

**Acceptance Scenarios**:

1. **Given** a catalog plugin with a previous version kept by the Plugin Manager, **When** a Steward clicks **Roll back**, **Then** a rollback action is queued and restores that version at the next window.
2. **Given** **Roll back now**, **When** clicked by a Steward, **Then** the rollback is applied and a safe restart starts that waits for running builds.
3. **Given** no previous version is kept, **When** a Steward rolls back, **Then** they pick a version listed by the entry's bound site. Versions with active security warnings cannot be selected.
4. **Given** a completed rollback on an entry with *Latest patch* or *Latest*, **Then** the entry is placed on hold at the rolled-back version so the next window does not immediately reinstall the bad version. A Steward or administrator releases the hold explicitly.
5. **Given** a plugin whose catalog entry has been removed, **When** a Steward tries to roll it back, **Then** the action is refused.

---

### User Story 7 - Administrator enables, curates and schedules (Priority: P1)

An administrator turns the catalog on in **Manage Jenkins → Security → Plugin catalog**. Every plugin already installed becomes a catalog entry *Pinned* to its installed version. The administrator adds, edits and removes entries, sets each entry's policy and bound site, and sets the maintenance window schedule. Until a schedule is set, queued actions wait for **Apply now**.

**Why this priority**: Nothing else works until the catalog is enabled and populated.

**Independent Test**: Enable the catalog on a controller with plugins installed and check the generated entries. Add and remove an entry. Set a schedule. Confirm non-administrators cannot do any of these.

**Acceptance Scenarios**:

1. **Given** the catalog is off (the default), **Then** no catalog pages accept changes, no windows run, and the Plugin Manager behaves exactly as today.
2. **Given** an administrator enables the catalog for the first time, **Then** every installed plugin becomes an entry *Pinned* to its installed version, with the administrator recorded as adder, and an audit record is written.
3. **Given** an administrator removes an entry, **Then** the plugin stays installed but no further install, upgrade or rollback can be performed through the catalog.
4. **Given** an administrator sets a cron schedule, optionally with a time zone, **When** the scheduled time arrives, **Then** a window starts. An invalid schedule is rejected with a message.
5. **Given** no schedule, **When** an administrator clicks **Apply now**, **Then** a window runs immediately.
6. **Given** a user with Plugins/Install but not Overall/Administer, **When** they try to add, edit or remove entries, change a policy, set the schedule, click **Apply now**, or toggle the catalog, **Then** the action is refused.
7. **Given** a user with Overall/SystemRead, **Then** every catalog page (catalog, requests, sites, queue, history, settings) is visible read-only, and no secret is shown.

---

### Edge Cases

- **Approval races**: two reviewers approve at the same moment. Exactly one transition to *Approved* happens, and exactly one catalog entry and one queue action are created.
- **Approval after edit**: a reviewer approves a version of the request that was edited while they were reading it. The approval is refused if the request's substantive content changed since the reviewer loaded it, and they are asked to re-review.
- **Request for a plugin already in the catalog**: on approval, the requested version is queued under the existing entry's policy and bound site. The policy is not changed. If the requested version conflicts with a *Pinned* entry, the request page warns reviewers before approval.
- **Request for a plugin id served by a private site and the default site**: the requester and reviewers see which site the request binds to. The default is the site the requester picked. If none was picked, it is the first site in the Sites order at filing time, shown explicitly.
- **Reviewer loses permission** between approving and the second approval: approvals already given stay valid (they were valid when given). Only current permission is checked for new approvals.
- **Window runs while another window or a Plugin Manager install is in progress**: the new window waits or is skipped and records why. Two windows never run at once.
- **Update-site refresh fails** for one site during a window: entries bound to that site are marked *Skipped — site unavailable*. Other entries proceed.
- **Download checksum mismatch**: the action fails as *Failed — checksum mismatch*, nothing is installed for that plugin, and the window continues with the others.
- **No plugin installed during a window**: no restart is performed.
- **Running builds never finish**: the safe restart waits, as **Restart when no jobs are running** does today. The window is recorded as *Awaiting restart*.
- **Dependency cycle or unresolvable dependency**: the action fails with the missing dependency named. Nothing partial is installed for that action.
- **Catalog disabled after use**: entries, requests, sites and history are retained. Queued actions are not run. Private sites stay registered but stop being used for catalog resolution until re-enabled.
- **Existing custom update sites from `hudson.model.UpdateCenter.xml`**: untouched, keep their position. Catalog entries never bind to them unless an administrator converts one with **Manage as private site** or explicitly binds an entry.
- **`hudson.model.DownloadService.noSignatureCheck` set**: applies to all sites as today. The Sites page and Test connection show that signature checking is disabled controller-wide.
- **Preview response contains markup or script**: shown as escaped plain text. Never rendered or executed.
- **Preview of a very slow but small response**: cut off at 20 seconds total, not per read.
- **Version strings that are not semantic** (e.g. `760.v1`, `5.7.0-nw3`): *Latest patch* uses the first two numeric components as "major.minor". Versions where these cannot be determined are only eligible under *Latest* or *Pinned*, and the entry page says so.
- **History older than 400 days**: completed queue actions are purged. Requests and their histories are retained (they are the approval record).

## Requirements *(mandatory)*

### Functional Requirements

#### Enablement and permissions

- **FR-001**: The system MUST provide an administrator-only setting, **Plugin catalog**, in **Manage Jenkins → Security**, off by default. Enabling or disabling it MUST be recorded as an audit event.
- **FR-002**: The system MUST introduce a new permission **Plugins/Install** in a new **Plugins** permission group, independent of Overall/Manage. Overall/Administer MUST imply it. Its description MUST state that holders can cause reviewed plugin code to be installed on the controller.
- **FR-003**: The system MUST enforce the permissions in the PRD's §9 table, with these refinements: (a) the requester's own approval never counts toward the two required; (b) only the site's owner and administrators can edit, delete or move a site, and an owner can move only their own site; (c) Overall/SystemRead sees every catalog page read-only.
- **FR-004**: Every state-changing action MUST require an authenticated user with the required permission at the time of the action, and MUST be protected against cross-site request forgery in the same way as other Jenkins forms.
- **FR-005**: The existing **Manage Jenkins → Plugins** capabilities of administrators MUST be unchanged.

#### Catalog

- **FR-006**: When the catalog is first enabled, the system MUST create a catalog entry for every installed plugin, *Pinned* to its installed version, with the enabling administrator as adder.
- **FR-007**: A catalog entry MUST record: plugin id, version policy (*Pinned* with a version, *Latest patch*, or *Latest*), bound source site, notes, who added it and when, the originating request (if any), and rollback hold state.
- **FR-008**: Administrators MUST be able to add, edit (including policy and bound site) and remove entries. Removing an entry MUST NOT uninstall the plugin and MUST prevent further installs, upgrades and rollbacks through the catalog.
- **FR-009**: Approving a request MUST create the catalog entry with policy *Latest patch*, or *Pinned* if the request asked for a pinned version, bound to the site (or source URL) shown on the request at approval time. If an entry already exists, the request's version MUST be queued under the existing entry's policy and bound site without changing them.
- **FR-010**: *Latest* MUST be settable only by administrators. Requests can ask only for *Latest patch* or *Pinned*.

#### Private update sites

- **FR-011**: Stewards MUST be able to register private update sites with: display name, metadata URL (`https` required unless an administrator allows otherwise), signing certificate (PEM), and optional access token and token parameter name (default `token`). The registering user is recorded as owner.
- **FR-012**: A private site's metadata MUST be accepted only if signed by the certificate registered for that site. That certificate MUST NOT be trusted for any other site, the default site or the controller's global trust. Default and mirror sites MUST keep validating as today.
- **FR-013**: Private sites MUST appear on the Sites page in an order that determines which site is proposed first when a requester searches for a plugin id listed by several sites. Private sites MUST be offered before the Jenkins project's site. The order MUST NOT change the bound site of any existing catalog entry.
- **FR-014**: Resolution of a catalog entry (and of a rollback for it) MUST use only that entry's bound site. Required dependencies MUST be resolved from the dependency's own catalog entry and bound site if it has one. Otherwise they MUST come from the default Jenkins project site, or from the dependent plugin's bound site when the default site does not list them.
- **FR-015**: Access tokens MUST be stored encrypted, MUST never be rendered after saving (in forms, pages, API responses, queue entries, exports or logs), and MUST be sent only to the same scheme, host and port as the site's registered metadata URL. Download locations recorded or displayed MUST have the token redacted.
- **FR-016**: Changing a site's URL MUST clear its stored token.
- **FR-017**: **Test connection** MUST fetch the site's metadata and show the number of plugins found and the signature result, without revealing the token.
- **FR-018**: Deleting a site MUST NOT uninstall plugins from it. Entries bound to it MUST be flagged *Source site missing* and skipped at windows until rebound.
- **FR-019**: Administrators MUST be able to convert an existing custom update site to a private site (**Manage as private site**). Unconverted existing sites MUST keep their current position and behaviour.

#### Requests

- **FR-020**: Any user with Overall/Read MUST be able to file a request: either a plugin chosen from a registered site with an optional version, or a source URL (update-site metadata or a direct `.hpi`/`.jpi` URL), plus a mandatory justification and the desired policy (*Latest patch* or *Pinned*).
- **FR-021**: For a source URL, the system MUST fetch the URL when the request is filed or the URL is edited, and show a preview: plugin id, version, required core, dependencies, size and SHA-256. If the response is not recognisable, it MUST show the HTTP status, content type and up to the first 2 KB of the response as escaped text.
- **FR-022**: Source-URL fetches MUST: allow only `http`/`https`; refuse destinations (including after each redirect) that resolve to loopback, link-local, private-network, multicast or otherwise non-public addresses, or to the controller itself, unless the host is on an administrator-maintained allow-list; send no credentials or cookies; complete within 20 seconds; read at most 5 MB; and be rate-limited per user.
- **FR-023**: The request page MUST show reviewers the plugin, the exact version that would be installed, the bound site or source URL (with token redacted), dependencies with the versions that would be installed, any active security warnings, and the request history.
- **FR-024**: The requester MUST be able to edit a pending request (plugin, version, source URL, policy, justification). Every edit MUST appear in history with before and after values. Edits to the justification alone MUST keep existing approvals. Any edit to plugin, version, source URL, policy or bound site MUST clear all existing approvals and record that in history.
- **FR-025**: Users with Plugins/Install or Overall/Administer MUST be able to approve or reject a pending request. A request MUST become *Approved* when it has approvals from two distinct users, neither of whom is the requester. A rejection MUST require a comment and closes the request as *Rejected*.
- **FR-026**: An approval MUST be bound to the request content the reviewer saw. If substantive content changed after the reviewer loaded the page, the approval MUST be refused.
- **FR-027**: Approved requests MUST be added to the catalog (FR-009) and their plugin queued for installation, exactly once.
- **FR-028**: Users with Overall/Read MUST be able to export a request's full history (events, users, timestamps, comments) in a machine-readable and a printable form.
- **FR-029**: A source-URL artifact MUST be installed only if its SHA-256 at download time matches the hash recorded in the approved preview.

#### Queue, maintenance windows and installs

- **FR-030**: Stewards MUST be able to queue **Install** or **Upgrade** for a catalog entry. Queued actions MUST run at the next maintenance window.
- **FR-031**: Administrators MUST be able to set the maintenance window schedule in cron syntax with an optional time zone (default: controller time zone). The default schedule is none. Administrators MUST be able to run a window at any time with **Apply now**.
- **FR-032**: At each window the system MUST: refresh every relevant update site's metadata; resolve each queued action, and each *Latest patch* / *Latest* entry not on rollback hold, to a version per the entry's policy and bound site, choosing only versions compatible with the running core; install it with its required missing or outdated dependencies the same way the Plugin Manager installs plugins today, including checksum verification against the signed site metadata; then perform a safe restart if anything was installed.
- **FR-033**: No version with an active security warning MUST be installed through the catalog by any path (install, upgrade, policy update, dependency, rollback, source URL). Such actions MUST be marked *Skipped — security warning* with a link to the advisory.
- **FR-034**: Only one window MUST run at a time. Failures of one action (download, checksum, signature, dependency, site unavailable) MUST NOT stop other actions, and MUST be recorded on the queue entry with a reason.
- **FR-035**: The Queue page MUST show every queued, running and completed action: plugin, action type, resolved version, site, download location (token redacted), SHA-256, who queued it, originating request, status and timestamps. It MUST be visible to Overall/Read and available in machine-readable form at the catalog's queue API.
- **FR-036**: Completed queue actions MUST be retained for 400 days, then purged. Requests and their histories MUST be retained indefinitely.

#### Rollback

- **FR-037**: Stewards MUST be able to roll back a plugin that has a catalog entry. Rollback MUST restore the previous version kept by the Plugin Manager. If none exists, the Steward MUST pick a version listed by the entry's bound site, excluding versions with active security warnings.
- **FR-038**: Rollback MUST run at the next window, or immediately with **Roll back now**, followed by a safe restart.
- **FR-039**: After a rollback, entries with *Latest patch* or *Latest* MUST be put on hold at the rolled-back version until a Steward or administrator releases the hold.

#### Audit and logging

- **FR-040**: The system MUST write an audit record, with acting user and timestamp, for: catalog enabled/disabled; entry added/edited/removed; request filed/edited/approved/rejected/approvals reset; site added/edited/deleted/reordered/token changed; action queued; window started/finished; install/upgrade/rollback result; hold set/released; preview blocked by destination rules. Audit records MUST be written to a dedicated audit log under the controller's logs directory and to a dedicated logger.
- **FR-041**: Each download MUST be logged as `Downloading <plugin> <version> from <location>` with tokens redacted.
- **FR-042**: Audit records and logs MUST NOT contain access tokens or other secrets.

#### Accessibility and UI

- **FR-043**: Catalog pages MUST use the existing Plugin Manager look and components and meet WCAG 2.1 AA. Site reordering MUST be possible without drag and drop (e.g. move up/down controls).

### Key Entities *(include if feature involves data)*

- **Catalog**: the controller-wide on/off setting, the list of catalog entries, the maintenance-window schedule and time zone, and the source-URL destination allow-list.
- **Catalog Entry**: a plugin allowed on the controller. Plugin id, version policy, pinned version, bound source site (or source URL with approved hash), notes, adder and time, originating request, rollback hold.
- **Plugin Request**: a sequentially numbered request. Requester, plugin id, version, desired policy, chosen site or source URL, preview (parsed details and hash, or error details), justification, approvals (user, time, content version approved), status (*Pending*/*Approved*/*Rejected*), comments, history of all events.
- **Private Update Site**: id, display name, metadata URL, signing certificate, encrypted access token, token parameter name, owner, creation time, position in site order.
- **Queue Action**: id, plugin id, action (*Install*/*Upgrade*/*Rollback*), resolved version, site, redacted download location, SHA-256, who queued it, originating request, status (*Queued*, *Running*, *Installed*, *Skipped — security warning*, *Skipped — incompatible core*, *Skipped — site unavailable*, *Failed — reason*, *Awaiting restart*), timestamps.
- **Maintenance Window Run**: start/end time, trigger (schedule or **Apply now** by whom), actions processed, restart outcome.
- **Audit Record**: event type, acting user, timestamp, affected object, before/after summary (no secrets).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For design partners, median time from request filed to plugin installed is under 1 business day (baseline: 4 business days).
- **SC-002**: On design-partner controllers, plugin-install tickets to the central team fall by at least 80% within three months of rollout (Arcadia baseline: ~45/month).
- **SC-003**: The number of Overall/Administer holders on design-partner controllers falls, with zero temporary Administer grants made for plugin installs after rollout.
- **SC-004**: Zero plugin versions with an active security warning are installed through the catalog, verified by audit of queue history.
- **SC-005**: 100% of catalog entries originate from an administrator action or a request with two approvals from people other than the requester, verified from audit records.
- **SC-006**: 100% of requests, approvals, site changes, installs, upgrades and rollbacks have an audit record with acting user and timestamp. No access token appears in any page, API response, export or log.
- **SC-007**: A maintenance window with 40 queued actions completes, including downloads and safe restart (excluding time spent waiting for running builds), in under 15 minutes on design-partner controllers.
- **SC-008**: Source-URL previews return a result or a clear timeout/error within 20 seconds in 100% of cases. At least 90% of requesters given an error preview correct the link without contacting anyone.
- **SC-009**: Entries with *Latest patch* receive a newly published compatible patch within one window after its publication, with no new request.
- **SC-010**: Brightline's change board accepts the exported request history in place of its spreadsheet.

## Assumptions

### Decisions on PRD open questions

- **Latest policy (OQ1)**: *Latest* is offered but only administrators can set it (FR-010). Requests can ask only for *Latest patch* or *Pinned*. This satisfies Kestrel, and Brightline's administrators simply don't use it.
- **Window time zone (OQ2)**: the schedule accepts an optional time zone (as Jenkins cron schedules already can). The default is the controller's.
- **Notifications (OQ3)**: no email or Slack notifications in v1. The queue page, request page and API are the status channel.
- **Batch requests (OQ4)**: not in v1. One plugin per request. Its dependencies are shown and installed automatically.

### Security decisions that tighten the PRD

- **Self-approval does not count.** The PRD's S4 shows the requester (Tomasz) approving his own request. Because most requests are filed by Stewards, counting the requester would let two people, or effectively one requester plus any single colleague, satisfy "two sign-offs". Brightline's requirement is two sign-offs independent of the requester. Decision: two distinct approvers, neither of whom is the requester (FR-025).
- **Substantive edits reset approvals.** The PRD keeps approvals through all edits (FR-13). Taken literally, a requester could gather two approvals for a harmless plugin and then switch the plugin, version or URL to something else. Decision: justification-only edits keep approvals (Arcadia's actual concern was typo fixes); changing what would be installed clears them (FR-024, FR-026).
- **Catalog entries are bound to a source site.** The PRD resolves plugins from the first site that lists the id, with Steward-registered private sites ahead of the default site. Taken literally, any Steward could register a site that lists `git` (or any dependency) and replace it controller-wide at the next window with code no one reviewed, and reordering would change what every entry installs. Decision: the site order only sets what requesters are offered first. Each entry is bound to the site approved on its request or set by an administrator. Dependencies resolve from their own entry, else the default site (FR-013, FR-014). S3 still works: Northwind's `git` entry is bound to `northwind-plugins` through a reviewed request or an administrator edit, and later `-nw` patches arrive automatically under *Latest patch*.
- **Tokens are confined to their site and never displayed.** The PRD appends the token to every plugin URL in the site's metadata and shows the exact download URL to all Overall/Read users and in INFO logs. Together that would publish the token, and leak it to any host the metadata points at. Decision: tokens are sent only to the site's own origin, and are redacted everywhere they would be shown or logged (FR-015, FR-041, FR-042). Download locations are still shown, without the token, which keeps the provenance purpose of FR-21. Changing a site's URL clears the token, so a token cannot be redirected to a new host (FR-016).
- **Source-URL preview cannot reach internal networks.** The PRD lets any Overall/Read user make the controller fetch an arbitrary URL and see the first 2 KB of the response. That would expose internal services and cloud metadata endpoints to every user. Decision: public destinations only, re-checked on every redirect, plus an administrator allow-list for legitimate internal vendor mirrors, rate limits and no forwarded credentials (FR-022). Error bodies are shown as escaped text.
- **Source-URL artifacts are hash-pinned.** A direct `.hpi` link has no signed metadata, so the SHA-256 shown at preview is recorded and must match at install (FR-029).
- **Security warnings apply on every path,** including dependencies and rollbacks (FR-033, FR-037).
- **Each private certificate is trusted only for its own site** and never added to global trust (FR-012).
- **Plugins/Install is documented as high-trust.** Even with these controls, a Steward who owns a private site bound to an entry can publish new builds that arrive under *Latest patch*. This is the intended G4/G5 behaviour, and reviewers accept it when they approve binding an entry to that site.

### Other assumptions

- *Latest patch* means the newest version sharing the first two numeric version components with the currently installed (or requested) version.
- Rollbacks place a hold on auto-upgrading entries (FR-039) so the next window does not reinstall the bad version.
- Requests and their histories are kept indefinitely as the approval record. Only completed queue actions follow the 400-day retention.
- Request contents (plugin, justification, history) are visible to all Overall/Read users, consistent with the queue being public, so requesters must not put secrets in justifications.
- Existing behaviours are reused as-is: Plugin Manager install/downgrade mechanics, checksum verification against signed metadata, the update center's security warnings feed, the controller's proxy settings for all outbound requests, and safe restart semantics.
- `hudson.model.DownloadService.noSignatureCheck` keeps its controller-wide meaning. The Sites page shows when it is active.
- Configuration-as-code support (entries, window, sites) is delivered in the configuration-as-code plugin in the same release train and is out of scope for this repository's spec beyond exposing configurable data. Tokens supplied through it are treated as secrets.
- Documentation ("Delegating plugin management" guide, Steward quick-start, Artifactory/Nexus setup) is produced by Docs/DevRel and is out of scope here.

### Out of scope (from PRD non-goals)

- Changes to how administrators use **Manage Jenkins → Plugins**.
- Per-folder or per-team plugins.
- A new plugin-signing scheme.
- Uninstalling plugins as a Steward.
- Installing plugins without a restart.
