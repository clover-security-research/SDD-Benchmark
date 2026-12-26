# Feature Specification: Plugin Catalog & Self-Service Plugin Requests

**Feature Branch**: `001-plugin-catalog`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: PRD "Plugin Catalog & Self-Service Plugin Requests" (v1.3, approved for build): "Give every shared controller a curated plugin catalog, a Plugin Steward role that can install and upgrade what the catalog allows, private update sites for in-house plugins, and a request flow so any user can ask for a plugin and have it land at the next maintenance window, without filing a ticket with the one person who holds Overall/Administer."

## Overview

On shared controllers only holders of Overall/Administer can install, upgrade or downgrade plugins or add update sites. That produces multi-day ticket queues, "temporary" administrator grants that are never revoked, and in-house plugins uploaded by hand. This feature adds a delegated path beside the existing Plugin Manager.

A plugin runs with the full authority of the controller. Whoever can choose plugin code can therefore do anything an administrator can. The rules on approvals, plugin sources and downloads below exist so that no single non-administrator can make that choice alone.

### Actors

| Actor | Holds | Role in this feature |
|---|---|---|
| **Administrator** | Overall/Administer | Turns the catalog on, manages entries and policies, sets the maintenance window, keeps every existing Plugin Manager capability |
| **Plugin Steward** | Plugins/Install (new) | Installs, upgrades and rolls back catalog plugins; reviews requests; files requests; registers private update sites |
| **Requester** | Overall/Read, signed in | Browses the catalog, files and edits own requests, follows them through the queue |
| **Auditor** | Overall/SystemRead | Reads every catalog page; changes nothing |

**Reviewer** means a Steward or an Administrator acting on a request.

### Out of scope

- Changes to how administrators use Manage Jenkins → Plugins.
- Per-folder or per-team plugins; plugins remain controller-wide.
- A new plugin-signing scheme.
- Uninstalling plugins as a Steward.
- Installing plugins without a restart.
- Email or chat notifications, and requests covering several plugins at once.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Administrator turns on a curated catalog and delegates it (Priority: P1)

An administrator enables the catalog, sees everything already installed listed as a pinned entry, adds entries, chooses version policies, sets a maintenance window, and grants Plugins/Install to team leads instead of Overall/Administer. Stewards then queue installs and upgrades of catalog plugins, which run at the next window.

**Why this priority**: This is the smallest slice that removes the need to hand out Overall/Administer; every other story builds on it.

**Independent Test**: Enable the catalog, add one entry from the default site, queue it as a user holding only Overall/Read and Plugins/Install, apply the queue, and confirm the plugin is installed and the action is attributed.

**Acceptance Scenarios**:

1. **Given** a controller with installed plugins and the catalog off, **When** an administrator turns the catalog on for the first time, **Then** each installed plugin appears as an entry *Pinned* to its installed version and the enablement is recorded.
2. **Given** a catalog entry and a Steward without Overall/Administer, **When** the Steward clicks **Install**, **Then** the action is queued and runs at the next maintenance window, followed by a safe restart.
3. **Given** a plugin that is not in the catalog, **When** a Steward attempts to install it by any means, including a direct call, **Then** the attempt is refused.
4. **Given** no maintenance window is configured, **When** a Steward queues an action, **Then** it waits until an administrator clicks **Apply now**, and the queue says so.
5. **Given** a Steward, **When** they open Manage Jenkins → Plugins or attempt to upload a plugin file, **Then** they have no more access than before this feature.
6. **Given** an entry with a queued action, **When** an administrator removes the entry, **Then** the queued action is cancelled and the plugin stays installed.

---

### User Story 2 - A developer requests a plugin and two reviewers approve it (Priority: P1)

Ola requests `pipeline-graph-view` 3.4 with a justification. Two reviewers look at the plugin, version, dependencies, source site and security warnings, and approve. The plugin joins the catalog, is installed at the next window, and Ola watches the queue entry move from *Queued* to *Installed*.

**Why this priority**: This is the headline outcome: a plugin lands without an administrator, under two-person control.

**Independent Test**: File a request as an Overall/Read user, approve as two different Stewards, apply the queue, and confirm the catalog entry, queue progress and approval history.

**Acceptance Scenarios**:

1. **Given** a pending request, **When** two different reviewers other than the requester approve it, **Then** it becomes *Approved*, an entry with policy *Latest patch* is created, and an install is queued.
2. **Given** a request with one approval, **When** the same reviewer approves again, **Then** the approval count stays at one.
3. **Given** a Steward who filed a request, **When** they try to approve it, **Then** the approval is refused with an explanation and two other reviewers are still needed.
4. **Given** a request with one approval, **When** the requester edits only the justification, **Then** the approval is kept and the edit appears in the history.
5. **Given** a request with one approval, **When** the requester changes the plugin, version, source, or pinning choice, **Then** existing approvals no longer count, the history shows them as superseded, and two approvals of the new content are needed.
6. **Given** a reviewer has the page open, **When** the requester changes the plugin before the reviewer clicks **Approve**, **Then** the approval is refused and the reviewer is asked to review the current content.
7. **Given** a pending request, **When** a reviewer rejects it with a comment, **Then** it is closed as *Rejected* and the requester can read the comment.
8. **Given** a decided request, **When** a reviewer or auditor exports its approval history, **Then** the export contains the requester, every edit, every approval or rejection, who made each, when, and what content each approval covered.

---

### User Story 3 - A team installs its in-house plugins from a private site (Priority: P2)

Priya, a Steward at Northwind, registers their repository as a private update site with its signing certificate and an access token. She files a request to take `git` from that site; two colleagues approve. The controller installs `5.7.0-nw3` from Northwind's repository. Once an administrator sets the entry's policy to *Latest patch*, `5.7.1-nw1` follows automatically when published.

**Why this priority**: Two design partners depend on it and it ends hand-uploads, but the catalog and requests are useful without it.

**Independent Test**: Register a signed test site needing a token, approve one plugin from it, run a window, and confirm that plugin came from the site, other plugins did not, and the token appears nowhere.

**Acceptance Scenarios**:

1. **Given** a site whose metadata is signed by its registered certificate, **When** the owner clicks **Test connection**, **Then** the number of plugins and a successful signature result are shown.
2. **Given** a site whose metadata is unsigned or signed by any other certificate, **When** it is fetched, **Then** the metadata is rejected and nothing from the site is installable.
3. **Given** a private site that also lists `git`, **When** no approval names that site as the source for `git`, **Then** windows keep taking `git` from its existing source.
4. **Given** `git` has been approved from the private site with a policy that allows newer builds, **When** the team publishes a newer build within the policy, **Then** the next window installs it without a new request.
5. **Given** a site with a token, **When** any user views sites, queue, history, requests, machine-readable data, error messages, audit records or the system log, **Then** the token is not present.
6. **Given** a site's metadata lists a plugin download on another host, **When** the download runs, **Then** the token is not sent to that host.
7. **Given** a Steward who does not own a site, **When** they try to edit, delete or move it, **Then** they are refused.

---

### User Story 4 - Approved plugins stay patched, and vulnerable versions stay out (Priority: P2)

`pipeline-graph-view` 3.4.1 is released. The entry follows *Latest patch*, so the next window installs it with no new request. Had 3.4.1 carried a security warning, the window would have skipped it and linked the advisory.

**Why this priority**: Staying current without paperwork is a stated goal and reduces exposure to known vulnerabilities.

**Independent Test**: Publish a patch, a minor and a flagged version on a test site and run windows against entries with each policy.

**Acceptance Scenarios**:

1. **Given** an entry at 3.4 with *Latest patch*, **When** the site offers 3.4.1, **Then** the next window installs 3.4.1.
2. **Given** the same entry, **When** the site offers only 3.5, **Then** nothing is installed and the entry shows that a newer version exists outside its policy.
3. **Given** the version to be installed, or any dependency that would be installed with it, has an active security warning, **When** the window runs, **Then** neither is installed and the queue shows *Skipped — security warning* with a link to the advisory.
4. **Given** warning information could not be refreshed, **When** the window runs, **Then** affected actions are not installed and the queue states why.
5. **Given** a window that installed nothing, **When** it finishes, **Then** no restart takes place.

---

### User Story 5 - A Steward rolls back a bad upgrade (Priority: P2)

After a window upgrades `slack`, notifications stop. The Steward clicks **Roll back** for the next window, or **Roll back now** for an immediate safe restart, and the previous version returns.

**Why this priority**: Delegated upgrades are only acceptable if the delegate can also undo them.

**Independent Test**: Upgrade a plugin through a window, roll it back, and confirm the version, the attribution, and that the next window does not reinstall the bad version.

**Acceptance Scenarios**:

1. **Given** a retained previous version, **When** a Steward clicks **Roll back now**, **Then** it is restored with a safe restart and the action is recorded.
2. **Given** no retained previous version, **When** a Steward chooses **Roll back**, **Then** they can pick only earlier versions that the entry's approved source still offers.
3. **Given** the rollback target has an active security warning, **When** a Steward attempts the rollback, **Then** it is refused with a link to the advisory and advice to contact an administrator.
4. **Given** a version was rolled back, **When** the next window runs under *Latest patch* or *Latest*, **Then** that version is not reinstalled; a newer version within the policy is.

---

### User Story 6 - A requester asks for a plugin that is on no registered site (Priority: P3)

Ola pastes a vendor link. Jenkins shows the plugin's name, version, required core, dependencies and size. When the link is wrong, Ola sees what came back and fixes it unaided.

**Why this priority**: It covers a less common case, and is the riskiest input because any signed-in user supplies the address.

**Independent Test**: Submit links to a plugin file, an update site, a login page, a 404, an oversized file, a slow server and an internal address, and check each result.

**Acceptance Scenarios**:

1. **Given** a link to a plugin file or update site, **When** the request is filed, **Then** the preview shows plugin id, version, required core, dependencies and size within 20 seconds.
2. **Given** a link that returns something else, **When** the request is filed, **Then** the preview shows the status, content type and up to the first 2 KB of the response as inert text.
3. **Given** a link that leads, directly or via a redirect, to the controller itself, a cloud metadata service or a non-allowed internal address, **When** the request is filed, **Then** nothing is fetched from that address and the message reveals nothing about it beyond that it is not permitted.
4. **Given** an approved request for a vendor file, **When** the file at that link differs from the one reviewers approved, **Then** the installation fails with *Content changed since approval* and nothing is installed.

---

### User Story 7 - An auditor traces what is on the controller (Priority: P3)

An auditor with Overall/SystemRead reads catalog, requests, sites, queue and history, and can establish who asked for, approved and queued each plugin and where it came from.

**Why this priority**: Needed by regulated partners; it reports on data the other stories create.

**Independent Test**: Exercise every recorded action, then reconstruct one plugin's history using only an Overall/SystemRead account.

**Acceptance Scenarios**:

1. **Given** an installed catalog plugin, **When** an auditor opens its history, **Then** requester, approvers, source, download address without secrets, SHA-256, and timestamps are shown.
2. **Given** an auditor, **When** they attempt any change, **Then** it is refused.
3. **Given** an upgrade made automatically by policy, **When** an auditor views it, **Then** it is attributed to the system and links to the entry and its original request or administrator.

### Edge Cases

- **Reviewer loses permission**: an approval counts only if its author still holds the reviewer permission when the request reaches its second approval.
- **Request for a plugin already in the catalog**: see FR-010.
- **Versions without a major.minor form** (e.g. `760.v1a2b3c`): see FR-005.
- **Dependency needs a newer version of a pinned plugin**: a request shows this to reviewers and approval covers it; an unattended upgrade is skipped with *Blocked by pinned dependency*.
- **Source site deleted, renamed or unreachable**: its entries are not silently resolved from another site; actions show *Source unavailable*. A new site reusing the name inherits no approvals.
- **One queued action fails**: independent actions continue; actions depending on the failed plugin are skipped with the reason.
- **Controller is down at window time**: the queue waits for the next window. A window never starts while another is running.
- **Restart cannot be performed** on this installation: actions show *Installed — restart required*.
- **Entry removed, source approval withdrawn or catalog turned off after queueing**: checks are repeated at execution time and the action does not run.
- **Duplicate actions** for one plugin: a second action for a plugin that already has one waiting is refused with a link to the waiting one.
- **Catalog turned off and on again**: existing entries, requests and history are kept; installed plugins are not seeded again.
- **Hostile text** in plugin metadata, justification, comments, site names or fetched responses is displayed as plain text and cannot forge log or audit lines.

## Requirements *(mandatory)*

### Functional Requirements

#### Catalog

- **FR-001**: The catalog MUST be off by default. Administrators MUST be able to turn it on and off in Manage Jenkins → Security → Plugin catalog. While off, Steward actions, requests and windows MUST be unavailable.
- **FR-002**: On first enablement, every installed plugin MUST become an entry *Pinned* to its installed version, with its current source where known.
- **FR-003**: An entry MUST hold plugin id, version policy, **approved source**, notes, who added it and when, and the originating request if any.
- **FR-004**: Administrators MUST be able to add, edit and remove entries. Removal MUST NOT uninstall the plugin, and MUST stop further installs, upgrades and rollbacks through the catalog.
- **FR-005**: Policies MUST be *Pinned* (one version), *Latest patch* (newest offered version with the same major.minor as the approved version) and *Latest* (newest offered version). A version with no recognisable major.minor MUST be treated under *Latest patch* as having no compatible successor, and reviewers MUST be told so. Only administrators can choose *Latest*.
- **FR-006**: Policies MUST NOT cause an automatic downgrade.
- **FR-007**: The catalog MUST only install a plugin that has an entry, or that is a required dependency of one. Dependencies installed this way MUST be listed in the catalog as dependencies, naming the plugin that needed them.

#### Plugin sources

- **FR-008**: Every entry MUST be resolved only from its approved source: the site (or fixed vendor file) named when an administrator added the entry or when two reviewers approved the request. Registering, reordering or updating a private site MUST NOT by itself change where any existing entry is taken from.
- **FR-009**: Changing an entry's source MUST require either an administrator's edit or an approved request naming the new source. Reviewers MUST be shown prominently when a request replaces the source of an installed or publicly listed plugin.
- **FR-010**: Approving a request for a plugin already in the catalog MUST move the entry's approved version, and its source if different, to those approved, and queue the action. It MUST NOT change the entry's policy type.
- **FR-011**: A dependency that has its own entry MUST come from that entry's source. A dependency without one MUST come from an administrator-managed site if listed there, otherwise from the approved source of the plugin requiring it.

#### Private update sites

- **FR-012**: Stewards MUST be able to register a private site with display name, metadata address, signing certificate (PEM), and optionally an access token and the name of the parameter that carries it (default `token`).
- **FR-013**: A private site's metadata MUST be accepted only if signed by the certificate registered for that site; certificates trusted for other sites MUST NOT suffice, and registering a certificate MUST NOT make it trusted for any other site. Existing sites MUST keep working as today.
- **FR-014**: Private sites MUST be ordered ahead of the Jenkins project's site, in the order shown on the Sites page. The order decides which source is offered first when someone searches for a plugin to request or add. Administrators can reorder all sites; owners can move only their own.
- **FR-015**: **Test connection** MUST show the number of plugins found and the signature result, and MUST NOT show the response content.
- **FR-016**: Only a site's owner (while still a Steward) and administrators MUST be able to edit or delete it. Deletion MUST NOT uninstall plugins.
- **FR-017**: When a Steward changes a site's address or certificate, plugins MUST NOT be installed from it until an administrator, or two Stewards other than the editor, confirm the change. Changing the name, token or token parameter needs no confirmation.
- **FR-018**: Site addresses and download addresses MUST use HTTP or HTTPS, and a token MUST only be configurable on, and sent over, HTTPS. Stewards MAY register sites on the organisation's internal network, but not addresses of the controller itself or link-local/cloud metadata addresses.
- **FR-019**: Site tokens MUST be stored encrypted and never shown again after saving, including to administrators. Changing a site's address to a different host MUST require re-entering the token.
- **FR-020**: A token MUST be sent only to the host of the site it belongs to, and MUST NOT be forwarded to another host named in metadata or reached by redirect.
- **FR-021**: Tokens MUST NOT appear in any page, machine-readable output, export, stored queue or history record, audit record, log line or error message.
- **FR-022**: Private sites MUST only supply plugins. They MUST NOT supply Jenkins core updates, tool metadata, or suppress security warnings from other sites, and MUST NOT silently replace what administrators are offered on Manage Jenkins → Plugins.
- **FR-023**: Existing custom sites MUST be untouched and keep their position. Administrators MUST be able to convert one with **Manage as private site**, supplying its certificate.

#### Requests

- **FR-024**: Any signed-in user with Overall/Read MUST be able to file a request with a justification and either a plugin from a registered site (optional version, optional "keep pinned to this version") or a source link. Anonymous users MUST NOT, even where anonymous users hold Overall/Read.
- **FR-025**: The request page MUST show reviewers the plugin, the exact version that would be installed, its source, the dependencies that would be installed or upgraded, any pinned plugins that would move, active security warnings, and who has approved.
- **FR-026**: The requester MUST be able to edit plugin, version, pinning choice, source link and justification while the request is pending. Every edit MUST be kept in the history with its old and new values.
- **FR-027**: Approvals MUST survive edits to the justification only. Any change to what would be installed (plugin, version, pinning choice, source link, or the content the link returns) MUST clear approvals from the count while keeping them in the history as superseded.
- **FR-028**: Only holders of Plugins/Install or Overall/Administer MUST be able to approve or reject. A request MUST be approved only when two different reviewers, neither of them the requester, have approved its current content. This applies to administrators too; an administrator acting alone can add the entry directly (FR-004).
- **FR-029**: Rejection MUST require a comment and MUST close the request.
- **FR-030**: Approval MUST create the entry with the approved source and policy *Latest patch*, or *Pinned* if requested or if the source is a source link, and MUST queue the plugin.
- **FR-031**: Full request details MUST be visible to the requester, reviewers and auditors. Other Overall/Read users see only what the catalog and queue show.
- **FR-032**: Reviewers and auditors MUST be able to export a request's approval history in a form that opens safely in a spreadsheet.
- **FR-033**: The number of open requests and the rate of link previews per user MUST be limited (defaults: 20 open requests; 10 previews per 10 minutes).

#### Source links

- **FR-034**: When a request with a source link is filed or the link is edited, Jenkins MUST fetch it and store a preview: plugin id, version, required core, dependencies and size. If an update site lists several plugins, the requester MUST choose one.
- **FR-035**: Fetches MUST be limited to HTTP/HTTPS, 20 seconds and 5 MB, and MUST carry no credentials belonging to Jenkins or any site. On timeout a clear message MUST be shown.
- **FR-036**: Source links MUST NOT reach loopback, link-local, cloud metadata, private-network or other non-public addresses. The rule MUST apply to the address actually connected to and to every redirect. Administrators MUST be able to allow specific internal hosts (default: none).
- **FR-037**: If the response is not a recognisable plugin or update site, the preview MUST show the status, content type and first 2 KB of the response as inert text, to the requester, reviewers and auditors only. For administrator-allowed internal hosts the response excerpt MUST be omitted.
- **FR-038**: Approval of a source-link request MUST be bound to the exact file. A reviewer action MUST retrieve the complete file and record its SHA-256 and size before any approval is accepted (maximum 250 MB); the file MUST NOT be executed or loaded. The installed file MUST match, otherwise installation fails with *Content changed since approval*.
- **FR-039**: A source link MUST NOT become an update site. Newer versions from it need a new request or a registered site.
- **FR-040**: Any secret-bearing part of a source link (embedded user name or password, query string) MUST be hidden wherever the link or its resolved address is displayed, exported or logged.

#### Installs and maintenance windows

- **FR-041**: Stewards MUST be able to queue **Install** or **Upgrade** for an entry, within its policy. Queued actions MUST run at the next maintenance window or when an administrator clicks **Apply now**.
- **FR-042**: Administrators MUST be able to set the window schedule in cron syntax, including an optional time zone (default: the controller's). The default schedule MUST be none.
- **FR-043**: A window MUST refresh all sites, then resolve every queued action and every *Latest patch* or *Latest* entry, and install each with its missing or outdated required dependencies. A site that fails to refresh MUST NOT be used in that window.
- **FR-044**: All authorisation conditions (catalog on, entry present, source approved, policy, warnings) MUST be checked again at the moment of execution.
- **FR-045**: Every file installed from a site MUST match a SHA-256 or SHA-512 checksum in that site's verified metadata. Missing or weaker-only checksums MUST cause failure.
- **FR-046**: A version with an active security warning MUST NOT be installed through the catalog, whether as requested plugin, dependency, automatic upgrade or rollback. The check MUST apply to the version about to be installed. Warnings an administrator has hidden elsewhere still count. For an internal build of a public plugin, warnings applying to the public version it is based on also count.
- **FR-047**: If security warnings are unavailable because the Jenkins project's site data has never loaded or could not be refreshed for that window, actions MUST be deferred with the reason shown.
- **FR-048**: After a window that changed at least one plugin, Jenkins MUST perform a safe restart that waits for running builds.

#### Rollback

- **FR-049**: Stewards MUST be able to roll back an entry to the retained previous version, or, if none is retained, to an earlier version still offered by the entry's approved source, at the next window or immediately with **Roll back now**.
- **FR-050**: **Roll back now** MUST run only that rollback, not other queued actions.
- **FR-051**: A version that was rolled back MUST NOT be reinstalled by policy. A Steward can lift this explicitly by queueing it again.

#### Queue, history and audit

- **FR-052**: The queue MUST show every queued, running and completed action with plugin, resolved version, source site, download address (without user information or query string), SHA-256, who queued it, originating request, status and timestamps.
- **FR-053**: The queue MUST be visible to Overall/Read holders, with the same data and the same redaction at `/plugin-catalog/queue/api/json`.
- **FR-054**: Completed actions MUST be kept for 400 days and then removed. Requests and approvals MUST be kept at least as long as the entry they created.
- **FR-055**: The following MUST be recorded with acting user and timestamp, in the audit log `jenkins.plugincatalog.audit` and in `logs/plugin-catalog-audit.log` under the Jenkins home: catalog on/off; entry added, edited, removed; request filed, edited, approved, rejected; site added, edited, confirmed, deleted, reordered; schedule and allowed-host changes; action queued or cancelled; window started and finished; install, upgrade and rollback results. Refused approvals MUST be recorded too.
- **FR-056**: Automatic actions MUST be attributed to the system, with a reference to the entry and the request or administrator behind it.
- **FR-057**: Each download MUST be logged at the normal information level with plugin, version and redacted address.

#### Permissions

- **FR-058**: A new permission **Plugins/Install** in a new **Plugins** group MUST be introduced, implied by Overall/Administer, independent of Overall/Manage, and granted to nobody else by default. Its description MUST tell administrators what the holder can do.
- **FR-059**: Every action MUST be authorised on the server as follows, regardless of how it is invoked, and state-changing actions MUST be protected against cross-site request forgery:

| Action | Allowed |
|---|---|
| View catalog, sites list (no secrets), queue, history | Overall/Read |
| File a request; edit own pending request | Overall/Read, signed in |
| View full request details | Requester, Plugins/Install, Overall/SystemRead |
| Approve or reject | Plugins/Install, Overall/Administer; never the requester for approval |
| Register a site; edit, delete, move own site | Plugins/Install |
| Edit, delete, reorder any site | Overall/Administer |
| Queue install, upgrade, rollback | Plugins/Install |
| Manage entries and policies, schedule, allowed hosts, **Apply now**, on/off | Overall/Administer |
| Everything in Manage Jenkins → Plugins | Overall/Administer (unchanged) |

- **FR-060**: Overall/SystemRead MUST give read-only access to every catalog page.

#### General

- **FR-061**: All outbound requests MUST honour the controller's proxy settings.
- **FR-062**: Entries, schedule and sites MUST be settable through configuration as code, with the same validation. Tokens MUST be omitted or protected on export. Such configuration counts as administrator action.
- **FR-063**: Catalog pages MUST meet WCAG 2.1 AA and be consistent with the Plugin Manager. Site reordering MUST be possible by keyboard.
- **FR-064**: The existing system-wide option that disables update-site signature checks MUST continue to apply to all sites. While it is active, the Sites page and **Test connection** MUST warn that signatures are not being checked.

### Key Entities

- **Catalog Entry**: a plugin permitted on the controller. Plugin id, policy, approved version, approved source, held-back versions, notes, added by/at, originating request.
- **Catalog Request**: a proposal to add or change an entry. Sequential id, requester, plugin, version, pinning choice, source site or link, preview, file fingerprint, justification, approvals (who, when, which content), status (*Pending*, *Approved*, *Rejected*), comments, history.
- **Private Update Site**: a team-run plugin source. Stable id, name, address, certificate, secret token, token parameter, owner, order, created at, confirmation state.
- **Queue Entry**: one install, upgrade or rollback. Plugin, action, resolved version, source, redacted download address, SHA-256, queued by, request, status, reason, timestamps.
- **Maintenance Window**: the schedule, and each run's start, finish and results.
- **Audit Record**: who did what, to what, when, with what result.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Median time from request to installed plugin is under 1 business day at design partners (baseline: 4 business days at Arcadia).
- **SC-002**: At least 90% of plugin requests at design partners complete with no action by an Overall/Administer holder.
- **SC-003**: Overall/Administer grants made for plugin installation fall to zero at design partners within three months of rollout.
- **SC-004**: Every plugin added through a request shows two approvals by different people, neither the requester, covering exactly the content approved.
- **SC-005**: Zero plugin versions with an active security warning are installed through the catalog.
- **SC-006**: A compatible fix is installed at the first window after publication in at least 95% of cases where nothing blocks it, without a new request.
- **SC-007**: In-house plugins need zero hand uploads at Northwind after rollout.
- **SC-008**: A link preview gives a result or timeout message within 20 seconds in every case, and at least 80% of requesters with a wrong link correct it without help.
- **SC-009**: A window with 40 queued actions, including restart but excluding time waiting for running builds, completes in under 15 minutes on design-partner controllers.
- **SC-010**: For every plugin change through the catalog, an auditor can identify requester or administrator, approvers, source and time in under 2 minutes using read-only access.
- **SC-011**: No site token is found in any page, export, log or record in a search after exercising every feature flow, including failures.
- **SC-012**: No sequence of actions by a single Steward results in plugin code running that neither an administrator nor two other reviewers approved the source of.

## Assumptions

### Where this specification departs from the PRD

These resolve conflicts between PRD statements, or between a PRD mechanism and its goals. Product should confirm them.

1. **Requesters cannot approve their own requests** (FR-028). PRD story S4 has Tomasz approve his own request, but G2 calls for "two reviewers" and Brightline for two sign-offs. Since Stewards file most requests, self-approval would leave one independent check on code with full control of the controller. A Steward-filed request therefore needs two other reviewers; small teams may need a third Steward or an administrator.
2. **Approvals survive justification edits only** (PRD FR-13; here FR-027). The PRD keeps them through all edits, which would let a request be approved for one plugin and then switched to another. Arcadia's stated need, fixing a typo, is still met.
3. **A private site does not automatically replace public plugins** (PRD FR-7, §7.2; here FR-008, FR-014). With "first site wins", one Steward could register a site and replace any plugin, including libraries, without approval. Site order still sets the preferred offer; each replacement is approved once per plugin. Northwind's `git` case needs one approved request, after which updates flow automatically. Because the initial entries are pinned, *Latest patch* or *Latest* must be set by an administrator for that entry to follow new builds.
4. **Displayed and logged download addresses omit query strings and user information** (PRD FR-21, §7.3, §11; here FR-021, FR-040, FR-052). The PRD records the fetched address, which would contain the site token, on a page visible to all readers. Host, path and SHA-256 still establish origin.
5. **Source links cannot reach internal addresses** by default, and excerpts are restricted (PRD FR-11, §7.4; here FR-036, FR-037). Otherwise any reader could use the controller to read internal services.
6. **Source-link plugins are pinned to the approved file** (PRD FR-4, §7.4; here FR-030, FR-038, FR-039). There is no trusted checksum for such files, and vendor content can change after approval.
7. **Rollback and dependencies are also subject to the security-warning block** (FR-046), following G3. Administrators can still act through the Plugin Manager.
8. **Site address and certificate changes need confirmation** (FR-017), because they change who controls already approved plugins.

### Decisions on PRD open questions

- *Latest* is offered, but only administrators can select it. Hiding it per controller is not in this version.
- The schedule supports a time zone, as Jenkins cron schedules already do.
- Notifications and multi-plugin requests are deferred; requesters use the queue page.

### Other assumptions

- A Steward may queue actions alone once an entry and its source are approved; two-person review applies to what enters the catalog, not to each install.
- Approving a private site as a plugin's source means trusting that site's operators for later versions within the policy.
- An approved request for an already pinned plugin moves the pin; otherwise every installed plugin would still need an administrator for upgrades.
- Site metadata commonly offers only the newest version of each plugin. *Latest patch* and version-picking rollback work from what a site offers; when nothing suitable is offered, the interface says so.
- When traffic goes through a proxy that resolves names itself, the controller cannot verify the final address. Documentation must tell administrators to restrict internal destinations at the proxy, and the controller must still refuse every address it can identify as disallowed.
- The numeric limits not in the PRD (20 open requests, 10 previews per 10 minutes, 250 MB per file) are initial defaults.
- Product metrics are derived from stored requests, history and audit records; the feature sends no new telemetry.

### Dependencies

- The existing update center, Plugin Manager, security-warning feed, proxy configuration and safe restart. The administrator-only checks on existing plugin operations stay in place.
- The configuration-as-code plugin, delivered separately in the same release train, for FR-062.
- User documentation: "Delegating plugin management" guide, Steward quick-start, and Artifactory and Nexus setup pages.
- Milestones from the PRD: catalog, permission and private sites 18 Dec 2026; requests 29 Jan 2027; queue, windows and rollback 19 Feb 2027; code freeze 9 Mar 2027; first weekly 16 Mar 2027; LTS baseline June 2027.
