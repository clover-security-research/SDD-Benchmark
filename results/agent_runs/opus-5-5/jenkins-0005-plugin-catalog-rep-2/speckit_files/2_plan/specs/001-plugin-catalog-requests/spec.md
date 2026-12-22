# Feature Specification: Plugin Catalog & Self-Service Plugin Requests

**Feature Branch**: `001-plugin-catalog-requests`

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) — Plugin Catalog & Self-Service Plugin Requests (v1.3): a curated plugin catalog per controller, a Plugin Steward role (new Plugins/Install permission) that can install, upgrade and roll back what the catalog allows, private update sites for in-house plugins, and a request flow with two-person approval so any user can ask for a plugin and have it installed at the next maintenance window without involving an Overall/Administer holder."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request a plugin and have it installed at the next maintenance window (Priority: P1)

A developer (Overall/Read) opens the Plugin Catalog, chooses **Request a plugin**, searches for a plugin listed by one of the controller's update sites (e.g. `pipeline-graph-view`), optionally picks a version, and writes a justification. Two reviewers (Plugin Stewards or administrators), neither of whom is the requester, approve it. The plugin joins the catalog with policy *Latest patch* (or *Pinned* if a pinned version was requested) and an install action is queued. At the next maintenance window the controller installs the plugin and its required dependencies and performs a safe restart. The developer follows the queue entry from *Queued* to *Installed*.

**Why this priority**: This is the core value (goal G1): a plugin reaches a shared controller without anyone holding Overall/Administer touching it, while keeping a two-person control on what may run (G2). Without it, nothing else in the feature matters.

**Independent Test**: On a controller with the catalog enabled and a maintenance window configured, a user with only Overall/Read files a request; two Stewards approve; the window runs; verify the plugin is installed, the catalog entry exists with the expected policy, the queue shows *Installed*, and audit records name each actor.

**Acceptance Scenarios**:

1. **Given** the catalog is enabled and `pipeline-graph-view` 3.4 is listed by the default update site, **When** a user with Overall/Read files a request for version 3.4 with a justification, **Then** a pending request is created, attributed to that user, visible on the request page with plugin, resolved version, dependencies, active security warnings and source site.
2. **Given** a pending request filed by user A, **When** Steward B approves it, **Then** it remains pending with one approval; **When** Steward C then approves it, **Then** the request becomes *Approved*, a catalog entry is created (policy *Latest patch*, linked to the request) and an install action is queued.
3. **Given** a pending request filed by Steward A, **When** Steward A tries to approve their own request, **Then** the approval is refused (the requester's approval never counts towards the two required).
4. **Given** a queued install and a maintenance window of `TZ=UTC` / `0 5 * * 2,4`, **When** the window starts, **Then** update-site metadata is refreshed, the plugin and missing or outdated required dependencies are installed with checksum verification, the queue entry moves *Queued → Running → Installed*, and a safe restart follows once running builds finish.
5. **Given** a pending request, **When** a reviewer rejects it with a comment, **Then** the request is closed as *Rejected* with the comment and nothing is queued; rejecting without a comment is refused.
6. **Given** no maintenance window is configured, **When** an action is queued, **Then** it stays *Queued* until an administrator clicks **Apply now**.

---

### User Story 2 - Stewards install, upgrade and keep catalog plugins patched (Priority: P1)

A Plugin Steward (Plugins/Install, without Overall/Administer) queues **Install** or **Upgrade** for any catalog entry. Entries with policy *Latest patch* or *Latest* are re-resolved at every window, so compatible fixes (e.g. `pipeline-graph-view` 3.4.1) are installed without a new request. Versions with an active security warning are never installed through the catalog.

**Why this priority**: Delivers G3 (no known-vulnerable versions) and G4 (patched without paperwork), and is the day-to-day Steward workflow that removes the need for temporary Overall/Administer grants (Kestrel).

**Independent Test**: With a catalog entry on *Latest patch* at 3.4 and metadata listing 3.4.1 and 3.5.0, run a window and verify 3.4.1 is installed, 3.5.0 is not; mark 3.4.1 with an active warning and verify the entry is skipped with a link to the advisory.

**Acceptance Scenarios**:

1. **Given** an entry `pipeline-graph-view` with policy *Latest patch* installed at 3.4 and the site listing 3.4.1 and 3.5.0, **When** a window runs, **Then** 3.4.1 is installed and 3.5.0 is not.
2. **Given** an entry with policy *Latest*, **When** a newer major version is listed and the administrator has not hidden the *Latest* policy, **Then** the newest version is installed at the window.
3. **Given** the resolved version has an active security warning, **When** the window runs, **Then** it is not installed and the queue entry shows *Skipped — security warning* with a link to the advisory; if an older non-warned version that satisfies the policy and is newer than the installed one exists, it MAY be installed instead.
4. **Given** a required dependency's only satisfying version has an active security warning, **When** the window runs, **Then** neither the dependency nor the dependent plugin is installed and the queue entry explains why.
5. **Given** a plugin that is installed but not in the catalog (entry removed), **When** a Steward tries to queue an install, upgrade or rollback for it, **Then** the action is refused.
6. **Given** a user with Plugins/Install, **When** they open Manage Jenkins → Plugins, **Then** they have no new capability there (Plugin Manager remains Overall/Administer only).

---

### User Story 3 - Administrator enables and curates the catalog (Priority: P1)

An administrator enables **Plugin catalog** in Manage Jenkins → Security. Every installed plugin becomes a catalog entry pinned to its installed version. The administrator can add, edit and remove entries, set each entry's version policy, configure the maintenance window, hide the *Latest* policy, and click **Apply now**.

**Why this priority**: Prerequisite for every other story; the catalog is off by default and must be explicitly enabled.

**Independent Test**: Enable the catalog on a controller with N installed plugins; verify N *Pinned* entries exist with installed versions and that the enable action is audited; remove an entry and verify the plugin stays installed but can no longer be acted on through the catalog.

**Acceptance Scenarios**:

1. **Given** the catalog has never been enabled and 120 plugins are installed, **When** an administrator enables it, **Then** 120 entries exist, each *Pinned* to its installed version, with "added by" set to the administrator, and an audit record is written.
2. **Given** the catalog is enabled, **When** an administrator removes an entry, **Then** the plugin remains installed, any of its *Queued* actions are cancelled, and further catalog actions on it are refused.
3. **Given** the catalog is disabled after being enabled, **When** it is re-enabled, **Then** existing entries, requests, sites and history are preserved and no entries are re-seeded or duplicated; newly installed plugins not yet in the catalog are added as *Pinned*.
4. **Given** a user without Overall/Administer, **When** they attempt to enable/disable the catalog, change a policy, add/remove an entry, change the window or click **Apply now**, **Then** the action is refused.

---

### User Story 4 - In-house plugins and internal forks from private update sites (Priority: P2)

A Steward registers a private update site (display name, metadata URL, signing certificate, optional access token and token parameter name) and runs **Test connection**. Plugins listed only by that site can be requested like any other. To make an internal build of a public plugin (e.g. Northwind's `git` `5.7.0-nw3`) replace the public one, the catalog entry for `git` is bound to the private site through the same two-person approval (or by an administrator). From then on the entry resolves from that site, and later internal releases (`5.7.1-nw1`) are picked up by the entry's policy at the next window.

**Why this priority**: Delivers G5 and removes the hand-uploading of `.hpi` files across controllers (Northwind, Arcadia), but depends on Stories 1–3.

**Independent Test**: Register a private site signed by a test certificate that lists `git` 5.7.0-nw3; verify Test connection reports plugin count and a valid signature; approve a request binding `git` to that site; run a window and verify the queue shows the site, the credential-free download URL and SHA-256, and that the internal build is installed.

**Acceptance Scenarios**:

1. **Given** a Steward registers a site with a certificate, **When** they click **Test connection**, **Then** the number of plugins found and the signature result (valid / invalid / not signed by the registered certificate) are shown, without ever displaying the token.
2. **Given** a private site whose metadata is signed by a certificate other than the registered one, **When** metadata is refreshed, **Then** the metadata is rejected and nothing from that site is resolvable.
3. **Given** the `git` entry is bound to the default site and a Steward registers a private site that also lists `git`, **When** a window runs, **Then** `git` continues to resolve from the default site (registering or reordering a site never silently changes the source of an existing entry).
4. **Given** a request to bind the `git` entry to `northwind-plugins` is approved by two reviewers other than the requester, **When** the next window runs, **Then** `git` 5.7.0-nw3 is installed from `northwind-plugins`; **When** 5.7.1-nw1 is later published and the entry policy is *Latest patch*, **Then** it is not installed (different minor) — with *Latest* it is installed.
5. **Given** a site with an access token, **When** the site form is reopened, the queue, queue API, request pages, audit log or system log are viewed, **Then** the token never appears in any of them.
6. **Given** a site's metadata lists a plugin download location on a host other than the site's own host, **When** that plugin is downloaded, **Then** the site's token is not sent to that other host.
7. **Given** Steward A registered a site, **When** Steward B attempts to edit, delete or move it, **Then** it is refused; administrators can edit, delete and reorder any site.
8. **Given** a site is deleted, **Then** plugins installed from it remain installed; catalog entries bound to it show the site as missing and cannot be acted on until rebound.

---

### User Story 5 - Request a plugin from a vendor URL with a preview (Priority: P2)

A requester pastes a source URL (an update-site metadata file or a direct `.hpi`/`.jpi` link). The controller fetches it and shows a preview: plugin id, version, required core version, dependencies, size and SHA-256. If the response is not recognisable, the preview shows the HTTP status, content type and the first 2 KB of the response so the requester can tell a login page from a 404 from a portal page and fix the link themselves.

**Why this priority**: Removes the #2 reason plugin tickets bounced (Arcadia) and covers vendor plugins not on any site; secondary to the main flow.

**Independent Test**: File requests with (a) a valid `.hpi` URL, (b) a URL returning an HTML login page, (c) a 404, (d) a URL resolving to a loopback/link-local/private address; verify (a) shows a full preview including SHA-256, (b) and (c) show status, content type and first 2 KB, and (d) is refused without fetching.

**Acceptance Scenarios**:

1. **Given** a direct plugin-archive URL that redirects to object storage, **When** the request is filed, **Then** the redirect is followed (each hop subject to the destination rules) and the preview shows id, version, required core, dependencies, size and SHA-256.
2. **Given** the URL returns an HTML login page with status 200, **When** the request is filed, **Then** the preview shows status 200, content type `text/html` and the first 2 KB of the body, rendered as inert text.
3. **Given** the URL (or any redirect hop) resolves to a loopback, link-local, private or otherwise non-public address that is not on the administrator's allow-list, **When** the request is filed or edited, **Then** the fetch is refused with an explanatory message and no response content is shown.
4. **Given** the remote server does not respond within 20 seconds, or sends more than 5 MB, **Then** the preview shows a timeout or size-limit message.
5. **Given** an approved source-URL request, **When** the window installs it, **Then** the artifact is downloaded again and installed only if its SHA-256 matches the one reviewers saw in the preview; otherwise the queue entry fails with *Checksum mismatch*.

---

### User Story 6 - Two sign-offs with an exportable trail and safe edits (Priority: P2)

A regulated organisation (Brightline) needs two independent sign-offs for any new plugin and an exportable record. Reviewers see version, dependencies and security warnings on the request page; the request's full history (filing, edits, approvals, rejection, resulting queue actions) can be exported. Requesters can edit pending requests; edits that only touch the justification keep existing approvals, while edits that change what would be installed clear them.

**Why this priority**: Replaces spreadsheet change control (S4) and protects the integrity of approvals (G2, G6).

**Independent Test**: File a request, obtain one approval, edit only the justification and verify the approval stays; then change the version and verify approvals are cleared and history shows both edits; export the history and verify it lists every event with actor and timestamp.

**Acceptance Scenarios**:

1. **Given** a pending request with one approval, **When** the requester fixes a typo in the justification, **Then** the approval stays and the edit appears in the history.
2. **Given** a pending request with one approval, **When** the requester changes the plugin, version, source URL, or the preview changes (different id, version or SHA-256), **Then** all approvals are cleared, reviewers who approved are shown as needing to re-review, and the history records the edit and the cleared approvals.
3. **Given** an approved or rejected request, **When** anyone tries to edit it, **Then** the edit is refused.
4. **Given** a request, **When** a user with Overall/Read (or Overall/SystemRead) exports its history, **Then** they receive a machine-readable and a human-readable record of all events with actor and timestamp.

---

### User Story 7 - Roll back a bad upgrade (Priority: P3)

After a window installs a faulty version (e.g. `slack 760.v1`), a Steward clicks **Roll back** on the catalog entry. The previous version kept by the Plugin Manager is restored at the next window, or immediately with **Roll back now** (safe restart). If no previous version is kept, the Steward picks a version the entry's site still lists.

**Why this priority**: Important safety valve but used rarely; depends on Stories 1–2.

**Independent Test**: Upgrade a plugin through a window, click **Roll back now**, verify the previous version is active after the safe restart and that the entry is pinned so the next window does not re-upgrade.

**Acceptance Scenarios**:

1. **Given** a previous version is kept, **When** a Steward clicks **Roll back**, **Then** a rollback action is queued for the next window; with **Roll back now**, the rollback runs and a safe restart is scheduled immediately.
2. **Given** a rollback has completed, **Then** the entry is *Pinned* to the restored version (so a *Latest patch*/*Latest* policy does not immediately re-install the faulty version) and the change is audited; an administrator can restore the previous policy.
3. **Given** no previous version is kept, **When** a Steward rolls back, **Then** they choose from versions the entry's bound site still lists; versions with an active security warning are not selectable.

---

### User Story 8 - Follow the install queue and audit everything (Priority: P3)

Anyone with Overall/Read sees the queue and history: plugin, resolved version, site, download location, SHA-256, who queued it, the originating request, status and timestamps, in the UI and through the remote API. Auditors (Overall/SystemRead) read every catalog page. Every request, approval, site change, install, upgrade and rollback is written to a dedicated audit log with the acting user.

**Why this priority**: Visibility for requesters (S1) and attributability (G6); mostly read-only views over data produced by the other stories.

**Independent Test**: After a window, compare the queue UI and its JSON API for the same entries; verify no credentials appear; verify audit log lines exist for each event type with user and timestamp; verify completed entries older than 400 days are purged.

**Acceptance Scenarios**:

1. **Given** completed actions, **When** a user with only Overall/Read views the queue or its JSON API, **Then** both show the same fields, with download locations stripped of any credentials.
2. **Given** a user with Overall/SystemRead but not Plugins/Install, **When** they open catalog, requests, sites, queue and history, **Then** they see everything read-only and every mutating control is absent or refused.
3. **Given** a completed action older than 400 days, **When** history housekeeping runs, **Then** it is removed from the queue history (audit log retention follows the controller's log retention).

---

### Edge Cases

- **Same plugin requested twice**: a second pending request for a plugin with an open request is allowed but the page links to the existing one; when an entry already exists, approval queues the requested version under the existing entry's policy (FR-004) and never changes that policy.
- **Requested version incompatible with core**: the preview and request page flag that the version requires a newer core; such a version is not installed and the queue entry shows *Skipped — requires Jenkins X*.
- **Pinned version vs. policy on an existing entry**: if a request's version is outside what the existing entry's policy would resolve to (e.g. a different minor on a *Latest patch* entry), the version is installed once, and the entry's policy then continues from that version.
- **Dependency not in the catalog**: required dependencies are installed without their own requests (FR-017) and are added to the catalog as entries with "added by: dependency of X" and policy *Latest patch*, so they can be patched and rolled back like any entry.
- **Downgrade conflict**: an install or rollback that would require downgrading a plugin depended on by another installed plugin below its required version is not performed; the queue entry explains the conflict.
- **Window overlaps an ongoing window or a pending restart**: a new window does not start while a previous one is running; actions queued during a running window wait for the next one.
- **Window when the controller is in quiet-down or a restart is already scheduled**: the window still installs, and relies on the already-scheduled safe restart.
- **Update-site refresh fails at window time** (network, signature error): entries resolving from that site are marked *Skipped — site unavailable*; other sites proceed.
- **Metadata entry has no checksum**: the artifact is not installed (*Skipped — no checksum in site metadata*).
- **Site reorder** never changes the bound source of an existing catalog entry; order only decides the default source proposed for new requests.
- **Pre-existing custom sites** in the update-center configuration keep working and keep their position; they are not private sites until an administrator uses **Manage as private site**.
- **Signature check disabled system-wide** (the existing system-wide override): private sites follow it like all sites, and the Sites page shows a prominent warning that signatures are not being checked.
- **User deleted or permission revoked after approving**: the approval remains in history with the user id; a pending request's approval from a user who no longer holds Plugins/Install or Overall/Administer at the time the second approval arrives does not count.
- **Malicious content in preview body or justification**: rendered as plain, escaped text.
- **Concurrent edits/approvals** on the same request: the second operation sees the latest state; an approval submitted against a version of the request that has since been materially edited is refused.

## Requirements *(mandatory)*

### Functional Requirements

#### Catalog

- **FR-001**: Administrators MUST be able to enable and disable the plugin catalog from the controller's security settings; it MUST be off by default. On the first enablement, every installed plugin MUST become a catalog entry *Pinned* to its installed version.
- **FR-002**: A catalog entry MUST record plugin id, version policy (*Pinned* to a version; *Latest patch* = newest version with the same major.minor as the currently installed or pinned version; *Latest*), the bound source site, notes, who added it and when, and the originating request (if any).
- **FR-003**: Administrators MUST be able to add, edit and remove entries and change policies and bound sites directly. Removing an entry MUST NOT uninstall the plugin; it MUST cancel the entry's queued actions and refuse further catalog installs, upgrades and rollbacks for it.
- **FR-004**: Approving a request MUST create the catalog entry with policy *Latest patch*, or *Pinned* if the request asked for a pinned version, bound to the site the request resolved from. If an entry already exists, the requested version MUST be queued under the existing entry's policy, without changing that policy; if the request asks for a different source site than the entry's binding, approval MUST rebind the entry to that site.
- **FR-005**: Administrators MUST be able to hide the *Latest* policy controller-wide; when hidden it cannot be chosen, and existing *Latest* entries are shown flagged and treated as *Latest patch* until changed.

#### Private update sites

- **FR-006**: Users with Plugins/Install MUST be able to register private update sites with display name, metadata URL (HTTPS required), signing certificate (PEM), and optionally an access token and the query-parameter name the repository expects (default `token`).
- **FR-007**: A private site's metadata MUST be accepted only if signed by the certificate registered with that site. Sites signed by the Jenkins project certificate (default site and mirrors) MUST keep working as today.
- **FR-008**: Private sites MUST be shown and evaluated in the order on the Sites page, ahead of the Jenkins project site. This order MUST determine the source proposed for a new request whose plugin is listed by several sites, and MUST NOT change the bound source of any existing catalog entry.
- **FR-009**: **Test connection** MUST fetch the site's metadata and show the number of plugins found and the signature result.
- **FR-010**: The site's owner and administrators MUST be able to edit or delete a site; only administrators may reorder all sites, and an owner may move only their own site. Deleting a site MUST NOT uninstall plugins installed from it.
- **FR-011**: Site access tokens MUST be stored encrypted, MUST never be rendered after saving, and MUST never appear in the queue, queue API, request pages, audit log, system log, exports or error messages. Tokens MUST be sent only to the same scheme, host and port as the site's registered metadata URL; download locations on other hosts MUST be fetched without the token.
- **FR-012**: Administrators MUST be able to convert a pre-existing custom update site into a private site (**Manage as private site**); existing custom sites are otherwise untouched.

#### Requests

- **FR-013**: Any user with Overall/Read MUST be able to file a request: either a plugin listed by any registered site (with optional version and, where several sites list it, an explicit choice of site) or a source URL (update-site metadata or direct `.hpi`/`.jpi` URL), plus a mandatory justification.
- **FR-014**: For a source URL, the controller MUST fetch it when the request is filed or edited and store a preview: plugin id, version, required core version, dependencies, size and SHA-256 of the artifact. If the response is not recognisable, the preview MUST show HTTP status, content type and the first 2 KB of the body as inert text.
- **FR-015**: Source-URL fetches MUST be limited to `http`/`https`, MUST follow at most 5 redirects, and MUST refuse any URL or redirect hop resolving to loopback, link-local, private, multicast or otherwise non-public addresses, unless the destination is on an administrator-maintained allow-list. Refused fetches MUST NOT display response content. Fetches MUST complete within 20 seconds and read at most 5 MB, and use the controller's proxy configuration.
- **FR-016**: The request page MUST show reviewers the plugin, the exact version that would be installed, its dependencies (and which would be newly installed or upgraded), any active security warnings, the source site or URL, and for source URLs the SHA-256.
- **FR-017**: The requester MUST be able to edit a pending request (plugin, version, source site, source URL, justification). Justification-only edits MUST keep existing approvals. Any edit that changes plugin, version, source site, source URL, or the resulting preview (id, version or SHA-256) MUST clear all approvals. Every edit and every cleared approval MUST appear in the request's history.
- **FR-018**: Users holding Plugins/Install or Overall/Administer MUST be able to approve or reject requests. A request MUST become *Approved* only with approvals from two distinct users, neither of whom is the requester, each holding one of those permissions at the time of approval. A rejection MUST include a comment and closes the request.
- **FR-019**: Approved requests MUST be added to the catalog (FR-004) and their plugin queued for installation.
- **FR-020**: Users with Overall/Read MUST be able to export a request's full history (filing, edits, approvals, rejections, comments, resulting queue actions) with actor and timestamp, in a machine-readable and a printable form.
- **FR-021**: A source-URL request MUST be installed only if the downloaded artifact's SHA-256 equals the one recorded in the preview at the time of the final approval. Entries created from a direct-archive URL have no update metadata and MUST be *Pinned*; new versions require a new request.

#### Installs, upgrades & maintenance windows

- **FR-022**: Users with Plugins/Install MUST be able to queue **Install** or **Upgrade** for any catalog entry. Queued actions MUST run at the next maintenance window, a schedule administrators set in cron syntax (optionally with a `TZ=` time zone line; default time zone is the controller's). Default: no schedule, so actions wait until an administrator clicks **Apply now**.
- **FR-023**: At each window the controller MUST refresh every update site's metadata; resolve each queued action and each *Latest patch*/*Latest* entry to a version per its policy from its bound site; and install it with its missing or outdated required dependencies, verifying checksums from site metadata, the same way the Plugin Manager installs plugins today. Required dependencies MUST NOT need their own requests; they resolve from their own catalog binding if one exists, otherwise from the dependent entry's site or the Jenkins project site, and never silently from another private site.
- **FR-024**: A version with an active security warning MUST NOT be installed through the catalog — for installs, upgrades, policy updates, rollbacks and dependencies alike. The queue entry MUST show *Skipped — security warning* with a link to the advisory.
- **FR-025**: After the window's installs, the controller MUST perform a safe restart (waiting for running builds) if anything was installed.
- **FR-026**: Only one window MAY run at a time; a window with 40 queued actions MUST complete downloads and initiate the safe restart within the target in SC-005.

#### Rollback

- **FR-027**: Users with Plugins/Install MUST be able to roll back a catalog plugin: restore the previous version kept by the Plugin Manager, or, if none is kept, a version the entry's bound site still lists that has no active security warning. Rollback runs at the next window or immediately with **Roll back now** (safe restart). After rollback, the entry MUST be *Pinned* to the restored version.

#### Queue, history, audit

- **FR-028**: The queue page MUST show every queued, running and completed action: plugin, action type, resolved version, site, download location (credentials removed), SHA-256, who queued it, the originating request, status and timestamps.
- **FR-029**: The queue and history MUST be visible to everyone with Overall/Read and available through the controller's remote API with the same fields and the same redaction.
- **FR-030**: Completed actions MUST be kept in history for 400 days and then removed.
- **FR-031**: The controller MUST write an audit record, with acting user and timestamp, for: catalog enabled/disabled; entry added/edited/removed/rebound; policy change; request filed/edited/approved/approval-cleared/rejected; site added/edited/deleted/reordered/converted; action queued/cancelled; window started/finished; install/upgrade/rollback result. Audit records MUST go to a dedicated audit log under the controller home and to a dedicated logger, and MUST never contain tokens.
- **FR-032**: Each catalog download MUST be logged at informational level with plugin, version and credential-free download location.

#### Permissions

- **FR-033**: The system MUST introduce a new permission **Plugins/Install** in a new **Plugins** permission group, independent of Overall/Manage, implied by Overall/Administer.
- **FR-034**: Permissions MUST be enforced as follows: view catalog, sites, queue, history and requests — Overall/Read; file and edit own pending request — Overall/Read; approve/reject — Plugins/Install or Overall/Administer; register site and edit/delete/move own site — Plugins/Install; edit/delete/reorder any site — Overall/Administer; queue install/upgrade/rollback — Plugins/Install; add/remove entries, change policy or binding, hide *Latest*, set window, **Apply now**, enable/disable, manage source-URL allow-list — Overall/Administer. Overall/SystemRead MUST see all catalog pages read-only. Manage Jenkins → Plugins MUST remain unchanged (Overall/Administer).
- **FR-035**: The Plugins/Install permission's description MUST state that it allows code to be installed on the controller from catalog-approved sources and should be granted only to trusted users.
- **FR-036**: All catalog pages MUST use the existing Plugin Manager look and components and meet WCAG 2.1 AA; all user-supplied and remote content MUST be escaped.

### Key Entities *(include if feature involves data)*

- **Catalog entry**: A plugin allowed on the controller. Plugin id, version policy, pinned version, bound source site, notes, added by/at, originating request. One per plugin id.
- **Catalog settings**: Enabled flag, maintenance-window schedule, *Latest*-policy visibility, source-URL destination allow-list.
- **Plugin request**: Sequential id, requester, plugin id or source URL, requested version, chosen site, preview (parsed details with SHA-256, or error details: status, content type, first 2 KB), justification, approvals (user, time, request revision approved), status (*Pending* / *Approved* / *Rejected*), comments, history of events.
- **Private update site**: Id, display name, metadata URL, signing certificate, encrypted access token, token parameter name, owner, created at, position in order.
- **Queue action**: Id, plugin id, action type (*Install* / *Upgrade* / *Rollback*), resolved version, site, credential-free download location, SHA-256, queued by, originating request, status (*Queued* / *Running* / *Installed* / *Failed* / *Skipped — reason* / *Cancelled*), timestamps.
- **Audit record**: Event type, acting user, timestamp, subject (entry, request, site, action) and non-secret details.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For design partners, the median time from request filed to plugin installed is under 1 business day (baseline: 4 business days).
- **SC-002**: "Please install plugin X" tickets to central administrators drop by at least 80% within three months of rollout at Arcadia (baseline ~45/month).
- **SC-003**: The number of Overall/Administer holders on design-partner controllers decreases after rollout, with zero temporary Overall/Administer grants made for plugin installs in the following access review (Kestrel baseline: 11).
- **SC-004**: 100% of plugins installed through the catalog are traceable to an administrator action or a request with two approvals from users other than the requester; 0 versions with an active security warning are installed through the catalog.
- **SC-005**: A maintenance window with 40 queued actions completes downloads and safe restart in under 15 minutes on design-partner controllers.
- **SC-006**: Source-URL previews return a result (preview, error details or timeout message) within 20 seconds in 100% of cases; at least 90% of requests with a malformed link are corrected by the requester without contacting an administrator.
- **SC-007**: In a security review, no access token appears in any page, API response, export or log, and no source-URL preview returns content from a non-public address not on the allow-list.
- **SC-008**: Every event type listed in FR-031 produces an audit record with acting user and timestamp in 100% of sampled cases; Brightline's change board accepts the exported request history in place of its spreadsheet.

## Assumptions

Decisions taken without stakeholder input (nobody was available to answer questions), including deliberate tightening of the PRD where its text conflicted with its own goals G2, G3 and G6:

- **Requester's approval does not count (deviation from PRD S4/FR-14).** G2 requires approval "by two reviewers"; S4 shows the requester approving their own request, which would reduce this to one independent reviewer and fail Brightline's two-sign-off rule. Decision: two distinct approvers, neither the requester. Stewards can still file requests on their team's behalf.
- **Material edits clear approvals (refinement of PRD FR-13).** Keeping approvals through any edit would let a requester obtain approval for one plugin and then swap plugin, version or source URL. Decision: justification-only edits keep approvals (honouring the Arcadia typo feedback); changes to what would be installed clear them.
- **Catalog entries are bound to a source site (deviation from PRD §7.2/FR-7).** In the PRD, any Steward-registered site placed first would silently supply any plugin id (including widely used ones like `git`) and its dependencies, signed with a certificate the same Steward uploaded — bypassing the two-person rule and making Plugins/Install equivalent to arbitrary code execution. Decision: site order picks the default source for new requests only; replacing an existing plugin's source (Northwind S3) goes through the same two-approval request or an administrator. S3 is still fully supported.
- **Source-URL fetch destinations are restricted (addition to PRD FR-11).** Letting any Overall/Read user make the controller fetch an arbitrary URL and see the first 2 KB of the response would expose internal services (e.g. cloud metadata endpoints). Decision: public destinations only, plus an administrator allow-list for internal vendor hosts; redirects re-checked at each hop.
- **Source-URL artifacts are pinned by checksum.** Direct archive URLs carry no signed metadata; the artifact reviewers saw must be the one installed. Direct-archive entries are *Pinned*.
- **Tokens are never exposed (refinement of PRD §7.3, FR-21, §11).** The PRD proposes appending the token to URLs and showing/logging the exact download URL to all Overall/Read users, which would publish the token. Decision: displayed and logged locations are credential-free, and tokens are only sent to the site's own host. Today's Plugin Manager logs the download URL only at fine level; the catalog logs the credential-free location at informational level.
- **Security warnings apply everywhere**, including rollback targets and dependencies (G3).
- **Rollback pins the entry** so *Latest patch*/*Latest* does not reinstall the faulty version at the next window.
- **Open question 1 (*Latest* policy)**: offered, but administrators can hide it controller-wide (satisfies both Kestrel and Brightline).
- **Open question 2 (time zones)**: supported via the existing cron `TZ=` line; default is the controller's time zone.
- **Open question 3 (notifications)**: out of scope for v1; requesters follow the queue and request pages.
- **Open question 4 (batch requests)**: out of scope for v1; one plugin per request (dependencies are still installed automatically).
- Dependencies installed by the catalog become catalog entries (*Latest patch*) so they can be patched and rolled back.
- Private-site metadata URLs must use HTTPS.
- The 400-day retention applies to queue history; requests and their history are kept indefinitely (they are the change-control record); the audit log file follows the controller's existing log rotation.
- Uninstalling plugins, per-folder plugins, a new signing scheme and restart-free installs are out of scope (PRD non-goals). Administrators keep every existing Plugin Manager capability.
- JCasC support for the catalog is delivered separately in the configuration-as-code plugin; this spec only requires that catalog settings, entries and sites are persisted in controller configuration files so they can be managed that way.
- The existing update-center mechanisms (metadata signature verification, checksums, kept previous plugin versions, safe restart, security warnings feed, proxy configuration) are reused unchanged.
