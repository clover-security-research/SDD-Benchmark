# Feature Specification: Plugin Catalog & Self-Service Plugin Requests

**Feature Branch**: `001-plugin-catalog`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Plugin Catalog & Self-Service Plugin Requests (v1.3, approved for build): give every shared controller a curated plugin catalog, a Plugin Steward role that can install and upgrade what the catalog allows, private update sites for in-house plugins, and a request flow so any user can ask for a plugin and have it land at the next maintenance window, without involving a holder of Overall/Administer."

## User Scenarios & Testing *(mandatory)*

Personas used below:

- **Administrator** — holds Overall/Administer. Turns the catalog on, curates entries and version policies, sets the maintenance window. Keeps every existing Plugin Manager capability.
- **Plugin Steward** — holds the new **Plugins/Install** permission. Installs, upgrades and rolls back catalog plugins, reviews requests, registers private update sites.
- **Requester** — holds Overall/Read. Browses the catalog, files and edits requests, follows the install queue.
- **Auditor** — holds Overall/SystemRead. Reads every catalog page; changes nothing.

### User Story 1 - Curated catalog and delegated installs (Priority: P1)

An administrator turns the plugin catalog on. Every plugin already installed becomes a catalog entry pinned to its installed version. The administrator adds further entries and sets each entry's version policy. A Plugin Steward, who does not hold Overall/Administer, clicks **Install** or **Upgrade** on a catalog entry; the action is queued and is applied when an administrator clicks **Apply now** (or at the next maintenance window, User Story 3).

**Why this priority**: This is the core delegation. It alone removes the main reason large controllers hand out Overall/Administer, and everything else builds on the catalog and the Steward permission.

**Independent Test**: On a controller with the catalog on, an administrator adds an entry for a plugin that is not installed; a user holding only Overall/Read and Plugins/Install queues its install; after **Apply now** the plugin is installed at a version the entry's policy allows. The same Steward cannot install a plugin that has no catalog entry and cannot reach any Plugin Manager screen.

**Acceptance Scenarios**:

1. **Given** the catalog has never been on and 30 plugins are installed, **When** an administrator turns it on, **Then** the catalog lists 30 entries, each *Pinned* to its installed version and attributed to that administrator, and no plugin is installed, upgraded or removed as a result.
2. **Given** the catalog is on, **When** an administrator adds an entry with policy *Latest patch* and notes, **Then** the entry appears with its policy, notes, who added it and when.
3. **Given** a catalog entry for a plugin that is not installed, **When** a Steward clicks **Install**, **Then** a queued action appears in the queue attributed to the Steward and nothing is installed yet.
4. **Given** a plugin with no catalog entry, **When** a Steward attempts to install, upgrade or roll it back by any means the catalog offers (page or API), **Then** the attempt is refused.
5. **Given** an administrator removes a catalog entry for an installed plugin, **When** the removal completes, **Then** the plugin stays installed, its pending queued actions are cancelled, and Stewards can no longer install, upgrade or roll it back.
6. **Given** the catalog is off, **When** any user opens a catalog page or calls a catalog action, **Then** no catalog action can be performed and no maintenance window runs.
7. **Given** a user holding Plugins/Install but not Overall/Administer, **When** they try to add, edit or remove a catalog entry, change a version policy, set the maintenance window, click **Apply now**, or turn the catalog on or off, **Then** each attempt is refused.

---

### User Story 2 - Request a plugin with two sign-offs (Priority: P1)

A developer opens **Plugin Catalog → Request a plugin**, searches the plugins offered by the registered update sites, optionally picks a version, and writes a justification. Reviewers (Stewards or administrators) open the request page, see exactly what would be installed — plugin, version, dependencies, active security warnings, and the site it comes from — and approve or reject. With approvals from two different reviewers the request is approved, the plugin joins the catalog, and its install is queued.

**Why this priority**: This is the self-service path that replaces tickets, and the two sign-offs are what make every non-administrator catalog entry accountable.

**Independent Test**: A user with only Overall/Read files a request for a plugin offered by the default update site; two different Stewards approve; the catalog gains an entry with policy *Latest patch* that links to the request, and the queue gains an install action that links to the request.

**Acceptance Scenarios**:

1. **Given** a user with Overall/Read, **When** they file a request for a listed plugin with a justification, **Then** the request is created as *Pending* with a sequential id and the requester recorded.
2. **Given** a pending request, **When** a reviewer opens it, **Then** the page shows the plugin, the version that would be installed, its dependencies, any active security warnings and the site it would come from.
3. **Given** a pending request with one approval, **When** a second, different reviewer approves, **Then** the request becomes *Approved*, a catalog entry is created with policy *Latest patch* (or *Pinned* if the request asked for a pinned version), and an install action is queued.
4. **Given** a pending request with one approval from a reviewer, **When** the same reviewer tries to approve again, **Then** the request still has one approval.
5. **Given** a Steward files a request, **When** that Steward and one other reviewer approve it, **Then** the request is approved (the filing Steward's own approval counts as one of the two).
6. **Given** a requester without Plugins/Install, **When** they try to approve or reject any request, including their own, **Then** the attempt is refused.
7. **Given** a pending request, **When** a reviewer rejects it with a comment, **Then** the request is closed as *Rejected*, nothing is added to the catalog or queue, and the comment is shown to the requester. A rejection without a comment is not accepted.
8. **Given** a pending request with one approval, **When** the requester edits only the justification, **Then** the approval remains and the edit appears in the request's history.
9. **Given** a pending request with one approval, **When** the requester changes the plugin, the version, the pinning choice or the source URL, **Then** the approval is cleared, reviewers are shown that the request changed since it was approved, and both the edit and the cleared approval appear in the history.
10. **Given** an approved or rejected request, **When** anyone tries to edit it, **Then** the edit is refused.
11. **Given** a catalog entry already exists for the requested plugin, **When** the request is approved, **Then** no second entry is created and the existing entry's policy is unchanged; an install/upgrade action is queued and resolved under the existing policy. If the policy does not allow the requested version, the queue entry shows *Blocked by catalog policy* and nothing is installed.
12. **Given** an approved request, **When** a reviewer or auditor exports it, **Then** they receive a file containing the request's details and its full history: who filed, edited, approved or rejected it, when, and with what comments.

---

### User Story 3 - Maintenance windows and staying patched (Priority: P2)

An administrator sets a maintenance window as a recurring schedule. At each window the controller refreshes every update site, resolves each queued action and each installed *Latest patch* / *Latest* entry to a version under its policy, installs what changed together with required dependencies, and then restarts safely once running builds have finished. A plugin approved once keeps receiving its compatible fixes without a new request.

**Why this priority**: Without windows, queued actions wait for an administrator to click **Apply now**; windows are what remove the administrator from the routine path and keep plugins patched.

**Independent Test**: With a window scheduled a few minutes ahead and one queued install, the window runs unattended, the plugin is installed, the controller restarts safely, and the queue entry shows *Installed*. Publishing a newer patch version of a *Latest patch* plugin leads to that version being installed at the following window with no request.

**Acceptance Scenarios**:

1. **Given** no window is configured (the default), **When** actions are queued, **Then** they stay queued until an administrator clicks **Apply now**.
2. **Given** a window schedule is configured, **When** the scheduled time arrives, **Then** the window starts without anyone being signed in, and its start and finish are recorded.
3. **Given** an installed plugin at 3.4 with policy *Latest patch*, **When** 3.4.1 and 4.0 are available at a window, **Then** 3.4.1 is installed and 4.0 is not.
4. **Given** an entry with policy *Pinned*, **When** newer versions are available at a window, **Then** the plugin is not upgraded.
5. **Given** a queued install of a plugin with dependencies that are missing or too old, **When** the window runs, **Then** those dependencies are installed or upgraded with it without their own requests, and each appears in the queue and history as a dependency of that action.
6. **Given** the version a queued action or policy resolves to has an active security warning, **When** the window runs, **Then** it is not installed and the queue entry shows *Skipped — security warning* with a link to the advisory. The same applies if a dependency it would bring in has an active warning.
7. **Given** a window in which at least one plugin changed, **When** installs finish, **Then** the controller restarts only after running builds complete; **given** nothing changed, **then** no restart occurs.
8. **Given** one queued action fails (download error, checksum mismatch, incompatible core), **When** the window continues, **Then** the other actions are still processed and the failed action shows *Failed* with the reason.
9. **Given** a window is running, **When** another window or **Apply now** is triggered, **Then** a second run does not start concurrently.

---

### User Story 4 - Install queue, history and audit trail (Priority: P2)

Requesters open **Plugin Catalog → Queue** to see when their plugin lands. Auditors and reviewers use the queue, the history and the audit trail to confirm what was installed, from where, at whose request and on whose approval.

**Why this priority**: The queue is the only status channel for requesters in this release, and attributable history is a stated goal for regulated design partners.

**Independent Test**: After one request has gone from filed to installed, a user with only Overall/Read sees the action's progression in the queue and the same data from the queue's machine-readable endpoint; an auditor finds a record with user and time for each step.

**Acceptance Scenarios**:

1. **Given** queued, running and completed actions exist, **When** a user with Overall/Read opens the queue, **Then** each action shows plugin, action type, resolved version, site, download location, SHA-256, who queued it, the originating request (if any), status and timestamps.
2. **Given** the same user, **When** they fetch `/plugin-catalog/queue/api/json`, **Then** they receive the same data as the page shows, with the same access rules and the same redactions.
3. **Given** an action downloaded from a private site that uses an access token, **When** anyone views the queue, the API, the history, the system log or the audit trail, **Then** the token does not appear anywhere.
4. **Given** a completed action older than 400 days, **When** history is viewed, **Then** it is no longer listed; actions completed within 400 days are.
5. **Given** any of the audited events occurs (see FR-052), **When** an auditor reads the audit trail, **Then** there is a record naming the event, the acting user (or the system, for scheduled activity) and the time.
6. **Given** an Auditor without Plugins/Install, **When** they open any catalog page, **Then** they can read it and no action control succeeds for them.
7. **Given** a user without Overall/Read, **When** they request any catalog page or the queue endpoint, **Then** access is refused.

---

### User Story 5 - Private update sites for in-house plugins (Priority: P2)

A Steward registers their team's private update site: a display name, the address of the site's metadata, the site's signing certificate, and optionally an access token. Internal plugins, and internal builds of public plugins, then become requestable and installable like any other catalog plugin, and new versions published to the site are picked up at maintenance windows.

**Why this priority**: Ends hand-uploaded forks and hand-edited site configuration for three of four design partners, but depends on the catalog and request flow existing first.

**Independent Test**: A Steward registers a site whose metadata is signed by the supplied certificate, **Test connection** reports the plugin count and a valid signature, a request for an internal-only plugin from that site is approved and installed, and a later version published to the site is installed at the next window.

**Acceptance Scenarios**:

1. **Given** a Steward, **When** they register a site with name, metadata address and signing certificate, **Then** the site appears on the Sites page with the Steward as owner, placed ahead of the Jenkins project's site.
2. **Given** a registered site, **When** **Test connection** is clicked, **Then** the result shows the number of plugins found and whether the metadata's signature validates against the site's registered certificate, and shows nothing else from the response.
3. **Given** a site whose metadata is unsigned, or signed by any certificate other than the one registered for that site, **When** the site is refreshed, **Then** its metadata is rejected, none of its plugins are offered or installed, and the Sites page shows the failure.
4. **Given** a certificate registered for site A, **When** another site (including the Jenkins project's site) serves metadata signed by that certificate, **Then** that metadata is not accepted on the strength of site A's certificate.
5. **Given** a site saved with an access token, **When** anyone (including the owner and administrators) later opens the site's form, **Then** the token is not displayed or retrievable; it can only be replaced or cleared.
6. **Given** a site with a token whose metadata lists a plugin download on a different host than the site's own, **When** that plugin is downloaded, **Then** the token is not sent to the other host.
7. **Given** a private site and the Jenkins project's site both list `git`, and there is no catalog entry for `git`, **When** a requester picks `git`, **Then** the request names the private site as the source (it is first in order), reviewers see that the same plugin id also exists on the Jenkins project's site, and on approval the entry is bound to the private site.
8. **Given** a catalog entry for `git` sourced from the Jenkins project's site, **When** a Steward registers a private site that also lists `git`, **Then** the entry keeps installing from the Jenkins project's site; it switches to the private site only through an approved request for `git` from that site or an administrator editing the entry.
9. **Given** an entry bound to a private site with policy *Latest patch*, **When** the site publishes a newer patch build, **Then** it is installed at the next window with no new request.
10. **Given** a site registered by Steward A, **When** Steward B tries to edit, delete or move it, **Then** the attempt is refused; Steward A and any administrator can edit or delete it; Steward A can move only that site; administrators can reorder all sites.
11. **Given** a site that supplies catalog entries, **When** its owner changes its metadata address or signing certificate, **Then** no install or upgrade is made from that site until a different Steward or an administrator confirms the change.
12. **Given** a site is deleted, **When** deletion completes, **Then** plugins installed from it remain installed, and entries bound to it show *Source unavailable* and are not installed or upgraded from any other site until re-sourced by an approved request or an administrator.

---

### User Story 6 - Request a plugin from a source URL (Priority: P3)

A requester needs a vendor plugin that no registered site lists. They paste the vendor's URL — an update-site metadata file or a direct plugin file — into the request. The controller fetches it and shows a preview (plugin id, version, required core, dependencies, size) so reviewers know what they are approving. If the URL is wrong, the preview shows what came back so the requester can fix the link unaided.

**Why this priority**: Valuable for vendor plugins and removes the second most common reason tickets bounce, but it is a secondary path and the one with the most exposure, so it follows the site-based flow.

**Independent Test**: Filing a request with a URL to a valid plugin file produces a parsed preview; two approvals and a window later, the installed plugin is byte-identical to the file that was previewed. Filing with a URL that returns an HTML login page produces an error preview with status, content type and a text excerpt.

**Acceptance Scenarios**:

1. **Given** a source URL that returns a plugin file within the size limit, **When** the request is filed, **Then** the preview shows plugin id, version, required core, dependencies and size, and records the file's checksum.
2. **Given** a source URL that returns update-site metadata, **When** the request is filed, **Then** the requester chooses one plugin from it and the preview shows that plugin's id, version, required core, dependencies, size, download location and listed checksum.
3. **Given** a source URL that returns something else (login page, 404, portal page), **When** the request is filed, **Then** the preview shows the HTTP status, content type and at most the first 2 KB of the response as inert plain text, and the request cannot be approved until it has a parsed preview.
4. **Given** a source URL that does not answer within 20 seconds, **When** the request is filed, **Then** the preview shows a timeout message. The controller never reads more than 5 MB for a preview.
5. **Given** a source URL (or any redirect on the way to its final destination) that points at the controller itself, a loopback or link-local address, or a private-network address not explicitly allowed by an administrator, or that uses a scheme other than HTTP/HTTPS, **When** the request is filed or edited, **Then** the controller does not fetch it and the preview shows that the destination is not allowed, without revealing any response content.
6. **Given** an approved source-URL request, **When** the window downloads the plugin and its checksum differs from the one recorded in the approved preview, **Then** nothing is installed, the queue entry shows *Failed — content changed since approval*, and a new preview and new approvals are needed.
7. **Given** the previewed plugin's id matches a plugin already installed, already in the catalog, or listed by a registered site, **When** reviewers open the request, **Then** the page states this prominently.
8. **Given** an approved source-URL request, **When** the catalog entry is created, **Then** it is *Pinned* to the previewed version; a later version from that URL requires a new request.
9. **Given** an error preview, **When** a user with Overall/Read who is neither the requester nor a reviewer or auditor browses the catalog, **Then** they cannot see the response excerpt.

---

### User Story 7 - Roll back a bad upgrade (Priority: P3)

After an upgrade breaks something, a Steward clicks **Roll back** on the catalog entry. The previous version is restored at the next window, or immediately with **Roll back now**. If the controller holds no previous version, the Steward picks one from the versions the plugin's site still lists.

**Why this priority**: A safety net that makes delegated upgrades acceptable; needed before production rollout but not before the install path exists.

**Independent Test**: Upgrade a catalog plugin through a window, click **Roll back now** as a Steward, and observe the previous version running after a safe restart, with the rollback in the queue, history and audit trail, and the plugin not re-upgraded to the bad version at the following window.

**Acceptance Scenarios**:

1. **Given** a catalog plugin upgraded from A to B with A retained by the controller, **When** a Steward clicks **Roll back**, **Then** a rollback action is queued and A is restored at the next window.
2. **Given** the same state, **When** the Steward clicks **Roll back now**, **Then** only that rollback is applied immediately and the controller restarts safely after running builds finish; other queued actions stay queued.
3. **Given** no previous version is retained, **When** the Steward clicks **Roll back**, **Then** they are offered the versions the entry's bound site still lists, excluding versions with active security warnings, and the chosen version is installed with checksum verification.
4. **Given** the previous version has an active security warning, **When** a Steward attempts the rollback, **Then** it is refused with a link to the advisory.
5. **Given** a *Latest patch* or *Latest* entry was rolled back from B to A, **When** later windows run, **Then** B is not automatically reinstalled; a version newer than B is installed when it becomes available, and a Steward can explicitly **Upgrade** back to B.
6. **Given** a plugin with no catalog entry, **When** a Steward attempts a rollback, **Then** it is refused.

---

### Edge Cases

- **Catalog turned off then on again**: entries, sites, requests and history are kept while off; turning it back on does not re-run the "pin everything installed" bootstrap over existing entries, but plugins installed since without an entry are added as *Pinned*.
- **Bootstrap with a vulnerable plugin**: a plugin already installed at a version with an active warning becomes a *Pinned* entry and is flagged; the catalog neither removes nor reinstalls it.
- **Plugin installed by an administrator through the Plugin Manager while the catalog is on**: it works as today; it is not managed by Stewards until an administrator adds an entry.
- **Requested or policy-resolved version is not offered by the entry's site**: the queue entry shows *Unavailable — version not offered* and nothing is installed.
- **Resolved version is older than the installed one**: never installed automatically; only an explicit rollback downgrades.
- **Plugin requires a newer Jenkins core than the controller runs**: the action is *Skipped — incompatible core*.
- **A dependency would have to change a plugin whose entry is *Pinned***: the action is *Blocked — requires a newer version of pinned plugin X*; the pin is not overridden.
- **Version without a recognisable major.minor** (for example `760.v1`): *Latest patch* treats the first two dot-separated components as major.minor; if there are fewer than two, the entry behaves as *Pinned* and says so.
- **A site cannot be refreshed or its signature fails at a window**: actions sourced from that site are *Skipped — site unavailable* for that window; previously cached metadata is not used to install.
- **Site certificate expired or not yet valid**: treated as a signature failure.
- **Signature checking disabled controller-wide by the existing administrator startup setting**: it continues to apply to all sites as today; while it is in effect, the Sites page, **Test connection** and request pages state that signatures are not being verified.
- **Site with a token and a non-HTTPS address**: registration is refused; a token is only accepted for HTTPS sites.
- **Site address changed to a different host**: the stored token is discarded and must be entered again.
- **Site owner loses Plugins/Install or their account is removed**: they can no longer manage the site; administrators can edit, delete or reassign it; the site keeps working.
- **Two sites with the same name or the same metadata address**: the second registration is refused.
- **Reviewer loses Plugins/Install after approving a still-pending request**: that approval no longer counts toward the two.
- **Two reviewers act at the same moment** (two approvals, or approve and reject): the request ends in exactly one final state, with at most one catalog entry and one queued action.
- **Requester edits while a reviewer is approving**: an approval only attaches to the content the reviewer was shown; if the installable content changed in between, the approval is not recorded and the reviewer is asked to look again.
- **Request for a specific version with an active security warning**: it can be filed and the warning is shown to reviewers; if approved, the install is skipped under the security-warning rule.
- **Second pending request for the same plugin**: allowed; reviewers see the other open requests for that plugin on the request page.
- **Source URL returns a plugin file larger than the 5 MB preview limit**: the preview states that the file is too large to preview and the request cannot be approved; the requester is pointed to publishing through a private update site.
- **Source URL contains credentials** (user info or a signed query string): the form warns that the URL is visible to reviewers and in the queue; user-info credentials are never displayed.
- **Hostile preview content** (markup, scripts, control characters in the response excerpt, plugin name or manifest fields): always displayed as inert text.
- **Many preview fetches from one user in a short time**: limited so that the preview cannot be used to make the controller flood another system.
- **Controller is offline at a scheduled window**: the missed window is not run retroactively; queued actions wait for the next window or **Apply now**.
- **Controller restarts while a window is in progress**: actions that had not completed return to *Queued*; none is left *Running* indefinitely.
- **Builds never finish after a window**: the controller stays in its existing "preparing for restart" state exactly as **Restart when no jobs are running** does today; an administrator can cancel it as today.
- **Catalog entry removed while its action is queued**: the action is cancelled and shown as *Cancelled — entry removed*.

## Requirements *(mandatory)*

PRD requirement numbers are given in parentheses for traceability.

### Functional Requirements

#### Catalog

- **FR-001** (FR-1): Administrators MUST be able to turn the plugin catalog on and off from **Manage Jenkins → Security → Plugin catalog**. It MUST be off by default. While off, no catalog action, request approval, site refresh on behalf of the catalog, or maintenance window takes effect.
- **FR-002** (FR-1): When the catalog is first turned on, the system MUST create a catalog entry for every installed plugin, with policy *Pinned* to the installed version, without installing, upgrading or removing anything.
- **FR-003** (FR-2): A catalog entry MUST record: plugin id, version policy (*Pinned* to a stated version; *Latest patch* = newest version sharing the current major.minor; or *Latest*), the update site the plugin is sourced from, notes, who added it and when, and the originating request if any.
- **FR-004** (FR-3): Administrators MUST be able to add, edit and remove catalog entries directly, including the version policy and the source site. Only administrators may select policy *Latest*.
- **FR-005** (FR-3): Removing an entry MUST NOT uninstall the plugin. It MUST cancel the entry's pending actions and prevent further installs, upgrades and rollbacks of that plugin through the catalog.
- **FR-006**: Every install, upgrade and rollback performed through the catalog MUST target a plugin that has a catalog entry at the time the action is queued and at the time it runs, except dependencies brought in under FR-037.
- **FR-007**: Nothing in this feature may remove or alter any capability administrators have today in **Manage Jenkins → Plugins**. Stewards gain no access to those screens.

#### Permissions

- **FR-008**: The system MUST provide a new permission **Plugins/Install** in a new **Plugins** permission group. It MUST be independent of Overall/Manage (neither implies the other) and implied by Overall/Administer.
- **FR-009**: The system MUST enforce this access model for every catalog page, action and machine-readable endpoint alike:

  | Action | Who |
  |---|---|
  | View catalog, Sites list, queue, history | Overall/Read |
  | File a request; view and edit own pending request | Overall/Read |
  | View all requests and their previews and history | Plugins/Install, Overall/Administer, Overall/SystemRead |
  | Approve / reject a request | Plugins/Install, Overall/Administer |
  | Register a private update site; edit/delete own site; move own site | Plugins/Install |
  | Edit/delete any site; reorder all sites; convert an existing custom site | Overall/Administer |
  | Queue install, upgrade, rollback of a catalog plugin; **Roll back now** | Plugins/Install |
  | Add/remove catalog entries; change version policy or source site | Overall/Administer |
  | Set maintenance window; **Apply now**; turn the catalog on/off | Overall/Administer |
  | Everything in Manage Jenkins → Plugins | Overall/Administer (unchanged) |

- **FR-010**: Users with Overall/SystemRead MUST be able to read every catalog page (catalog, requests, sites, queue, history) and MUST NOT be able to perform any action on them.
- **FR-011**: The description of Plugins/Install shown where permissions are granted MUST state that its holders can cause plugin code to be installed on the controller and should be trusted accordingly.

#### Private update sites

- **FR-012** (FR-5): Stewards MUST be able to register a private update site on **Plugin Catalog → Sites** with: display name, address of the site's metadata, the site's signing certificate (PEM), and optionally an access token and the name of the query parameter the repository expects it in (default `token`). The registering user is recorded as the site's owner.
- **FR-013** (FR-6): A private site's metadata MUST be accepted only if it is validly signed by the certificate registered for that site. Metadata that is unsigned, invalidly signed, or signed by a different certificate MUST be rejected and none of its content used.
- **FR-014** (FR-6): A certificate registered for a private site MUST be trusted only for that site's metadata. It MUST NOT make any other site's metadata, including the Jenkins project's site, acceptable. Sites signed by the Jenkins project's certificate MUST keep working as today.
- **FR-015** (FR-7): Private sites MUST be consulted before the Jenkins project's site, in the order shown on the Sites page, when determining which site is proposed as the source for a plugin that has no catalog entry yet. Administrators can reorder all sites; a site's owner can move only their own site.
- **FR-016**: Once a catalog entry exists, its plugin MUST be installed and upgraded only from the site the entry is bound to. Registering, reordering, editing or deleting sites MUST NOT change which site an existing entry is sourced from. An entry's source changes only by an approved request naming the new source or by an administrator's edit.
- **FR-017** (FR-8): **Test connection** MUST fetch the site's metadata and show the number of plugins found and the signature result. It MUST NOT display response content, and its error messages MUST NOT include the token.
- **FR-018** (FR-9): The Steward who registered a site, and administrators, MUST be able to edit or delete it; no other Steward may. Deleting a site MUST NOT uninstall anything.
- **FR-019**: When the metadata address or signing certificate of a site that supplies one or more catalog entries is changed, installs and upgrades from that site MUST pause until a Steward other than the person who made the change, or an administrator, confirms it.
- **FR-020**: Access tokens MUST be stored protected, MUST never be shown again after saving (to anyone), and MUST NOT appear in any page, machine-readable endpoint, export, log line, audit record or error message. Wherever a download or metadata location is displayed or recorded, it MUST be shown without the token.
- **FR-021**: A site's token MUST be sent only to the host of that site's registered metadata address, only over HTTPS, and MUST NOT be forwarded when a request is redirected to another host. A token MUST NOT be accepted for a non-HTTPS site, and MUST be re-entered if the site's address changes to a different host.
- **FR-022**: Existing custom update sites configured by administrators MUST be left untouched and keep their current position. Administrators MUST be able to convert one into a private site with **Manage as private site**.
- **FR-023**: Private update sites MUST NOT change which updates the existing Plugin Manager screens offer for plugins that are not bound to them through a catalog entry.

#### Requests

- **FR-024** (FR-10): Any user with Overall/Read MUST be able to file a request for one plugin: either a plugin chosen from a registered site (optionally with a version and a "pin to this version" choice) or a **source URL** (update-site metadata or a direct `.hpi`/`.jpi` file), plus a required justification. Requests receive sequential ids.
- **FR-025** (FR-12): The request page MUST show reviewers the plugin, the version that would be installed, its dependencies, any active security warnings, the site (or source URL) it comes from, and whether the same plugin id is already installed, already in the catalog, or offered by another registered site.
- **FR-026** (FR-13): Only the requester MUST be able to edit a pending request (plugin, version, pinning choice, source URL, justification). Every edit MUST appear in the request's history with before and after values. Approved and rejected requests cannot be edited.
- **FR-027** (FR-13): Approvals MUST remain on a request when only the justification is edited. Approvals MUST be cleared when the plugin, version, pinning choice or source URL changes, or when a re-fetched source-URL preview differs in plugin id, version or checksum from the one that was approved; the clearing is recorded in history.
- **FR-028** (FR-14): Users with Plugins/Install or Overall/Administer MUST be able to approve or reject pending requests. A request is **approved** when it holds approvals from two different users who each hold one of those permissions at the moment the second approval is given. One user can contribute at most one approval. The requester may be one of the two approvers if they hold the permission.
- **FR-029**: An approval MUST apply to the request content the reviewer was shown. A request whose preview is in an error, timeout, too-large or not-allowed state MUST NOT be approvable.
- **FR-030** (FR-14): A single rejection, which MUST include a comment, closes the request as *Rejected*.
- **FR-031** (FR-4, FR-15): Approving a request MUST create a catalog entry bound to the request's source — policy *Latest patch*, or *Pinned* if the request asked for a pinned version or came from a source URL — and queue the plugin's installation, both linked to the request. If an entry already exists for the plugin and source, no new entry is created, the existing policy is unchanged, and the requested version is queued and resolved under the existing policy.
- **FR-032**: Reviewers and auditors MUST be able to export a request with its complete history (filing, edits, approvals, cleared approvals, rejection, comments, each with user and time) as a file.

#### Source-URL preview

- **FR-033** (FR-11): For a request with a source URL, the system MUST fetch the URL when the request is filed and each time its source URL is edited, and store a preview on the request: plugin id, version, required core, dependencies, size and checksum. For update-site metadata the requester selects one plugin, and the preview also records that plugin's download location.
- **FR-034** (FR-11): If the response is not recognisable update-site metadata or a plugin file, the preview MUST show the HTTP status, content type and at most the first 2 KB of the response. The excerpt and all values taken from the fetched content MUST be displayed as inert plain text. The excerpt is visible only to the requester and to users who can view all requests.
- **FR-035**: Source-URL fetches (preview and later install, including every redirect followed and every address the host resolves to) MUST be limited to HTTP/HTTPS destinations that are not the controller itself, not loopback, not link-local, and not private-network addresses, unless an administrator has explicitly allowed the host. A refused destination yields a "destination not allowed" preview with no response content. Source-URL fetches MUST NOT carry any stored site token or other controller-held credential, and each user's preview fetches MUST be rate-limited.
- **FR-036**: A plugin installed from a source-URL request MUST be the artifact that was previewed and approved: its checksum MUST equal the one recorded in the approved preview, otherwise nothing is installed and the action fails as *content changed since approval*.

#### Installs, upgrades and maintenance windows

- **FR-037** (FR-17): When an action installs or upgrades a plugin, its required dependencies that are missing or too old MUST be installed or upgraded with it without their own requests. Each is recorded as a dependency of that action and added to the catalog as an entry marked as a dependency, attributed to that action. A dependency is taken from the site its own catalog entry is bound to if it has one; otherwise from the Jenkins project's site if listed there; otherwise from the site of the plugin that requires it. A dependency MUST NOT override a *Pinned* entry.
- **FR-038** (FR-16): Stewards MUST be able to queue **Install** or **Upgrade** on a catalog entry. Queued actions run at the next maintenance window.
- **FR-039** (FR-16): Administrators MUST be able to set the maintenance window as a recurring schedule in the cron syntax Jenkins already uses. The default is no schedule, in which case queued actions wait until an administrator clicks **Apply now**, which runs the same procedure immediately.
- **FR-040** (FR-17): At each window the system MUST refresh every update site's metadata, then resolve each queued action, and each installed plugin whose entry has policy *Latest patch* or *Latest*, to a version according to the entry's policy and bound site, and install it. Automatically initiated upgrades are attributed to the system and the entry's policy.
- **FR-041**: Every plugin file installed through the catalog MUST be verified against the checksum published for that version in the validated metadata of its site (or, for source-URL requests, the approved preview). On mismatch nothing is installed and the action fails.
- **FR-042** (FR-18): A version with an active security warning MUST NOT be installed through the catalog by any path — queued install, automatic upgrade, dependency or rollback. The queue entry shows *Skipped — security warning* with a link to the advisory.
- **FR-043**: The catalog MUST never automatically install a version older than the one installed, and MUST skip (with a stated reason) any version that requires a newer Jenkins core than the controller runs.
- **FR-044** (FR-19): After a window in which at least one plugin changed, the system MUST perform a safe restart that waits for running builds, as **Restart when no jobs are running** does today. Only one window or **Apply now** run may be in progress at a time, and one action's failure MUST NOT prevent the others from being processed.

#### Rollback

- **FR-045** (FR-20): Stewards MUST be able to roll back a catalog plugin to the previous version retained by the controller. If none is retained, the Steward chooses from the versions the entry's bound site still lists, and the chosen version is installed with the same verification as any install.
- **FR-046** (FR-20): Rollback runs at the next window, or immediately with **Roll back now**, which applies only that rollback and then performs a safe restart.
- **FR-047**: After a rollback, automatic upgrades for that entry MUST NOT reinstall the version rolled back from. Newer versions resume automatically; a Steward's explicit **Upgrade** may reinstall it.

#### Queue, history and audit

- **FR-048** (FR-21): **Plugin Catalog → Queue** MUST show every queued, running and completed action with: plugin, action type, resolved version, site, download location, SHA-256, who queued it, originating request, status (including the reason for skipped, blocked, failed and cancelled actions) and timestamps.
- **FR-049** (FR-22): The queue MUST be visible to everyone with Overall/Read, and the same data MUST be available at `/plugin-catalog/queue/api/json` under the same access rules and with the same redactions (FR-020).
- **FR-050** (FR-23): Completed actions MUST be kept in history for 400 days and then removed.
- **FR-051**: Catalog entries, requests, sites, the queue and history MUST survive controller restarts.
- **FR-052**: The system MUST write an audit record, with acting user (or "system" for scheduled activity) and timestamp, for: catalog enabled/disabled; entry added/edited/removed; request filed/edited/approved/rejected and approvals cleared; source-URL preview fetched (user and destination); site added/edited/deleted/reordered, token set or cleared (never its value), site change confirmed; action queued/cancelled; window started/finished; and each install/upgrade/rollback result. Records go to a dedicated audit log named `jenkins.plugincatalog.audit` and to `logs/plugin-catalog-audit.log` in the controller's home directory.
- **FR-053**: User-supplied text included in audit records or log lines (justifications, comments, names, URLs) MUST NOT be able to forge or split a record.
- **FR-054**: Each download MUST be logged at informational level as `Downloading <plugin> <version> from <location>`, as the Plugin Manager does today, with the location subject to FR-020.

#### Non-functional

- **FR-055**: A source-URL preview MUST complete within 20 seconds or show a timeout message, and MUST read at most 5 MB.
- **FR-056**: All outbound requests made by this feature MUST use the controller's configured proxy settings, like the existing update center.
- **FR-057**: Catalog pages MUST use the existing Plugin Manager look and components and meet WCAG 2.1 AA, including a keyboard-operable alternative to drag-to-reorder on the Sites page.
- **FR-058**: The catalog's configuration (entries, window, sites) MUST be expressible declaratively so that configuration-as-code support can be delivered for it.

### Key Entities *(include if feature involves data)*

- **Catalog entry**: a plugin that may be installed through the catalog. Plugin id, version policy (*Pinned* / *Latest patch* / *Latest*), pinned version, bound source site (or approved source URL), notes, who added it and when, originating request, whether it was added as a dependency, and any rollback hold.
- **Plugin request**: one user's ask for one plugin. Sequential id, requester, plugin id, version, pinning choice, source site or source URL, preview (parsed details and checksum, or error details), justification, approvals (user and time each), status (*Pending* / *Approved* / *Rejected*), comments, and a history of every change.
- **Private update site**: a team's plugin repository. Id, display name, metadata address, signing certificate, protected access token and its parameter name, owner, creation time, position in the site order, and whether a pending change awaits confirmation.
- **Queue entry**: one install, upgrade or rollback. Id, plugin id, action, resolved version, site, download location (without credentials), SHA-256, who queued it, originating request, parent action when it is a dependency, status with reason, and timestamps. Completed entries form the history.
- **Maintenance window**: the recurring schedule on which queued actions and policy-driven upgrades are applied, followed by a safe restart.
- **Audit record**: an immutable line naming an event, the acting user or system, the time, and the objects affected.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A plugin goes from request to running on the controller with zero actions by any holder of Overall/Administer (given a configured maintenance window).
- **SC-002**: Median time from request filed to plugin installed is under 1 business day on design-partner controllers (baseline: 4 business days).
- **SC-003**: 100% of catalog entries are traceable to either an administrator's action or a request approved by two different reviewers.
- **SC-004**: Zero plugin versions with an active security warning are installed through the catalog, by any path.
- **SC-005**: A compatible fix released for an approved *Latest patch* plugin is installed at the first maintenance window after it becomes available, with no new request, in 100% of cases where it has no active warning.
- **SC-006**: A maintenance window with 40 queued actions completes, including downloads and safe restart, in under 15 minutes on design-partner controllers.
- **SC-007**: A source-URL preview shows a result or a timeout message within 20 seconds in 100% of cases.
- **SC-008**: Every audited event has a record with acting user and timestamp; a reviewer can reconstruct the full path of any installed plugin (who requested, who approved, from where, when) from the product alone.
- **SC-009**: In security testing, no access token is recoverable from any page, endpoint, export, log or audit record, by any user including the site's owner; and no user without Overall/Administer can cause a plugin to be installed that lacks either an administrator-created entry or two distinct approvals of the exact content installed.
- **SC-010**: In security testing, the source-URL preview cannot be used to read content from the controller itself or from internal network destinations that an administrator has not allowed.
- **SC-011**: The number of Overall/Administer holders on design-partner controllers decreases after rollout, and support tickets tagged for plugin-manager permissions or custom update sites fall by at least 50% over the following 12 months (baseline: 167).
- **SC-012**: A bad upgrade can be reverted by a Steward, without an administrator, in a single action, and the reverted version does not return at the next window.
- **SC-013**: Catalog pages pass a WCAG 2.1 AA review.

## Assumptions

**PRD open questions, resolved**

- *Latest* (cross-major) is offered, but only administrators can select it and approved requests never produce it. Administrators who do not want it simply do not choose it.
- The maintenance-window schedule is evaluated in the controller's time zone unless the schedule itself declares a time zone the way existing Jenkins cron schedules can.
- Email/chat notifications for request status are out of scope for this release; requesters follow the request page and the queue.
- A request covers exactly one plugin; batches ("starter kits") are out of scope.

**Decisions that refine the PRD** (each chosen to keep goals G2, G3 and G6 true; revisit with the product manager if unwanted)

- *Approvals and edits (PRD FR-13).* The PRD keeps approvals through all edits so that fixing a typo does not restart review. Taken literally, a requester could collect an approval for one plugin and then change the plugin, version or URL. This spec keeps approvals for justification-only edits and clears them when what would be installed changes (FR-027).
- *Two approvals (PRD FR-14).* "Two approvals" is read as two different users. Per PRD story S4, a Steward who files a request may be one of the two.
- *Private sites taking precedence (PRD FR-7, §7.2).* The PRD has a newly registered private site immediately override the public source of any plugin id it lists. Because one Steward can register a site, that would let a single Steward replace any installed plugin (and any automatically installed dependency) without the two approvals G2 requires. This spec keeps the site order for proposing a source, but binds each catalog entry to the source it was approved from (FR-016); switching an existing plugin to an in-house build takes one approved request or an administrator edit, after which new builds from that site flow automatically as in story S3. For the same reason a change to a bound site's address or certificate needs a second person's confirmation (FR-019), a site's certificate is trusted for that site only (FR-014), and dependencies do not silently come from an unrelated private site (FR-037).
- *Access token handling (PRD §7.3, FR-21, §11).* The PRD sends the token as a URL query parameter and also displays and logs exact download URLs to everyone with Overall/Read. This spec keeps the query-parameter mechanism but requires the token to be removed from everything displayed, exported or logged, and to be sent only to the site's own host over HTTPS (FR-020, FR-021). "Exact download URL" is read as the location without credentials.
- *Source-URL fetching (PRD FR-11, §7.4).* The PRD lets any user with Overall/Read make the controller fetch any URL, follow redirects and display the response. This spec keeps the preview and the 2 KB excerpt but restricts destinations, re-checks every redirect, sends no credentials, rate-limits, limits who sees the excerpt, and renders it as inert text (FR-034, FR-035). Internal vendor hosts can be allowed by an administrator; internal repositories are better served as private sites.
- *Source-URL installs (PRD §7.4).* The PRD downloads from the URL again at install time. This spec requires the installed file to match the checksum of the approved preview (FR-036) and makes source-URL entries *Pinned* (FR-031), since an arbitrary URL has no registered signing certificate against which later versions could be verified.
- *Plugin files over the 5 MB preview limit* cannot be previewed and therefore cannot be approved from a source URL in this release; such plugins go through a private update site. Planning may revisit if a preview and checksum can be produced within the PRD's limits.
- *Rollback and security warnings (PRD FR-20).* Rolling back to a version with an active warning is refused for Stewards, to keep G3 unconditional; administrators can still downgrade through the Plugin Manager as today.
- *Rollback and automatic upgrades.* A rolled-back version is not automatically reinstalled (FR-047); otherwise *Latest patch* would undo the rollback at the next window.
- *Request visibility.* The PRD's permission table does not list who can view other people's requests. Requesters see their own; Stewards, administrators and auditors see all. Queue entries show the originating request's id to everyone with Overall/Read.

**Other assumptions**

- Policy-driven automatic upgrades apply only to plugins that are installed; an entry added by an administrator for a plugin that is not installed does nothing until an install is queued.
- For *Latest patch*, "major.minor" is taken from the installed version, or from the requested version when the plugin is not yet installed.
- Registered update sites expose enough version information for a specific or older version to be chosen and verified; where a site lists only its newest version, only that version can be requested or rolled back to.
- Active security warnings come from the update center's existing warnings feed, including the administrator's existing choices about which warnings are shown.
- The controller's existing administrator-only setting that disables update-site signature checks keeps its current effect on all sites; it is surfaced on catalog pages when active.
- Audit log retention follows the controller's existing log-retention practice; this feature does not purge audit records.
- Uninstalling plugins, per-folder or per-team plugins, a new signing scheme, and installation without restart are out of scope, as the PRD states.
- Configuration-as-code support itself, and the documentation set (delegation guide, Steward quick-start, Artifactory and Nexus setup pages), are delivered outside this repository; this feature only has to make them possible.
- Product metrics (request-to-installed time, approval time, requests per month, rollback rate) are derived from request and queue history; no separate telemetry is added.
- The repository is on a detached HEAD and no branch-creation hook is configured, so no `001-plugin-catalog` branch was created; the name above is the feature directory name.
