# Feature Specification: Plugin Catalog & Self-Service Plugin Requests

**Feature Branch**: Detached checkout  
**Created**: 2026-12-09  
**Status**: Draft  
**Input**: Approved Plugin Catalog & Self-Service Plugin Requests PRD v1.3

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request and track a plugin (Priority: P1)

A developer requests a controller-wide plugin and tracks it through review, installation and restart.

**Why this priority**: Teams can get approved plugins without routing each change through a controller administrator.

**Independent Test**: With the feature enabled and a compatible plugin on a registered site, submit a request as a reader and process it with two Stewards.

**Acceptance Scenarios**

1. **Given** a pending request, **when** one Steward approves twice, **then** only one approval counts. When a second eligible user approves, one catalog entry and one install action result.
2. **Given** a pending request with one approval, **when** the requester fixes the justification, **then** the approval remains and the edit appears in history. When the requester changes the selected artifact, both reviewers must approve the changed selection.
3. **Given** a queued approved plugin, **when** a scheduled window completes successfully, **then** the requester sees Installed after the safe restart and can trace the action to the request.
4. **Given** a pending request, **when** a reviewer rejects it with a comment, **then** the requester can see the reason and the request closes without creating an install action.

### User Story 2 - Delegate catalog maintenance (Priority: P1)

An administrator enables the catalog and sets version policies. A Steward manages catalog plugins within those policies.

**Why this priority**: The catalog gives Stewards a defined set of controller-wide changes they can make without Overall/Administer.

**Independent Test**: Enable the catalog on a controller with installed plugins and exercise policy changes, queued upgrades and rollback using separate Administrator and Steward accounts.

**Acceptance Scenarios**

1. **Given** an existing installation, **when** the administrator first enables the catalog, **then** every installed plugin appears pinned to its installed version.
2. **Given** a Latest patch entry based on 3.4, **when** compatible 3.4.1 and 3.5 are available, **then** the window selects 3.4.1. If 3.4.1 has an active warning, the action shows Skipped — security warning and links to the advisory.
3. **Given** a catalog plugin with a previous artifact, **when** a Steward selects Roll back now, **then** the previous eligible version is restored through a safe restart. If the previous artifact is missing, the Steward can select an eligible version still listed by the source site.
4. **Given** a Steward with Plugins/Install, **when** they attempt a catalog policy change, removal or Apply now, **then** access is denied.

### User Story 3 - Register a private update site (Priority: P2)

A Steward registers an authenticated repository so the controller can install in-house plugins and patched builds.

**Why this priority**: Teams can publish and maintain internal builds without repeated manual uploads.

**Independent Test**: Register a signed private repository containing a compatible fork of a public plugin, then resolve and install that plugin.

**Acceptance Scenarios**

1. **Given** valid site credentials and a matching signature, **when** the Steward tests the connection, **then** the result shows the plugin count and signature result. Signature failure is visible and the metadata is ineligible for catalog resolution under normal verification.
2. **Given** a private and a public site listing the same plugin, **when** a window resolves the plugin, **then** the higher-priority site supplies it. A new compatible patch from the private site can be applied at the next window.
3. **Given** a saved site token, **when** any user views the Sites form, queue, machine-readable queue or logs, **then** provenance is visible and the token remains secret.

### User Story 4 - Request a plugin from a vendor URL (Priority: P2)

A developer previews a vendor source before reviewers decide whether to approve the request.

**Why this priority**: The requester can fix a broken vendor link and reviewers can see which artifact they are approving.

**Independent Test**: Submit a valid vendor update-site URL and archive URL, then edit the request to use a vendor login page and a missing page.

**Acceptance Scenarios**

1. **Given** an allowed vendor URL returning update-site metadata or a plugin archive, **when** the requester saves it, **then** the preview shows the plugin ID, version, required core, dependencies and size where available.
2. **Given** an allowed URL returning an unrecognized response, **when** preview finishes, **then** the HTTP status, content type and up to the first 2 KB of safely displayable response text are available. When the time limit is reached, a timeout message appears.
3. **Given** a previewed artifact, **when** the artifact changes before installation, **then** the queue reports the integrity failure and the changed artifact is not installed.

### User Story 5 - Verify approvals and artifact provenance (Priority: P2)

An auditor can export the two sign-offs and connect them to the artifact, source and installation result.

**Why this priority**: Shared controllers need attributable changes and evidence for access and change-control reviews.

**Independent Test**: Process a request through a maintenance window, then inspect and export approval evidence using a read-only auditor account.

**Acceptance Scenarios**

1. **Given** a completed action, **when** an auditor opens its history, **then** they can identify the approval actors and times, plugin, version, site, sanitized download URL, SHA-256 and outcome.
2. **Given** a user with Overall/SystemRead, **when** they open any catalog page, **then** read-only catalog, request, site, queue and history views are available. Overall/Read users can track their requests and see the full queue.
3. **Given** a completed action 399 days old, **when** history is opened, **then** the action remains available. Completed queue actions become eligible for expiration after 400 days.

### Edge Cases

- With no maintenance schedule, queued actions wait for administrator Apply now. Roll back now applies only the selected rollback.
- Removing an entry leaves the installed plugin in place and prevents catalog actions for that entry, including work still queued. Deleting a site leaves installed plugins in place. Work that can no longer resolve its approved source shows a blocked or failed result with a reason.
- An unavailable site, incompatible core or dependency, failed signature or checksum, changed artifact, rejected destination or oversized preview gets a visible outcome. If a required dependency is ineligible, the dependent install is blocked.
- An already installed target version is a no-op. Overlapping windows and repeated approvals do not duplicate actions or trigger competing restarts.
- An action can remain pending restart while builds finish. Downloads and failures have distinct outcomes from a successful install, upgrade or rollback.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01 — Activation and migration.** The catalog MUST ship off by default behind Manage Jenkins → Security → Plugin catalog. Overall/Administer MUST control enablement. First enablement MUST pin each installed plugin to its installed version. Disabling MUST suspend catalog execution. Re-enabling MUST restore prior catalog settings and queued work.
- **FR-02 — Authorization.** Jenkins MUST expose Plugins/Install in a new Plugins permission group, independent of Overall/Manage. Plugins/Install holders and administrators MUST be able to approve or reject requests, register private sites, and queue catalog installs, upgrades and rollbacks, including Roll back now. Overall/Read MUST grant catalog, Sites list, queue and history access, request submission and editing of the user's own pending requests. Overall/SystemRead MUST grant read-only access to every catalog page. These permissions MUST apply to corresponding programmatic access. Existing Plugin Manager administration and uninstall capabilities remain administrator-controlled.
- **FR-03 — Catalog entries.** Administrators MUST be able to add, edit or remove entries and set Pinned, Latest patch or Latest. Pinned selects one exact version. Latest patch selects the newest compatible version in the entry's major.minor series. Latest selects the newest compatible version across releases. Each entry MUST show plugin ID, policy and version reference, notes, who added it and when, and the originating request when applicable.
- **FR-04 — Private sites.** Stewards and administrators MUST be able to register a display name, update-site metadata URL, PEM signing certificate and optional access token with a configurable query-parameter name defaulting to `token`. Test connection MUST report discovered plugin count and signature result or a fetch diagnostic. Registered owners with Plugins/Install MUST be able to edit, delete and move their own site. Administrators MUST be able to manage and reorder any private site and convert an existing custom site using Manage as private site.
- **FR-05 — Source trust and order.** Private site metadata MUST verify against the registered certificate under normal signature verification. Default site and mirrors MUST retain existing signing behavior and the existing system-wide signature-check override MUST retain its documented behavior. Private sites MUST precede the Jenkins project site in their displayed order, preserving relative order among legacy sites. For top-level plugins and dependencies, the first eligible site listing the plugin defines the source, subject to an explicit approved vendor source or site selection. Private repository credentials MUST be protected at rest, scoped to authorized repository destinations, and redacted from rendered or exported URLs, response diagnostics and logs.
- **FR-06 — Submission and preview.** Requesters MUST be able to select a plugin from any registered site with an optional version, or provide a vendor update-site URL or direct .hpi/.jpi URL, plus a justification. Filing or editing a vendor request MUST refresh and retain its preview or diagnostic. Metadata previews MUST support plain JSON and the existing JSONP wrapper. When a site lists multiple plugins, the requester MUST select one plugin for review. Preview MUST finish within 20 seconds or report a timeout, and consume at most 5 MB. Malformed responses MUST show the HTTP status, content type and up to the first 2 KB of safely displayable text. Outbound fetches MUST honor the controller proxy and enforce permitted destinations for the original URL and redirects. Ordinary requester previews MUST be limited to public HTTP(S) destinations and run without controller or site credentials.
- **FR-07 — Reviews and approval.** Authorized reviewers MUST see the source, candidate version, dependencies, active warnings and review history. Two distinct approvals on the same reviewable artifact selection MUST approve the request. A Steward requester may be one approver. A rejection with a comment MUST close the request. The requester MUST be able to edit plugin, version, source URL or justification while pending. All edits MUST be recorded. Justification-only edits MUST preserve approvals and changes to the approved artifact selection MUST require renewed approval.
- **FR-08 — Approval outcome.** Approval MUST create one catalog entry with Latest patch, or Pinned when expressly requested, and queue the plugin. For an existing entry, the request MUST be queued under its existing policy. The review and queue MUST identify the applicable policy and show a conflict if the approved target cannot be resolved within that policy.
- **FR-09 — Windows and queueing.** Eligible users MUST be able to queue Install, Upgrade and Roll back for catalog entries. Administrators MUST be able to set a cron schedule in controller local time or use Apply now. The default is no schedule. At execution Jenkins MUST refresh each registered site's metadata, resolve queued work and check every Latest patch and Latest entry for a newer compatible version. The window MUST resolve and include needed dependencies using existing Plugin Manager compatibility and dependency behavior. Required dependency plugins may be installed without separate requests.
- **FR-10 — Artifact eligibility.** Catalog actions MUST skip a selected version with an active warning, including dependencies and rollback targets. The affected queue action MUST show Skipped — security warning and link to the advisory. Catalog actions MUST verify available trusted site checksums. Vendor selections MUST be bound to reviewed artifact identity and digest. When a vendor site is unregistered, its trust and artifact integrity MUST be verified before automated installation. Direct vendor archives MUST be verified against an independently trusted digest before installation.
- **FR-11 — Restart and rollback.** After applying window actions that require activation, Jenkins MUST safe-restart after running builds finish. A rollback MUST prefer the previous artifact retained by Plugin Manager, allowing a Steward to choose an eligible version listed by the source site if that artifact is unavailable. Roll back now MUST execute the selected rollback and use the same safe-restart behavior.
- **FR-12 — Queue and retention.** Overall/Read MUST be able to see queued, running and completed actions on Plugin Catalog → Queue and retrieve the same authorized fields from `/plugin-catalog/queue/api/json`. Records MUST include plugin, action, resolved version, site, sanitized artifact URL, SHA-256, initiating actor, request link if applicable, status and timestamps as each becomes known. Completed actions MUST remain available for 400 days. Reviewers and auditors MUST be able to export approval history with actors, timestamps and decisions.
- **FR-13 — Audit and metrics.** The `jenkins.plugincatalog.audit` logger and dedicated catalog audit log MUST record enablement, entry changes, request filing and edits, review decisions, site changes and reordering, queue actions, window start and finish, and each action outcome. Each record MUST include a timestamp and acting user or scheduled system identity. Each download MUST log plugin, version and sanitized source URL at INFO. Records MUST support measurement of request-to-installed time, monthly request count, approval time and rollback rate. Rollout measurement MUST compare Overall/Administer holder counts before and after adoption.
- **FR-14 — Release and accessibility.** Catalog pages MUST use existing Plugin Manager interaction conventions and meet WCAG 2.1 AA. The release MUST include delegation and Steward guides and Artifactory and Nexus setup instructions. Configuration as Code support for entries, schedule and private sites is a companion-plugin deliverable in the same release train.

### Key Entities

- **Catalog entry** — Controller-wide plugin eligibility, version policy and reference, notes, creator, creation time and optional linked request.
- **Plugin request** — Sequential identity, requesting user, plugin and requested version, source and preview, justification, approvals, comments, status and change history.
- **Private update site** — Identity, display order, metadata URL, signing certificate, optional protected token and parameter name, owner and creation time.
- **Queue action** — Install, upgrade or rollback with artifact identity and provenance, initiating actor, optional related request, state and timestamps.
- **Maintenance window and audit event** — Controller schedule and its runs, plus attributable records of changes, decisions and outcomes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01**: Design partners reach a median of under one business day from filing to installed. After controller setup, a representative successful request from filing through activation requires zero Overall/Administer actions.
- **SC-02**: Every approved request in acceptance testing has two distinct attributable approvals. All tested attempts to install actively warned versions through the catalog are skipped with advisory links.
- **SC-03**: A design-partner controller processes 40 eligible queued actions, including downloads and safe restart, in under 15 minutes in a representative window where running builds finish in time for that target.
- **SC-04**: Each vendor preview produces a result or timeout within 20 seconds and consumes at most 5 MB. A requester can distinguish a login page, a missing page and a portal page from the diagnostics in acceptance testing.
- **SC-05**: Auditors can trace every sampled completed action inside the retention period to its recorded actor, outcome and available artifact provenance, and export both approvals for request-driven installs.
- **SC-06**: At least 90% of design-partner participants in a usability test can submit a valid request and find its queue status on their first attempt without administrator assistance.

## Assumptions

- **Version policy** — Latest ships as an administrator-controlled option. Latest patch remains the default for new unpinned requests. Versions without a recognizable major.minor series use Pinned unless an administrator explicitly chooses Latest. An unspecified requested version means the newest compatible version from the selected source at review time.
- **Schedule and request scope** — The controller time zone governs cron. V1 uses request and queue pages for status, with email and Slack notifications deferred. Each request covers one controller-wide plugin. Per-team plugins and changes to dynamic loading are outside scope.
- **Approval continuity** — Two sign-offs apply to the reviewed artifact selection. This resolves the tension between preserving typo-fix approvals and allowing edits to plugin, version or source. Explicit rollback may temporarily override the entry policy for one action. Automated updates hold the restored version until a Steward explicitly queues an upgrade or an administrator changes the policy.
- **Source failures and private access** — Registered private repositories use destinations authorized for that site. A configured higher-priority source that fails verification or cannot refresh blocks affected installs rather than silently substituting a public build. Preview diagnostics are rendered as inert text with sensitive data removed. Credentials are excluded from provenance displays even when present in the actual download URL.
- **Vendor artifacts** — A public vendor URL may be previewed before trust is established. An unverified source remains ineligible for installation until the required trust evidence is configured. A direct archive stays associated with the reviewed version, with future updates requiring an eligible update site or another approved request.
- **Release coordination** — Core depends on existing update-center warnings, plugin compatibility checks and safe restart. The rollout targets the first weekly on 16 March 2027, design-partner production in April, and the June 2027 LTS line. Usability threshold and performance workload conditions are acceptance assumptions.
