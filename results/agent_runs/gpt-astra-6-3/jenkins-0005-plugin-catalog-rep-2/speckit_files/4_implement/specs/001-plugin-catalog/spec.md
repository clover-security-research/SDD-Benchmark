# Feature Specification: Plugin Catalog & Self-Service Plugin Requests

**Feature Branch**: Detached checkout, no branch created  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved PRD v1.3 for controller-wide plugin delegation on shared Jenkins controllers.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Get a plugin without an administrator (Priority: P1)

Ola requests a stage graph viewer and follows the decision through installation.

**Why this priority**: This replaces the ticket and temporary administrator grant.

**Independent Test**: Start with an enabled catalog, a scheduled window and two Stewards. Complete a request using only those Stewards and a reader.

**Acceptance Scenarios**:

1. **Given** an available pipeline-graph-view 3.4, **when** Ola submits it with a reason and one Steward approves twice, **then** the request remains pending with one sign-off.
2. **Given** that sign-off, **when** Ola corrects the reason and a different Steward approves, **then** history includes the edit and both decisions, one Latest patch entry appears and Ola sees one queued install.
3. **Given** a compatible release without warnings, **when** the window completes, **then** Ola sees Installed and can use the viewer after restart.
4. **Given** a Steward filing for a team, **when** that Steward and another approve, **then** both count and an auditor can export the trail. A commented rejection while pending instead closes the request without queueing work.

### User Story 2 - Delegate changes within a curated list (Priority: P1)

An administrator establishes the list and a Steward maintains approved plugins.

**Why this priority**: Delegation requires enforceable boundaries.

**Independent Test**: Enable on a populated controller and compare reader, Steward, Manage-only and administrator actions.

**Acceptance Scenarios**:

1. **Given** first activation, **when** the administrator opens the catalog, **then** every installed version is pinned and existing custom sites retain their order.
2. **Given** no schedule, **when** a Steward queues an approved install, **then** it waits for administrator Apply now. Manage alone cannot queue it.
3. **Given** a pending upgrade, **when** an administrator removes the entry, **then** the upgrade cannot run and the installed copy remains usable.

### User Story 3 - Use an internal build (Priority: P1)

Priya registers Northwind's repository to supply its patched git plugin.

**Why this priority**: Teams need repeatable distribution across shared controllers.

**Independent Test**: Offer git from a private and public site and test both valid and mismatched signing certificates with signature checks enabled.

**Acceptance Scenarios**:

1. **Given** a valid private site, **when** Priya tests it, **then** she sees the plugin count and valid signature. A mismatched certificate produces a failed check and unusable metadata.
2. **Given** private git 5.7.0-nw3 under Latest patch, **when** the site publishes 5.7.1-nw1, **then** the next window installs that build even if a newer public version exists.
3. **Given** another Steward's site, **when** Priya attempts to edit, move or delete it, **then** no change occurs.

### User Story 4 - Review a vendor link (Priority: P2)

A requester can correct a vendor link before reviewers decide.

**Why this priority**: This extends requests to software outside registered repositories.

**Independent Test**: Submit a portal page, then replace it with a vendor archive and separately test a multi-plugin site.

**Acceptance Scenarios**:

1. **Given** a login page, **when** preview finishes, **then** the requester sees bounded diagnostic text and can correct the link.
2. **Given** a recognized archive or selected site release, **when** reviewers open the request, **then** they see its origin, size, compatibility, dependencies and warnings before deciding.

### User Story 5 - Recover from a bad upgrade (Priority: P1)

A Steward restores working Slack notifications without administrator intervention.

**Why this priority**: Automatic upgrades need an accessible recovery path.

**Independent Test**: Exercise scheduled and immediate recovery with and without a saved previous release.

**Acceptance Scenarios**:

1. **Given** a saved working copy, **when** the Steward selects Roll back now, **then** Jenkins restores it immediately and waits for running builds before restarting.
2. **Given** no saved copy, **when** the Steward selects an older listed version for scheduled rollback, **then** it runs at the next window unless warned, in which case the queue links the advisory and the current version remains.

### Edge Cases

- Concurrent second approvals produce one decision and one action. A closed request rejects edits and further votes.
- A missing pinned version, incompatible core, unavailable preferred source or failed integrity check leaves the affected action unsuccessful with a visible reason. Never silently substitute a different source after a refresh failure.
- If a required dependency is warned, block the dependent install and identify the dependency and advisory. Unrelated eligible actions can proceed.
- A pending source edit with an invalid preview cannot complete approval. A changed archive that no longer matches the reviewed release requires a fresh preview and decision.
- An empty window causes no restart. A long build delays restart even beyond the performance target.

## Requirements *(mandatory)*

### Functional Requirements

#### Catalog and authority

- **FR-001** Ship disabled. Only administrators can toggle Plugin catalog under Manage Jenkins → Security. First enablement imports all installed plugins pinned to their current versions. Disabling pauses catalog actions and scheduling. Re-enabling preserves existing decisions and policies.
- **FR-002** Only administrators directly add, edit or remove entries and set policies. Removal prevents all subsequent catalog actions for that entry, including pending work, without uninstalling anything.
- **FR-003** Pinned selects exactly the stated version. Latest patch selects the newest compatible release on the approved major.minor line. Latest selects the newest compatible release across major versions. Never upgrade a pinned entry automatically.
- **FR-004** Provide Plugins/Install in a new Plugins group independent of Overall/Manage. Stewards receive only the delegated actions below. Overall/Administer includes them all and retains every existing Plugin Manager capability. Steward authority alone excludes uninstall, arbitrary uploads and controller configuration.
- **FR-005** Overall/Read allows browsing the catalog, Sites list, queue and history and filing and following one's own requests. Overall/SystemRead grants read-only inspection of all catalog pages and requests. Enforce permissions on every action regardless of how invoked.

#### Sites and provenance

- **FR-006** Stewards can register a private site under Plugin Catalog → Sites with name, update-center.json URL, PEM signing certificate and optional protected access token with configurable query parameter defaulting to `token`. Use it for that repository's metadata and plugin downloads. Never redisplay saved tokens.
- **FR-007** Test connection retrieves metadata and reports plugin count and signature outcome or a retrieval error. Accept private metadata only under its own registered certificate. Preserve Jenkins project and mirror validation and the existing global signature-check override across all sites.
- **FR-008** Only the registering Steward or an administrator may edit, delete or drag that site to reorder it. Administrators may reorder all sites and convert existing custom sites via Manage as private site. Preserve unconverted sites in place. Deleting a site leaves installed plugins intact.
- **FR-009** For registered sources use the first site listing the plugin ID in displayed order, private sites ahead of the project site, equally for dependencies. Show the effective source even when the requester searched another site.

#### Requests and decisions

- **FR-010** Require a justification and one plugin from any registered site with optional version, or an update-site or direct .hpi/.jpi URL. Allow an explicit pin. Let users select one plugin from multi-plugin metadata.
- **FR-011** Fetch and retain a preview on filing and editing a URL request. Follow permitted redirects and recognize plain or wrapped update-site data and plugin archives. Show ID, version, required Jenkins version, dependencies and size. For unrecognized responses show HTTP status, content type and up to the first 2 KB as inert text. Limit reads to 5 MB and show a result or timeout within 20 seconds.
- **FR-012** Show reviewers the effective plugin, version, source, dependencies and active warnings. Only the requester can edit a pending request's plugin, version, URL or reason. Preserve previous approvals through edits and record each revision with its actor and time. Show which revision each reviewer saw.
- **FR-013** Stewards and administrators can approve or reject pending requests. Two distinct approving accounts finalize approval. One rejection requires a comment and closes the request. Support export of request revisions, decisions, comments, identities and times for change review.
- **FR-014** On approval create a Latest patch entry based on the reviewed version unless explicitly pinned. Preserve any existing entry's policy and queue the requested release subject to that policy. Report conflicts without overriding policy. Use the approved URL or its selected site artifact for vendor requests.

#### Execution and recovery

- **FR-015** Stewards can queue Install and Upgrade for listed plugins. Only administrators set the cron schedule or invoke Apply now. Without a schedule, ordinary queued actions wait for Apply now.
- **FR-016** At each scheduled or manually started window refresh all sites, resolve queued actions and check every Latest patch and Latest entry for updates. Install missing or outdated required dependencies using existing Plugin Manager compatibility and checksum checks, including published SHA-512 or SHA-256 values. Required libraries need no separate requests.
- **FR-017** Check current update-center warnings before every catalog installation, including dependencies, vendor releases and both rollback paths. Never install an affected version. Display “Skipped — security warning” and link the advisory.
- **FR-018** Steward Roll back restores the Plugin Manager's saved previous version. If absent, allow selection of any version still listed by the plugin's site. Run at the next window or immediately via Roll back now. Give rollback precedence over automatic upgrades in that run.
- **FR-019** After changes perform one safe restart, waiting for running builds to finish. Preserve queued work and outcomes across controller restarts. Report failures separately from successful actions.
- **FR-020** Route all outbound catalog traffic through controller proxy settings. Respect controller destination restrictions throughout redirects and keep repository credentials confined to their intended destination.

#### Visibility and operations

- **FR-021** Plugin Catalog → Queue and its JSON view at `/plugin-catalog/queue/api/json` must give Overall/Read identical queued, running and completed records with the action fields below. Retain completed records for 400 days from completion.
- **FR-022** Record enablement, disablement, every entry and site change including reorder, request submission, edits and decisions, queueing, window start and finish and each operation's result in the catalog audit logger and dedicated audit file. Include actor and timestamp, distinguishing automated work from the originating user. Log each download at INFO with plugin, version and source URL.
- **FR-023** Match Plugin Manager interaction conventions and meet WCAG 2.1 AA across catalog pages, including keyboard alternatives for reordering.
- **FR-024** Provide records for monthly request counts, filing-to-approval and filing-to-install times and rollback rate. Compare administrator counts before and after partner rollout using access reviews.

### Key Entities

- **Catalog entry** — Unique controller plugin ID, policy, pinned version or patch baseline, notes, contributor, addition time and originating request if applicable.
- **Request** — Sequential ID, requester, plugin, version, pin preference, source URL or site, preview, justification, pending/approved/rejected state, revisions, comments and dated approvals.
- **Private site** — ID, display name, location, certificate, protected credential and parameter name, owner, creation time and position.
- **Queue action** — ID, plugin, install/upgrade/rollback, resolved version, site or vendor origin, exact download URL with secrets masked, SHA-256, initiator, related request, status and queue/start/completion times. Mark unresolved fields pending and local restores as local.
- **Maintenance window and audit history** — Controller schedule, individual runs, related actions and chronological records of who changed what, when and with what result.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Median filing-to-installed time across design-partner requests that reach installation is under one business day using each partner's working calendar.
- **SC-002** At each partner, a reader and two Stewards can complete the standard request journey without administrator intervention or a temporary grant on a configured controller.
- **SC-003** Every preview trial returns a result or timeout within 20 seconds while reading at most 5 MB.
- **SC-004** A representative 40-action window on each partner controller completes in under 15 minutes including downloads and safe restart. Record elapsed build wait in the total.
- **SC-005** Across acceptance trials, zero warned versions are installed and every blocked version has a visible advisory. Every completed action can be traced to its initiator and outcome throughout the 400-day retention period.
- **SC-006** A partner auditor can reconstruct both approvals and subsequent installation from exported history and queue records without a separate spreadsheet. A requester can correct a bad vendor link without support.

## Assumptions

- Offer cross-major Latest only by administrator choice. Use controller-local cron time with no per-schedule timezone. Use request and queue pages for updates, defer email and Slack, and accept one top-level plugin per request.
- A Steward requester may contribute one of two votes as in Brightline's example. Retaining votes through material edits means earlier reviewers may have seen a different release. The export must make this visible.
- Treat 3.4 as the 3.4 patch line. If no major.minor line can be determined, hold the reviewed version pending administrator policy selection. Rollback does not permanently change policy, so an administrator can pin to prevent a later repeat upgrade.
- Interpret exact URL visibility as retaining all nonsecret components. Mask credentials in every view, export, diagnostic and log, including token query values. Use the reviewed digest for direct archives without published checksums.
- Rely on existing Jenkins permissions, warning feeds, site trust settings, dependency handling, saved backups and safe restart behavior. No new signing scheme, per-team plugin scope, dynamic loading changes or changes to ordinary administrator workflows.
- Configuration-as-code support for entries, schedules and sites belongs to the companion plugin release. Rollout documentation includes a delegation guide, Steward quick-start and Artifactory and Nexus setup instructions.
