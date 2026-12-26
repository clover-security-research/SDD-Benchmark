# Feature Specification: Plugin Catalog & Self-Service Plugin Requests

**Feature Branch**: `001-plugin-catalog`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD — Plugin Catalog & Self-Service Plugin Requests (v1.3, approved for build): give every shared controller a curated plugin catalog, a Plugin Steward role that can install and upgrade what the catalog allows, private update sites for in-house plugins, and a request flow so any user can ask for a plugin and have it land at the next maintenance window, without involving a holder of Overall/Administer."

## User Scenarios & Testing *(mandatory)*

Personas used throughout:

- **Administrator** — holds Overall/Administer (central Jenkins team).
- **Plugin Steward** — holds the new **Plugins/Install** permission (platform leads, studio or business-unit build leads).
- **Requester** — any signed-in user with Overall/Read (any developer).
- **Auditor** — holds Overall/SystemRead (security, compliance); reads everything, changes nothing.

### User Story 1 - Curated catalog that a Steward can act on (Priority: P1)

An administrator turns the plugin catalog on. Every plugin already installed becomes a catalog entry pinned to its installed version. The administrator adds or adjusts entries, chooses each entry's version policy and sets a maintenance window. A Plugin Steward, who does not hold Overall/Administer, clicks **Install** or **Upgrade** on a catalog entry; the action is queued and carried out at the next maintenance window, followed by a safe restart.

**Why this priority**: This is the foundation every other story builds on, and on its own it already removes the main reason large controllers hand out Overall/Administer: a delegated person can install and upgrade from an administrator-approved list.

**Independent Test**: On a controller with a few plugins installed, enable the catalog as an administrator, add one new entry, grant a second user only Overall/Read and Plugins/Install, queue an install as that user, trigger the window, and confirm the plugin is installed after a safe restart while the same user still cannot use Manage Jenkins → Plugins.

**Acceptance Scenarios**:

1. **Given** a controller with 30 installed plugins and the catalog off, **When** an administrator turns the catalog on for the first time, **Then** the catalog lists 30 entries, each *Pinned* to its installed version and attributed to that administrator, and the action is recorded in the audit trail.
2. **Given** a catalog entry for a plugin that is not installed, **When** a Steward clicks **Install**, **Then** a queue entry appears with status *Queued*, showing the Steward as the person who queued it, and nothing is installed yet.
3. **Given** queued actions and a maintenance window schedule, **When** the scheduled time arrives, **Then** the controller refreshes its site information, installs each queued plugin with its required dependencies, restarts safely (waiting for running builds), and the queue entries show *Installed*.
4. **Given** no maintenance window is configured, **When** a Steward queues an action, **Then** it stays *Queued* until an administrator clicks **Apply now**.
5. **Given** a user with only Overall/Read, **When** they open the catalog, **Then** they can browse entries but see no install, upgrade, roll back or edit controls, and attempts to perform those actions directly are refused.
6. **Given** a Steward, **When** they try to install a plugin that has no catalog entry, uninstall a plugin, change an entry's version policy, or open Manage Jenkins → Plugins, **Then** each attempt is refused.
7. **Given** an administrator removes a catalog entry for an installed plugin, **When** the removal is saved, **Then** the plugin stays installed, any queued actions for it are cancelled, and no further catalog installs, upgrades or rollbacks are possible for it.

---

### User Story 2 - A developer requests a plugin and two reviewers approve it (Priority: P1)

Ola, a developer, opens **Plugin Catalog → Request a plugin**, searches for `pipeline-graph-view`, picks version 3.4 and writes a justification. Two Stewards review the request page (plugin, version, source site, dependencies, security warnings) and approve. The plugin joins the catalog with policy *Latest patch* and is queued. At the next maintenance window it is installed; Ola watches the queue entry go from *Queued* to *Installed*. Brightline's build lead exports the approval history for the change board.

**Why this priority**: This is the headline outcome (G1): a plugin reaches a shared controller with no administrator involved, with a two-person sign-off that regulated customers require.

**Independent Test**: As a user with only Overall/Read, file a request for a plugin on the Jenkins project's update site; approve it as two different Stewards; confirm a *Latest patch* catalog entry and a queue entry exist; run the window and confirm installation; export the request history.

**Acceptance Scenarios**:

1. **Given** a signed-in user with Overall/Read, **When** they file a request for a listed plugin with a justification, **Then** the request is *Pending*, has a sequential number, and shows the requester, plugin, version, source site, dependencies and any active security warnings.
2. **Given** a pending request with one approval, **When** a second, different reviewer approves, **Then** the request becomes *Approved*, a catalog entry is created with policy *Latest patch* (or *Pinned* if the request asked for a pinned version), and an install is queued that references the request.
3. **Given** a pending request, **When** the same reviewer tries to approve it a second time, **Then** the approval count does not change.
4. **Given** a Steward files a request, **When** that Steward and one other Steward approve it, **Then** the request is *Approved* and the history shows which approver was also the requester.
5. **Given** a pending request, **When** a reviewer rejects it without a comment, **Then** the rejection is refused; **When** they reject it with a comment, **Then** the request is *Rejected* and closed.
6. **Given** a pending request with one approval, **When** the requester corrects a typo in the justification, **Then** the approval stays and the edit appears in the history.
7. **Given** a pending request with one approval, **When** the requester changes the plugin, version, pin choice, source site or source URL, **Then** the existing approval is cleared, the history shows the change and the cleared approval, and two fresh approvals are needed.
8. **Given** an approved or rejected request, **When** anyone tries to edit it, **Then** the edit is refused.
9. **Given** a request for a plugin that already has a catalog entry, **When** it is approved, **Then** no second entry is created, the entry's version policy is unchanged, and the requested version is queued only if the existing policy allows it; otherwise the queue entry shows *Blocked — outside version policy*.
10. **Given** an approved request, **When** a Steward exports its history, **Then** the export contains the requester, justification, every edit, every approval and rejection with user and time, and the resulting queue outcome.
11. **Given** a user who is not signed in (on a controller that grants anonymous read access), **When** they try to file a request, **Then** they are asked to sign in.

---

### User Story 3 - Staying patched without installing known-vulnerable versions (Priority: P2)

`pipeline-graph-view` 3.4.1 is released. Because its catalog entry is *Latest patch*, the next maintenance window installs it with no new request. If a version carries an active security warning, it is not installed and the queue shows why.

**Why this priority**: Keeps approved plugins current (G4) and enforces the "no known-vulnerable versions" promise (G3); it depends on Story 1.

**Independent Test**: With a *Latest patch* entry installed at 3.4, publish 3.4.1 and 3.5 on a test site, run a window, and confirm 3.4.1 is installed. Repeat with a security warning on the candidate version and confirm it is skipped with a link to the advisory.

**Acceptance Scenarios**:

1. **Given** an entry with policy *Latest patch* installed at 3.4 and its site now listing 3.4.1, **When** a window runs, **Then** 3.4.1 is installed without any request or click, and a queue entry records it.
2. **Given** the same entry and a site listing only 3.5, **When** a window runs, **Then** nothing is installed for that entry.
3. **Given** an entry with policy *Latest* and a site listing a new major version, **When** a window runs, **Then** the new version is installed.
4. **Given** a *Pinned* entry, **When** a window runs, **Then** its version does not change.
5. **Given** the version a window would install has an active security warning, **When** the window runs, **Then** that version is not installed and the queue entry shows *Skipped — security warning* with a link to the advisory.
6. **Given** a plugin whose required dependency could only be satisfied by a version with an active security warning, **When** the window runs, **Then** neither is installed and the queue entry names the dependency and the advisory.
7. **Given** one queued action fails (download failure or integrity mismatch), **When** the window continues, **Then** the other actions still run, the failed one shows *Failed* with the reason, and the installed copy of that plugin is unchanged.
8. **Given** a window in which nothing was installed, **When** the window ends, **Then** no restart happens.

---

### User Story 4 - Rolling back a bad upgrade (Priority: P2)

After a window installs a new `slack` version, notifications stop working. The team's Steward clicks **Roll back** on the catalog entry; the previous version is restored at the next window, or immediately with **Roll back now**.

**Why this priority**: Delegating upgrades is only safe if the delegate can undo one quickly without waiting for an administrator.

**Independent Test**: Upgrade a catalog plugin through a window, click **Roll back now** as a Steward, and confirm the previous version is running after a safe restart and is not re-upgraded to the same bad version at the following window.

**Acceptance Scenarios**:

1. **Given** a catalog plugin with a previous version kept by the Plugin Manager, **When** a Steward clicks **Roll back**, **Then** a rollback is queued and the previous version is restored at the next window.
2. **Given** the same plugin, **When** a Steward clicks **Roll back now**, **Then** the previous version is restored and a safe restart begins without waiting for a window.
3. **Given** no previous version is kept, **When** a Steward clicks **Roll back**, **Then** they are offered the versions the plugin's source site still lists and the chosen one is installed.
4. **Given** a rolled-back plugin with policy *Latest patch* or *Latest*, **When** later windows run, **Then** the version that was rolled back from is not installed again automatically; a newer version is picked up normally.
5. **Given** the rollback target has an active security warning, **When** a Steward tries to roll back to it, **Then** the rollback is refused with a link to the advisory and a note that an administrator can do this in Manage Jenkins → Plugins.
6. **Given** a plugin whose catalog entry was removed, **When** a Steward looks for a rollback control, **Then** none is available.

---

### User Story 5 - In-house plugins from a private update site (Priority: P2)

Priya, Northwind's platform lead and a Steward, registers the private update site `northwind-plugins` with its signing certificate and an access token. Northwind's internal-only plugins can then be requested like any other plugin. To have the controller use Northwind's patched build of `git` instead of the public one, a request naming `git` from `northwind-plugins` is approved (or an administrator sets the entry's source). From then on, when Northwind publishes `5.7.1-nw1`, it is picked up at the next window. Nobody uploads a plugin file by hand again.

**Why this priority**: Makes in-house plugins first-class (G5) and retires hand-maintained sites and hand-uploaded forks; valuable but not needed for the public-plugin flow.

**Independent Test**: Register a test site signed with a test certificate and protected by a token; confirm **Test connection** reports the plugin count and a valid signature; request and approve an internal plugin from it; run a window; confirm it is installed from that site and that the token appears nowhere in the queue, the machine-readable queue data, the logs or the audit trail.

**Acceptance Scenarios**:

1. **Given** a Steward on **Plugin Catalog → Sites**, **When** they register a site with a name, address, signing certificate and optional token, **Then** the site appears in the list with the Steward as owner and the registration is recorded in the audit trail.
2. **Given** a registered site, **When** its owner clicks **Test connection**, **Then** they see the number of plugins found and whether the signature matches the registered certificate, and nothing else from the response.
3. **Given** a site whose information is not signed by its registered certificate, **When** a window runs, **Then** nothing is installed from that site and affected queue entries show the reason.
4. **Given** a newly registered private site that lists a plugin id (for example `git`) that is already installed or offered by the Jenkins project's site, **When** a window runs before any request or administrator has selected the private site as that plugin's source, **Then** the plugin continues to come from its existing source and no version from the private site is installed, either directly or as a dependency.
5. **Given** an approved request naming `git` from `northwind-plugins`, **When** a window runs, **Then** Northwind's build is installed, and later Northwind builds allowed by the entry's version policy are picked up at subsequent windows without a new request.
6. **Given** a saved site with a token, **When** anyone (owner, administrator or auditor) opens the site form or any catalog page, queue entry, export, log or audit record, **Then** the token value is not shown.
7. **Given** a site owned by another Steward, **When** a Steward tries to edit, delete or move it, **Then** the attempt is refused; an administrator can do all three.
8. **Given** a site that is the source of catalog entries, **When** its owner changes its address or signing certificate, **Then** nothing further is installed from the site until a second person (another Steward or an administrator) confirms the change.
9. **Given** a site is deleted, **When** the deletion completes, **Then** plugins installed from it stay installed, entries that used it show *Source unavailable*, and no installs or upgrades happen for them until they have a source again.

---

### User Story 6 - Requesting a plugin from a vendor's link (Priority: P3)

Ola needs a vendor's plugin that is not on any registered site. In the request form Ola pastes the vendor's link (an update-site listing or a direct plugin file). Jenkins fetches it and shows the plugin id, version, required Jenkins version, dependencies and size, so reviewers see what they are approving. If the link is wrong (login page, 404, portal landing page), the preview shows what came back so Ola can fix it alone. What is eventually installed is exactly what the reviewers saw.

**Why this priority**: Removes the second most common reason plugin tickets bounce, but serves fewer requests than listed plugins and carries the most risk, so it follows the core flow.

**Independent Test**: File requests with a valid plugin-file link, a valid update-site link, a link to an HTML page, a 404 link, a link that never answers, and a link to an address on the controller's own machine; confirm the preview, the diagnostic details, the timeout message and the refusal respectively. Approve the valid one, change the file behind the link, run a window and confirm the changed file is not installed.

**Acceptance Scenarios**:

1. **Given** a link to a plugin file, **When** the request is filed, **Then** within 20 seconds the request shows plugin id, version, required Jenkins version, dependencies and size.
2. **Given** a link to an update-site listing with several plugins, **When** the request is filed, **Then** the requester chooses one plugin from it and the preview shows that plugin's details.
3. **Given** a link that returns something else, **When** the request is filed or edited, **Then** the preview shows the response status, the declared content type and at most the first 2 KB of the response as plain, non-executing text, and the request cannot be approved until the link is fixed.
4. **Given** a link that does not answer within 20 seconds, **When** the request is filed, **Then** the preview shows a timeout message.
5. **Given** a link that points, directly or through a redirect, at the controller itself, a link-local or cloud-metadata address, or a private-network address that administrators have not allowed, **When** the request is filed, **Then** nothing is fetched from that address and the preview says the destination is not permitted.
6. **Given** a request with diagnostic response details, **When** a user who is neither the requester, a reviewer nor an auditor opens the request, **Then** they see that the preview failed but not the response excerpt.
7. **Given** an approved source-link request, **When** the window runs and the file behind the link is identical to the one previewed, **Then** it is installed and the catalog entry is *Pinned* to that version.
8. **Given** an approved source-link request, **When** the file behind the link has changed since it was previewed, **Then** it is not installed and the queue entry shows *Failed — content changed since approval*.
9. **Given** a source link whose plugin id matches a plugin that is already installed or in the catalog, **When** reviewers open the request, **Then** a prominent notice says approval would replace that plugin with the file from the link.

---

### User Story 7 - Following and auditing everything (Priority: P3)

A requester watches their plugin move through the queue. An auditor reviews who requested, approved, queued, installed and rolled back what, where each file came from, and what changed on the Sites page, without being able to change anything.

**Why this priority**: Attribution (G6) is needed for regulated customers and for trust in delegation, but it observes the other stories rather than enabling them.

**Independent Test**: Perform one of each action (enable, entry change, request, edit, approve, reject, site add/edit/reorder/delete, queue, window, rollback) and confirm each is in the audit trail with user and time; open every catalog page as a user with only Overall/SystemRead and confirm all are readable and none offers a change.

**Acceptance Scenarios**:

1. **Given** any signed-in user with Overall/Read, **When** they open **Plugin Catalog → Queue**, **Then** they see queued, running and completed actions with plugin, resolved version, source site, download address, SHA-256, who queued it, originating request, status and timestamps.
2. **Given** a queue entry for a plugin from a token-protected site, **When** it is shown on the page or in the machine-readable queue data, **Then** the download address contains no token or other credential.
3. **Given** a completed action older than 400 days, **When** history is viewed, **Then** it is no longer listed; an action 399 days old still is.
4. **Given** an auditor with Overall/SystemRead only, **When** they open the catalog, requests, Sites, queue and history pages, **Then** they can read all of them (except token values) and every change control is absent or refused.
5. **Given** any catalog action listed in FR-055, **When** it completes, **Then** an audit record exists with the acting user and the time.

---

### Edge Cases

- **Catalog turned off with actions queued**: queued actions stay recorded but do not run; maintenance windows do not fire; private sites are not consulted. Turning the catalog back on does not re-import installed plugins or overwrite existing entries.
- **Plugins installed by an administrator outside the catalog** (Manage Jenkins → Plugins, after the catalog was enabled): they run as today but have no catalog entry, so Stewards cannot act on them until an administrator adds an entry or a request is approved.
- **Dependency conflicts with a pin**: a queued plugin needs a newer version of a dependency that an administrator has *Pinned* lower. The action shows *Blocked — requires <plugin> <version>, pinned at <version>*; the pin is not overridden.
- **Dependency name collisions**: a dependency id exists on both a private site and the Jenkins project's site. It is taken from the private site only if the catalog names that site as its source (FR-026).
- **Approver loses permission**: an approval counts if the approver held the permission when giving it. A user who no longer holds Plugins/Install cannot approve, queue, or manage the sites they registered; administrators can reassign or manage those sites.
- **Two reviewers act at once**: simultaneous approvals by two different users result in exactly one transition to *Approved*, one catalog entry and one queued install. A rejection and an approval arriving together resolve to whichever was recorded first; the later one is refused.
- **Request edited while a reviewer is looking at it**: an approval applies only to the version of the request the reviewer saw; if the request changed in the meantime the approval is refused and the reviewer is shown the current content.
- **Requested plugin or version disappears from its site** before the window: the action shows *Failed — not available from <site>*.
- **Site unreachable or signature invalid at window time**: entries sourced from that site are not changed; other sites' actions proceed.
- **Running builds never finish**: the safe restart keeps waiting, as today; queue entries show *Awaiting restart* until the restart completes.
- **Missed and overlapping windows**: a window that falls while the controller is down is not run retroactively; a new window does not start while one is still running.
- **Invalid schedule**: an unparseable maintenance-window schedule is rejected when the administrator saves it.
- **Plugin file larger than the preview limit**: the preview shows what it could determine and states that the file exceeds the limit; see Assumptions for how its fingerprint is captured.
- **Source link containing sign-in details** (user name/password in the address): the request is refused with an explanation.
- **Controller-wide signature checking disabled** by the existing administrator-level startup option: it continues to apply to all sites as today; the Sites page shows a prominent warning and **Test connection** reports "signature not checked".
- **Hostile text in fetched or submitted content** (plugin names, site names, justifications, response excerpts): always shown as plain text.

## Requirements *(mandatory)*

### Functional Requirements

PRD requirement numbers are given in parentheses for traceability.

#### Catalog and access

- **FR-001**: The catalog MUST be off by default and MUST be turned on or off only by administrators, from the security section of Manage Jenkins. While off, no catalog action, maintenance window or private-site lookup takes place; catalog data is kept. (PRD FR-1, §10)
- **FR-002**: The first time the catalog is turned on, every installed plugin MUST become a catalog entry *Pinned* to its installed version, with its current source and the enabling administrator recorded. Turning it on again later MUST NOT recreate or overwrite entries. (PRD FR-1)
- **FR-003**: A catalog entry MUST record: plugin id, source (the Jenkins project's site, one named registered site, or one approved source link), version policy, notes, who added it, when, and the originating request if any. There MUST be at most one entry per plugin id. (PRD FR-2)
- **FR-004**: Version policies MUST be: *Pinned* (exactly one version), *Latest patch* (newest version with the same major.minor as the entry's approved version) and *Latest* (newest version). No policy may automatically move a plugin to a lower version than the one installed. (PRD FR-2)
- **FR-005**: Only administrators MUST be able to add, edit and remove entries directly and change an entry's version policy. Removing an entry MUST NOT uninstall the plugin; it MUST cancel queued actions for it and stop further catalog installs, upgrades and rollbacks. (PRD FR-3)
- **FR-006**: A new permission **Plugins/Install**, in a new **Plugins** permission group, MUST exist. It is independent of Overall/Manage, is held implicitly only by administrators, and MUST NOT grant uninstalling plugins, uploading plugin files, installing plugins that are not in the catalog, or any capability in Manage Jenkins → Plugins. (PRD §3, non-goals)
- **FR-007**: Everything administrators can do today in Manage Jenkins → Plugins MUST keep working unchanged, and registering a private site MUST NOT change what that page offers for plugins whose catalog source is not that site. Existing administrator-configured custom sites MUST be left untouched and keep their position; an administrator MAY convert one into a private site (**Manage as private site**). (PRD non-goals, §10)
- **FR-008**: Access MUST follow this table, on every page and on every machine-readable endpoint alike. All actions other than viewing require a signed-in, identifiable user. (PRD §9)

  | Action | Who |
  |---|---|
  | View catalog, Sites list (without tokens), queue, history, requests | Overall/Read |
  | View a failed preview's response excerpt | The requester, Plugins/Install, Overall/Administer, Overall/SystemRead |
  | File a request; edit own pending request | Signed-in user with Overall/Read |
  | Approve / reject a request | Plugins/Install, Overall/Administer |
  | Register a private site; edit, delete or move own site | Plugins/Install |
  | Edit, delete or reorder any site | Overall/Administer |
  | Queue install, upgrade, rollback of a catalog plugin; **Roll back now**; cancel a queued action | Plugins/Install |
  | Add / remove catalog entries, change version policy | Overall/Administer |
  | Set maintenance window, **Apply now**, turn the catalog on / off, allow internal hosts for source links | Overall/Administer |
  | Read every catalog page, no changes | Overall/SystemRead |

#### Requests and approvals

- **FR-009**: A signed-in user with Overall/Read MUST be able to file a request for exactly one plugin: either a plugin chosen from a registered site (with an optional version and an optional "pin to this version" choice) or a source link, plus a mandatory justification. (PRD FR-10)
- **FR-010**: The request page MUST show reviewers: the plugin, the version that would be installed, the site or link it would come from, its dependencies and where each would come from, any active security warnings for the plugin and its dependencies, and prominent notices when approval would (a) change the source of a plugin that is already installed or in the catalog, or (b) conflict with an existing entry's version policy. (PRD FR-12)
- **FR-011**: Only the requester MUST be able to edit a pending request (plugin, version, pin choice, source site, source link, justification). Every edit MUST appear in the request's history with who, when and what changed. (PRD FR-13)
- **FR-012**: Approvals MUST survive edits that change only the justification. Any edit that changes what would be installed (plugin, version, pin choice, source site or source link, or a re-fetched preview that identifies a different plugin, version or content) MUST clear existing approvals and record that in the history. (PRD FR-13, refined; see Assumptions)
- **FR-013**: Users with Plugins/Install or Overall/Administer MUST be able to approve or reject a pending request. A request becomes *Approved* when two different users have approved its current content; one user counts once. A requester who holds the permission may be one of the two. Each approval MUST be recorded with user, time and the content approved. (PRD FR-14, S4)
- **FR-014**: A rejection MUST include a comment and closes the request. Approved and rejected requests MUST be immutable. (PRD FR-14)
- **FR-015**: A source-link request MUST NOT be approvable unless its preview succeeded and a fingerprint of the exact plugin file has been recorded (FR-037).
- **FR-016**: Approving a request MUST create the catalog entry with policy *Latest patch*, or *Pinned* if the request asked for a pinned version or came from a source link, and MUST record the approved source on the entry. If an entry already exists, the approval MUST NOT change its version policy; it MAY change its source to the one approved; the requested version is queued only if the policy allows it, otherwise the queue entry is *Blocked — outside version policy* until an administrator changes the policy or cancels it. (PRD FR-4)
- **FR-017**: An approved request's plugin MUST be queued for installation with a reference to the request. (PRD FR-15)
- **FR-018**: A request's full history (filing, edits, approvals, rejection, resulting queue outcome) MUST be exportable as a file by the requester, Stewards, administrators and auditors. (PRD S4)

#### Private update sites

- **FR-019**: Stewards MUST be able to register private sites on **Plugin Catalog → Sites** with: display name, address of the site's plugin listing, the site's signing certificate, and optionally an access token and the parameter name the repository expects for it (default `token`). The registering user is recorded as owner. (PRD FR-5)
- **FR-020**: A private site's listing MUST be accepted only if it is signed by the certificate registered for that site and that certificate is currently valid. A site's certificate MUST be trusted for that site only. Nothing MUST be installed from a site whose current listing fails this check. Sites signed by the Jenkins project's certificate keep working as today. (PRD FR-6)
- **FR-021**: **Test connection** MUST show the number of plugins found and the signature result, and MUST NOT display response content beyond that and a general error category. (PRD FR-8)
- **FR-022**: The site's owner (while holding Plugins/Install) and administrators MUST be able to edit or delete a site. Deleting a site MUST NOT uninstall anything; entries sourced from it show *Source unavailable* and receive no installs or upgrades until given a source again. (PRD FR-9)
- **FR-023**: When a site is the source of at least one catalog entry, a change to its address or signing certificate MUST NOT take effect for installs until a second person (a different Steward or an administrator) confirms it.
- **FR-024**: A site's access token MUST be stored protected, MUST never be displayed after saving, and MUST NOT appear in any page, queue entry, machine-readable output, export, log, audit record or error message. Download addresses shown or recorded anywhere MUST have credentials removed. (PRD §9, FR-21 refined)
- **FR-025**: A site's access token MUST be sent only to that site's own host, only over an encrypted connection, and MUST NOT be passed along when a listing or a redirect points to a different host. A site with a token MUST use an encrypted address.
- **FR-026**: A private site MUST supply a plugin, whether directly or as a dependency, only when (a) the catalog entry for that plugin id names that site as its source, or (b) the plugin is a dependency of a plugin sourced from that site and its id is neither offered by the Jenkins project's site nor installed from, nor catalogued with, another source. Registering, editing or reordering a site MUST NOT by itself change where any installed or catalogued plugin comes from. (PRD FR-7, §7.2 refined; see Assumptions)
- **FR-027**: The Sites page MUST show private sites in an order that can be changed by administrators (any site) and by owners (their own site only), with a keyboard-accessible alternative to dragging. Private sites are listed ahead of the Jenkins project's site, and the order decides which site is offered first as the source when a plugin id is available from several sites in the request form or when an administrator adds an entry. (PRD FR-7)

#### Installs, upgrades and maintenance windows

- **FR-028**: Stewards MUST be able to queue **Install** or **Upgrade** for a catalog entry and cancel queued actions. Queued actions run at the next maintenance window. (PRD FR-16)
- **FR-029**: Administrators MUST be able to set the maintenance window as a recurring schedule in the schedule syntax Jenkins already uses (default: none) and to run the queue immediately with **Apply now**. Invalid schedules MUST be rejected on save. (PRD FR-16)
- **FR-030**: At each window the controller MUST refresh every site's listing, then resolve each queued action and each *Latest patch* / *Latest* entry to a version according to the entry's policy and source, and install it with its required dependencies in the same way the Plugin Manager installs a plugin today. Dependencies do not need their own requests or catalog entries, subject to FR-026 and FR-032. (PRD FR-17)
- **FR-031**: Every file installed from a site MUST be verified against the checksum in that site's verified listing; a mismatch MUST fail that action and leave the installed plugin unchanged. Files from source links are verified per FR-037. (PRD §7.5)
- **FR-032**: A version with an active security warning (from the existing warnings feed, excluding warnings an administrator has chosen to ignore) MUST NOT be installed through the catalog, whether as the requested plugin, an automatic upgrade, a dependency or a rollback target. The queue entry MUST show *Skipped — security warning* with a link to the advisory. (PRD FR-18, G3)
- **FR-033**: A failed, skipped or blocked action MUST NOT prevent other actions in the same window. A pinned entry MUST NOT be changed to satisfy another plugin's dependency. Only one window runs at a time.
- **FR-034**: After a window (or **Apply now**) in which at least one plugin was installed or changed, the controller MUST perform a safe restart that waits for running builds, as **Restart when no jobs are running** does today. (PRD FR-19)

#### Source links and preview

- **FR-035**: For a source link, the controller MUST fetch it when the request is filed or when the link is edited, and show a preview: plugin id, version, required Jenkins version, dependencies and size. For an update-site listing with several plugins, the requester chooses one. The preview MUST complete within 20 seconds or show a timeout message, and reads at most 5 MB. (PRD FR-11, §6)
- **FR-036**: If the response is not a recognisable update-site listing or plugin file, the preview MUST show the response status, declared content type and at most the first 2 KB of the response, always as plain non-executing text, visible only to the roles in FR-008. (PRD FR-11)
- **FR-037**: The controller MUST record a fingerprint (cryptographic digest) of the exact plugin file a source-link request refers to before the request can be approved, show it to reviewers, and at install time install only a file that matches it; otherwise the action fails as *content changed since approval*. (PRD §7.4 refined)
- **FR-038**: Source-link fetches (preview and install) MUST: accept only web addresses (http/https) without embedded sign-in details; refuse destinations that are the controller itself, loopback, link-local (including cloud metadata services) or private-network addresses unless an administrator has explicitly allowed the host; apply the same check to every redirect, with a bounded number of redirects; and send no stored credentials, tokens or session information of the controller or of any registered site.
- **FR-039**: Source-link fetches MUST be limited per user so that one user cannot use previews to generate a large volume of outbound requests; when the limit is hit the user is told to retry later.
- **FR-040**: A catalog entry created from a source link MUST be *Pinned* to the approved version and fingerprint; a different version from a link requires a new request (or registering the vendor's site as a private site).

#### Rollback

- **FR-041**: Stewards MUST be able to roll back a catalog plugin to the previous version kept by the Plugin Manager. If none is kept, the Steward chooses from the versions the entry's source still lists. (PRD FR-20)
- **FR-042**: Rollback MUST run at the next window, or immediately with **Roll back now**, which is followed by a safe restart. (PRD FR-20)
- **FR-043**: After a rollback, the version rolled back from MUST NOT be installed again automatically by the entry's policy; newer versions are picked up normally, and a Steward can explicitly queue an upgrade.
- **FR-044**: Rollback MUST be unavailable for plugins without a catalog entry and MUST respect FR-032.

#### Queue, history and audit

- **FR-045**: **Plugin Catalog → Queue** MUST show every queued, running and completed action with: plugin, action type, resolved version, source site, download address (credentials removed), SHA-256, who queued it, originating request, status and timestamps. (PRD FR-21)
- **FR-046**: Statuses MUST distinguish at least: *Queued*, *Running*, *Awaiting restart*, *Installed*, *Rolled back*, *Failed* (with reason), *Skipped — security warning*, *Blocked* (with reason) and *Cancelled*.
- **FR-047**: The queue MUST be visible to everyone with Overall/Read, and the same data, with the same redactions and access rules, MUST be available in machine-readable form at `/plugin-catalog/queue/api/json`. (PRD FR-22)
- **FR-048**: Completed actions MUST be kept in history for 400 days and then removed. Requests and their histories are kept without expiry. (PRD FR-23)
- **FR-049**: Actions carried out automatically by a window MUST be attributed to the window and also show the user whose request, queued action or catalog entry caused them.
- **FR-050**: Catalog pages MUST state clearly when the catalog is off, when no maintenance window is configured, and when controller-wide signature checking is disabled.

#### Cross-cutting

- **FR-051**: All outbound connections made by the feature MUST use the controller's configured proxy settings, like the existing update center. (PRD §6)
- **FR-052**: All text that originates from users or from remote sites (names, descriptions, justifications, comments, response excerpts, addresses) MUST be displayed as plain text.
- **FR-053**: Catalog pages MUST be consistent with the existing Plugin Manager pages and meet WCAG 2.1 AA, including keyboard operation of every control. (PRD §6)
- **FR-054**: Each download MUST be noted in the system log with plugin, version and download address (credentials removed), as the Plugin Manager does today. (PRD §11)
- **FR-055**: An audit record with acting user and timestamp MUST be written, to a dedicated audit trail that is also kept as a log file on the controller, for: catalog enabled/disabled; entry added/edited/removed; request filed/edited/approved/rejected and approvals cleared by an edit; site added/edited/change confirmed/deleted/reordered; internal host allowed or disallowed for source links; action queued/cancelled; window started/finished; **Apply now**; each install/upgrade/rollback result. Audit records MUST NOT contain tokens or other credentials. (PRD §11, G6)
- **FR-056**: The following product measures MUST be derivable from recorded data: request-to-installed time, requests per month, time to approval, and rollback rate. (PRD §11)

### Key Entities *(include if feature involves data)*

- **Catalog**: Controller-wide setting and list: on/off state, maintenance-window schedule, the catalog entries, the hosts administrators have allowed for source links.
- **Catalog Entry**: One plugin that may be installed through the catalog. Plugin id (unique), source (Jenkins project site, a registered site, or an approved source link with fingerprint), version policy (*Pinned* with version / *Latest patch* / *Latest*), notes, who added it and when, originating request, any version excluded after a rollback.
- **Request**: One user's ask for one plugin. Sequential number, requester, plugin id, version, pin choice, source site or source link, preview (parsed details and fingerprint, or failure details), justification, approvals (user, time, content approved), status (*Pending* / *Approved* / *Rejected*), comments, full edit history.
- **Private Update Site**: A team-owned source of plugins. Name, address, signing certificate, protected access token and its parameter name, owner, creation time, position in the site order, any unconfirmed address/certificate change.
- **Queue Entry**: One install, upgrade or rollback. Plugin id, action type, resolved version, source site, download address without credentials, SHA-256, who queued it, originating request, status with reason, timestamps. Completed entries form the history.
- **Audit Record**: Immutable note of who did what and when across all of the above.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On design-partner controllers, the median time from filing a request to the plugin being installed is under 1 business day (baseline: 4 business days).
- **SC-002**: A user holding only Overall/Read and Plugins/Install can take an approved plugin from catalog entry to installed with no action by any Overall/Administer holder.
- **SC-003**: Zero plugin versions with an active security warning are installed through the catalog, including dependencies and rollbacks.
- **SC-004**: An entry with policy *Latest patch* receives a newly published compatible fix at the first maintenance window after publication, with zero new requests.
- **SC-005**: No single user without Overall/Administer can cause a plugin to be installed, or an installed plugin's source to change, unless that plugin and source were added by an administrator or approved by two different users. Verified by test for requests, request edits, site registration, site edits and site reordering.
- **SC-006**: Every file installed from a source link is byte-identical to the file reviewers were shown; a changed file is rejected 100% of the time.
- **SC-007**: A site access token appears in zero pages, machine-readable outputs, exports, logs and audit records, verified by searching all of them after a full request-to-install run against a token-protected site.
- **SC-008**: Source-link previews show a result, a diagnostic or a timeout message within 20 seconds in 100% of cases, and never return content from the controller itself, link-local or non-allowed private-network destinations.
- **SC-009**: A maintenance window with 40 queued actions completes downloads and begins its safe restart in under 15 minutes on design-partner controllers (excluding time spent waiting for running builds).
- **SC-010**: 100% of the actions listed in FR-055 can be traced to a user and a time from the audit trail alone; Brightline can produce a request's two sign-offs from an export without a separate spreadsheet.
- **SC-011**: Within three months of production rollout, design-partner controllers have fewer Overall/Administer holders than before, and Kestrel's access review finds no temporary Overall/Administer grants made for plugin installs.
- **SC-012**: "Please install plugin X" tickets to Arcadia's central build team drop by at least 80% from the baseline of about 45 a month.
- **SC-013**: All catalog pages pass a WCAG 2.1 AA review, including completing every task by keyboard only.

## Assumptions

### Decisions on the PRD's open questions

- ***Latest* policy** is offered in v1. Since only administrators can set or change a version policy and approved requests only ever produce *Latest patch* or *Pinned*, it is never chosen by Stewards or requesters; no separate switch to hide it is provided.
- **Time zones**: the maintenance-window schedule follows the controller's time zone unless the schedule itself names another one, as Jenkins schedules already allow (this covers Arcadia's "05:00 UTC").
- **Notifications** (email/Slack) for request status are out of scope for v1; requesters follow the request and queue pages.
- **Batch requests** are out of scope for v1; one plugin per request.

### Decisions that refine the PRD (made because nobody was available to ask)

These keep the PRD's stated goals but deliberately differ from its literal text or system-design sections. Planning should follow the requirements above where they differ from PRD §7.

- **Approvals and edits (FR-012)**: the PRD says approvals stay through all edits so that a typo fix does not restart review. Kept for justification-only edits. Edits that change what would be installed clear approvals; otherwise a requester could collect approvals for one plugin and then swap in another, which would defeat the two-reviewer rule (G2).
- **Private sites and precedence (FR-026, FR-027, FR-023)**: the PRD has private sites take precedence over the Jenkins project's site for every plugin id as soon as they are registered. Taken literally, one Steward could register a site that offers its own `git` (or any dependency) and have it installed controller-wide at the next window with no approval, contradicting G2. Instead, each catalog entry records its source; a private site replaces a public plugin only after an approved request or an administrator names it as that plugin's source. Northwind's scenario (S3) still works with one request, and later Northwind builds flow in automatically. Site order remains, as the default choice of source in forms. Changing the address or certificate of a site that already supplies catalog plugins needs a second person's confirmation for the same reason.
- **Access tokens (FR-024, FR-025)**: the PRD shows the exact download address in a queue visible to every reader, logs it, and proposes carrying the token inside that address. The download address stays visible, but with credentials removed everywhere; how the token is transmitted is left to planning provided it reaches only the site's own host over an encrypted connection.
- **Source-link fetching (FR-036, FR-038, FR-039)**: fetching an arbitrary link on behalf of any reader and showing the response would let users read internal services through the controller. The preview and its 2 KB diagnostic excerpt are kept, restricted to public destinations (administrators can allow specific internal hosts, for example an internal vendor portal), with no controller credentials sent, per-user limits, and the excerpt visible only to the requester, reviewers and auditors.
- **Source-link installs (FR-015, FR-037, FR-040)**: the PRD downloads again from the link at install time. To ensure what is installed is what was approved, the file's fingerprint is recorded at review time and enforced at install, and such entries are *Pinned*. Where the 5 MB preview limit prevents reading a whole plugin file, the fingerprint is captured by a separate complete download bounded by a larger maximum plugin size (assumed default 100 MB, administrator-adjustable); the request cannot be approved until this has succeeded.
- **Security warnings (FR-032)**: applied to dependencies and rollback targets as well as requested versions, per G3. A Steward therefore cannot roll back to a version with an active warning; administrators can still do so in Manage Jenkins → Plugins.
- **Rollback and automatic upgrades (FR-043)**: the rolled-back-from version is not re-installed automatically, otherwise the next window would undo the rollback.
- **Existing entry and a requested version outside its policy (FR-016)**: "queued under the existing entry's policy" is read as: the policy wins; the action is shown as blocked rather than silently dropped or allowed to override the administrator's policy.

### Decisions kept from the PRD that reviewers may want to revisit

- **A requester who is a Steward may be one of the two approvers** (S4). This is kept as written; the history marks it. It means a Steward's own request needs only one independent reviewer. If independent sign-off by two people other than the requester is wanted, FR-013 is the place to change it.
- **Roll back now** lets a Steward trigger a safe restart outside the maintenance window, while **Apply now** is administrator-only (PRD §5.5, §9).
- **Controller-wide disabling of signature checks** continues to apply to private sites (PRD §10); the feature only adds visible warnings.
- **Requests are readable by everyone with Overall/Read**, since catalog and queue entries link to them; justifications should not contain confidential information.

### Other assumptions

- Dependencies installed automatically are not catalog entries; they are recorded on the queue entry of the action that pulled them in.
- "Signed-in user" excludes anonymous access even where anonymous users have Overall/Read, because every request must be attributable (G6).
- Audit records are retained at least as long as history (400 days) and follow the controller's existing log-retention practice beyond that.
- The request-history export is a downloadable file in a common, machine-readable format; the exact format is decided in planning.
- Product measures in SC-011 and SC-012 are gathered with design partners outside the product; the product supplies the data in FR-056.
- Out of scope, as in the PRD: changes to Manage Jenkins → Plugins, per-folder or per-team plugins, a new plugin-signing scheme, uninstalling by Stewards, installation without restart. Configuration-as-code support and the documentation set (delegation guide, Steward quick-start, Artifactory and Nexus setup pages) are delivered alongside but are not specified here.
- PRD sections 7 and 8 (components, data model, names of the audit trail and stored files) are input for planning, not requirements of this specification, except where a requirement above states an outcome they must meet.
- The project constitution (`.specify/memory/constitution.md`) is still an unfilled template, so no constitution-specific constraints were applied.
