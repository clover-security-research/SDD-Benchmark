# Feature Specification: Plugin Catalog & Self-Service Plugin Requests

**Feature Branch**: Detached checkout, feature directory `001-plugin-catalog`  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved PRD v1.3 for shared Jenkins controllers

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Delegate routine plugin changes (Priority: P1)

An administrator defines which plugins can run through the catalog. A Plugin Steward manages those plugins without temporary administrator access.

**Why this priority**: Delegation depends on a predictable boundary around controller-wide changes.

**Independent Test**: Enable the catalog on a populated controller and compare what a Steward, a manager and an administrator can change.

**Acceptance Scenarios**:

1. **Given** two installed plugins, **when** an administrator first enables the catalog, **then** both appear pinned to their installed versions.
2. **Given** an administrator adds a third entry, **when** a Steward queues its installation without a schedule, **then** it waits for Apply now and Overall/Manage alone cannot initiate either action.
3. **Given** a queued upgrade, **when** the administrator removes the entry, **then** the upgrade cannot proceed and the installed plugin remains.

### User Story 2 - Get a plugin with two sign-offs (Priority: P1)

Ola requests pipeline-graph-view 3.4 and explains why the team needs it. Two Stewards review the proposed change. Ola follows it through restart.

**Why this priority**: This replaces the administrator ticket and spreadsheet.

**Independent Test**: Use a scheduled controller, a requester and two reviewers to complete a request without administrator intervention.

**Acceptance Scenarios**:

1. **Given** one approval, **when** Ola corrects the justification, **then** the approval remains and the history shows the edit.
2. **Given** a second distinct approval, **when** review closes, **then** one Latest patch entry and one linked queued installation appear. After the next successful window Ola sees Installed.
3. **Given** a Steward files and approves a request, **when** that Steward votes again, **then** it still has one approval. A different reviewer can approve or close it with a rejection comment.
4. **Given** a completed request, **when** an auditor exports its history, **then** the change board can identify the reviewed versions, edits, reviewers, decisions and times.

### User Story 3 - Stay patched and recover (Priority: P1)

A Steward relies on routine fixes and can restore service after a regression.

**Why this priority**: Delegated upgrades need both warning checks and a recovery path.

**Independent Test**: Start with an installed 3.4 entry on Latest patch and publish 3.4.1 and 3.5.0.

**Acceptance Scenarios**:

1. **Given** compatible releases, **when** the window opens, **then** 3.4.1 installs without review and running builds finish before restart.
2. **Given** a warning on a required dependency, **when** the change runs, **then** the affected installation is skipped with an advisory link.
3. **Given** a regression, **when** the Steward chooses Roll back now, **then** the saved previous version is restored with a safe restart. Without a backup the Steward can select a listed version for the next window.

### User Story 4 - Prefer an internal build (Priority: P2)

Priya registers Northwind's repository so its patched git plugin reaches the controller through normal maintenance.

**Why this priority**: Internal releases replace repeated manual uploads.

**Independent Test**: Configure private and public sites listing git and compare the selected source before and after changing site order.

**Acceptance Scenarios**:

1. **Given** valid site credentials and certificate, **when** Priya tests the site, **then** she sees the signature result and plugin count. A mismatched signature prevents use under normal signature checks.
2. **Given** Northwind first and Latest patch on 5.7, **when** 5.7.1-nw1 follows 5.7.0-nw3, **then** the next window takes the internal fix even if a newer public build exists.
3. **Given** another Steward, **when** they try to edit Priya's site, **then** access is denied. Priya can delete it without removing git.

### User Story 5 - Review a vendor release (Priority: P2)

Ola supplies a vendor link and can diagnose a portal page before review.

**Why this priority**: Vendors outside registered sites otherwise require administrator assistance.

**Independent Test**: Submit a login page, then replace it with a redirected plugin archive and separately try a vendor update site.

**Acceptance Scenarios**:

1. **Given** an unrecognized response, **when** preview finishes, **then** Ola sees response details and can correct the pending request.
2. **Given** a valid replacement, **when** reviewers open it, **then** they see the selected release, origin, size, core requirement, dependencies and warnings. Approval queues that source without registering a controller-wide site.

### Edge Cases

- Concurrent final votes must produce a single decision and at most one queued request action. Closed requests reject further edits and votes.
- A missing pin, incompatible core, unavailable selected source or unverifiable download must leave the affected change unapplied with a visible reason. Independent actions can finish.
- A repeated schedule trigger during a window must not start overlapping work. A window with no applied changes needs no restart.
- If a version lacks a recognizable major.minor, Latest patch holds the approved version and explains why automatic advancement is unavailable.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01** Only Overall/Administer may toggle Plugin catalog under Manage Jenkins → Security. Default off. First enablement imports every installed plugin as Pinned. Disabling suspends catalog changes and windows. Re-enabling retains configuration, requests and outstanding work.
- **FR-02** Administrators alone may directly add, edit or remove entries and set policies. Removal blocks all subsequent catalog actions for that entry without uninstalling it. Existing administrator Plugin Manager capabilities remain unchanged.
- **FR-03** Plugins/Install in the new Plugins permission group grants Steward actions independently of Overall/Manage. Administrators inherit them. Enforce permissions on every action. Overall/SystemRead grants read-only access throughout. Overall/Read permits browsing catalog, sites, queue and history, filing requests and following one's requests.
- **FR-04** Readers may request one plugin from any registered site with optional version, or supply an update-site or direct .hpi/.jpi URL. Require justification and offer pinning. Resolve omitted versions to the newest compatible release at preview. Require selection when metadata lists multiple plugins.
- **FR-05** On filing or editing a URL request, follow permitted redirects and save a preview of plain or wrapped update-site data or a plugin archive. Show ID, version, required Jenkins core, dependencies and size. For unrecognized responses show HTTP status, content type and up to the first 2 KB as inert text. Limit reads to 5 MB and return a result or timeout within 20 seconds. Explain size and connection failures and allow correction.
- **FR-06** Only the requester may edit a pending request's plugin, version, source or justification. Retain existing approvals across all edits. Record every revision and display what changed since each vote. Show reviewers the effective version, source, dependencies and active warnings. An unresolved preview cannot receive final approval.
- **FR-07** Two distinct Stewards or administrators approve a request, including the filing Steward if eligible. A single eligible rejection requires a comment and closes review. Provide exportable chronological approval and revision history.
- **FR-08** On approval create a linked entry using Latest patch anchored to the approved version, or Pinned if requested, and queue installation. Reuse an existing entry without changing its policy. Show any policy conflict before voting and resolve the queued request under that policy.
- **FR-09** On Plugin Catalog → Sites, Stewards may register a name, update-center.json URL, PEM signing certificate and optional access token with configurable query parameter name (default `token`). Test connection fetches metadata and reports plugin count and signature result or failure reason.
- **FR-10** Verify private metadata against that site's certificate alone. Preserve Jenkins project and mirror trust and the existing global signature-check override across sites. Protect stored tokens and never redisplay saved values. Use the configured parameter for that repository's metadata and artifact downloads only.
- **FR-11** Only the registering Steward or an administrator may edit, delete or move that site. Administrators may reorder all sites and convert existing sites using Manage as private site. Support dragging and keyboard reordering. Preserve existing custom site positions unless explicitly changed. Deletion leaves installed plugins intact.
- **FR-12** For registered sources choose the first site listing the ID in displayed order, private sites ahead of the Jenkins project site, including for dependencies. Explicit vendor requests use their supplied archive or selected vendor release. Use controller proxy settings for all outbound requests.
- **FR-13** Stewards may queue installs and upgrades only for catalog entries. Administrators configure a cron maintenance schedule or use Apply now. Reject invalid schedules without replacing the last valid setting. With no schedule, ordinary queued work waits for Apply now.
- **FR-14** At each scheduled or manual run refresh all sites, recheck eligibility and resolve queued work and all Latest patch and Latest entries. Pinned requires the exact version, Latest patch the newest compatible release within the anchor major.minor, Latest the newest compatible release across majors. Avoid reinstalling unchanged releases.
- **FR-15** Include missing or outdated required dependencies without separate requests. Check core compatibility, verify available published SHA-512/SHA-256 checksums and check active update-center warnings for every target including dependencies and rollbacks. Block affected changes with *Skipped — security warning* and link the advisory whenever a target is warned.
- **FR-16** Stewards may restore a catalog plugin's previous backup or, only without a backup, choose any version still listed by its site. Roll back queues for the next window. Roll back now runs only that recovery immediately. After applied changes perform a safe restart that waits for running builds. Confirm installed versions after restart before reporting success.
- **FR-17** Plugin Catalog → Queue and its equivalent machine-readable JSON view must expose identical pending, running and completed records to readers. Show queued, running, installed, skipped and failed outcomes with reasons where applicable. Retain completed actions for 400 days across restarts.
- **FR-18** Record actor and time in both the controller audit logger and dedicated catalog audit file for toggles, schedule changes, entry changes, request submissions, edits and decisions, site changes including ordering, queue submissions, window starts and finishes and every action result. Identify automatic work separately and preserve its initiator. Log each download at information level with plugin, version and source URL.
- **FR-19** Support reporting monthly request count, time to approval and installation, rollback rate and before/after counts of administrator holders at partner controllers. Match Plugin Manager interaction conventions and meet WCAG 2.1 AA throughout.

### Key Entities

- **Catalog entry** — unique controller-wide plugin ID, policy, anchor or pin, notes, adding actor and date, optional originating request.
- **Request** — sequential ID, requester, plugin, version, pin preference, source, saved preview or error, justification, pending/approved/rejected state, dated votes, comments and revision history.
- **Private site** — ID, display name, address, certificate, protected credential and parameter name, owner, creation time and priority.
- **Queue action** — ID, plugin, install/upgrade/rollback, resolved version, site, exact download address subject to credential masking, SHA-256, initiator, optional request, status and queue/start/completion times. Mark unavailable details explicitly until known.
- **Maintenance window** — scheduled or manual run grouping actions, start, finish and outcomes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** Median filing-to-installed time is under one business day across design-partner installations. Each partner can complete a scheduled request with two Stewards and no administrator action after setup.
- **SC-02** A 40-action window completes downloads and safe restart in under 15 minutes on design-partner controllers. Measure elapsed time including build drain.
- **SC-03** Every preview test returns details, an error or a timeout within 20 seconds and reads at most 5 MB. A requester can distinguish a login page from a missing file and correct the link unaided.
- **SC-04** Zero actively warned versions install in acceptance trials covering direct releases, dependencies, automatic upgrades and both rollback sources.
- **SC-05** An auditor can reconstruct every sampled completed request through installation from the prior 400 days, including both reviewers and the actual source, without a separate spreadsheet.
- **SC-06** A Steward can complete the internal fork upgrade and recovery scenarios without administrator rights or manual uploads. All catalog pages pass WCAG 2.1 AA review.

## Assumptions

- Offer cross-major Latest as an explicit administrator choice. Use controller-local cron time only. Use request and queue pages for status, with no email or Slack notifications. Each request covers one plugin plus required dependencies, with no bundles.
- Roles are additive. SystemRead itself grants no changes. A Steward's own approval counts once. Retained approvals may predate substantive edits, so the export identifies the revision each reviewer saw.
- Rollback overrides the policy for that action only. Future windows resume the configured policy. A direct archive supplies one release until another source is approved. For archives without published checksums, require the downloaded content to match the reviewed archive.
- Source previews are limited to permitted web destinations at every redirect. Mask credentials in previews, exports, logs and queue addresses while preserving all non-secret URL details. This qualifies the PRD's exact URL requirement.
- Measure business time using each partner's working calendar. Track rollbacks per completed upgrade and compare administrator counts before enablement and after rollout.
- Scope is controller-wide. Removal of installed plugins remains administrative. No new signing scheme, folder-specific plugins or changes to dynamic loading. Delivery depends on existing update-site metadata, warning feeds, backup availability and safe restart support. Configuration-as-code support belongs to its companion plugin. Release documentation covers delegation, Steward onboarding, Artifactory and Nexus setup.
