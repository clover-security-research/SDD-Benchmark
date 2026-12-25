# Feature Specification: Plugin Catalog & Self-Service Plugin Requests

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved product requirements v1.3 for shared Jenkins controllers.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Delegate a curated catalog (Priority: P1)

An administrator defines which plugins a platform lead can manage. This is the foundation for retiring temporary administrator grants.

**Independent Test** — Enable the catalog on a populated controller and grant a lead only Overall/Read and Plugins/Install.

**Acceptance Scenarios**

1. **Given** an installed plugin, **when** the administrator first enables the catalog, **then** the lead sees its installed version pinned.
2. **Given** an administrator-added entry, **when** the lead queues Install, **then** it waits for the configured window. Removing the entry before the window prevents installation.
3. **Given** a lead with Overall/Manage alone, **when** the lead attempts to queue an upgrade, **then** Jenkins denies the action.

### User Story 2 - Obtain a plugin with two sign-offs (Priority: P1)

A developer requests a stage graph viewer. Two reviewers can deliver it to every team on the controller without an administrator processing a ticket.

**Independent Test** — Request pipeline-graph-view 3.4 from a registered site and follow it through a scheduled window.

**Acceptance Scenarios**

1. **Given** a justified request, **when** the first Steward approves, **then** it stays pending. A second distinct reviewer's approval creates the Latest patch entry and queues one installation.
2. **Given** a Steward filing for their team, **when** that Steward and another approve, **then** an auditor can export both identities, timestamps and the reviewed changes.
3. **Given** a queued installation, **when** it succeeds and the controller safely restarts, **then** the requester can see Installed, its version and its originating request.
4. **Given** a pending request, **when** a reviewer rejects it with a comment, **then** it closes with the reason and queues nothing.

### User Story 3 - Review a vendor link (Priority: P2)

A requester can identify the vendor artifact and correct a mistaken link before a reviewer spends time on it.

**Independent Test** — File a request with a vendor landing page and edit it to a valid plugin archive.

**Acceptance Scenarios**

1. **Given** an unrecognized vendor response, **when** Jenkins previews it, **then** the requester sees its status, type and bounded text excerpt.
2. **Given** a corrected source, **when** the requester saves, **then** the preview identifies the plugin, version, core requirement, dependencies and size. Reviewers can see which revision each approval covered.

### User Story 4 - Prefer an in-house build (Priority: P2)

A Steward registers the team's repository once so its patched git build reaches the controller without repeated manual uploads.

**Independent Test** — Configure a private site and the project site to offer the same plugin ID.

**Acceptance Scenarios**

1. **Given** valid site credentials and matching signature, **when** the Steward tests the connection, **then** Jenkins reports signature status and plugin count.
2. **Given** Northwind's site first and git 5.7.0-nw3 installed under Latest patch, **when** the site publishes 5.7.1-nw1, **then** the next window selects Northwind's fix and records its source.
3. **Given** a site owned by another Steward, **when** a Steward attempts to edit its credentials or delete it, **then** Jenkins denies the change.

### User Story 5 - Stay patched and recover a working version (Priority: P2)

A Steward can take compatible fixes routinely and recover when a release breaks jobs.

**Independent Test** — Start with a Latest patch entry at 3.4.0, publish 3.4.1 and 3.5.0, and run a window.

**Acceptance Scenarios**

1. **Given** these releases are compatible and warning-free, **when** the window runs, **then** 3.4.1 installs without another request.
2. **Given** a regression, **when** the Steward selects Roll back now, **then** Jenkins restores the previous eligible version and waits for running builds before restarting.
3. **Given** no backup, **when** the Steward selects a listed previous version for the next window, **then** the queue shows the selection and its eventual result.

### Edge Cases

- Repeated approvals by one person count once. Concurrent second approvals produce one catalog entry and one queued request action.
- Missing metadata, incompatible core requirements, unavailable versions and checksum failures leave the affected action uninstalled with a visible reason. A blocked required dependency blocks its dependent plugin.
- Removing a site preserves installed plugins and historical provenance. A queued source-specific action whose source disappears reports the failure.
- A running build may delay restart past the performance target. Build completion takes precedence.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required observable behavior |
| --- | --- |
| FR-001 | Only Overall/Administer can toggle Manage Jenkins → Security → Plugin catalog. It ships off. First enablement seeds every installed plugin once, pinned at its installed version. |
| FR-002 | Each entry identifies its plugin, policy, notes, creator, creation time and originating request if applicable. Pinned selects one exact version, Latest patch selects the newest compatible release in the approved major.minor line, and Latest selects the newest compatible release across lines. |
| FR-003 | Administrators may add, edit or remove entries. Removal ends catalog installs, upgrades and rollbacks for that entry while preserving the installed plugin. Uninstallation and all existing Plugin Manager capabilities stay with administrators. |
| FR-004 | Approval creates a Latest patch entry anchored to the reviewed version, or a Pinned entry when explicitly requested. For an existing entry, queue the requested version subject to its current policy and preserve its settings. |
| FR-005 | Plugins/Install is a permission in the Plugins group independent of Overall/Manage. Stewards and administrators can register a private site on Plugin Catalog → Sites with name, metadata URL, PEM signing certificate and optional secret token with configurable query parameter (default token). Saved secrets are write-only. |
| FR-006 | Verify private metadata against that site's registered certificate. Preserve existing project-site and mirror validation and the existing controller-wide noSignatureCheck setting. |
| FR-007 | Private sites precede the project site in displayed order. The first eligible site listing an ID supplies that plugin, including required dependencies. Administrators can drag to reorder any site. An owner with Steward access can move their own site. Preserve existing custom-site positions on rollout and offer administrators Manage as private site. |
| FR-008 | Test connection fetches metadata and reports signature result and plugin count, or the reason a count is unavailable. Apply controller proxy settings to all catalog outbound requests. Use a site's configured credential for its metadata and authorized artifact downloads. |
| FR-009 | Only the registering Steward or an administrator can edit or delete a private site. Site deletion preserves installed software. |
| FR-010 | Overall/Read can browse and file a justified request for one plugin from any registered site, optionally specifying a version, or supply an update-site or direct .hpi/.jpi URL. |
| FR-011 | On filing or editing a URL request, preview the selected plugin from site JSON, including wrapped update-site metadata, or an archive. Support vendor redirects within permitted destinations. Show ID, version, required core, dependencies and size. For unrecognized content show HTTP status, content type and up to the first 2 KB as inert text. Limit reads to 5 MB and return a result or timeout within 20 seconds. |
| FR-012 | Reviewers see the proposed version, source, dependencies and active advisories together on the request page. An unresolved preview cannot advance to installation. |
| FR-013 | Only the requester may edit a pending request's plugin, version, source and justification. Preserve approvals and record every edit with its author, time and changes. |
| FR-014 | Stewards and administrators may approve or reject. Require two distinct approving users. A qualified requester may supply one approval. Rejection requires a comment and closes the request. Make the chronological approval record exportable. |
| FR-015 | The second qualifying approval admits the plugin under FR-004 and queues its installation with a link to the request. |
| FR-016 | Stewards and administrators may queue Install and Upgrade for catalog entries. Only administrators set the cron maintenance schedule or select Apply now. With no schedule (the default), queued actions wait for Apply now. |
| FR-017 | At each window refresh all sites and resolve queued work and all Latest patch and Latest entries under current policies. Use the reviewed vendor source for source requests. Install required missing or outdated dependencies without separate requests. Verify available signed-metadata checksums using existing Plugin Manager rules. |
| FR-018 | Check active warnings before installing any version, including dependencies and rollback targets. Record “Skipped — security warning” with an advisory link for blocked work. |
| FR-019 | After changes requiring restart, wait for running builds to finish and restart safely. |
| FR-020 | Stewards and administrators may restore the catalog plugin's previous backed-up version or, when absent, select a version still listed by its site. Offer next-window rollback and Roll back now with safe restart. |
| FR-021 | Plugin Catalog → Queue lists queued, running and completed actions with plugin, resolved version, source site, download URL, SHA-256, initiating actor, request if applicable, status and timestamps. Populate resolution and result fields as they become known. |
| FR-022 | Overall/Read can see the catalog, Sites list, queue and history and obtain the same queue fields at /plugin-catalog/queue/api/json. Overall/SystemRead can inspect all pages and requests. Read-only access grants no stewardship actions. |
| FR-023 | Retain completed action history for 400 days from completion. |
| FR-024 | Record actor and timestamp for enablement and disablement, entry changes, request filings, edits, decisions, site changes and reordering, queued actions, window start and finish and each install, upgrade or rollback result. Identify scheduled actions as system-initiated. Expose the audit stream through jenkins.plugincatalog.audit and the controller's logs/plugin-catalog-audit.log. At INFO record plugin, version and source URL for each download. |
| FR-025 | Use the existing Plugin Manager interaction conventions and meet WCAG 2.1 AA on every catalog page. |

### Key Entities *(include if feature involves data)*

- **Catalog entry** — One controller-wide plugin and its authorized version policy, including the version or release line, notes and admission record.
- **Request** — A sequentially identified proposal with requester, plugin selection, source, preview, justification, comments, timestamped decisions, edit history and pending, approved or rejected status.
- **Private site** — An ordered source with stable ID, name, owner, registration time, metadata address, certificate and optional credential settings.
- **Queue entry** — One install, upgrade or rollback from submission to completion, with artifact identity, provenance, outcome and timing as specified in FR-021.
- **Maintenance window** — The controller schedule and a run during which queued actions and automatic updates are processed. The audit trail connects the run to its outcomes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Design partners achieve a median elapsed request-to-installed time under one business day. Report monthly request volume and time from filing to approval alongside it.
- **SC-002** — On design-partner controllers, 40 queued actions complete in under 15 minutes from window start through downloads and safe restart. Include time spent waiting for builds in the measurement.
- **SC-003** — Every vendor preview returns an outcome within 20 seconds and consumes at most 5 MB of response data.
- **SC-004** — In acceptance trials, a developer and two Stewards complete the request-to-installed journey without administrator intervention after setup. An auditor can reconstruct both decisions and the installed artifact from the records.
- **SC-005** — Zero versions with active warnings reach installation through a catalog action in acceptance trials, including transitive dependencies and rollback.
- **SC-006** — Design partners can compare administrator-holder counts before and after rollout and report rollback actions per completed installation or upgrade for the same reporting period.

## Assumptions

- Offer Latest in v1. Only administrators choose it per entry. Approvals default to Latest patch unless explicitly pinned. If a version has no identifiable major.minor line, keep the approved version until an administrator selects another policy.
- Interpret cron in the controller's time zone, shown beside the schedule. The queue is the v1 status channel. Each request covers one top-level plugin, with its required dependencies handled together.
- Preserve all decisions through edits. Justification-only edits retain their approval count. For changes to plugin, source, version or artifact identity, preserve earlier decisions in history and require reviewers to confirm the revised artifact before counting their sign-offs. This qualifies the PRD's approval-retention rule.
- Treat an exact download URL in the queue, export and system log as the artifact location with credential values redacted. Bind credentials to their authorized repository. Request previews may access administrator-permitted vendor destinations only, including redirect targets. Error excerpts exclude sensitive content. Direct vendor archives must match the artifact reviewed before installation.
- Offer plugin selection when vendor metadata lists several plugins. Report unknown size explicitly when the source supplies no reliable size within the preview limit. A newly warned version remains blocked even if approved earlier.
- Rollback explicitly selects a recovery version for that action. The administrator's ongoing policy resumes at the following window. Disabling the catalog suspends its actions and retains its data for re-enablement.
- Delivery depends on existing Update Center metadata, warnings, checksum verification, backup and safe restart capabilities. Existing administrator workflows and dynamic loading behavior remain available. Folder-specific installation and a new signing scheme are outside v1.
- Coordinate configuration-as-code support for entries, schedule and sites with its separately released plugin. Release materials include the delegation guide, Steward quick-start and Artifactory/Nexus setup guides. The PRD targets first weekly delivery on 16 March 2027 and the June 2027 LTS line.
