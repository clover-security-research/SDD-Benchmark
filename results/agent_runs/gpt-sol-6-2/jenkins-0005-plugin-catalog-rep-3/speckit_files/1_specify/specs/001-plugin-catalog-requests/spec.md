# Feature Specification: Plugin Catalog & Self-Service Plugin Requests

**Feature Branch**: None assigned  
**Created**: 2026-12-09  
**Status**: Draft  
**Input**: Approved product requirements document v1.3

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request a plugin and track its installation (Priority: P1)

A developer requests a plugin for the shared controller. Two reviewers approve it, and the developer follows it through the next maintenance window.

**Why this priority** — Replaces the administrator ticket for routine plugin additions.

**Independent Test** — On an enabled controller with a registered site, submit a request as a reader, approve it as two Stewards, and run a scheduled window.

1. **Given** a pending request, **when** one reviewer approves twice, **then** the request remains pending with one approval.
2. **Given** a valid request and two distinct approvals, **when** the second approval is recorded, **then** the catalog entry and queue action appear once and the requester can track the outcome.
3. **Given** an approved request queued for the next window, **when** the window runs and the safe restart finishes, **then** the requester can see the installed version and trace it to the request.
4. **Given** a pending request, **when** a reviewer rejects it with a comment, **then** the request closes with the reason in its history.

### User Story 2 - Delegate catalog operations (Priority: P1)

An administrator enables the catalog and curates its entries. A Steward installs approved plugins and keeps them current under the configured policies.

**Why this priority** — Gives platform leads the access they need for controller-wide plugin maintenance.

**Independent Test** — Enable the feature on a controller with installed plugins, configure an entry and exercise it using a Steward account.

1. **Given** a controller with preinstalled plugins, **when** an administrator first enables the catalog, **then** each installed version is pinned and the enablement is audited.
2. **Given** a Latest patch entry, **when** a compatible patch and a newer minor release are available, **then** the next window selects the patch.
3. **Given** an action without a configured window, **when** a Steward queues it, **then** it waits until an administrator uses Apply now or schedules a window.
4. **Given** a selected version or required dependency with an active advisory, **when** installation is evaluated, **then** the affected action is skipped and the advisory is visible.

### User Story 3 - Install internal plugins from a private site (Priority: P2)

A Steward registers a team's signed private repository and uses it to install an internal plugin or a patched build of a public plugin.

**Why this priority** — Makes internal releases available through routine controller maintenance.

**Independent Test** — Register an authenticated test site with a public plugin ID and run a catalog install with the private site ordered ahead of the public site.

1. **Given** a valid repository and signing certificate, **when** the owner tests the connection, **then** the result shows the signature status and number of plugins.
2. **Given** both sites list the same plugin ID, **when** the catalog resolves it, **then** the first site in precedence supplies the candidate versions.
3. **Given** a private site owned by another Steward, **when** a Steward tries to edit or delete it, **then** the change is denied and its configuration is preserved.

### User Story 4 - Request a vendor plugin by URL (Priority: P2)

A requester submits a vendor update-site or plugin URL and checks the preview before reviewers decide.

**Why this priority** — Lets users correct vendor links without routing the request through support.

**Independent Test** — Submit a vendor URL, inspect the preview, replace it with an invalid URL, and verify the stored error and edit history.

1. **Given** a valid vendor source, **when** a requester files or edits a request, **then** the preview identifies the selected plugin, version, required core, dependencies and size.
2. **Given** an unrecognizable response, **when** the preview finishes, **then** the requester sees the HTTP status, content type and up to 2 KB of safely displayable response text.
3. **Given** a pending request with one approval, **when** its owner edits it, **then** the approval remains and reviewers can see the changed fields and the revision that received the approval.

### User Story 5 - Recover from an upgrade and review the record (Priority: P2)

A Steward restores a previous catalog version and an auditor traces the original upgrade and the rollback.

**Why this priority** — Restores service after a regression and gives change reviewers an attributable record.

**Independent Test** — Upgrade a catalog plugin with a known prior version, invoke Roll back now, and inspect the queue and audit trail with SystemRead.

1. **Given** an eligible backed-up version, **when** a Steward queues a rollback or selects Roll back now, **then** the backup is restored at the scheduled window or in an immediate run, respectively, followed by a safe restart.
2. **Given** no backup and eligible versions listed by the source site, **when** the Steward chooses one, **then** that version is queued for rollback.
3. **Given** a completed request and rollback, **when** an auditor reviews history, **then** they can export the approval history and trace the action to its actor, version, artifact provenance and outcome.

### Edge Cases

- A removed catalog entry invalidates its outstanding catalog actions and leaves the installed plugin in place. A deleted site leaves installed plugins in place. An action tied to a deleted source reports source unavailable.
- A timeout, unreadable archive, invalid signature, checksum mismatch, incompatible core or unresolved required dependency produces a visible outcome. A failed site refresh blocks actions that require that site's refreshed data for the run.
- A version that cannot be mapped to a major.minor line requires Pinned or Latest. A policy with no eligible candidate reports that outcome. Existing installed versions are never automatically downgraded by an upgrade policy.
- Concurrent approvals and overlapping window triggers result in one approval transition, one resulting queue action and one active application run. The safe restart waits for running builds. The queue reports the wait and marks success after the expected version is active.
- Disabling the feature pauses catalog processing and preserves its records and configuration. Re-enabling resumes processing without reseeding the catalog.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Administrators MUST be able to toggle the catalog under Manage Jenkins → Security → Plugin catalog. It MUST ship off by default and pin each installed plugin on first enablement. The existing administrator Plugin Manager, including uploads, removals and dynamic loading, MUST retain its behavior. Catalog changes apply controller-wide.
- **FR-002** — Administrators MUST be able to add, edit and remove catalog entries. Each entry MUST capture the plugin ID, policy, notes, adding actor and time, and originating request where applicable. Policies MUST support Pinned to an exact version, Latest patch within the selected major.minor line, and Latest across releases compatible with the controller.
- **FR-003** — The feature MUST enforce Plugins/Install independently of Overall/Manage. Stewards and administrators can approve or reject requests, register sites, and queue catalog installs, upgrades and rollbacks. Stewards can edit, delete or move only their own sites. Administrators can manage all sites, entry policies, the schedule, and Apply now. Steward uninstall is outside scope.
- **FR-004** — Overall/Read MUST grant catalog, Sites list, queue and action history access and the ability to create and edit one's own pending requests. Request details MUST be readable by the requester, reviewers and auditors. Overall/SystemRead MUST grant read-only access to every feature page and its records, including approval history, unless a separate permission grants a write action.
- **FR-005** — Site registration MUST accept a display name, update-center metadata URL, PEM signing certificate and optional access token with configurable query parameter name defaulting to `token`. The site MUST validate signed metadata against its registered certificate and Test connection MUST show signature result and plugin count when metadata can be read. Jenkins-signed default sites and mirrors MUST retain their existing trust behavior, including existing administrator-controlled signature-check configuration.
- **FR-006** — The Sites page MUST show and allow reordering of private sites. For ordinary catalog and dependency resolution the first site listing the plugin ID supplies the candidate versions. Private sites precede the Jenkins project site. Existing custom sites keep their relative order and remain editable through existing administration. Administrators MUST be able to convert one using Manage as private site.
- **FR-007** — Outbound preview, metadata and artifact requests MUST honor controller proxy settings. Authenticated private-site requests MUST support the configured query token for metadata and authorized artifact destinations. Saved credentials MUST be protected and omitted from rendered forms, diagnostics, queue views and exports, and download and audit logs. Requester-controlled URLs and redirects MUST remain within the controller's permitted preview destinations and use no stored site credentials.
- **FR-008** — A request MUST capture a justification and one plugin selected from a registered site or identified by a source URL, with optional version and explicit pin selection. Vendor sources MAY be update-site JSON, including the standard wrapped format, or direct HPI/JPI links. For metadata listing multiple plugins, the requester MUST select one plugin before approval.
- **FR-009** — Filing or editing a URL request MUST refresh its stored preview. Preview MUST support permitted redirects, show plugin ID, version, core requirement, dependencies and artifact size where available, and report recognizable errors. An unrecognizable response MUST show status, content type and up to the first 2 KB as inert text with credentials and sensitive content redacted. Preview MUST read at most 5 MB and return results or a timeout within 20 seconds.
- **FR-010** — Reviewers MUST see the resolved plugin and version, dependencies, source and active warnings. Requesters MUST be able to edit their own pending plugin, version, source and justification. Existing approvals MUST carry forward, with edit history showing who changed what and when and identifying the revision each approval covered.
- **FR-011** — Two distinct authorized users MUST approve a valid request before it becomes approved. A Steward who filed it MAY provide one approval. An authorized rejection with a comment MUST close the pending request. Authorized reviewers and auditors MUST be able to export its approval history.
- **FR-012** — Approval MUST create an entry with Latest patch anchored to the approved version, or Pinned when requested or when a direct archive has no trusted version feed, and queue installation. Where an entry already exists, its policy MUST govern the requested version. Incompatible requests MUST show a policy conflict before final approval. Explicit source requests MUST preserve the reviewed source and artifact identity within the existing policy. A direct archive MUST have a verifiable digest and remain at its approved version until another source/version is approved.
- **FR-013** — Stewards MUST be able to queue Install, Upgrade and Roll back for catalog entries. Administrators MUST be able to configure a cron schedule and run Apply now. With no schedule configured by default, ordinary actions wait for an administrator-triggered run. Each run MUST refresh site metadata and evaluate queued actions and all Latest patch and Latest entries.
- **FR-014** — Installs and upgrades MUST honor core and dependency compatibility, resolve required missing or outdated dependencies without separate requests, and verify artifacts against source checksums or the reviewed digest. All catalog installs, upgrades and rollbacks MUST block versions with active security warnings, including required dependency versions proposed for installation. Affected actions MUST show Skipped — security warning and link the advisory.
- **FR-015** — Scheduled and immediate rollback MUST restore the eligible previous backup if available. With no backup, a Steward MUST be able to select an eligible version still listed by the plugin's source. Rollback overrides the normal upgrade policy for that action. A run that changes installed plugins MUST initiate a safe restart that waits for running builds.
- **FR-016** — Plugin Catalog → Queue and `/plugin-catalog/queue/api/json` MUST expose the same permission-checked data for queued, running and completed actions. Records MUST show plugin, action, resolved version, site, exact artifact location with credentials redacted, SHA-256, queue actor, originating request, status and timestamps. Fields pending resolution MUST be identified as unavailable. Completed actions MUST remain available for 400 days.
- **FR-017** — The catalog MUST audit enablement changes, entry changes, request submissions and edits, approval and rejection decisions, site changes and reordering, queue actions, window start and finish, and install, upgrade and rollback outcomes. Records MUST show actor and timestamp, using a system actor for automation and retaining initiating user attribution where applicable. Audit events MUST be available through `jenkins.plugincatalog.audit` and `$JENKINS_HOME/logs/plugin-catalog-audit.log` and download provenance MUST be visible at INFO to Overall/SystemRead.
- **FR-018** — Catalog pages MUST use existing Plugin Manager interaction conventions and meet WCAG 2.1 AA. Release documentation MUST cover delegation, Steward quick-start and Artifactory and Nexus setup. Configuration as Code support for entries, windows and sites is a coordinated dependency in the same release train.
- **FR-019** — Rollout measurement MUST capture request-to-installed time, monthly request count, approval time, rollback rate and before/after administrator counts on design-partner controllers.

### Key Entities *(include if feature involves data)*

- **Catalog entry** — Controller-wide plugin allowance with version policy and anchor, notes, provenance and optional request.
- **Plugin request** — Requester, selected plugin and source, requested version and pin preference, preview, justification, status and revision history.
- **Review decision** — Request, reviewer, revision, time, outcome and any comment.
- **Private update site** — Owned and ordered repository with display identity, URL, signing trust and optional protected credentials.
- **Queue action** — Requested operation, resolved artifact and provenance, initiating actor, lifecycle status and timestamps.
- **Maintenance window** — Controller schedule and individual runs, including immediate runs and restart outcome.
- **Audit event** — Attributable record of a change or operational outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Design partners see a median request-to-installed time under one business day. In the acceptance exercise, a requester and two Stewards complete a standard catalog request through installation with zero administrator actions after setup.
- **SC-002** — Preview returns usable metadata, a diagnostic or a timeout within 20 seconds while reading at most 5 MB. A requester can correct a test login-page, 404 or landing-page link from the diagnostic and submit a valid replacement without assistance.
- **SC-003** — A window with 40 queued actions, including downloads and safe restart, completes in under 15 minutes on design-partner controllers when running builds allow restart within that time. Waiting for builds is visible and measured.
- **SC-004** — Every catalog acceptance case involving a version with an active warning blocks installation of that version and links the corresponding advisory.
- **SC-005** — Every completed action in the 400-day retention period can be traced to its outcome and provenance by an auditor. A reviewer can export a two-approval record and identify the approved revisions. Catalog pages pass the WCAG 2.1 AA acceptance review.

## Assumptions

- V1 offers Latest as an administrator-selected policy. Approved requests default to Latest patch unless they explicitly request Pinned. The controller time zone governs maintenance cron. The interface and queue provide status in v1. Email and Slack notifications and multi-plugin requests are deferred.
- One authenticated reviewer counts once even when they filed the request. Approvals carry across every pending edit as required by the PRD. Revision attribution lets reviewers see the scope of each earlier approval. The current request must pass validation before final approval.
- Registered-site selection helps discovery. Ordinary catalog resolution follows site precedence. An explicit vendor source is tied to its reviewed identity, verified on installation, and does not become a global site merely by approval. Signed vendor metadata must satisfy controller trust policy before it can supply artifacts. A direct archive without a trusted version feed is pinned to the reviewed digest. Latest patch anchors use the version's numeric major and minor where available.
- Private sites follow their displayed order before the project site and retain existing custom sites' relative order. An owner can move their own site while preserving the relative order of every other site. Only authorized artifact destinations receive site credentials. Queue and log provenance preserves the full non-secret location.
- Warning and compatibility checks are repeated at execution for all affected versions. Catalog entries govern catalog operations, with an exception for required dependencies. Administrator operations and existing installations retain their independent lifecycle.
- Rollback suppresses automatic re-upgrade of that entry until a Steward explicitly requests an upgrade or an administrator changes its policy. Immediate rollback uses the same validation and safe restart as a scheduled run.
- The approved rollout targets the March 2027 weekly and June 2027 LTS baseline. Proxy settings, current update-site trust and warnings, existing restart behavior, and coordinated Configuration as Code support are external dependencies.
