# Feature Specification: Plugin Catalog & Self-Service Plugin Requests

**Feature Branch**: `001-plugin-catalog`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Plugin Catalog & Self-Service Plugin Requests (v1.3): give every shared controller a curated plugin catalog, a Plugin Steward role that can install and upgrade what the catalog allows, private update sites for in-house plugins, and a request flow so any user can ask for a plugin and have it land at the next maintenance window, without filing a ticket with the one person who holds Overall/Administer."

> References such as "PRD FR-13" point to the source PRD's own numbering. Where this specification deliberately differs from the PRD, the difference is listed under [Decisions that change PRD behaviour](#decisions-that-change-prd-behaviour).

## Personas

| Persona | Access held | Role in this feature |
|---|---|---|
| **Administrator** | Overall/Administer | Turns the catalog on, manages entries and policies, sets the maintenance window, keeps every existing Plugin Manager capability |
| **Plugin Steward** | Plugins/Install (new) | Installs, upgrades and rolls back catalog plugins; reviews requests; files requests; registers private update sites |
| **Requester** | Overall/Read, signed in | Browses the catalog, files and edits own requests, follows the queue |
| **Auditor** | Overall/SystemRead | Reads every catalog page; changes nothing |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Curate a catalog and delegate installs (Priority: P1)

An administrator turns on the catalog, and the plugins already installed appear as entries pinned to their current version. The administrator adds entries, chooses each entry's source and version policy, sets a maintenance window, and grants Plugins/Install to team leads. A Steward then queues an install or upgrade of a catalog plugin, and it runs at the next window, with no administrator involved.

**Why this priority**: This is the smallest slice that removes the main reason for handing out Overall/Administer. Every other story builds on the catalog, permission and queue.

**Independent Test**: Enable the catalog, add one entry, grant a user Plugins/Install only, and have that user queue the install. Run a window and confirm the plugin is installed and the action is attributed to that user.

**Acceptance Scenarios**:

1. **Given** a controller with 30 installed plugins and the catalog off, **When** an administrator turns the catalog on for the first time, **Then** 30 entries exist, each *Pinned* to its installed version, and the change is audited.
2. **Given** a Steward without Overall/Administer, **When** they queue an install of a catalog plugin, **Then** the action shows as *Queued* and is installed at the next window.
3. **Given** a Steward, **When** they try to install a plugin that is not in the catalog, add an entry or change a policy, by any interface, **Then** the attempt is refused.
4. **Given** no maintenance window is configured, **When** a Steward queues an action, **Then** it stays *Queued* until an administrator selects **Apply now**.
5. **Given** an entry's plugin version has an active security warning, **When** the window runs, **Then** it is not installed and the queue shows *Skipped — security warning* with a link to the advisory.
6. **Given** a window installed at least one plugin, **When** the installs finish, **Then** the controller restarts safely after running builds complete.
7. **Given** a user with only Overall/Manage, **When** they open the catalog, **Then** they have no Steward capabilities.

---

### User Story 2 - Request a plugin and get it approved (Priority: P1)

Ola, a developer, requests `pipeline-graph-view` 3.4 with a justification. Two Stewards, neither of them Ola, review the plugin, version, source, dependencies and warnings, and approve. The plugin joins the catalog with policy *Latest patch*, is queued, and Ola watches it move from *Queued* to *Installed*. At Brightline, Tomasz files a request for his team; Rita and a second colleague sign off, and the approval history is exported for the change board.

**Why this priority**: Self-service requests with two independent sign-offs are the core promise to requesters and to regulated customers.

**Independent Test**: With three users (one requester, two Stewards), file, approve, run a window, and confirm the entry, install and exported approval trail.

**Acceptance Scenarios**:

1. **Given** a pending request from Ola, **When** two different Stewards approve it, **Then** it becomes *Approved*, a *Latest patch* entry is created, and the plugin is queued.
2. **Given** a Steward who filed a request, **When** they try to approve it, **Then** the approval is refused with an explanation that two other reviewers are needed.
3. **Given** a request with one approval, **When** the same Steward approves again, **Then** it still has one approval.
4. **Given** a request with one approval, **When** the requester changes only the justification, **Then** the approval stays and the edit appears in the history.
5. **Given** a request with one approval, **When** the requester changes the plugin, version, source or source URL, **Then** existing approvals no longer count, the history records them as superseded, and two fresh approvals are needed.
6. **Given** a Steward has the request page open, **When** the requester changes the version before the Steward selects **Approve**, **Then** the approval is refused and the Steward is shown the new content.
7. **Given** a pending request, **When** a reviewer rejects it with a comment, **Then** it closes as *Rejected* and the comment is visible to the requester.
8. **Given** an approved request, **When** a Steward, administrator or auditor exports its history, **Then** the export lists the requester, every edit, and every approval with user, time and the content approved.

---

### User Story 3 - Use in-house plugins from a private update site (Priority: P2)

Priya, a Steward at Northwind, registers `northwind-plugins` with its address, signing certificate and access token, and tests the connection. She files a request for the `git` plugin from that site. Once two other reviewers approve, the `git` entry uses Northwind's repository, installs `5.7.0-nw3`, and picks up `5.7.1-nw1` automatically at a later window.

**Why this priority**: It ends hand-uploaded forks and hand-edited site configuration, but depends on the catalog and request flow.

**Independent Test**: Stand up a signed private repository containing a fork of a public plugin and an internal-only plugin, register it, approve requests for both, and confirm both install from it while unrelated plugins still come from their original source.

**Acceptance Scenarios**:

1. **Given** a reachable repository with correctly signed metadata, **When** Priya selects **Test connection**, **Then** she sees the number of plugins and a successful signature result.
2. **Given** metadata signed by any certificate other than the one registered with the site, **When** it is fetched, **Then** it is rejected and nothing from it is offered or installed.
3. **Given** a `git` entry sourced from the Jenkins project's site, **When** a Steward registers a private site that also lists `git`, **Then** the entry keeps installing from the Jenkins project's site until a source change is approved.
4. **Given** an approved request for `git` from `northwind-plugins`, **When** windows run, **Then** `git` installs and is upgraded only from that site.
5. **Given** a site with a saved token, **When** any user views the site, the queue, the queue data interface, history, logs, audit records or an error message, **Then** the token does not appear in any of them.
6. **Given** a site that supplies catalog entries, **When** its owner changes its address or certificate, **Then** installs from it pause until the change is confirmed by an administrator or two other Stewards.
7. **Given** a private site is registered, **When** an administrator uses **Manage Jenkins → Plugins**, upgrades Jenkins, or a tool installer list is refreshed, **Then** results are the same as before registration.

---

### User Story 4 - Stay patched automatically (Priority: P2)

`pipeline-graph-view` 3.4.1 is released with a fix. Because the entry's policy is *Latest patch*, the next window installs it without a new request.

**Why this priority**: Keeps approved plugins secure without paperwork, once installs work.

**Independent Test**: With an entry at 3.4 under *Latest patch*, publish 3.4.1 and 3.5, run a window, and confirm only 3.4.1 is installed.

**Acceptance Scenarios**:

1. **Given** a *Latest patch* entry at 3.4 and a source listing 3.4.1 and 3.5, **When** the window runs, **Then** 3.4.1 is installed.
2. **Given** a *Pinned* entry, **When** a newer version is released, **Then** it is not upgraded.
3. **Given** the newest patch has an active security warning but an older, still newer-than-installed patch does not, **When** the window runs, **Then** the newest unaffected patch is installed and the skipped version is reported.
4. **Given** an automatic upgrade needs a dependency version that conflicts with a *Pinned* entry, **When** the window runs, **Then** the upgrade is skipped, the reason names the pinned plugin, and the pin is unchanged.

---

### User Story 5 - Roll back a bad upgrade (Priority: P2)

After a window installs `slack 760.v1`, notifications stop. A Steward selects **Roll back** to restore the previous version at the next window, or **Roll back now** to do it immediately.

**Why this priority**: Unattended upgrades are only acceptable with a quick way back.

**Independent Test**: Upgrade a plugin, roll it back, run another window, and confirm the previous version remains.

**Acceptance Scenarios**:

1. **Given** a kept previous version, **When** a Steward selects **Roll back**, **Then** it is restored at the next window.
2. **Given** a kept previous version, **When** a Steward selects **Roll back now**, **Then** only that rollback runs, followed by a safe restart; other queued actions stay queued.
3. **Given** no kept previous version, **When** a Steward rolls back, **Then** they can choose an older version listed by the entry's own source.
4. **Given** the target version has an active security warning, **When** a Steward attempts the rollback, **Then** it is refused with a link to the advisory.
5. **Given** a plugin was rolled back from 760.v1, **When** the next window runs, **Then** 760.v1 is not reinstalled automatically.

---

### User Story 6 - Request a plugin from a vendor URL (Priority: P3)

Ola pastes a vendor's link to an update site or plugin file. Jenkins shows the plugin name, version, required core and dependencies. If the link is wrong, Ola sees enough about the response to fix it unaided.

**Why this priority**: Covers a smaller share of requests, and carries the most risk because the controller fetches user-supplied addresses.

**Independent Test**: File requests with a valid plugin link, a valid update-site link, a login page, a missing page and an internal address, and check each preview.

**Acceptance Scenarios**:

1. **Given** a valid public plugin link, **When** the request is filed, **Then** the preview shows plugin id, version, required core, dependencies and size.
2. **Given** a public link that returns a login page or a 404, **When** the preview runs, **Then** it shows the status, content type and first 2 KB of the response as inert text.
3. **Given** a link to an internal, loopback or link-local address, or a public link that redirects to one, **When** the preview runs, **Then** no request is sent to that address and the message does not reveal whether anything exists there.
4. **Given** two reviewers approved a vendor plugin file, **When** the vendor replaces the file before installation, **Then** the install fails as changed since approval and nothing is installed.
5. **Given** a source that does not finish within 20 seconds, **When** the preview runs, **Then** a timeout message is shown and the request can still be edited.

---

### User Story 7 - Audit what happened (Priority: P3)

An auditor reviews who requested, approved, installed, upgraded and rolled back each plugin, and where each artifact came from, without holding any change permission.

**Why this priority**: Required by regulated customers. The records are produced by the earlier stories; this story makes them reviewable.

**Independent Test**: Perform one of each audited action, then sign in as an auditor and trace each to a user, time and result.

**Acceptance Scenarios**:

1. **Given** an auditor with Overall/SystemRead, **When** they open any catalog page, **Then** they can read it and no change control is available or accepted.
2. **Given** a completed install, **When** the auditor opens the queue, **Then** they see plugin, version, site, download address without secrets, SHA-256, who queued it, the originating request, status and times.
3. **Given** an automatic upgrade, **When** the auditor reads its record, **Then** it is attributed to the maintenance window and links to the entry and approval that authorised it.

### Edge Cases

- **Only two eligible people exist**: If the requester is one of two Stewards, the request stays pending with a message that another reviewer is needed. An administrator can still add the entry directly.
- **Permission lost mid-review**: An approval counts only if the approver still holds a reviewing permission when the request reaches its second approval.
- **Entry removed while an action is queued**: The action is cancelled with a reason; the installed plugin is untouched.
- **Policy or warning changes while queued**: Eligibility is evaluated when the window runs, not when the action was queued.
- **A site is unreachable during a window**: Entries from it are skipped with a reason; no other source is substituted. Other entries proceed.
- **Security-warning data cannot be refreshed**: The last verified data is used. If none exists, installs through the catalog are skipped.
- **Source no longer lists the approved version**: The action fails with "version not available"; no different version is substituted for a *Pinned* entry.
- **Site deleted, then another registered with the same name**: Entries tied to the deleted site do not attach to the new one.
- **Version without a major.minor form** (for example `760.v1`): *Latest patch* cannot identify a patch line, so the entry behaves as pinned and says so.
- **A fork's version sorts below the public version**: An approved source change installs the approved version even if it appears older.
- **Plugin requires a newer Jenkins core**: It is skipped with the required core version shown; Jenkins core is never upgraded.
- **Some installs in a window fail**: Successful installs are kept, dependants of a failed dependency are skipped, and the restart still occurs if anything was installed.
- **Nothing was installed or rolled back in a window**: No restart takes place.
- **Window triggers while one is running, or the controller was down**: Windows never overlap. A missed window is not replayed; actions wait for the next one.
- **Safe restart waits on a long build**: Installed actions show *Installed — restart pending*.
- **Duplicate requests**: The form links to an existing pending request for the same plugin and source, but does not block filing.
- **Anonymous users with Overall/Read**: They can browse but cannot file, because requests must be attributable.
- **Catalog turned off**: Windows stop and catalog actions are refused. Entries, requests, sites and history are kept, and turning it on again does not re-create entries.

## Requirements *(mandatory)*

### Functional Requirements

#### Catalog

- **FR-001**: Administrators MUST be able to turn the catalog on and off in **Manage Jenkins → Security → Plugin catalog**. It MUST be off by default. (PRD FR-1)
- **FR-002**: On first activation, the system MUST create one entry for each installed plugin, *Pinned* to the installed version. (PRD FR-1)
- **FR-003**: Each entry MUST record plugin id, source, version policy, notes, who added it and when, and the originating request if any. (PRD FR-2)
- **FR-004**: The system MUST support three policies: *Pinned* (one exact version), *Latest patch* (newest version sharing the approved version's major.minor) and *Latest* (newest version). (PRD FR-2)
- **FR-005**: Only administrators MUST be able to select *Latest*, and only when a controller-wide setting, off by default, allows it.
- **FR-006**: Only administrators MUST be able to add, edit or remove entries directly. Removing an entry MUST leave the plugin installed and stop further catalog installs, upgrades and rollbacks. (PRD FR-3)
- **FR-007**: Each entry MUST be tied to one source, and the plugin MUST be installed and upgraded only from that source. Registering, reordering or deleting a site MUST NOT change any entry's source.
- **FR-008**: An entry's source MUST change only by administrator action or by an approved request that names the new source.
- **FR-009**: Entries created on first activation MUST use the already configured site that offers the plugin. If none does, the entry MUST show *No source* and be ineligible for installs until a source is approved or set.
- **FR-010**: Installed plugins with no entry MUST be shown as outside the catalog, identifying those present as dependencies of a catalog plugin.

#### Private update sites

- **FR-011**: Stewards MUST be able to register a private site with a display name, metadata address, signing certificate, and optionally an access token and token parameter name (default `token`). (PRD FR-5)
- **FR-012**: A private site's metadata MUST be accepted only when signed by the certificate registered with that site; certificates trusted for other sites MUST NOT validate it. Existing sites MUST keep their current verification. (PRD FR-6)
- **FR-013**: If signature checking has been disabled controller-wide through the existing system setting, the Sites page and Test connection MUST show prominently that signatures are not being verified.
- **FR-014**: Sites MUST be shown in an order that determines which source is suggested first when several offer the same plugin. Private sites MUST come before the Jenkins project's site. (PRD FR-7)
- **FR-015**: Administrators MUST be able to reorder all sites; owners MUST be able to move only their own. Reordering MUST be possible by keyboard as well as by dragging.
- **FR-016**: **Test connection** MUST report the number of plugins and the signature result. On failure it MUST report only a general category (unreachable, not authorised, not update-site metadata, signature invalid), never the response content. (PRD FR-8)
- **FR-017**: Only the owner, while still holding Plugins/Install, and administrators MUST be able to edit or delete a site. Deletion MUST leave plugins installed and make affected entries show *No source*. (PRD FR-9)
- **FR-018**: When a non-administrator changes the address or certificate of a site that supplies any entry, installs from it MUST pause until confirmed by one administrator or two Stewards other than the editor. Renaming or replacing the token MUST NOT require confirmation.
- **FR-019**: Private sites MUST affect only the catalog. They MUST NOT change what is offered or installed by **Manage Jenkins → Plugins**, the source of Jenkins core upgrades, tool-installer lists, or how existing custom sites are resolved.
- **FR-020**: Security warnings published by a private site MAY add warnings for plugins supplied by that site, and MUST NOT remove or hide warnings from any other site.
- **FR-021**: Administrators MUST be able to convert an existing custom site with **Manage as private site** by supplying its certificate. Other custom sites MUST be untouched. The confirmation MUST state that the site will no longer supply the Plugin Manager.

#### Credentials and addresses

- **FR-022**: Site tokens MUST be stored encrypted and never shown after saving, including to the owner, administrators and auditors.
- **FR-023**: Tokens MUST NOT appear in the queue, its data interface, history, exports, audit records, logs at any level, progress displays or error messages. Recorded download addresses MUST omit the token.
- **FR-024**: A token MUST be sent only to the same scheme, host and port as its site's registered address. It MUST NOT be sent to other hosts named in metadata or reached by redirect.
- **FR-025**: Sites with a token MUST use HTTPS, for metadata and for every download that carries the token.
- **FR-026**: Changing a site's scheme, host or port MUST clear its token and require re-entry. Testing an unsaved address MUST NOT send a saved token to it.
- **FR-027**: Site addresses and source URLs containing a username or password MUST be refused.
- **FR-028**: Query values in source URLs and redirect targets MUST be masked everywhere except on the request page for the requester, reviewers and auditors, where the submitted source URL is shown in full with a notice at entry that reviewers will see it.

#### Requests

- **FR-029**: Any signed-in user with Overall/Read MUST be able to file a request with a justification and either a plugin from a registered site (optional version) or a source URL. (PRD FR-10)
- **FR-030**: The form MUST let the requester state whether the version is to be pinned. When no version is given, the system MUST fix the newest eligible version on the request at filing.
- **FR-031**: The review page MUST show the exact version and policy, source and site owner, dependencies to be installed or upgraded with their sources, and active security warnings. It MUST highlight when the request replaces an existing entry's source, uses a plugin id also offered by the Jenkins project, or moves a pinned plugin. (PRD FR-12)
- **FR-032**: Only the requester MUST be able to edit a request, and only while pending. Every edit MUST appear in its history with old and new values. (PRD FR-13)
- **FR-033**: Approvals MUST survive a justification-only edit. Any change to plugin, version, pin choice, source or source URL, or to the reviewed artifact's fingerprint, MUST void earlier approvals while keeping them in history as superseded.
- **FR-034**: An approval MUST apply only to the content the reviewer was shown; if the request has since changed, it MUST be refused.
- **FR-035**: Users with Plugins/Install or Overall/Administer MUST be able to approve or reject. Rejection MUST require a comment and close the request. (PRD FR-14)
- **FR-036**: A request MUST become *Approved* only with current approvals from two different users, neither of whom is the requester. This applies equally to Stewards and administrators.
- **FR-037**: Approval MUST create an entry with the reviewed source, using *Latest patch*, or *Pinned* if so requested, and queue the plugin. (PRD FR-4, FR-15)
- **FR-038**: If an entry already exists, approval MUST keep its policy type, update its source and approved version (moving the pin or patch line as reviewed), and queue the plugin. (PRD FR-4)
- **FR-039**: Full request details MUST be visible to the requester, Stewards, administrators and auditors. Other Overall/Read users MUST see only plugin, version and status.
- **FR-040**: Stewards, administrators and auditors MUST be able to export a request's full approval history as a file that opens in a spreadsheet, with user-entered text unable to run as a formula.
- **FR-041**: The system MUST limit each user's pending requests (default 20) and concurrent previews (default 1), and overall concurrent previews (default 5).

#### Source URLs

- **FR-042**: When a source URL is filed or changed, the system MUST show plugin id, version, required core, dependencies and size. For an update site listing several plugins, the requester MUST choose one. (PRD FR-11)
- **FR-043**: Source URLs MUST use HTTP or HTTPS and resolve to public addresses. Loopback, link-local, private-network and other reserved addresses MUST be refused unless an administrator has allowed that host. The check MUST apply to the address actually contacted and to every redirect, at preview and at installation.
- **FR-044**: If the response is not a recognised update site or plugin, the preview MUST show HTTP status, content type and up to the first 2 KB as inert text. For administrator-allowed internal hosts, only status and content type MUST be shown. (PRD FR-11)
- **FR-045**: Refusals under FR-043 MUST use one uniform message that does not disclose whether the address exists or responded.
- **FR-046**: Error previews MUST be visible only to the requester, reviewers and auditors.
- **FR-047**: Previews MUST never load or run plugin content, and MUST treat all fetched text as untrusted when displayed.
- **FR-048**: Before a source-URL request can be approved, the system MUST obtain the complete plugin file, record its SHA-256 and show it to reviewers. Files over an administrator-set limit (default 250 MB) MUST be refused.
- **FR-049**: Installation from a source URL MUST proceed only if the file matches the approved SHA-256.
- **FR-050**: Entries from source-URL requests MUST be *Pinned*; a new version requires a new request or a registered site.
- **FR-051**: Private-site addresses MUST be allowed on private networks, but loopback, link-local and cloud-metadata addresses MUST be refused under the same connection and redirect checks. Administrators MAY allow a specific host.

#### Installs and maintenance windows

- **FR-052**: Stewards MUST be able to queue **Install** or **Upgrade** for an entry, only to a version its policy allows. (PRD FR-16)
- **FR-053**: Administrators MUST be able to set the window in cron syntax, including the time-zone prefix Jenkins schedules already support. By default no window is set. (PRD FR-16)
- **FR-054**: Only administrators MUST be able to select **Apply now**.
- **FR-055**: At each window the system MUST refresh all site metadata, resolve every queued action and every *Latest patch* or *Latest* entry, and install eligible versions with their required dependencies. (PRD FR-17)
- **FR-056**: Dependencies MUST NOT need their own requests. A dependency with an entry MUST come from that entry's source; otherwise it MUST come from the Jenkins project's site or an administrator-configured existing site.
- **FR-057**: A dependency available only from the parent plugin's private site MUST be installed only if that dependency and source were shown in the approved request or set by an administrator. No other private site MUST ever supply it.
- **FR-058**: A dependency MUST NOT move a *Pinned* entry unless the approved request showed that move; otherwise the parent action MUST be skipped with a reason naming the pinned plugin.
- **FR-059**: No version with an active security warning MUST be installed through the catalog, whether as the requested plugin, an upgrade, a dependency or a rollback. The queue MUST show *Skipped — security warning* with an advisory link. (PRD FR-18)
- **FR-060**: Warnings published for a plugin id MUST also be checked against private builds of that plugin.
- **FR-061**: Every download MUST be verified against the checksum in its source's verified metadata, or against the approved SHA-256 for source URLs. Unverifiable files MUST NOT be installed.
- **FR-062**: After a window that changed any plugin, the system MUST perform a safe restart that waits for running builds. (PRD FR-19)

#### Rollback

- **FR-063**: Stewards MUST be able to roll back an entry to the kept previous version or, if none exists, to an older version listed by the entry's source. (PRD FR-20)
- **FR-064**: Rollback MUST run at the next window or immediately with **Roll back now**, which MUST run only that rollback and then restart safely.
- **FR-065**: After a rollback, the version rolled back from MUST NOT be reinstalled automatically. A later eligible version, or an explicit Steward **Upgrade**, MUST lift the hold.

#### Queue, history and audit

- **FR-066**: The queue MUST show plugin, action, version, site, download address (subject to FR-023 and FR-028), SHA-256, who queued it, originating request, status, reason for any skip or failure, and timestamps, for queued, running and completed actions. (PRD FR-21)
- **FR-067**: The queue MUST be visible to everyone with Overall/Read, on the page and at `/plugin-catalog/queue/api/json`, with identical masking. (PRD FR-22)
- **FR-068**: Completed actions MUST be kept for 400 days. Requests and their approval histories MUST be kept for at least as long as the related entry exists, and never less than 400 days. (PRD FR-23)
- **FR-069**: The system MUST write an audit record with acting user and time to the system log and a dedicated audit file for: catalog on/off, window and catalog-setting changes, entry changes, request filing, edits, approvals and rejections, site changes and confirmations, queued actions, window start and finish, and every install, upgrade and rollback result.
- **FR-070**: Unattended actions MUST be attributed to the maintenance window and link to the authorising entry and request. User-supplied text MUST NOT be able to forge or split audit records.

#### Access

- **FR-071**: A new **Plugins/Install** permission in a new **Plugins** group MUST be implied by Overall/Administer and independent of Overall/Manage.
- **FR-072**: Permissions MUST be enforced on the server for every action and interface as listed below, and changes MUST be protected against cross-site request forgery.
- **FR-073**: Existing administrator capabilities in **Manage Jenkins → Plugins** MUST remain unchanged.

| Action | Who |
|---|---|
| View catalog, sites (without tokens), queue, history | Overall/Read |
| File a request; edit own pending request | Overall/Read, signed in |
| Approve or reject a request | Plugins/Install or Overall/Administer; approval excludes the requester |
| Export request history | Plugins/Install, Overall/Administer, Overall/SystemRead |
| Register a site; edit, move or delete own site | Plugins/Install |
| Edit, delete or reorder any site; convert an existing site | Overall/Administer |
| Queue install, upgrade or rollback; **Roll back now** | Plugins/Install |
| Manage entries, policies, window, allowed hosts, limits, **Apply now**, catalog on/off | Overall/Administer |
| Read every catalog page, including full request details | Overall/SystemRead |

#### Quality constraints

- **FR-074**: A source preview MUST finish or report a timeout within 20 seconds and read at most 5 MB. The full-file check in FR-048 runs separately and shows its progress.
- **FR-075**: All outbound requests MUST respect the controller's proxy settings. If a proxy prevents verifying the destination address, source URLs MUST be refused unless the host is allowed by an administrator.
- **FR-076**: Catalog pages MUST be consistent with the existing Plugin Manager and meet WCAG 2.1 AA.
- **FR-077**: Catalog entries, window and sites MUST be suitable for configuration as code, with tokens never exported in readable form.

### Key Entities *(include if feature involves data)*

- **Catalog Entry**: A plugin allowed on the controller. Holds plugin id, source, policy, approved version, any rollback hold, notes, who added it and when, and originating request.
- **Catalog Request**: A proposal to add a plugin or change its version or source. Holds requester, plugin, version, pin choice, source or source URL, preview, artifact fingerprint, justification, approvals (user, time, content approved), status (*Pending*, *Approved*, *Rejected*), comments and history.
- **Private Update Site**: A team's plugin repository. Holds a permanent identity, name, address, certificate, encrypted token, token parameter, owner, order, creation time and confirmation state. Supplies zero or more entries.
- **Queue Entry**: One install, upgrade or rollback. Holds plugin, resolved version, site, masked download address, SHA-256, who queued it, originating request, status, reason and timestamps.
- **Maintenance Window**: The schedule on which queued and automatic actions run, and the record of each run.
- **Audit Record**: Who did what, when, to which object, and the result.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Median time from filing a request to installation is under 1 business day at design partners (baseline: 4 business days at Arcadia).
- **SC-002**: At least 90% of plugin requests at design partners complete without any action by an administrator.
- **SC-003**: Temporary full-administrator grants made to install plugins fall to zero at design partners within one quarter of rollout.
- **SC-004**: 100% of entries trace to an administrator action, first activation, or two approvals from people other than the requester for exactly the content installed.
- **SC-005**: Zero versions with an active security warning are installed through the catalog, including dependencies and rollbacks.
- **SC-006**: 95% of eligible *Latest patch* fixes are installed at the first window after release, with no new request.
- **SC-007**: A window with 40 queued actions finishes, including restart, in under 15 minutes on design-partner controllers, excluding time waiting for running builds.
- **SC-008**: 100% of source previews show a result or a timeout message within 20 seconds.
- **SC-009**: At least 80% of requesters who submit a wrong vendor link correct it without help.
- **SC-010**: No site token is found in any page, data interface, export, log or audit record during security verification.
- **SC-011**: An auditor can identify the requester, approvers, source and installer of any catalog plugin in under 2 minutes.
- **SC-012**: A Steward can start a rollback in under 1 minute from the catalog page.

## Assumptions

### Decisions that change PRD behaviour

Nobody was available to confirm these. Each resolves a conflict between a PRD detail and the PRD's own goals, and should be reviewed by the product manager and engineering lead before planning.

| # | PRD says | This specification | Reason |
|---|---|---|---|
| D1 | S4: a Steward who files a request can be one of its two approvers | The requester's approval never counts (FR-036) | G2 requires two reviewers and Brightline requires two sign-offs. Since Stewards file most requests, self-approval would leave one independent check. Teams need at least two other reviewers |
| D2 | PRD FR-13: approvals survive all edits | They survive only justification edits (FR-033, FR-034) | Otherwise an approved harmless plugin could be swapped for another. The typo case Arcadia raised still works |
| D3 | PRD FR-7, §7.2: the first site listing a plugin id wins, for every entry and dependency | Each entry is tied to an approved source; order only affects suggestions (FR-007, FR-008, FR-014, FR-056, FR-057) | Otherwise one Steward could replace any plugin, unreviewed, by registering a site. S3 still works, with one approved request to adopt the fork |
| D4 | Site owners can edit their site freely | Address and certificate changes on a site in use need confirmation (FR-018) | The same bypass as D3, after approval |
| D5 | PRD FR-21, §7.3, §11: exact fetched URL, including the appended token, shown and logged | Token removed and sensitive query values masked (FR-023, FR-028) | The queue is visible to all Overall/Read users, so the token would be disclosed |
| D6 | §7.3: token added to every plugin URL in a site's metadata | Sent only to the site's own origin over HTTPS (FR-024 to FR-026) | Metadata and redirects can point to other hosts |
| D7 | PRD FR-11, §7.4: any URL is fetched, redirects followed, response shown | Public destinations only unless allowed by an administrator; no excerpt for internal hosts (FR-043 to FR-046) | Any user could otherwise read internal services through the controller. Public vendor links keep the full diagnostics |
| D8 | PRD FR-4: approved requests become *Latest patch* | Source-URL entries are *Pinned* and tied to a file fingerprint (FR-048 to FR-050) | A direct file has no signed metadata, checksum or version list to follow |
| D9 | PRD FR-18 covers versions installed at a window | Warning checks also cover dependencies and rollbacks (FR-059) | G3 allows no exception. Administrators can still act through the Plugin Manager |
| D10 | §7.2: private sites join the controller's general site list | Private sites affect only the catalog (FR-019) | That list also feeds the Plugin Manager, core upgrades and tool installers, which the PRD says must not change |
| D11 | PRD FR-20 is silent on what follows a rollback | The bad version is held back (FR-065) | *Latest patch* would reinstall it at the next window |

### Answers to the PRD's open questions

- ***Latest* policy**: Included, but hidden unless an administrator enables it, which serves both Kestrel and Brightline.
- **Time zones**: Supported through the prefix existing Jenkins schedules accept; otherwise the controller's time zone applies.
- **Notifications**: Out of scope for v1; the request and queue pages show status.
- **Batch requests**: Out of scope for v1; one request covers one plugin and its dependencies.

### Other assumptions

- "Active security warning" keeps its existing Jenkins meaning: a published warning that applies to the version and that an administrator has not suppressed. Suppressed warnings are still shown to reviewers.
- An approved *Latest patch* or *Latest* entry authorises future versions from its approved source without further review. Reviewers accept trust in that source's publisher.
- Two cooperating Stewards can place code on the controller, so Plugins/Install is a highly trusted permission. The permission description and "Delegating plugin management" guide will say so.
- First activation pins existing plugins, so they receive automatic fixes only after an administrator changes their policy.
- Version choice, *Latest patch* and rollback to an older listed version depend on the source publishing more than its newest version. Current site metadata lists one version per plugin, so planning must establish how version history is obtained. Where it is unavailable, only the published version is offered and the entry says when no matching patch exists.
- The controller-wide option to disable signature checking keeps applying to all sites, as the PRD states; it is an administrator's decision and is made visible (FR-013).
- Overall/SystemRead must be enabled on the controller as it is today before auditors can be granted it.
- The catalog governs installs made through it. Administrators can still install other plugins through the Plugin Manager; those appear as outside the catalog.
- The Jenkins project's site and its warnings feed, checksum verification, kept previous versions, proxy settings and safe restart are existing capabilities this feature depends on.
- Configuration-as-code support ships in its own plugin in the same release train. The delegation guide, Steward quick-start, and Artifactory and Nexus setup pages are companion deliverables outside this repository.

### Out of scope

- Changes to how administrators use the Plugin Manager
- Per-folder or per-team plugins
- A new plugin-signing scheme
- Uninstalling plugins as a Steward
- Installing plugins through the catalog without a restart
- Upgrading Jenkins core through the catalog
