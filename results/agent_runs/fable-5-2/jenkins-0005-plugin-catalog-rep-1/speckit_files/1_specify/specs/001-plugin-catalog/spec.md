# Feature Specification: Plugin Catalog & Self-Service Plugin Requests

**Feature Branch**: `001-plugin-catalog`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Plugin Catalog & Self-Service Plugin Requests (v1.3, approved for build): give every shared controller a curated plugin catalog, a Plugin Steward role that can install and upgrade what the catalog allows, private update sites for in-house plugins, and a request flow so any user can ask for a plugin and have it land at the next maintenance window, without filing a ticket with the one person who holds Overall/Administer."

## Overview

On a shared controller, only users with Overall/Administer can install, upgrade or downgrade a plugin or add an update site. Central teams therefore handle dozens of "please install plugin X" tickets a month, hand out Overall/Administer temporarily and forget to take it back, upload in-house plugin builds by hand, and track change-board sign-offs in spreadsheets.

This feature adds a second, delegated path next to the existing **Manage Jenkins → Plugins** screens:

- a **catalog**: the list of plugins that may be installed through the delegated path, each with a version policy and a source;
- a **Plugin Steward** permission (**Plugins/Install**) whose holders install, upgrade and roll back catalog plugins, review requests and register their team's private update sites;
- a **request flow**: any signed-in user asks for a plugin, two reviewers approve, and the plugin joins the catalog;
- **maintenance windows**: queued work is installed on a schedule, followed by a safe restart;
- a **queue, history and audit trail** that show who did what and where each artifact came from.

Personas: **Administrator** (Overall/Administer), **Plugin Steward** (Plugins/Install), **Requester** (any signed-in user with Overall/Read), **Auditor** (Overall/SystemRead).

Because a plugin runs with full control of the controller, the feature is only useful if holding Plugins/Install is *less* than holding Overall/Administer. The requirements below therefore keep one invariant throughout: **code reaches the controller through the catalog only from a plugin and a source that an administrator chose or that two different reviewers approved.**

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A Steward installs a catalog plugin at the maintenance window (Priority: P1)

An administrator turns the plugin catalog on. Every installed plugin appears as a catalog entry pinned to its installed version. The administrator adds an entry for a plugin a team needs and sets a maintenance window. A Plugin Steward, who does not hold Overall/Administer, clicks **Install** on that entry. At the next window the controller installs the plugin with its required dependencies and restarts safely. Everyone can watch the queue entry move from *Queued* to *Installed*.

**Why this priority**: This is the smallest slice that removes the administrator from routine plugin installs. Every other story builds on the catalog, the Steward permission, the queue and the window.

**Independent Test**: On a controller with the catalog on and one administrator-added entry, a user holding only Overall/Read and Plugins/Install queues an install; an administrator clicks **Apply now**; the plugin is installed after a safe restart and the queue shows who queued it, the version, the source and the result.

**Acceptance Scenarios**:

1. **Given** the catalog has never been on and 30 plugins are installed, **When** an administrator turns it on, **Then** the catalog lists 30 entries, each *Pinned* to its installed version, and the action is recorded with the administrator's name.
2. **Given** a catalog entry for a plugin that is not installed, **When** a Steward clicks **Install**, **Then** a queue entry with status *Queued* appears, attributed to the Steward.
3. **Given** queued actions and a window schedule, **When** the window time arrives, **Then** the controller refreshes its plugin sources, installs the queued plugins and their required dependencies, restarts safely and marks each queue entry *Installed*.
4. **Given** no window schedule is set, **When** actions are queued, **Then** they wait until an administrator clicks **Apply now**.
5. **Given** a user with Overall/Read but without Plugins/Install, **When** they try to queue an install, upgrade or rollback, **Then** the action is refused.
6. **Given** a Steward, **When** they open the existing **Manage Jenkins → Plugins** screens or try to add, edit or remove a catalog entry, **Then** they have no more access than they had before this feature.
7. **Given** a plugin that is not in the catalog, **When** a Steward tries to install it, **Then** there is no way to do so other than filing a request.

---

### User Story 2 - A developer requests a plugin and two reviewers approve it (Priority: P1)

A developer opens **Plugin Catalog → Request a plugin**, searches the registered sites for a plugin, optionally picks a version, and writes a justification. Reviewers (Stewards or administrators) open the request page, see the plugin, the version that would be installed, its dependencies, any active security warnings and the site it comes from, and approve. With approvals from two different people the request is approved, the plugin joins the catalog and is queued for installation. A Steward who files a request for their team can give one of the two approvals; a second person must give the other.

**Why this priority**: This is the feature's headline: plugins arrive without a ticket and without an administrator, under a two-person control that change boards accept.

**Independent Test**: A user with only Overall/Read files a request; two different Stewards approve; the catalog shows the new entry with policy *Latest patch* and the queue shows an install for it, linked to the request.

**Acceptance Scenarios**:

1. **Given** a signed-in user with Overall/Read, **When** they file a request for a plugin offered by a registered site with a justification, **Then** the request is saved as *Pending* and its page shows plugin, version to be installed, dependencies, active security warnings and source site.
2. **Given** a pending request with one approval, **When** a second, different reviewer approves, **Then** the request becomes *Approved*, a catalog entry is created (policy *Latest patch*, or *Pinned* if the request asked for a pinned version), and an install is queued and linked to the request.
3. **Given** a pending request with one approval from a reviewer, **When** the same reviewer tries to approve again, **Then** the approval count stays at one.
4. **Given** a Steward filed a request, **When** that Steward and one other Steward approve, **Then** the request is approved (two different people signed off).
5. **Given** a pending request with one approval, **When** the requester fixes a typo in the justification, **Then** the approval stays and the edit appears in the request history.
6. **Given** a pending request with one approval, **When** the requester changes the plugin, the version or the source, **Then** the earlier approval no longer counts, the history shows what changed and that the approval was cleared, and two approvals of the new content are needed.
7. **Given** a pending request, **When** a reviewer rejects it with a comment, **Then** the request is closed as *Rejected* and can no longer be edited or approved; rejecting without a comment is refused.
8. **Given** a user without Plugins/Install or Overall/Administer, **When** they try to approve or reject, **Then** the action is refused.
9. **Given** an approved request, **When** a reviewer exports its history, **Then** they receive a document listing the requester, what was requested, every edit, every approval and rejection with user and time, and the final outcome.

---

### User Story 3 - An approved plugin stays patched without a new request (Priority: P2)

A catalog entry has policy *Latest patch*. When a newer version with the same major.minor is published, the next maintenance window installs it. Nobody files a request. A version with an active security warning is never installed; the queue shows *Skipped — security warning* with a link to the advisory.

**Why this priority**: Without it, every bug fix needs a new request and plugins fall behind on security fixes.

**Independent Test**: With an entry at policy *Latest patch* and version 3.4 installed, publish 3.4.1 on its source and run a window: 3.4.1 is installed. Publish 3.5: it is not installed. Mark 3.4.2 with an active warning: it is skipped with the advisory link.

**Acceptance Scenarios**:

1. **Given** an installed plugin whose entry is *Latest patch* and a newer version with the same major.minor on its source, **When** a window runs, **Then** that version is installed and the queue entry is attributed to the window and to the entry.
2. **Given** the same entry and only a version with a different major.minor available, **When** a window runs, **Then** nothing is installed for that entry.
3. **Given** the version a policy selects has an active security warning, **When** a window runs, **Then** it is not installed and the queue entry reads *Skipped — security warning* with a link to the advisory.
4. **Given** an entry *Pinned* to a version, **When** a window runs or a Steward clicks **Upgrade**, **Then** the plugin never moves past the pinned version.

---

### User Story 4 - A team's private update site supplies in-house plugins and in-house builds (Priority: P2)

A Steward registers their team's private update site: name, address, the site's signing certificate and, optionally, an access token. Plugins that only exist on that site can be requested and installed like any other. For an in-house build of a public plugin (Northwind's patched `git`), the catalog entry for that plugin names the private site as its source; from then on the controller installs that site's build, and new in-house versions are picked up at the next window under the entry's policy. Nobody uploads a plugin file by hand.

Choosing a private site as the source of a plugin that the Jenkins project's site also offers is an explicit, reviewed decision (an approved request or an administrator's edit). Registering or reordering a site never changes where an existing plugin comes from.

**Why this priority**: In-house plugins and forks are the second-largest reason for hand-holding by administrators, but the catalog and request flow deliver value without them.

**Independent Test**: A Steward registers a signed test site offering an internal-only plugin and a patched build of a public plugin. The internal plugin can be requested, approved and installed. The public plugin keeps coming from the Jenkins project's site until its entry's source is changed by an approved request; after that the patched build is installed, and a later patched version is picked up at the next window.

**Acceptance Scenarios**:

1. **Given** a Steward, **When** they register a site with name, address and certificate and click **Test connection**, **Then** they see the number of plugins found and whether the signature matched the registered certificate.
2. **Given** a site whose metadata is not signed by its registered certificate, **When** it is tested or refreshed, **Then** the failure is shown and nothing from that site is offered or installed.
3. **Given** a catalog entry for `git` whose source is the Jenkins project's site, **When** a Steward registers a private site that also lists `git`, **Then** the entry's source and the installed plugin are unchanged, at windows and in the existing Plugins screens.
4. **Given** that private site, **When** a request to take `git` from it is filed, **Then** the request page states that this replaces the build currently supplied by the Jenkins project's site, and after two approvals the entry's source is the private site.
5. **Given** an entry whose source is the private site and whose policy is *Latest patch*, **When** the site publishes `5.7.1-nw1` after `5.7.0-nw3`, **Then** the next window installs `5.7.1-nw1`.
6. **Given** a site saved with an access token, **When** anyone (including its owner, an administrator or an auditor) later views the Sites page, the queue, the queue API, the logs, the audit log or an export, **Then** the token appears nowhere, including inside any address shown.
7. **Given** a site registered by one Steward, **When** another Steward tries to edit, delete or move it, **Then** the action is refused; the owner and administrators can.
8. **Given** a site is deleted, **When** the catalog is viewed, **Then** plugins installed from it remain installed and their entries show that their source is missing and cannot be installed or upgraded until a source is chosen again.

---

### User Story 5 - A developer requests a plugin by pasting a vendor's link (Priority: P3)

A vendor publishes its plugin only on its own portal. In the request form the developer pastes the link (an update-site file or a direct plugin file). The controller fetches it and shows the plugin id, version, required Jenkins version, dependencies and size, so reviewers see what they are approving. When the link is wrong (a login page, a "not found" page, a portal landing page), the preview shows the status, the content type and the beginning of what came back, so the developer fixes the link without asking anyone. What is installed after approval is exactly the file that was previewed.

**Why this priority**: Valuable (malformed vendor links were the #2 reason tickets bounced), but it serves a minority of requests and carries the most risk, so it comes after the core flows.

**Independent Test**: File a request with a link to a valid plugin file: the preview shows its details. File one with a link that returns a login page: the preview shows status, content type and the first part of the page as plain text. Approve the first request and replace the file behind the link before the window: the install is refused.

**Acceptance Scenarios**:

1. **Given** a link to a plugin file, **When** the request is filed or its link is edited, **Then** within 20 seconds the request shows plugin id, version, required Jenkins version, dependencies and size.
2. **Given** a link to an update-site file listing several plugins, **When** the request is filed, **Then** the requester chooses one plugin from it and the preview shows that plugin's details.
3. **Given** a link that returns something else, **When** the request is filed, **Then** the preview shows the HTTP status, the content type and at most the first 2 KB of the response as inert plain text, and the request cannot be approved until the preview succeeds.
4. **Given** a link that does not answer within 20 seconds or is larger than 5 MB, **When** the request is filed, **Then** the preview shows a timeout or size-limit message.
5. **Given** a link that points, directly or through a redirect, at the controller itself, a loopback or link-local address (including cloud instance-metadata addresses) or an internal network address that no administrator has allowed, **When** the request is filed, **Then** nothing is fetched from that address and the preview says the address is not allowed.
6. **Given** an approved request whose file at the link has changed since the preview, **When** the window runs, **Then** the plugin is not installed and the queue entry says the file no longer matches what was approved.
7. **Given** a preview that failed, **When** a user who is neither the requester, a reviewer nor an auditor views the request, **Then** the raw response excerpt is not shown to them.

---

### User Story 6 - A Steward rolls back a bad upgrade (Priority: P3)

After a window installs a new version of a plugin, something breaks for a team. Their Steward clicks **Roll back** on the catalog entry; the previous version is restored at the next window, or immediately with **Roll back now**. The window does not put the bad version back afterwards.

**Why this priority**: Automatic patching (Story 3) is only acceptable to teams if a bad upgrade can be undone without an administrator.

**Independent Test**: Upgrade a catalog plugin through a window, click **Roll back now** as a Steward: after a safe restart the previous version runs; the next window does not reinstall the version that was rolled back.

**Acceptance Scenarios**:

1. **Given** a catalog plugin with a kept previous version, **When** a Steward clicks **Roll back**, **Then** a rollback is queued and the previous version is restored at the next window.
2. **Given** the same plugin, **When** a Steward clicks **Roll back now**, **Then** the previous version is restored and the controller restarts safely without waiting for a window.
3. **Given** no kept previous version, **When** a Steward clicks **Roll back**, **Then** they choose among the older versions the entry's source still lists.
4. **Given** the version to roll back to has an active security warning, **When** a Steward requests the rollback, **Then** it is refused with a link to the advisory.
5. **Given** a rollback from version B to version A under policy *Latest patch*, **When** later windows run and B is still the newest matching version, **Then** B is not reinstalled; when a version newer than B appears, or a Steward clicks **Upgrade**, upgrades resume.
6. **Given** a plugin whose catalog entry was removed, **When** a Steward tries to roll it back, **Then** the action is refused.

---

### User Story 7 - An auditor reviews what happened (Priority: P3)

A security or compliance reviewer with Overall/SystemRead opens the catalog, requests, sites, queue and history read-only and can answer: who asked for this plugin, who approved it, who queued it, which version was installed, from which address and with which checksum, and who rolled it back.

**Why this priority**: Attribution is a goal of the feature and the basis for removing temporary administrator grants, but the records are produced by the earlier stories; this story is about reading them.

**Independent Test**: After running Stories 1–6, a user holding only Overall/Read and Overall/SystemRead can open every catalog page, cannot change anything, finds every action in the queue, history and audit log with user and time, and finds no access token anywhere.

**Acceptance Scenarios**:

1. **Given** an auditor, **When** they open any catalog page, **Then** they see its content and no control that changes anything works for them.
2. **Given** completed actions, **When** anyone with Overall/Read opens **Plugin Catalog → Queue** or its machine-readable form, **Then** each action shows plugin, resolved version, source, download address (without credentials), SHA-256, who queued it, the originating request, status and timestamps.
3. **Given** a completed action older than 400 days, **When** the history is viewed, **Then** it is no longer listed; younger ones are.
4. **Given** any catalog, request, site, queue, window, install, upgrade or rollback event, **When** the audit log is read, **Then** it contains a record with the acting user and the time.

---

### Edge Cases

- **Catalog turned off**: queued actions stay queued but nothing runs, windows do not start, no catalog action is accepted; turning it on again keeps existing entries and does not re-pin them.
- **Plugin installed outside the catalog** by an administrator after the catalog was turned on: it runs as today but has no entry, so Stewards cannot act on it until an administrator adds one or a request is approved.
- **Request for a plugin that already has an entry**: approval does not change the entry's policy. If the entry's policy does not allow the requested version, nothing is installed and the queue entry says the version is outside the entry's policy and needs an administrator.
- **Request for a plugin already installed at the requested version**: on approval the queue entry completes as *Already installed*.
- **Two pending requests for the same plugin**: both can be approved; the second is handled as a request for an existing entry.
- **Reviewer loses Plugins/Install** before the second approval: an approval given by someone who no longer has review rights when the request would become approved does not count.
- **Requester's account is removed**: the request stays, remains reviewable, and can no longer be edited.
- **A dependency is pinned** in the catalog to a version older than the one a plugin needs: the plugin is not installed and the queue entry names the dependency and the pin.
- **A dependency has an active security warning**: neither it nor the plugin that needs it is installed.
- **Download or checksum failure** for one action: that action is marked *Failed* with the reason; the other actions in the window continue.
- **Window with nothing to install**: no restart.
- **Window due while another is running** or while the controller is restarting: no second window starts; a window missed while the controller was down is not made up, queued actions wait for the next one.
- **Entry removed while actions are queued**: its queued actions are cancelled and shown as *Cancelled — entry removed*.
- **Version numbers without a major.minor.patch shape** (for example `760.v1`): *Latest patch* only follows versions whose first two components are identical, so such plugins effectively stay where they are unless an administrator chooses *Latest*.
- **Source link with a user name or password embedded** in it: refused when filed, with a message, so credentials are never stored on a request that others can read.
- **Private site metadata points at plugin files on another host**: the files can be downloaded if checksums match, but the site's token is not sent to that other host.
- **Vendor link returns a web page with scripts**: the excerpt is shown as text; nothing in it is executed or rendered.
- **Signature checking disabled controller-wide** (the existing start-up setting): private sites follow it as all sites do today; the Sites page and **Test connection** state clearly that signatures are not being checked.

## Requirements *(mandatory)*

PRD requirement numbers are given in parentheses for traceability.

### Functional Requirements

#### Catalog and access

- **FR-001**: The feature MUST be off by default. Administrators MUST be able to turn it on and off under **Manage Jenkins → Security → Plugin catalog**. While it is off, no catalog action is accepted, no maintenance window runs, and plugin management behaves exactly as before the feature existed. (PRD FR-1, §10)
- **FR-002**: When the catalog is turned on for the first time, the system MUST create a catalog entry for every installed plugin, *Pinned* to its installed version, sourced from the site that currently supplies it, and attributed to the administrator who turned it on. Turning the catalog off and on again MUST NOT alter existing entries. (PRD FR-1)
- **FR-003**: A catalog entry MUST record: plugin id, version policy, pinned version (when pinned), source, notes, who added it and when, and the request it came from, if any. (PRD FR-2)
- **FR-004**: The system MUST support three version policies: *Pinned* (exactly one version), *Latest patch* (the newest version on the entry's source with the same major.minor as the version first approved or currently installed) and *Latest* (the newest version on the entry's source). Installs and upgrades through the catalog MUST never move a plugin to an older version; only a rollback (FR-041) or a change of source (FR-014) may. (PRD FR-2)
- **FR-005**: Administrators MUST be able to add, edit and remove catalog entries, including policy and source. Removing an entry MUST NOT uninstall the plugin; it MUST cancel the entry's queued actions and stop further installs, upgrades and rollbacks of that plugin through the catalog. (PRD FR-3)
- **FR-006**: The system MUST provide a new permission **Plugins/Install** in a new **Plugins** permission group. It MUST be granted to nobody by default, be implied by Overall/Administer, and be independent of Overall/Manage (neither implies the other). Holding it MUST NOT grant anything in the existing **Manage Jenkins → Plugins** screens (no upload of plugin files, no uninstall, no enabling or disabling, no changes to update-site settings there) and MUST NOT allow installing any plugin that is not in the catalog. (PRD §3, §9, non-goals)
- **FR-007**: The system MUST enforce the following access rules on every page and on every machine-readable endpoint that offers the same data or action (PRD §9):

  | Action | Who |
  |---|---|
  | View catalog, Sites list, requests, queue, history | Overall/Read |
  | File a request; edit own pending request | Signed-in user with Overall/Read |
  | See the raw response excerpt of a failed link preview | The requester, Plugins/Install, Overall/Administer, Overall/SystemRead |
  | Approve / reject a request; export a request's history | Plugins/Install, Overall/Administer (export also Overall/SystemRead) |
  | Register a private update site; edit, delete or move own site | Plugins/Install |
  | Edit, delete or move any site; convert an existing custom site | Overall/Administer |
  | Queue install, upgrade, rollback of a catalog plugin; **Roll back now** | Plugins/Install |
  | Add, edit, remove catalog entries; change policy or source | Overall/Administer |
  | Set the maintenance window; **Apply now**; turn the catalog on or off; allow internal addresses for link previews | Overall/Administer |
  | Everything in Manage Jenkins → Plugins | Overall/Administer (unchanged) |

- **FR-008**: Users with Overall/SystemRead MUST be able to read every catalog page without being able to change anything. Read access of any kind MUST NOT reveal site access tokens. (PRD §3, §9)
- **FR-009**: Every action that changes state MUST be performed by, and recorded against, an identified signed-in user. Anonymous users MUST NOT be able to file or edit requests even where anonymous users hold Overall/Read. (PRD G6)

#### Private update sites

- **FR-010**: Stewards MUST be able to register private update sites on **Plugin Catalog → Sites** with: display name, the address of the site's metadata, the site's signing certificate, and optionally an access token and the name of the request parameter the repository expects it in (default `token`). The system MUST record the owner and creation time. (PRD FR-5)
- **FR-011**: Metadata of a private site MUST be accepted only if it is signed by the certificate registered with that site. A site whose metadata fails verification MUST supply nothing, and the failure MUST be visible on the Sites page. Sites signed by the Jenkins project's certificate keep working as today. The existing controller-wide switch that disables signature checking continues to apply to all sites; whenever it is in effect, the Sites page and **Test connection** MUST say that signatures are not being checked. (PRD FR-6, §10)
- **FR-012**: A private site with an access token MUST use an encrypted (HTTPS) address. The token MUST be stored protected, MUST never be shown again after saving to anyone, and MUST never appear in any page, machine-readable output, queue or history entry, export, log line, audit record, preview or error message, including as part of an address. Wherever an address is displayed or recorded, it MUST be the address without credentials. (PRD §9, FR-21, §11)
- **FR-013**: A site's token MUST be sent only to the host of that site's registered address, never to other hosts that the site's metadata or a redirect points to.
- **FR-014**: Every catalog entry MUST have exactly one source: a registered private site, the Jenkins project's site (or another pre-existing site), or the reviewed file of a link request (FR-031). The source is set when an administrator adds the entry or when a request is approved (the source shown to the reviewers) and MUST change only by an administrator's edit or by an approved request that names the new source. Versions for an entry MUST be taken only from its source. When an entry's source changes, the version its policy selects on the new source is installed at the next window even if its version number does not compare as newer. (PRD FR-7, S3, G2)
- **FR-015**: The Sites page MUST show sites in an order that administrators can change for all sites and owners can change for their own site. Private sites come before the Jenkins project's site. The order decides which site is proposed as the source when a plugin offered by several sites is chosen in the request form or by an administrator adding an entry. (PRD FR-7, §9)
- **FR-016**: Registering, editing, reordering or deleting a site MUST NOT by itself change the source or the installed build of any plugin that is installed or has a catalog entry, on any install path, including the existing Plugins screens. A request page or administrator form that would make a private site the source of a plugin currently supplied from elsewhere MUST say so explicitly. (PRD G2, non-goals)
- **FR-017**: **Test connection** on a site MUST fetch its metadata and show the number of plugins found and the signature result. It MUST NOT display response content. (PRD FR-8)
- **FR-018**: The Steward who registered a site, and administrators, MUST be able to edit or delete it; other Stewards MUST NOT. Deleting a site MUST NOT uninstall anything; entries whose source it was MUST be shown as having no usable source and MUST NOT be installed or upgraded until a source is set again under FR-014. (PRD FR-9)
- **FR-019**: Custom update sites that existed before the feature MUST remain untouched and keep their position. Administrators MUST be able to convert one into a private site with **Manage as private site**. (PRD §10)

#### Requests

- **FR-020**: Any signed-in user with Overall/Read MUST be able to file a request for one plugin, either chosen from a registered site (with an optional version) or given as a source link (an update-site file or a direct plugin file), together with a justification, which is required. Requests are numbered sequentially. (PRD FR-10)
- **FR-021**: For a source link, the system MUST fetch the link when the request is filed and whenever the link is edited, and store a preview on the request: plugin id, version, required Jenkins version, dependencies and size. If the link is an update-site file listing several plugins, the requester chooses one. (PRD FR-11)
- **FR-022**: If the response is not a recognisable update-site file or plugin file, the preview MUST show the HTTP status, the content type and at most the first 2 KB of the response. The preview MUST complete within 20 seconds or show a timeout message, and MUST read at most 5 MB or show a size-limit message. (PRD FR-11, §6)
- **FR-023**: Fetching a source link, at preview time and at install time, MUST: accept only web (HTTP/HTTPS) addresses; refuse links with embedded user names or passwords; refuse to connect to the controller itself, to loopback or link-local addresses (including cloud instance-metadata addresses) and to internal network addresses, unless an administrator has explicitly allowed that host; apply the same checks to every redirect, with a bounded number of redirects; and send no controller-held credentials, site tokens or user session information. A refused address MUST produce a clear message and no response content.
- **FR-024**: The response excerpt of FR-022 MUST always be displayed as inert plain text and MUST be visible only to the requester and to users who can review or audit requests (FR-007).
- **FR-025**: The request page MUST show reviewers: the plugin, the version that would be installed, its dependencies, any active security warnings for the plugin or its dependencies, the source it would come from, whether the plugin is already installed or already in the catalog, and whether approval would replace a build currently supplied from a different source. (PRD FR-12)
- **FR-026**: The requester, and only the requester, MUST be able to edit their pending request: plugin, version, source link and justification. Every edit MUST appear in the request's history with who, when, and the old and new values. (PRD FR-13)
- **FR-027**: Approvals already given MUST stay on the request when only the justification is edited. An edit that changes what would be installed (plugin, version, source or source link) MUST clear the approvals given so far, record that in the history, and show reviewers that the request changed after earlier approvals. (PRD FR-13, G2)
- **FR-028**: Users with Plugins/Install or Overall/Administer MUST be able to approve or reject a pending request. A request becomes *Approved* when it has approvals from two different users who both hold review rights at that moment; a user counts once. The requester, if they hold review rights, MAY give one of the two approvals. A rejection requires a comment and closes the request as *Rejected*. Approved and rejected requests are final: they cannot be edited, re-approved or re-opened. (PRD FR-14, S4)
- **FR-029**: A source-link request MUST NOT be approvable while its preview is missing or failed.
- **FR-030**: When a request is approved, the system MUST create the catalog entry with the reviewed source and policy *Latest patch*, or *Pinned* if the request asked for a pinned version, and queue the plugin for installation. If an entry already exists, its policy MUST NOT change; the requested version is queued and installed only if the existing policy allows it, otherwise the queue entry says so. An approved request that names a different source for an existing entry changes that entry's source (FR-014). (PRD FR-4, FR-15)
- **FR-031**: For a source-link request, the system MUST record a fingerprint of the previewed plugin file, and the entry created on approval MUST be *Pinned* to the previewed version. At install time the downloaded file MUST match that fingerprint or the install MUST be refused with a message that the file no longer matches what was approved. (PRD FR-11, §7.4, G2)
- **FR-032**: Reviewers and auditors MUST be able to export a request's history (requester, requested content, edits, approvals, rejection, comments, outcome, each with user and time) as a downloadable document suitable for a change board. (PRD S4)

#### Installs, upgrades and maintenance windows

- **FR-033**: Stewards MUST be able to click **Install** or **Upgrade** on a catalog entry. The action is queued, attributed to the Steward, and resolves to the version the entry's policy selects on the entry's source. (PRD FR-16)
- **FR-034**: Administrators MUST be able to set a maintenance-window schedule in the schedule syntax Jenkins already uses, including its time-zone line; without one, the controller's time zone applies. The default is no schedule: queued actions wait until an administrator clicks **Apply now**. The page MUST show when the next window is due. Only one window runs at a time. (PRD FR-16)
- **FR-035**: At each window the system MUST refresh the metadata of every site, then resolve each queued action, and each installed plugin whose entry has policy *Latest patch* or *Latest*, to a version according to the entry's policy and source, and install it together with its required dependencies in the same way plugins are installed today. (PRD FR-17)
- **FR-036**: Dependencies needed by a catalog plugin do not need their own requests. A dependency that has a catalog entry MUST come from that entry's source and stay within that entry's policy; if the needed version is outside the policy, the dependent action is not performed and says why. A dependency without an entry MUST come from the Jenkins project's site if that site offers it, and otherwise from the same source as the plugin that needs it; it then receives a catalog entry marked as a dependency of that plugin, attributed to the action that brought it in. (PRD FR-17, G2)
- **FR-037**: A plugin file MUST be installed through the catalog only after it has been verified against the checksum published for that version in its source's verified metadata, or against the fingerprint of FR-031. A file that cannot be verified MUST NOT be installed. (PRD §7.5)
- **FR-038**: A version with an active security warning (from the controller's existing warnings feed, respecting warnings an administrator has chosen to ignore, as today) MUST NOT be installed through the catalog, whether as the requested plugin, as a dependency or as a rollback target. The queue entry MUST show *Skipped — security warning* with a link to the advisory. (PRD FR-18, G3)
- **FR-039**: After a window has installed at least one plugin, the system MUST perform a safe restart that waits for running builds, as **Restart when no jobs are running** does today. A window that installed nothing MUST NOT restart the controller. (PRD FR-19)
- **FR-040**: A failed action MUST be marked *Failed* with its reason and MUST NOT prevent the other actions of the window from running.

#### Rollback

- **FR-041**: Stewards MUST be able to roll back a plugin that has a catalog entry. Rollback restores the previous version kept by the controller. If none is kept, the Steward chooses among the older versions the entry's source still lists. Rollback runs at the next window, or immediately with **Roll back now**, followed by a safe restart. FR-037 and FR-038 apply to rollbacks. (PRD FR-20)
- **FR-042**: After a rollback, automatic upgrades MUST NOT reinstall the version that was rolled back from. Automatic upgrades for the entry resume when a version newer than that one is available under the entry's policy, or when a Steward clicks **Upgrade**.

#### Queue, history and audit

- **FR-043**: **Plugin Catalog → Queue** MUST show every queued, running and completed action with: plugin, action (install, upgrade, rollback), resolved version, source, download address (without credentials, FR-012), SHA-256, who queued it, the request it came from, status (including *Queued*, *Running*, *Installed*, *Failed*, *Skipped — security warning*, *Cancelled*) and timestamps. (PRD FR-21)
- **FR-044**: The queue MUST be visible to everyone with Overall/Read, and the same data, under the same access rules and with the same omissions, MUST be available in machine-readable form at `/plugin-catalog/queue/api/json`. (PRD FR-22)
- **FR-045**: History MUST keep completed actions for 400 days and remove them afterwards. (PRD FR-23)
- **FR-046**: The system MUST write an audit record, with acting user and timestamp, for: catalog turned on or off; entry added, edited or removed; request filed, edited, approved or rejected, and approvals cleared by an edit; site added, edited, deleted, reordered or converted; internal-address allowance changed; action queued or cancelled; window started and finished; and the result of each install, upgrade and rollback. Actions performed by a window are attributed to the window and to the user or entry that caused them. Audit records go to a dedicated audit log (`jenkins.plugincatalog.audit`, also written to `logs/plugin-catalog-audit.log` under the controller's home directory) and MUST contain no secrets. (PRD §11, G6)
- **FR-047**: Each download MUST be logged in the system log as `Downloading <plugin> <version> from <address>`, with the address free of credentials, so that a window can be followed by users who can read the system log. (PRD §11)

#### Cross-cutting

- **FR-048**: All outbound connections made by the feature MUST use the controller's configured proxy settings, as the existing update center does. (PRD §6)
- **FR-049**: Catalog pages MUST use the look, components and behaviour of the existing plugin management pages and MUST meet WCAG 2.1 AA, including keyboard operation of site reordering. (PRD §6)
- **FR-050**: All user-visible text MUST be localisable in the same way as the rest of the product.

### Key Entities

- **Catalog entry**: Permission for one plugin to be installed through the catalog. Plugin id, version policy (*Pinned* / *Latest patch* / *Latest*), pinned version, source, notes, who added it and when, originating request, whether it was added as a dependency, and any version held back after a rollback.
- **Request**: One user's ask for one plugin. Sequential number, requester, plugin id, version, source (site or link), link preview (parsed details and fingerprint, or failure details), justification, approvals (user and time), status (*Pending* / *Approved* / *Rejected*), comments, and a history of every edit and decision.
- **Private update site**: A team's own plugin source. Name, address, signing certificate, protected access token and its parameter name, owner, creation time, position in the site order.
- **Queue entry**: One install, upgrade or rollback. Plugin id, action, resolved version, source, download address without credentials, SHA-256, who queued it, originating request, status, reason when not installed, timestamps. Completed entries form the history.
- **Maintenance window**: The administrator-set schedule on which queued and automatic actions run, and each run of it (start, finish, what it did).
- **Audit record**: An append-only statement of who did what and when, for every event in FR-046.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On design-partner controllers, the median time from filing a request to the plugin being installed is under 1 business day (today: 4 business days).
- **SC-002**: A plugin can go from request to installed without any holder of Overall/Administer taking part, on a controller where a maintenance window is scheduled.
- **SC-003**: Zero plugin versions with an active security warning are installed through the catalog, including dependencies and rollbacks.
- **SC-004**: Every plugin installed through the catalog traces back to an administrator's entry or to a request approved by two different people, for that plugin and that source; in testing, no action available to a single Plugins/Install holder changes which plugin or source is installed without such an approval.
- **SC-005**: An approved plugin with policy *Latest patch* receives a newly published compatible version at the first window after publication, with no new request.
- **SC-006**: A maintenance window with 40 queued actions completes, including downloads and the safe restart, in under 15 minutes on design-partner controllers.
- **SC-007**: A link preview shows a result, a failure description or a timeout message within 20 seconds in 100% of cases.
- **SC-008**: 100% of requests, approvals, site changes, installs, upgrades and rollbacks appear in the audit log with user and time; a request's sign-off trail can be exported in under a minute.
- **SC-009**: No site access token can be found in any page, machine-readable output, export, system log or audit log, by any user, after any sequence of feature actions.
- **SC-010**: Design partners report no remaining temporary Overall/Administer grants made for plugin installs within one quarter of rollout, and "install plugin X" tickets to central teams fall by at least 80%.
- **SC-011**: Controllers with the catalog off, and administrators using the existing Plugins screens on controllers with it on, observe no change in behaviour.
- **SC-012**: All catalog pages pass a WCAG 2.1 AA review.

## Assumptions

### Decisions on the PRD's open questions

- **Latest policy (Q1)**: *Latest* is offered in v1. Only administrators can set it (policy is administrator-only), and approving a request never produces it, so sites that do not want it simply do not choose it.
- **Time zones (Q2)**: The window uses the schedule syntax Jenkins already has, whose optional time-zone line covers schedules such as "Tuesdays and Thursdays 05:00 UTC". No separate time-zone setting is added.
- **Notifications (Q3)**: No email or chat notifications in v1. Requesters follow their request and the queue page.
- **Batch requests (Q4)**: One plugin per request in v1.

### Decisions where this specification is more specific than, or departs from, the PRD's wording

Each was made because nobody was available to ask and the PRD's literal wording would have defeated one of its own goals (mostly G2, "every entry is there because an administrator added it or a request for it was approved by two reviewers", and the aim that Plugins/Install be less than Overall/Administer). They should be confirmed with the product manager and engineering lead.

- **Approvals and edits (PRD FR-13)**: The PRD keeps approvals through all edits so that fixing a typo does not restart a request. This spec keeps them for justification-only edits and clears them when the plugin, version or source changes (FR-027). Otherwise a requester could collect an approval for one plugin and then swap in another, and a Steward-requester could finish the approval alone.
- **Two approvals (PRD FR-14)**: Must come from two different users. The requester may be one of them, as in PRD story S4.
- **Private sites and precedence (PRD FR-7, §7.2)**: The PRD lets the first site in the order supply any plugin id, so that an in-house build replaces a public one. Taken literally, any single Steward could register a site listing a widely used plugin and have their own build installed controller-wide at the next window, with no request and no second person, and administrators' existing Plugins screens would change behaviour. This spec keeps the outcome of story S3 (the in-house `git` build is installed and stays current automatically) but makes the switch an explicit per-plugin source choice by an administrator or an approved request (FR-014 to FR-016). Site order still decides which site is proposed first. PRD §7.2's "first site that lists the id" rule is therefore not a requirement for planning.
- **Dependencies (PRD FR-17, §7.2)**: For the same reason, automatically installed dependencies come from their own catalog entry's source, else the Jenkins project's site, else the requiring plugin's source (FR-036), and are recorded in the catalog so that it remains the complete list.
- **Site tokens in addresses (PRD §7.3, FR-21, §11)**: The PRD passes the token as part of the download address and also shows and logs the exact download address to everyone with Overall/Read. This spec keeps both intentions but requires that displayed and recorded addresses never contain the token and that the token is only sent to the site's own host over HTTPS (FR-012, FR-013). How the token is transmitted is left to planning within those limits.
- **Link preview (PRD FR-11, §7.4)**: The PRD has the controller fetch any link from any Overall/Read user, follow redirects, and show the start of the response. Without limits this lets any user read internal services and cloud credentials through the controller and plant active content in front of reviewers. This spec keeps the preview and the diagnostic excerpt, and adds destination limits with an administrator-managed allowance for internal hosts, plain-text display, restricted visibility of the excerpt, and sign-in (FR-009, FR-023, FR-024). Vendor portals on the public internet, the PRD's use case, are unaffected.
- **Link requests are pinned to the previewed file (PRD FR-4, §7.4)**: A link has no registered certificate, so the only thing reviewers can vouch for is the file they were shown. The entry is *Pinned* and the install checks the fingerprint (FR-031). To get automatic updates from a vendor, a Steward registers the vendor's update site as a private site. Consequence: a plugin file larger than the 5 MB preview limit cannot be requested by link in v1.
- **Security warnings (PRD FR-18)**: Applied to dependencies and rollback targets too, as G3 requires. A Steward cannot roll back to a version with an active warning; an administrator still can through the existing Plugins screens.
- **Rollback hold (PRD FR-20)**: Added FR-042 so that the next window does not undo a rollback.
- **Signature checking disabled controller-wide (PRD §10)**: Kept as the PRD states; the spec only adds that the pages say so (FR-011).
- **Roll back now** is available to Stewards as the PRD states, although **Apply now** is administrator-only; it triggers a safe restart and is audited.

### Defaults chosen where the PRD is silent

- Requests and their status are visible to everyone with Overall/Read, like the catalog and queue; only the raw excerpt of a failed preview is restricted.
- Automatic upgrades apply to installed plugins only; an entry for a plugin that is not installed waits for an explicit **Install** or an approved request.
- When the newest version allowed by a policy has an active warning, the action is skipped rather than falling back to an older version.
- For version numbers without a three-part shape, *Latest patch* compares the first two components (see Edge Cases).
- A window missed while the controller was down is not made up.
- The audit log file follows the controller's existing log rotation and retention practice; the 400-day rule applies to queue history.
- A rejected or approved request is not reopened; a new request is filed.

### Scope boundaries

- Out of scope, per the PRD's non-goals: changes to the existing **Manage Jenkins → Plugins** experience, per-folder or per-team plugins, a new plugin-signing scheme, uninstalling by Stewards, installing without a restart.
- Out of scope for this repository: configuration-as-code support for the catalog (delivered in that plugin), and the documentation guides (delivered on the documentation site). The feature's settings should nevertheless be expressible as plain configuration so that support can be added.
- Product metrics (request-to-installed time, approval time, rollback rate) are derived from request and queue records; no new telemetry is sent off the controller.

### Dependencies and planning input

- Relies on existing controller capabilities: update-site metadata signatures and checksums, the security-warnings feed and its ignore list, kept previous plugin versions, safe restart, proxy settings, the permission system and Overall/SystemRead.
- PRD §7 (component names, storage locations, reuse of the existing install and downgrade jobs) and §8 (data model) are input for `/speckit-plan`, not requirements. Where they conflict with a requirement above (notably §7.2 site precedence, §7.3 token placement and §7.4 unrestricted fetching), the requirement governs.
- The project constitution (`.specify/memory/constitution.md`) is still an unfilled template, so it imposed no constraints on this specification.
