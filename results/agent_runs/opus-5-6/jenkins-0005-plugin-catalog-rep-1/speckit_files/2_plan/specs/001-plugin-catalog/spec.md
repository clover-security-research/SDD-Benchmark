# Feature Specification: Plugin Catalog & Self-Service Plugin Requests

**Feature Branch**: `001-plugin-catalog`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: PRD "Plugin Catalog & Self-Service Plugin Requests" (v1.3, approved for build): "Give every shared controller a curated plugin catalog, a Plugin Steward role that can install and upgrade what the catalog allows, private update sites for in-house plugins, and a request flow so any user can ask for a plugin and have it land at the next maintenance window, without filing a ticket with the one person who holds Overall/Administer."

## Overview

On shared controllers only administrators can install plugins, so teams wait days for tickets or are given full administrator rights "for a week". This feature adds a delegated path with four roles:

| Role | Permission | Can do |
|---|---|---|
| **Administrator** | Overall/Administer | Everything, including turning the catalog on, editing entries and policies, and setting the maintenance window |
| **Plugin Steward** | Plugins/Install (new, in a new **Plugins** group, independent of Overall/Manage) | Queue installs, upgrades and rollbacks of catalog plugins; review requests; register private update sites |
| **Requester** | Overall/Read, signed in | Browse the catalog, file requests, edit own pending requests, follow the queue |
| **Auditor** | Overall/SystemRead | Read every catalog page; change nothing |

A plugin runs with the controller's full privileges. The central guarantee is therefore: **nothing is installed through the catalog unless an administrator, or two reviewers other than the requester, approved that plugin from that source.** Several requirements below make the PRD more precise to keep that guarantee; each difference is listed under [Decisions that differ from the PRD](#decisions-that-differ-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Stewards install and upgrade from an administrator's catalog (Priority: P1)

An administrator turns the catalog on, adds entries, sets a maintenance window and grants a team lead Plugins/Install. The lead queues an install or upgrade; it runs at the next window with no further administrator involvement.

**Why this priority**: It is the smallest slice that removes the need to hand out Overall/Administer, and every other story depends on it.

**Independent Test**: Enable the catalog, add one entry, queue it as a Steward, run a window, and confirm the plugin is installed and the actions are recorded.

**Acceptance Scenarios**:

1. **Given** a controller with installed plugins, **When** an administrator turns the catalog on for the first time, **Then** each installed plugin appears as an entry pinned to its installed version, and nothing is installed or restarted.
2. **Given** an entry that is not installed, **When** a Steward clicks **Install**, **Then** a queue entry appears as *Queued* with the Steward's name, and the plugin is installed at the next window, followed by a safe restart.
3. **Given** no maintenance window is set, **When** a Steward queues an action, **Then** it waits, and the page says so, until an administrator clicks **Apply now**.
4. **Given** a user without Plugins/Install or Overall/Administer, **When** they attempt to queue an action by any route, including a direct call, **Then** it is refused and nothing is queued.
5. **Given** a plugin that is not in the catalog, **When** a Steward attempts to queue it, **Then** it is refused.
6. **Given** the resolved version, or a dependency to be installed with it, has an active security warning, **When** the window runs, **Then** the action ends as *Skipped — security warning* with an advisory link and nothing is installed for it.

---

### User Story 2 - A developer requests a plugin and two reviewers approve it (Priority: P1)

Ola requests `pipeline-graph-view` 3.4 with a justification. Two Stewards review the plugin, version, dependencies, warnings and source, and approve. It joins the catalog as *Latest patch*, is queued, and Ola watches it become *Installed*. Tomasz, a Steward, files a request for his team; two other reviewers approve it, and the approval trail is exported for the change board.

**Why this priority**: This delivers "plugins without an administrator" and the two sign-offs regulated customers require.

**Independent Test**: File a request as a user with only Overall/Read, approve it as two different Stewards, and confirm the entry and queue entry exist.

**Acceptance Scenarios**:

1. **Given** a pending request, **When** two different reviewers, neither of them the requester, approve it, **Then** it becomes *Approved*, the catalog entry is created and the plugin is queued.
2. **Given** a Steward who filed a request, **When** they try to approve it, **Then** the approval is refused with an explanation, and the request still needs two other reviewers.
3. **Given** a reviewer who has already approved, **When** they approve again, **Then** the count stays at one.
4. **Given** a request with one approval, **When** the requester changes only the justification, **Then** the approval stays and the edit appears in the history.
5. **Given** a request with one approval, **When** the requester changes the plugin, version, pin choice or source, **Then** existing approvals no longer count, the history shows why, and two new approvals are needed.
6. **Given** a reviewer has the request page open, **When** the requester changes what would be installed and the reviewer then clicks **Approve**, **Then** the approval is refused and the reviewer is asked to review the current content.
7. **Given** a pending request, **When** a reviewer rejects it with a comment, **Then** it closes as *Rejected*, the requester can see the comment, and nothing is queued.
8. **Given** a closed request, **When** a reviewer or auditor exports it, **Then** the export contains the content approved, every edit, and each decision with user and time.

---

### User Story 3 - In-house plugins from a private update site (Priority: P2)

Priya, a Steward, registers Northwind's repository with its signing certificate and access token, tests the connection, and requests `git` from that site. Once approved, `git` comes from Northwind's repository, and new Northwind builds that match the entry's policy are picked up automatically.

**Why this priority**: It removes hand uploads and hand-edited site files for two design partners. It needs Stories 1 and 2 to be useful.

**Independent Test**: Register a signed test site containing a fork of a public plugin, approve the fork, run a window, and confirm the fork is installed; confirm another plugin on the same site is not used until approved.

**Acceptance Scenarios**:

1. **Given** a site signed by its registered certificate, **When** a Steward clicks **Test connection**, **Then** the number of plugins and a successful signature result are shown.
2. **Given** metadata signed by any other certificate, including one trusted for another site, **When** it is fetched, **Then** it is rejected and none of its content is used.
3. **Given** `git` is approved from the Jenkins project's site, **When** a Steward registers a private site that also lists `git`, **Then** `git` continues to come from the Jenkins project's site until an administrator or an approved request changes its source.
4. **Given** `git` 5.7.0-nw3 is approved from `northwind-plugins` as *Latest patch*, **When** Northwind publishes 5.7.1-nw1, **Then** it is installed from `northwind-plugins` at the next window with no new request.
5. **Given** a site with an access token, **When** any user, including an administrator, views any page, API response, log, audit record or error message, **Then** the token does not appear.
6. **Given** site metadata pointing a plugin download at a different host, **When** it is downloaded, **Then** the token is not sent to that host.
7. **Given** a Steward who does not own a site, **When** they try to edit, delete or move it, **Then** it is refused.

---

### User Story 4 - Requesting a plugin that is not on any site (Priority: P2)

Ola pastes a vendor's link. The controller fetches it and shows what it contains, so reviewers see what they are approving. If the link is wrong, Ola sees enough of the response to fix it.

**Why this priority**: Malformed vendor links are the second most common reason tickets bounce, but most requests are for plugins already on a site.

**Independent Test**: File requests with a valid plugin link, a login page, a 404 and an internal address, and check each preview.

**Acceptance Scenarios**:

1. **Given** a valid link to a plugin file or update site, **When** the request is filed, **Then** the preview shows plugin id, version, required core, dependencies and size.
2. **Given** a public link that returns a login page or 404, **When** it is previewed, **Then** the requester sees the status, content type and the first 2 KB of the response as plain text.
3. **Given** a link that is, or redirects to, an address inside the controller's own network that an administrator has not allowed, **When** it is previewed, **Then** no request is sent to that address and the message does not reveal whether anything is there.
4. **Given** an approved source-URL request, **When** the file at the link has changed since approval, **Then** the install fails with *File differs from the approved one* and nothing is installed.
5. **Given** a server that does not answer, **When** 20 seconds pass, **Then** a timeout message is shown.

---

### User Story 5 - Approved plugins stay patched (Priority: P2)

`pipeline-graph-view` 3.4.1 is released. Its entry is *Latest patch*, so the next window installs it with no new request.

**Why this priority**: It keeps controllers secure without repeat approvals, once installs work.

**Independent Test**: Publish a patch version and a new minor version on a test site, run windows, and confirm only the patch is installed.

**Acceptance Scenarios**:

1. **Given** a *Latest patch* entry at 3.4, **When** the site offers 3.4.1, **Then** the next window installs it, attributed to the policy and the window.
2. **Given** a *Latest patch* entry at 3.4, **When** the site offers only 3.5, **Then** nothing is installed and the entry shows that a newer version outside its policy exists.
3. **Given** a *Pinned* entry, **When** any newer version is published, **Then** it is never upgraded automatically.
4. **Given** nothing needs changing, **When** the window runs, **Then** the controller does not restart.

---

### User Story 6 - Rolling back a bad upgrade (Priority: P3)

After a `slack` upgrade breaks notifications, a Steward rolls it back at the next window or immediately.

**Why this priority**: It is an essential safety net, though administrators can already downgrade today.

**Independent Test**: Upgrade a plugin, roll it back, run another window, and confirm the bad version does not return.

**Acceptance Scenarios**:

1. **Given** a kept previous version, **When** a Steward clicks **Roll back**, **Then** it is restored at the next window.
2. **Given** the same, **When** they click **Roll back now** and confirm, **Then** only that rollback runs, followed by a safe restart; other queued actions keep waiting.
3. **Given** no kept previous version, **When** they click **Roll back**, **Then** they choose from the versions the entry's approved source still lists.
4. **Given** the target version has an active security warning, **When** a rollback is attempted, **Then** it is refused with an advisory link.
5. **Given** a completed rollback, **When** the next window runs, **Then** the version rolled back from is not reinstalled automatically.

---

### User Story 7 - Following and auditing what happened (Priority: P3)

Requesters follow their plugin through the queue. Auditors trace each installed file to its source, request, approvers and the person who queued it.

**Why this priority**: Basic queue status ships with Story 1; full history and audit complete the change-control case.

**Independent Test**: Run one full request-to-install cycle and reconstruct it from the queue, history and audit records alone.

**Acceptance Scenarios**:

1. **Given** a user with Overall/Read, **When** they open the queue page or its API, **Then** they see plugin, version, site, download address without secrets, SHA-256, who queued it, request, status and times.
2. **Given** an auditor, **When** they open any catalog page, **Then** they can read it, no change controls are offered, and direct change attempts are refused.
3. **Given** an action completed 399 days ago, **When** history is viewed, **Then** it is present; after 400 days it is removed.

### Edge Cases

- **Requested version no longer listed**: sites normally list only one, current version per plugin. If the approved version or a version allowed by the policy is not available at the window, the action ends as *Failed — version not available*. Another version or source is never substituted.
- **A site is unreachable or its signature fails at the window**: actions depending on it fail with a clear status. Other actions continue. The controller does not fall back to another site for the same plugin.
- **No security-warning data**: if a refresh fails, the last successfully loaded data is used and the window record says so. If none has ever been loaded, nothing is installed.
- **Dependency conflicts with a pin**: see FR-034.
- **Entry removed or catalog turned off while actions are queued**: affected actions are cancelled and shown as such.
- **Reviewer loses permission before the second approval**: their approval no longer counts.
- **Two approvals arrive together**: the request is approved once and queued once.
- **Site deleted**: installed plugins stay. Entries using it show *Source missing* and cannot be installed or upgraded until given a new source. A new site never inherits a deleted site's approvals, even with the same name.
- **Site owner loses Plugins/Install**: they can no longer change the site; administrators can.
- **Rollback would break dependents**: the Steward sees which installed plugins need the newer version before confirming.
- **Window due while another is running, or the controller is already shutting down**: a second window does not start; its work waits for the next.
- **Controller stops mid-window**: actions still marked *Running* are shown as *Interrupted* after restart, not as installed.
- **Plugin versions with no minor part** (for example `760.v1`): *Latest patch* compares the parts that exist, so most such plugins get no automatic upgrades; the policy selector says so.

## Requirements *(mandatory)*

### Functional Requirements

#### Catalog

- **FR-001**: Administrators MUST be able to turn the catalog on and off in **Manage Jenkins → Security → Plugin catalog**. It MUST be off by default; while off, no catalog page, API or scheduled work is active.
- **FR-002**: On first activation, every installed plugin MUST become an entry *Pinned* to its installed version. Its source is the Jenkins project's site if that site lists the plugin, otherwise *unassigned*. Later activations MUST keep existing entries and not seed again.
- **FR-003**: An entry MUST record plugin id, approved source, version policy, notes, who added it and when, the originating request if any, and whether its pin came from first activation or was set by an administrator.
- **FR-004**: Policies MUST be *Pinned*, *Latest patch* (newest version with the same major.minor as the approved version) and *Latest*. Only administrators can select *Latest* or change an entry's policy directly.
- **FR-005**: Administrators MUST be able to add, edit and remove entries. Removal MUST NOT uninstall the plugin, and MUST stop further catalog installs, upgrades and rollbacks of it.
- **FR-006**: Every entry MUST be bound to one approved source. A plugin MUST only be installed or upgraded from that source. Only an administrator or an approved request naming the new source can change it; registering, editing or reordering sites cannot.

#### Private update sites

- **FR-007**: Stewards and administrators MUST be able to register a site with display name, metadata URL, signing certificate, and optionally an access token and the parameter name used to send it (default `token`).
- **FR-008**: A private site's metadata MUST be accepted only if signed by the certificate registered for that site; certificates trusted for other sites MUST NOT be accepted for it, and its certificate MUST NOT be accepted for any other site. Existing sites keep today's verification.
- **FR-009**: Private sites MUST be ordered ahead of the Jenkins project's site, as shown on the Sites page. Order decides which source is offered first when a plugin is requested or added; it MUST NOT change the source of an existing entry (FR-006).
- **FR-010**: Administrators MUST be able to reorder all sites; a Steward can move only a site they own.
- **FR-011**: Only a site's owner (while holding Plugins/Install) and administrators MUST be able to edit or delete it. Deletion MUST NOT uninstall plugins.
- **FR-012**: Changing a site's metadata URL or certificate MUST suspend installs and upgrades from it until an administrator, or a Steward other than the one who made the change, confirms it. Administrators' own changes need no confirmation. Token, parameter-name and display-name changes do not suspend it.
- **FR-013**: **Test connection** MUST show the number of plugins found and the signature result. On failure it MUST show a reason and HTTP status but no response content. It MUST be limited to users who may edit the site.
- **FR-014**: Private sites MUST only supply plugins to the catalog. They MUST NOT supply Jenkins core upgrades, tool-installer metadata, or security-warning suppressions, and MUST NOT change what **Manage Jenkins → Plugins** offers.
- **FR-015**: Existing custom sites MUST keep their position and behaviour. Administrators MUST be able to convert one with **Manage as private site**, supplying its certificate.

#### Protecting tokens and fetched content

- **FR-016**: Site tokens MUST be stored encrypted and never returned after saving. They MUST NOT appear in pages, APIs (including existing update-center APIs), queue or history records, exports, system logs, audit records, error messages, or stored site metadata, at any log level.
- **FR-017**: A token MUST be sent only over HTTPS and only to the same scheme, host and port as the site's registered URL, including after redirects. Changing any of those three MUST require entering the token again.
- **FR-018**: Recorded and displayed download addresses MUST omit user information and query strings. Site URLs containing embedded credentials MUST be rejected with advice to use the token field.
- **FR-019**: Text from sites, plugin files, previews and users MUST be displayed as plain text, and links from them limited to web addresses, so that they cannot run script in a viewer's browser. Exports MUST NOT contain values a spreadsheet would run as formulas.
- **FR-020**: Private-site fetches MUST be limited to HTTP and HTTPS, MUST refuse the controller's own machine and link-local (including cloud metadata) addresses, and MUST permit other internal addresses, since in-house repositories live there.

#### Requests and review

- **FR-021**: Any signed-in user with Overall/Read MUST be able to file a request naming either a plugin and source site (optional version and pin), or a source URL, plus a justification. Anonymous users MUST NOT, even if they have Overall/Read.
- **FR-022**: The request page MUST show the plugin, the exact version that would be installed, source, dependencies to be installed or upgraded with their versions, active security warnings, and the file's SHA-256 for source URLs. It MUST prominently flag when approval would change an existing entry's source or raise a pin.
- **FR-023**: The requester, and nobody else, MUST be able to edit a pending request. Every edit MUST be kept in its history with old and new values.
- **FR-024**: Editing only the justification MUST keep approvals. Any change to plugin, version, pin choice, source or source URL, or a new preview that identifies a different file, MUST void them.
- **FR-025**: Users with Plugins/Install or Overall/Administer MUST be able to approve or reject. An approval MUST apply only to the content the reviewer was shown.
- **FR-026**: A request MUST become *Approved* only with approvals from two different users, neither of whom is the requester, both still holding a reviewing permission at that moment. Administrators are subject to the same rule; they can add entries directly instead.
- **FR-027**: Rejection MUST require a comment and MUST close the request. Closed requests cannot be edited, approved or reopened.
- **FR-028**: Approval MUST create an entry with the approved source and policy *Latest patch*, or *Pinned* if asked for or if it came from a source URL, and MUST queue the plugin.
- **FR-029**: If an entry already exists, approval MUST keep its policy, update its source if the request named a different one, and queue the plugin. A pin created at first activation MUST move to the approved version; a pin set by an administrator MUST NOT, and the requester and reviewers MUST be told beforehand that the requested version will not be installed.
- **FR-030**: Requests, including decisions and comments, MUST be readable by the requester, reviewers and auditors. Reviewers and auditors MUST be able to export a request's full approval history. Other users see only what the queue shows.

#### Maintenance windows and installs

- **FR-031**: Administrators MUST be able to set the window as a cron schedule with an optional time zone (default: the controller's), and run it on demand with **Apply now**. The default is no schedule.
- **FR-032**: Stewards and administrators MUST be able to queue **Install** or **Upgrade** for a catalog entry. An identical action already waiting MUST NOT be duplicated.
- **FR-033**: Each window MUST refresh all sites, then resolve each queued action and each *Latest patch* or *Latest* entry whose plugin is installed, using the entry's approved source and policy as they stand at that moment.
- **FR-034**: Missing or outdated required dependencies MUST be installed with the plugin without their own requests. A dependency with a catalog entry MUST come from that entry's source; any other MUST come from the plugin's own approved site or the Jenkins project's site, never another private site. If a dependency would exceed a pin, the action MUST be blocked and say which pin, except that an approved request may raise a first-activation pin to the version shown to its reviewers.
- **FR-035**: No plugin or dependency version with an active security warning may be installed, upgraded to or rolled back to through the catalog. This is checked when the action runs, whatever the plugin's source. Requests for source-URL plugins are checked by plugin id and version in the same way.
- **FR-036**: Every downloaded file MUST match a SHA-256 or SHA-512 checksum from its site's verified metadata, or for a source URL the SHA-256 shown to its approvers, and MUST contain the expected plugin id and version. Otherwise it MUST NOT be installed. Weaker or missing checksums are not accepted.
- **FR-037**: One action's failure MUST NOT stop the others. A plugin MUST NOT be installed if one of its required dependencies could not be.
- **FR-038**: If a window changed anything, it MUST end with a safe restart that waits for running builds. Otherwise it MUST NOT restart.

#### Source-URL previews

- **FR-039**: When a source-URL request is filed or its URL edited, the controller MUST fetch the URL and show plugin id, version, required core, dependencies and size. For an update site listing several plugins, the requester MUST choose one.
- **FR-040**: Source-URL fetches, for both previews and installs, MUST use only HTTP or HTTPS and MUST refuse loopback, link-local, private and other non-public addresses, unless an administrator has listed the host as allowed. The rule MUST apply to the address actually contacted, to every redirect, and to download addresses found in fetched metadata. If the controller cannot determine the address, for example because its proxy resolves names, only listed hosts are fetched.
- **FR-041**: If the response is not a recognisable plugin or update site, the preview MUST show HTTP status, content type and the first 2 KB as plain text, only to the requester, reviewers and auditors. Refused addresses MUST yield one generic message with no status, content or timing detail.
- **FR-042**: A preview MUST finish or time out within 20 seconds and read at most 5 MB. No controller credential, cookie or site token may be sent. Fetched files MUST NOT be loaded or run.
- **FR-043**: For a recognised plugin, the controller MUST separately determine the complete file's SHA-256, up to 200 MB. Approval MUST be unavailable until it is known.
- **FR-044**: Each user MUST be limited to 10 source-URL fetches in 10 minutes, with a clear message when exceeded.

#### Rollback

- **FR-045**: Stewards and administrators MUST be able to roll back a catalog plugin to the kept previous version or, if none, to a version its approved source lists. It runs at the next window, or immediately with **Roll back now**.
- **FR-046**: After a rollback, automatic upgrades MUST NOT reinstall the version rolled back from. A later version permitted by the policy may be installed, and a Steward may explicitly queue an upgrade.

#### Queue, history and audit

- **FR-047**: The Queue page MUST show each queued, running and completed action with plugin, resolved version, site, download address (FR-018), SHA-256, who queued it, request, status and timestamps. It MUST be visible with Overall/Read, with the same data and the same restrictions at `/plugin-catalog/queue/api/json`.
- **FR-048**: Completed actions MUST be kept for 400 days. Closed requests MUST be kept at least as long, and for as long as a catalog entry refers to them.
- **FR-049**: The system MUST write an audit record, with acting user and time, for: catalog on/off; entry added, edited or removed; request filed, edited, approved, rejected or approvals voided; site added, edited, confirmed, deleted or reordered; window and allowed-host changes; action queued or cancelled; window started or finished; and each install, upgrade or rollback result. Automatic actions MUST name the policy and window. User-supplied text MUST NOT be able to forge or split a record.
- **FR-050**: Each download MUST be recorded in the system log with plugin, version and address, subject to FR-016 and FR-018.

#### Access and general

- **FR-051**: Every permission MUST be enforced on the server for each page, API and action. Every state-changing action, preview and connection test MUST be protected against cross-site request forgery.
- **FR-052**: Overall/SystemRead MUST give read-only access to every catalog page. Catalog, Sites list, queue and history MUST be readable with Overall/Read.
- **FR-053**: Administrators MUST keep every capability in **Manage Jenkins → Plugins**, unchanged. Plugins/Install MUST NOT grant uninstall, file upload, or access to that page, and MUST be implied only by Overall/Administer.
- **FR-054**: All outbound requests MUST use the controller's proxy settings.
- **FR-055**: Catalog pages MUST follow the existing Plugin Manager look and meet WCAG 2.1 AA; reordering sites MUST also work by keyboard.
- **FR-056**: Entries, window and sites MUST be configurable through the standard configuration model so that the configuration-as-code plugin can support them; exported tokens MUST NOT be readable.
- **FR-057**: The existing system setting that disables signature checks MUST continue to apply to all sites. While it is active, the Sites and request pages MUST warn that signatures are not verified.

### Key Entities

- **Catalog entry**: a plugin allowed on the controller. Has an approved source, version policy, optional pinned version and pin origin, notes, who added it and when, and optionally the request behind it.
- **Request**: a proposal to add or change a plugin. Has a requester, plugin, version, source, preview, justification, status (*Pending*, *Approved*, *Rejected*), decisions, comments and full edit history. Each approval refers to specific content.
- **Private update site**: a team's plugin repository. Has a permanent unique identity, name, URL, certificate, optional token and parameter name, owner, position, creation time and confirmation state.
- **Queue entry**: one install, upgrade or rollback. Has plugin, resolved version, source, download address without secrets, SHA-256, who or what queued it, optional request, status and timestamps. Becomes history on completion.
- **Maintenance window**: the schedule and time zone for queued actions, plus a record of each run.
- **Audit record**: who did what, to what, and when.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Median time from request to installed plugin is under 1 business day at design partners (baseline at Arcadia: 4).
- **SC-002**: At least 90% of approved requests at design partners are installed without any administrator action.
- **SC-003**: The number of people holding Overall/Administer at design partners falls, with no new temporary grants made for plugin installs, within 3 months of adoption.
- **SC-004**: 100% of plugins installed through the catalog trace to an administrator's action or to two approvals by people other than the requester, for that plugin and source. Dependencies trace to the plugin that required them.
- **SC-005**: No version with an active security warning is installed through the catalog.
- **SC-006**: Compatible patch releases reach the controller at the first window after publication, with no new request.
- **SC-007**: A window with 40 queued actions finishes, including restart but excluding time spent waiting for running builds, in under 15 minutes on design-partner controllers.
- **SC-008**: Every link preview gives a result or timeout message within 20 seconds, and at least 80% of requesters with a wrong public link correct it without help.
- **SC-009**: No site token is found in any page, API response, log, export or record during a security review covering successful and failed operations.
- **SC-010**: An auditor can identify the source, approvers and requester of any catalog-installed plugin from the last 400 days in under 5 minutes.

## Assumptions

### Decisions that differ from the PRD

These narrow the PRD where its text would undermine its own goals. Product should confirm them.

| PRD | Decision here | Reason |
|---|---|---|
| S4: the Steward who files a request also approves it | The requester's approval does not count (FR-026) | Otherwise "two sign-offs" means one independent person, contrary to G2 and Brightline's change control. Teams need at least two reviewers besides the requester; administrators can serve. |
| FR-13: approvals survive all edits | They survive justification edits only (FR-024) | Otherwise a request can be approved and then switched to a different plugin or link. Arcadia's typo case still works. |
| FR-7, §7.2: the first site listing a plugin wins | Each entry is bound to an approved source (FR-006); order only sets the default offered | Otherwise any one Steward could replace any catalog plugin or dependency by listing it on their own site, with no approval. Northwind approves its fork once. |
| §7.2: private sites join the general site list | They serve only the catalog (FR-014) | That list also feeds the administrators' Plugins page, core upgrades and tool installers, which the PRD says must not change. |
| §7.3, FR-21: the token is added to plugin URLs and the fetched URL is recorded | Address is recorded without its query, and the token goes only to the site's own origin (FR-016 to FR-018) | The queue is visible to everyone with Overall/Read, and plugin URLs already appear in existing APIs and logs. |
| FR-11, §7.4: fetch any URL, follow redirects, show the response | Non-public addresses are refused unless allowed (FR-040) | Otherwise any reader could use the controller to read internal services. |
| §7.4: source-URL installs use the normal download path | The approved file's SHA-256 is required (FR-036, FR-043) | There is no site metadata to verify against, and the file could change after approval. |
| FR-4: *Latest patch* for all approved requests | Source-URL entries are pinned (FR-028) | There is no verified site to follow. Registering the vendor's site enables upgrades. |
| FR-20: roll back to any listed version | Versions with active warnings are refused (FR-035) | G3. Administrators can still use the Plugin Manager in an emergency. |

### PRD open questions

- **Latest policy**: offered, but only administrators can select it and it is never a default. An organisation that does not want it need not use it.
- **Time zones**: supported, following the existing schedule syntax.
- **Notifications**: out of scope for v1; the request and queue pages show status.
- **Batch requests**: out of scope for v1; one request covers one plugin plus its dependencies.

### Other assumptions

- An "active" warning is one published for that version in the existing warnings feed that an administrator has not chosen to ignore. Ignored warnings are still shown to reviewers. Warnings match published version numbers, so forks with unusual numbering may not match; reviewers of private-site and source-URL plugins therefore see all warnings for that plugin id.
- Update sites today list one current version per plugin. *Latest patch* and older-version requests are limited to what the source lists; S1's version picker offers only those. Whether to use an additional version index is a planning question.
- Editing or approving entries never installs anything outside a window, except **Apply now** and **Roll back now**.
- Granting Plugins/Install is a significant trust decision: two cooperating Stewards can put code on the controller. Documentation must say so.
- User accounts are individual. Preventing one person from using several accounts is the security realm's responsibility.
- The 200 MB file limit and the fetch rate limit are defaults chosen here, not PRD values.

### Out of scope

- Per-folder or per-team plugins; a new signing scheme; uninstalling as a Steward; installing without a restart; changes to the administrators' Plugins page.

### Dependencies

- Configuration-as-code support ships in that plugin's own repository, on the same release train.
- The "Delegating plugin management" guide, Steward quick-start, and Artifactory and Nexus pages are delivered by Docs.
- Rollout targets: code freeze 9 March 2027, first weekly 16 March 2027, June 2027 LTS. The feature ships off by default.
