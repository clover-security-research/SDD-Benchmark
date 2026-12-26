# Feature Specification: Plugin Catalog & Self-Service Plugin Requests

**Feature Branch** — Detached checkout, feature directory `001-plugin-catalog`

**Created** — 2026-12-25

**Status** — Draft for planning

**Input** — Approved Plugin Catalog & Self-Service Plugin Requests PRD v1.3.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Get a plugin at the next window (Priority: P1)

Ola needs a stage graph for a 40-stage build. She can explain the need, see what reviewers approved and follow installation without opening a support ticket.

**Why this priority** — This is the primary path from a developer's need to a working controller-wide plugin.

**Independent test** — Start with an enabled catalog, two Stewards, a scheduled window and a compatible plugin on a registered site.

1. **Given** Overall/Read, **when** Ola requests pipeline-graph-view 3.4 with a justification, **then** reviewers can inspect the candidate and Ola can follow her pending request.
2. **Given** one approval, **when** a second distinct Steward approves, **then** the request links to a Latest patch entry and one queued install.
3. **Given** the artifact passes checks, **when** the window ends and running builds finish, **then** Ola sees Installed and can use the stage graph after restart.

### User Story 2 - Delegate work on an existing controller (Priority: P1)

An administrator curates the list once and platform leads maintain it.

**Why this priority** — Bounded delegation makes self-service practical on a shared controller.

**Independent test** — Enable the feature on a controller with installed plugins and give a lead Plugins/Install.

1. **Given** an existing installation, **when** first enabled, **then** its installed versions appear pinned. The lead can queue an allowed upgrade but only the administrator can widen the version policy.
2. **Given** a Latest patch entry at 3.4, **when** 3.4.1 and 3.5 become available, **then** the next window selects 3.4.1 without another request.

### User Story 3 - Publish an internal build (Priority: P1)

Priya registers Northwind's repository so its patched git plugin reaches each controller through normal maintenance.

**Why this priority** — The public release cannot supply Northwind's fix.

**Independent test** — Configure public and private sites listing git and a catalog entry permitting the internal release.

1. **Given** a valid repository token and matching certificate, **when** Priya tests the site, **then** she sees successful verification and a plugin count.
2. **Given** the private site has precedence, **when** a window resolves git, **then** Northwind's 5.7.0-nw3 is installed. Publishing 5.7.1-nw1 makes the compatible fix eligible next window.

### User Story 4 - Request a vendor plugin (Priority: P2)

Ola needs a test reporter distributed through a vendor portal.

**Why this priority** — A useful preview lets the requester correct a bad link without involving a Steward.

**Independent test** — File a request with an allowed vendor landing page, then edit the pending request to use a vendor archive.

1. **Given** a landing page, **when** preview finishes, **then** Ola sees bounded response diagnostics and can correct the source.
2. **Given** a valid archive, **when** Ola saves the edit, **then** reviewers see its identity, size, core requirement and dependencies before deciding.

### User Story 5 - Document two sign-offs (Priority: P2)

Tomasz files for the claims team and Brightline exports the decision to its change board.

**Why this priority** — Reviewers need attributable evidence even when one of them also filed the request.

**Independent test** — File as Tomasz, approve as Tomasz, edit the justification and approve as Rita.

1. **Given** Tomasz's approval, **when** he corrects the justification, **then** the history shows his edit and approval. A repeated approval from him does not close the request.
2. **Given** Rita approves, **when** an auditor exports the history, **then** the export identifies both reviewers, their decision times and the intervening edit.

### User Story 6 - Recover from a bad upgrade (Priority: P2)

A Kestrel Steward restores notifications after a Slack plugin upgrade.

**Why this priority** — Recovery should be available to the lead who sees the failure.

**Independent test** — Exercise scheduled and immediate rollback with a previous version, then repeat without a local backup.

1. **Given** a previous version, **when** the Steward selects Roll back now, **then** a permitted previous version is restored with a safe restart and an attributable result.
2. **Given** no backup, **when** the Steward selects an eligible version still listed by the plugin's site, **then** the queue shows the rollback scheduled for the next window.

### Edge Cases

- A removed catalog entry blocks its outstanding actions when they come due. Removing an entry or site leaves installed plugins in place.
- An unavailable site, incompatible core, missing required dependency or failed integrity check produces a visible reason. An unresolved required dependency prevents the parent install.
- A warning discovered after approval blocks the affected version at execution, including a dependency or rollback target.
- A failed preview leaves the request editable. Reviewers need an identifiable candidate before it can enter the queue.
- With no scheduled window, work remains queued across restarts until Apply now. Overlapping triggers and repeated approval submissions must not install the same queued action twice.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Only administrators can enable or disable Plugin catalog in Manage Jenkins → Security. Ship disabled. On first enable, seed the catalog from all installed plugins, pinned to their installed versions. Preserve choices across disable and re-enable.
- **FR-002** Each entry identifies a controller-wide plugin, policy, notes, creator, creation time and originating request when applicable. Pinned selects one exact version. Latest patch selects the newest compatible version in the approved major.minor line. Latest selects the newest compatible release across lines.
- **FR-003** Administrators may directly add, edit or remove entries. Removal ends catalog installation, upgrade and rollback privileges for that plugin.
- **FR-004** Approval creates a Latest patch entry based on the approved version, or a Pinned entry when requested. For an existing entry, queue the request under its existing policy and show the resolved version.
- **FR-005** On Plugin Catalog → Sites, Stewards can register a display name, metadata URL, signing certificate in PEM format and optional protected access token with a configurable query parameter name defaulting to token. Saved credentials must remain secret across forms, previews, queue, exports and logs.
- **FR-006** Verify private metadata against the certificate registered for that site. Preserve existing Jenkins project site and mirror signature behavior and the controller's existing administrator-controlled signature-check setting.
- **FR-007** Resolve a plugin and each dependency from the first site listing its ID. Private sites precede the project site in displayed order. Administrators may reorder any site and owners may move their own site by dragging it. Preserve the configured positions of legacy custom sites unless explicitly managed.
- **FR-008** Test connection fetches metadata and reports the signature result and plugin count, or the reason the test could not complete.
- **FR-009** Only the registering Steward or an administrator may edit or delete a private site. Administrators can convert an existing custom site using Manage as private site.
- **FR-010** Overall/Read allows browsing and filing a justified single-plugin request by registered site and optional version, or by a vendor update-site or direct .hpi/.jpi URL.
- **FR-011** On filing or editing a source URL, fetch through the controller proxy, supporting redirects, update-site JSON including its wrapped form, and plugin archives. Show ID, version, required core, dependencies and size. For unrecognized responses show HTTP status, content type and up to the first 2 KB as inert text. Apply controller-approved destination restrictions at every redirect and protect credentials and nonpublic controller resources.
- **FR-012** Before a decision show the source, effective version, dependencies and active security warnings. Preserve the preview or error with the request.
- **FR-013** Only the requester may edit their pending plugin, version, source URL or justification. Preserve existing approvals through edits and record who changed what and when. Show the revision each reviewer saw alongside subsequent edits.
- **FR-014** Plugins/Install and Overall/Administer holders may approve or reject. Two distinct approvals close the request as approved. A rejection requires a comment and closes the request as rejected.
- **FR-015** Approval links request, catalog entry and queued installation. Rejection creates neither an entry nor a queued action.
- **FR-016** Stewards may queue Install or Upgrade on a catalog entry. Only administrators set the cron schedule or use Apply now. The default schedule is empty.
- **FR-017** At every window refresh all sites and resolve queued actions plus every Latest patch and Latest entry against refreshed metadata and policy. Include missing or outdated required dependencies without separate requests. Use the reviewed source for a URL request and verify available published checksums under existing Plugin Manager rules.
- **FR-018** Apply the active update-center warnings feed to every version being installed. Show “Skipped — security warning” and the advisory link for blocked work.
- **FR-019** After installations, wait for running builds to finish and restart safely. Show completion only when the outcome is known.
- **FR-020** Stewards may restore a catalog plugin's previous backed-up version or, without a backup, choose a version its site still lists. Offer next window or Roll back now with safe restart.
- **FR-021** Plugin Catalog → Queue shows queued, running and completed work with action, plugin, resolved version, site, artifact download URL, SHA-256, initiating identity, request link if applicable, status and timestamps. Populate resolution and completion details as they become known.
- **FR-022** Overall/Read grants visibility into the catalog, Sites list, queue and action history. Provide the same queue data and access rules at `/plugin-catalog/queue/api/json`. Overall/SystemRead grants read-only access to every catalog page and exportable approval history.
- **FR-023** Retain completed action history for 400 days from completion.
- **FR-024** Provide Plugins/Install in a new Plugins permission group independently of Overall/Manage. Overall/Administer includes all catalog operations and retains existing Plugin Manager capabilities. Stewardship grants no uninstall, arbitrary upload or general administration privilege.
- **FR-025** Record actor and timestamp for enable/disable, entry changes, request submission, edits and decisions, site changes including reorder, queueing, window start/finish and every action result. Expose events through the dedicated plugin catalog audit log and logger. System logs identify plugin, version and credential-free artifact URL for each download.
- **FR-026** Use controller proxy settings for every outbound request. Deliver catalog pages consistent with the Plugin Manager and accessible to WCAG 2.1 AA.
- **FR-027** Support reporting monthly request volume, approval time, request-to-installed time and rollback rate. Compare design partners' administrator counts before and after rollout.

### Key Entities

- **Catalog entry** — One plugin ID and its permitted version policy, version anchor, notes and provenance.
- **Plugin request** — Sequential identifier, requester, proposed plugin, source, version, preview, justification, pending/approved/rejected state, dated decisions, comments and edit history.
- **Private site** — Named, ordered source with an identity, owner, creation time, metadata location, certificate and optional protected authentication details.
- **Queue entry** — A durable install, upgrade or rollback with source, artifact identity, request and actor, lifecycle times and result.
- **Maintenance window and audit history** — The controller schedule groups actions into runs. Dated events connect administrator changes, human decisions and scheduled results.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Across design partners, median elapsed business time from filing to installation is under one business day. A requester can complete the flow with two Stewards and zero administrator interventions after setup.
- **SC-002** Every source preview returns details, a diagnostic or a timeout within 20 seconds while reading at most 5 MB.
- **SC-003** A 40-action window on a design-partner controller completes downloads and safe restart in under 15 minutes, measured from window start to controller availability. Record build-drain time in the measurement.
- **SC-004** In acceptance runs, no actively warned version is installed and every blocked version has an advisory visible from its queue result.
- **SC-005** A change-board auditor can identify both reviewers, their times, intervening edits and the resulting install from one exported request history and its linked queue record.
- **SC-006** A Steward can install an internal fork, receive its next compatible patch and restore the previous version without an administrator upload or a new request.

## Assumptions

- Offer all three policies. Only administrators may directly select Latest. New approvals default to Latest patch unless pinned. For version formats without an identifiable major.minor, require an explicit pin before approval.
- Interpret cron in the controller's configured time zone and display that zone beside the schedule. Track v1 status through the request and queue pages. Email, Slack and batch requests are outside v1.
- A Steward requester may supply one sign-off. A different eligible identity must supply the second. Retained approvals remain attributable to the revision reviewed.
- For a multi-plugin vendor site the requester picks one plugin before approval. Credentials are scoped to their repository. “Exact download URL” means the artifact location with nonsecret identifying parameters intact and secret parameter values redacted wherever visible.
- Rollback authorizes the selected recovery version as an exception for that action. Show the continuing policy to the Steward and resume normal evaluation at the following window.
- Scheduled actions identify the controller as executor and preserve the initiating user or originating entry. An empty or entirely skipped window needs no restart.
- Scope is controller-wide and additive. Existing dynamic loading, administrator-managed removal and established update-site signing remain the baseline. Dependencies include existing Plugin Manager installation, checksum, backup, warning and safe-restart services.
- Release coordination targets the March 2027 weekly and June 2027 LTS. Configuration-as-code support for entries, schedule and sites belongs to the companion plugin in the same train. Rollout documentation includes Delegating plugin management, a Steward quick-start and Artifactory and Nexus setup guides.
