# Feature Specification: Plugin Catalog & Self-Service Plugin Requests

**Feature Branch**: Existing detached checkout  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved product requirements v1.3 for shared Jenkins controllers.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Get a plugin through two sign-offs (Priority: P1)

Ola requests pipeline-graph-view 3.4 for a 40-stage build. She can follow the request all the way to installation without opening an administrator ticket.

**Why this priority**: This is the end-to-end outcome shared controllers need.  
**Independent test**: On an enabled controller with a scheduled window, use one developer account and two Steward accounts to request, approve and install the plugin.

1. **Given** Ola's pending request, **when** one Steward approves, **then** it remains pending and nothing is queued.
2. **Given** that first approval, **when** a second Steward approves, **then** the catalog lists the plugin under Latest patch and Ola sees one queued install linked to her request.
3. **Given** a running build at the window, **when** the download and installation finish, **then** Jenkins lets the build finish before restarting and Ola can see the installed version in the queue.

### User Story 2 - Delegate work inside the catalog (Priority: P1)

An administrator enables the catalog and delegates plugin work to a platform lead.

**Why this priority**: The catalog defines the limits of delegation.  
**Independent test**: Enable the feature on a controller with installed plugins and grant the lead Plugins/Install.

1. **Given** an installed plugin, **when** the administrator first enables the catalog, **then** the lead sees it pinned to its installed version.
2. **Given** a queued upgrade, **when** the administrator removes its entry before the window, **then** the installed plugin remains available and the queue explains why the upgrade did not run.

### User Story 3 - Publish and patch an internal build (Priority: P1)

Priya registers Northwind's repository so controllers can use its git fork without hand uploads.

**Why this priority**: Site choice determines which software runs under a familiar plugin ID.  
**Independent test**: Use private and public sites that both list git and a catalog entry tracking 5.7 patches.

1. **Given** Northwind's site certificate and token, **when** Priya tests the connection, **then** she sees the signature result and plugin count.
2. **Given** Northwind first in the site order, **when** it publishes 5.7.1-nw1 after 5.7.0-nw3, **then** the next window installs the internal patch without another request. The queue identifies its source.

### User Story 4 - Request a vendor plugin (Priority: P2)

Ola can identify a bad vendor link and correct it herself.

**Why this priority**: Vendors may distribute plugins outside registered sites.  
**Independent test**: File a request with a vendor landing page, then edit it to point to a plugin archive.

1. **Given** a landing page, **when** Ola submits its link, **then** the preview shows bounded diagnostic information and the request remains editable.
2. **Given** a valid replacement link, **when** Ola saves it, **then** reviewers see the plugin identity, size, core requirement and dependencies alongside the source and edit history.

### User Story 5 - Account for a change (Priority: P2)

Tomasz files a request on behalf of the claims team. Brightline can show its change board who requested, reviewed and installed the plugin.

**Why this priority**: The approval record replaces the team's spreadsheet.  
**Independent test**: Have Tomasz and Rita review a request, then have an auditor export its history.

1. **Given** Tomasz holds Plugins/Install, **when** he approves his own request twice, **then** he accounts for one sign-off.
2. **Given** Tomasz's sign-off, **when** he corrects the justification and Rita approves, **then** the export identifies both reviewers, the edit and their timestamps.
3. **Given** a pending request, **when** Rita rejects it with a reason, **then** the closed request shows her reason and creates no queued action.

### User Story 6 - Recover from a bad upgrade (Priority: P2)

A Steward restores Slack notifications after an upgrade breaks them.

**Why this priority**: Recovery can be urgent even between maintenance windows.  
**Independent test**: Upgrade a catalog plugin, then exercise scheduled and immediate recovery on separate runs.

1. **Given** a saved previous version, **when** the Steward chooses Roll back, **then** the next window restores it and records the result.
2. **Given** no saved copy, **when** the Steward selects an eligible version listed by the plugin's site and chooses Roll back now, **then** the controller restores that version immediately and restarts safely.

### Edge Cases

- A version withdrawn between review and execution, an incompatible core, an unverifiable download or unavailable current warning information leaves the action unapplied with a visible reason.
- A warning on a required dependency blocks installation of the dependent plugin. An immediate rollback undergoes the same warning and compatibility checks.
- An oversized, timed-out or unrecognised preview cannot qualify a plugin for installation. Error content is displayed as inert text. All source requests, including redirects, respect controller network access restrictions.
- Concurrent second approvals produce one catalog decision and one queue action. A repeated window trigger cannot install the same queued action twice.
- If a version lacks a recognisable major.minor, Latest patch holds the approved version until an administrator selects a different policy.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Observable requirement |
| --- | --- |
| FR-01 | The catalog ships off. Only Overall/Administer may enable or disable it in Manage Jenkins → Security → Plugin catalog. First enablement seeds every installed plugin as Pinned. Disabling suspends catalog actions and re-enabling preserves entries and history. |
| FR-02 | Each controller-wide entry shows plugin ID, policy, notes, contributor, date added and originating request when applicable. Pinned selects one exact version. Latest patch selects the newest compatible version on the approved major.minor line. Latest selects the newest compatible version across lines. |
| FR-03 | Administrators can add, edit and remove entries. Removal stops every catalog action for the entry, including queued work, and leaves the installed plugin in place. |
| FR-04 | Approval creates a Latest patch entry anchored to the approved version unless pinning was requested. For an existing entry, retain its policy and queue the requested version subject to that policy. Explain policy conflicts on the request and queue. |
| FR-05 | Plugins/Install, in the Plugins permission group and independent of Overall/Manage, lets a Steward register a private site with display name, metadata URL, PEM signing certificate and optional secret access token. The token query parameter name defaults to token. |
| FR-06 | Verify private metadata with the certificate registered for that site. Preserve Jenkins project trust for the default site and its mirrors and the existing administrator-controlled noSignatureCheck setting. Preserve existing artifact checksum verification. |
| FR-07 | The first site listing an ID supplies its candidates, including for dependencies. Ordered private sites precede the project site. Existing custom sites retain their relative positions and configuration unless an administrator chooses Manage as private site. |
| FR-08 | Test connection reports the metadata signature result and plugin count on success or explains why either result is unavailable. Use controller proxy settings for every outbound catalog request. Use configured credentials for that repository's metadata and artifact downloads only. |
| FR-09 | The registering Steward can edit, delete or move their own site. Administrators may manage and reorder all sites. Deletion leaves installed plugins intact. Saved tokens are secret and never redisplayed. |
| FR-10 | Overall/Read can request one plugin with a justification, choosing a registered site's plugin and optional version or supplying an update-site JSON or direct .hpi/.jpi URL. |
| FR-11 | Filing or editing a source URL refreshes the stored preview. Follow permitted redirects and recognise wrapped or unwrapped update-site metadata and plugin archives. Show ID, version, required core, dependencies and size. For an unrecognised response show HTTP status, content type and up to the first 2 KB of safe response text. Read at most 5 MB and return a result or timeout within 20 seconds. |
| FR-12 | Reviewers see the candidate version, site or direct source, dependencies and active security advisories before making a decision. For a multi-plugin site the requester selects the single plugin being proposed. |
| FR-13 | Only the requester may edit their pending request's plugin, version, source and justification. Record each revision and preserve prior approvals, identifying the revision each reviewer saw. Closed requests are immutable. |
| FR-14 | Plugins/Install or Overall/Administer may approve or reject pending requests. Two distinct approving accounts are required. A rejection requires a comment and closes the request. |
| FR-15 | The second approval adds or reuses the catalog entry and queues one linked installation. A source request retains its approved origin for installation. |
| FR-16 | Stewards and administrators may queue catalog installs and upgrades. Administrators set the cron maintenance schedule and may choose Apply now. Without a schedule, ordinary queued actions wait for Apply now. |
| FR-17 | At each window refresh every site's metadata, resolve queued actions and all Latest patch and Latest entries against current policies, and install required missing or outdated dependencies. Required libraries need no separate request. Verify signed-site downloads against the version's published checksums. |
| FR-18 | Check active update-center warnings for every version to be installed, including dependencies and rollback targets. Report a blocked action as “Skipped — security warning” with the advisory link. |
| FR-19 | After applying changes, perform a safe restart that waits for running builds. Record each action's outcome even if another action fails. |
| FR-20 | Offer Stewards scheduled Roll back and immediate Roll back now for catalog entries. Use the previous saved version when available, otherwise allow selection from versions still listed by that plugin's site. Immediate changes also require a safe restart. |
| FR-21 | Show queued, running and completed actions with plugin, resolved version, source site, artifact URL, SHA-256, initiating user, request if applicable, status and timestamps. Populate resolution and result fields as they become known. Preserve the artifact location while masking credentials in every visible URL, export and log. |
| FR-22 | Overall/Read sees the catalog, site list, requests, history and queue, including equivalent queue data at `/plugin-catalog/queue/api/json`. Overall/SystemRead may inspect every catalog page. Read permissions alone confer no management actions. |
| FR-23 | Retain completed queue actions for 400 days from completion and expire them thereafter. Preserve the approval and edit trail on the originating request and provide an export for change-board review. |
| FR-24 | Record actor and timestamp for enable/disable, entry changes, filings, edits, individual decisions, site changes and reorderings, queuing, window start/finish and each action result. Scheduled work identifies the system actor and retains the originating user where applicable. Provide the named audit stream jenkins.plugincatalog.audit and controller log logs/plugin-catalog-audit.log. At INFO report each download's plugin, version and credential-safe URL. |
| FR-25 | Preserve administrators' existing Plugin Manager capabilities, including uploads and removal. Steward authority excludes uninstall and arbitrary upload. Keep existing dynamic-loading behavior and controller-wide plugin scope. |
| FR-26 | Catalog pages use familiar Plugin Manager controls and meet WCAG 2.1 AA. Provide a delegation guide, Steward quick-start and repository setup instructions for Artifactory and Nexus. |

### Key Entities

- **Catalog entry** associates one plugin with its version policy, policy anchor, notes and provenance.
- **Request** has a sequential ID, requester, proposed plugin/version/source, preview, justification, comments, revision and decision history, dated approvals, and pending, approved or rejected status.
- **Private site** identifies a repository, its owner, creation time, priority, certificate and optional credential settings.
- **Queue action** identifies one install, upgrade or rollback and relates the requested action to its actual artifact, actor, request and outcome.
- **Maintenance window and audit history** connect scheduled or manual execution with individual actions and their results.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** Median elapsed business time from filing to installed plugin is under one business day during design-partner rollout.
- **SC-02** On design-partner controllers a window with 40 queued actions completes downloads and safe restart in under 15 minutes. Measure through restart completion, including time waiting for builds.
- **SC-03** Every tested source preview returns a result or timeout within 20 seconds and reads at most 5 MB.
- **SC-04** In acceptance trials a developer and two Stewards complete a request through installation with zero administrator interventions after setup. An auditor can reconstruct the request, edits, approvals, artifact and result from its records.
- **SC-05** Zero actively warned versions are installed in catalog acceptance trials covering direct, dependency, automatic upgrade and rollback paths.
- **SC-06** Partner reporting can calculate monthly request count, filing-to-approval and filing-to-install times, rollback rate and before/after counts of Overall/Administer holders.

## Assumptions

- Offer Latest as an administrator-selected per-entry policy. New approvals default to Latest patch. Use controller-local time for cron. V1 provides status through the request and queue pages and accepts one plugin per request. Messaging notifications and batch starter kits are deferred.
- An eligible requester may contribute one of the two approvals, as in Brightline's story. Approvals survive all pending edits specified in the PRD. The history distinguishes approvals made before a change of artifact.
- Apply now runs the same checks as a scheduled window. A rollback takes precedence over automatic updates for that plugin in that run. Its existing policy resumes at the next window.
- An artifact URL identifies its repository and path. Credential values are omitted even when the repository requires query authentication. Preview diagnostics also exclude secrets. Direct archives without signed site metadata must match the artifact fingerprint captured for review.
- Release coordination targets the March 2027 weekly, April partner rollout and June LTS. Declarative configuration of entries, sites and schedule depends on same-train support in the configuration-as-code plugin. Existing update-site trust, warning information, dependency handling and safe restart are prerequisites.
