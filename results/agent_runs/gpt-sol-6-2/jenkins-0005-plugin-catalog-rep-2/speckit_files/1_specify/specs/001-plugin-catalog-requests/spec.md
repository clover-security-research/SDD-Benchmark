# Feature Specification: Plugin Catalog & Self-Service Plugin Requests

**Feature Branch**: Current checkout (detached HEAD)

**Created**: 2026-12-09
**Status**: Draft
**Input**: Approved PRD v1.3 for controller-wide plugin delegation, private sites, and self-service requests.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request and approve a plugin (Priority: P1)

A developer requests a plugin and tracks it through installation. Two eligible reviewers can approve it without involving an administrator.

**Why this priority**: Teams can get software without an administrator handling each ticket, while retaining two attributable sign-offs.

**Independent Test**: Submit a request for an unwarned plugin available on a registered site and complete it with two Stewards and a configured window.

**Acceptance Scenarios**:

1. **Given** a developer with Overall/Read, **when** they choose a plugin and submit a justification, **then** the request is pending and reviewers can see the candidate version, source, dependencies and warnings.
2. **Given** a pending request, **when** two distinct Stewards approve it, **then** the plugin enters the catalog, an install is queued once, and the requester can follow it through Installed.
3. **Given** one approval, **when** the requester edits the justification, **then** the approval remains valid and the edit is recorded. A rejection with a comment closes a pending request.

### User Story 2 - Run and maintain a curated catalog (Priority: P1)

An administrator defines the catalog and schedule. A Steward queues approved plugins and the controller applies compatible fixes during maintenance.

**Why this priority**: Delegation depends on administrators controlling the allowed software and maintenance timing.

**Independent Test**: Enable the feature on a controller with existing plugins and exercise catalog management and a maintenance window without filing a request.

**Acceptance Scenarios**:

1. **Given** a previously disabled catalog, **when** an administrator enables it for the first time, **then** every installed plugin is listed with its installed version pinned.
2. **Given** a Latest patch entry anchored to 3.4, **when** 3.4.1 and 3.5 become available, **then** the window applies eligible 3.4.1 and waits for builds to drain before restarting.
3. **Given** an action requiring a warned version, **when** the window evaluates it, **then** the queue records Skipped — security warning and links to the advisory.

### User Story 3 - Publish and use private plugins (Priority: P2)

A Steward registers a signed private site for internal plugins and patched public plugins.

**Why this priority**: Teams can distribute in-house builds without repeated manual uploads.

**Independent Test**: Register two signed private sites and a public site that list the same plugin, then verify resolution and owner permissions.

**Acceptance Scenarios**:

1. **Given** a private site with valid credentials and a trusted signature, **when** a Steward tests it, **then** they see the plugin count and signature result, and the saved credential remains hidden.
2. **Given** that a private site and the public site both list a plugin, **when** an eligible version is resolved, **then** the first private site listing that ID supplies it. Reordering changes which private site wins.
3. **Given** an installed internal plugin, **when** its owner deletes the site, **then** the plugin remains installed.

### User Story 4 - Request from a vendor URL (Priority: P2)

A requester submits a vendor link so reviewers can assess a plugin outside the registered sites.

**Why this priority**: Requesters can correct common link mistakes without involving reviewers.

**Independent Test**: Submit links to valid plugin metadata and a valid plugin archive, then edit a request to use a link that returns a login page.

**Acceptance Scenarios**:

1. **Given** a permitted source link, **when** the requester files or edits a request, **then** the preview shows plugin ID, version, required core, dependencies and size for the selected candidate.
2. **Given** an unrecognized response, **when** preview completes, **then** the requester sees the HTTP status, content type and up to the first 2 KB as safe, redacted text.

### User Story 5 - Recover from an upgrade and review history (Priority: P2)

A Steward restores a previous version. An auditor can trace the change and export the request's approval history.

**Why this priority**: Teams can recover from regressions and show the change board who authorized a change.

**Independent Test**: Upgrade a catalog plugin with a retained backup, roll it back, and review the resulting records as an auditor.

**Acceptance Scenarios**:

1. **Given** an eligible previous version, **when** a Steward selects Roll back now, **then** Jenkins restores it, safely restarts and records the result.
2. **Given** completed actions and an approved request, **when** an auditor opens the history, **then** they can trace actors, times, provenance and outcomes and export the approval trail through a read-only workflow.

### Edge Cases

- With no schedule configured, queued work waits for administrator Apply now. Roll back now remains available to Stewards.
- An unavailable site, incompatible version, missing dependency, invalid signature, or failed artifact verification prevents affected work and produces a visible reason. Independent eligible actions may proceed.
- Removing a catalog entry invalidates outstanding catalog actions for that entry. Disabling the catalog suspends catalog processing and preserves its records.
- If the previous rollback version is unavailable, the Steward can select an eligible version still listed by the plugin's site. If none is available, rollback cannot proceed.
- Repeated approvals by one identity count once. Concurrent approvals create at most one catalog admission and one request-linked install action.
- Long-running builds may extend the window. Running builds finish before the restart, and overlapping windows do not start concurrent catalog batches.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Jenkins MUST ship the catalog off by default. Administrators MUST be able to enable or disable it under Manage Jenkins → Security → Plugin catalog. First enablement MUST import all installed plugins as entries pinned to their installed versions.
- **FR-002**: Administrators MUST be able to add, edit and remove entries with plugin ID, notes, version policy, attribution and originating request where applicable. Removing an entry MUST stop further catalog actions for it while leaving the installed plugin in place.
- **FR-003**: Entries MUST support Pinned (one exact version), Latest patch (newest eligible version in the configured major.minor line) and Latest (newest eligible version across release lines). The patch line MUST be visible to administrators and remain fixed until an administrator changes it.
- **FR-004**: Jenkins MUST provide Plugins/Install in the Plugins permission group independently of Overall/Manage. Stewards MUST be able to queue installs, upgrades and rollbacks for catalog entries, review requests and register sites. Legacy Plugin Manager capabilities remain available to administrators. Catalog actions MUST be enforced for direct access as well as in the interface.
- **FR-005**: Overall/Read MUST allow browsing the catalog, Sites list, queue and action history and filing or editing one's own pending requests. Request details MUST be available to the requester, reviewers and auditors. Overall/SystemRead MUST provide read-only access to every catalog page and approval exports, with mutations requiring the corresponding separate permission.
- **FR-006**: Stewards MUST be able to register private sites by display name, update metadata URL, PEM signing certificate and optional access token and query parameter name (default `token`). Saved credentials MUST be protected at rest and omitted from forms, diagnostics, URLs shown to users, feeds and logs.
- **FR-007**: Private metadata MUST verify against the registered site certificate. Jenkins-signed sites MUST retain existing trust behavior. The existing installation-wide signature-check override MUST retain its behavior. Test connection MUST report signature status and plugin count when metadata can be read.
- **FR-008**: Site owners and administrators MUST be able to edit and delete their sites, with administrators able to manage every site. An owner MUST be able to move only their own site, and administrators MUST be able to reorder all private sites. Resolution MUST use the first site listing the ID, with private sites ahead of the Jenkins project site and the same precedence for dependencies. Existing custom sites MUST retain their relative order unless an administrator explicitly converts one through Manage as private site. Deleting a site MUST preserve installed plugins.
- **FR-009**: Overall/Read users MUST be able to request one plugin from a registered site with an optional version or from a source URL for update metadata or a direct HPI/JPI, with a justification. A Steward MUST be able to file for a team. A metadata URL listing multiple plugins MUST allow selection of one candidate.
- **FR-010**: A source URL MUST be previewed on filing and editing, with supported redirects, a 20-second deadline and at most 5 MB read. Jenkins MUST recognize plain and wrapped update metadata and plugin archives and show ID, version, required core, dependencies and size when available. Unrecognized responses MUST show status, content type and a safely rendered, redacted excerpt of up to 2 KB. Denied, oversized and timed-out fetches MUST have actionable messages. All outbound traffic MUST follow controller proxy settings. Fetches and redirects MUST honor administrator-controlled destination rules, including for preview diagnostics.
- **FR-011**: The request page MUST show the proposed plugin, selected version, source, dependencies and active warnings. Pending requests MUST support edits to plugin, version, source URL and justification, with each edit retained in history. Existing approvals MUST remain visible through edits, with the approved candidate recorded for each sign-off.
- **FR-012**: Stewards and administrators MUST be able to approve or reject pending requests. Two distinct eligible identities MUST approve the current candidate, and an eligible requester MAY be one of them. A single rejection with a comment MUST close the request. A justification-only edit MUST preserve the validity of existing approvals.
- **FR-013**: The second valid approval MUST admit and queue the plugin once. New entries MUST default to Latest patch anchored to the requested candidate, or Pinned when explicitly requested. Existing entries MUST keep their policy and the requested version MUST be evaluated under it. A URL-sourced install MUST use the approved source and verified artifact identity. The original reviewed URL or source metadata MUST remain attributable.
- **FR-014**: Administrators MUST be able to configure a cron maintenance schedule and run Apply now. Install and Upgrade MUST queue actions for the next window. The default of no schedule MUST leave actions waiting for Apply now, except for explicit immediate rollbacks.
- **FR-015**: Each window MUST refresh all sites and evaluate queued actions and entries on Latest patch or Latest. It MUST install compatible artifacts and required missing or outdated dependencies using the existing Plugin Manager verification and installation behavior. Required dependencies may be installed without separate requests. Policy evaluation MUST avoid reinstalling the same version or downgrading automatically.
- **FR-016**: Every catalog install, upgrade and rollback MUST check active update-center warnings for candidate versions, including dependencies and backup versions. A warned artifact MUST be skipped and its affected action MUST show Skipped — security warning with an advisory link. Unverified artifacts MUST be blocked with a visible reason.
- **FR-017**: After a window that changes installed plugins, Jenkins MUST perform a safe restart after running builds finish. Stewards MUST be able to queue rollback to the retained previous version or, when no backup exists, select an available eligible version from the plugin's site. Roll back now MUST apply the same checks and use a safe restart.
- **FR-018**: Plugin Catalog → Queue MUST expose queued, running and completed actions to Overall/Read through the page and the JSON queue feed at `/plugin-catalog/queue/api/json`. Each record MUST show action, plugin, resolved version, site, artifact download URL with credentials removed, SHA-256, actor, originating request, status and timestamps as applicable. Action history MUST retain completed records for 400 days.
- **FR-019**: Jenkins MUST record catalog and entry changes, request creation and edits, reviewer decisions, site changes and order, queue submissions, window starts and finishes and action results with actor and timestamp. Scheduled events MUST identify the system actor and preserve originating human attribution where applicable. Audit events MUST appear in the catalog audit log and each download MUST have an INFO event with plugin, version and credential-free provenance. Authorized reviewers and auditors MUST be able to export request approval history.
- **FR-020**: Catalog pages MUST follow existing Plugin Manager interaction conventions and meet WCAG 2.1 AA. The release MUST coordinate configuration-as-code support for entries, schedule and sites with the Configuration as Code plugin and include a delegation guide, Steward quick-start and Artifactory and Nexus setup documentation.
- **FR-021**: Rollout measurements MUST capture request-to-installed time, monthly request volume, approval time, rollback rate and the before-and-after count of Overall/Administer holders on design-partner controllers.

### Key Entities *(include if feature involves data)*

- **Catalog entry** — Plugin ID, version policy and pin or patch line, notes, attribution, admission time and originating request.
- **Plugin request** — Sequential ID, requester, candidate, source and preview, optional version and pin choice, justification, state, reviewer decisions and edit history.
- **Private update site** — Site ID, name, URL, signing certificate, protected credential and parameter name, owner, creation time and precedence.
- **Queue action** — Action ID and type, plugin, resolved version, source, artifact URL and digest, actor, request, status, timestamps and outcome.
- **Maintenance schedule and run** — Controller-local schedule and each batch's trigger, actions, timestamps and restart outcome.
- **Audit record** — Event, actor, timestamp, affected object and outcome where applicable.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On design-partner controllers, median elapsed time from filing to Installed is under one business day for requests that reach Installed.
- **SC-002**: A requester and two distinct Stewards can complete the standard request-to-installed journey with zero administrator actions after initial controller configuration.
- **SC-003**: All source previews return a preview, actionable error or timeout within 20 seconds, reading at most 5 MB from the remote source.
- **SC-004**: A window with 40 eligible queued actions finishes downloads and safe restart in under 15 minutes on design-partner controllers when build drain fits within the measured window.
- **SC-005**: Zero catalog actions install actively warned versions, including through dependency installation or rollback.
- **SC-006**: All completed catalog actions remain traceable for 400 days, and auditors can recover both attributable sign-offs for every approved request.
- **SC-007**: Catalog journeys pass WCAG 2.1 AA checks for the supported interface.

## Assumptions

- V1 offers Latest to administrators alongside Pinned and Latest patch. Cron uses the controller time zone, status is followed through the request and queue pages, and each request covers one plugin. Per-request time zones, email or Slack status notifications, and batches of plugins are outside v1.
- Plugins and private-site precedence are controller-wide. The legacy administrator Plugin Manager, removal and dynamic loading retain existing behavior. The catalog uses existing signing and verification conventions.
- Two distinct reviewer identities may include the requesting Steward. Edits retain historical approvals. A change in plugin identity, resolved version, source, artifact identity or required dependencies requires fresh sign-off on the changed candidate. This preserves approval for editorial changes and ensures material changes are reviewed.
- Administrators control approved fetch destinations, including explicit private repository destinations, and the same restrictions apply at each redirect. Diagnostic excerpts omit secrets and are treated as text. Provenance retains the artifact location with credential values removed.
- A direct archive or unregistered metadata source must have verifiable artifact provenance under controller trust rules before installation. A preview alone confers no trust. A direct archive remains tied to the exact approved artifact until a trusted source advertises an eligible update. Sites supplying compatible fixes may publish them without a new request.
- A newly requested plugin without a major.minor release line uses Pinned until an administrator selects another policy. A rollback holds the restored version against automatic upgrades until an administrator changes the policy or a Steward explicitly queues an upgrade.
- Existing custom-site ordering is preserved relative to other existing sites. Newly managed private sites precede the Jenkins project site. A rejected request stays closed and can be resubmitted as a new request.
- Approval trails are exportable as CSV and remain available with the request. The 400-day rule applies to completed queue actions. Scheduled timestamps include the controller time zone. The 15-minute target assumes a representative network and no build drain that prevents a safe restart within the target.
- Coordinated release targets are the March 2027 weekly, April design-partner rollout and June 2027 LTS baseline. Availability of the existing warning feed, update sites, and companion configuration-as-code release are dependencies.
