# Feature Specification: Plugin Catalog & Self-Service Plugin Requests

**Feature Branch**: Existing detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved product requirements v1.3 for shared Jenkins controllers

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request and track a plugin (Priority: P1)

A developer needs a stage graph for a long build. Two Stewards can approve the request and deliver the plugin without an administrator handling a ticket.

**Why this priority**: This is the primary measure of successful delegation.

**Independent Test**: On an enabled controller with a scheduled window, submit a request as a reader and follow it through restart.

**Acceptance Scenarios**:

1. **Given** a justified request for pipeline-graph-view 3.4, **When** two distinct Stewards approve, **Then** one Latest patch entry appears and the requester sees one queued install followed by Installed after a successful window.
2. **Given** a Steward filed the request and approved it, **When** that Steward approves again, **Then** the count stays at one and a second reviewer can still reject with a comment, closing the request without queuing work.
3. **Given** one approval, **When** the requester edits the pending version or justification, **Then** reviewers see the updated details, original approval and dated change history.

### User Story 2 - Delegate catalog operations (Priority: P1)

An administrator sets the boundaries for controller-wide changes. A Steward keeps approved plugins current.

**Why this priority**: Delegation must preserve control over which software can run.

**Independent Test**: Enable the catalog with installed plugins and compare administrator, Steward and Manage-only actions.

**Acceptance Scenarios**:

1. **Given** first enablement, **When** the administrator inspects the catalog, **Then** each installed version is pinned and existing sites retain their order.
2. **Given** an installed 3.4 entry set to Latest patch, **When** 3.4.1 and 3.5 become available, **Then** the next window applies 3.4.1 without another request.
3. **Given** a queued upgrade, **When** an administrator removes its entry before execution, **Then** the upgrade is blocked and the installed version remains.

### User Story 3 - Use a private build (Priority: P1)

A platform lead wants the company's patched git plugin on every participating controller.

**Why this priority**: Private builds eliminate repeated manual uploads.

**Independent Test**: Register a signed private repository that lists the same plugin as the public site.

**Acceptance Scenarios**:

1. **Given** valid credentials and certificate, **When** the owner tests the connection, **Then** the plugin count and signature result appear and the saved token stays hidden.
2. **Given** the private site takes precedence, **When** git 5.7.0-nw3 is installed under Latest patch and 5.7.1-nw1 appears, **Then** the next window upgrades from that private site.
3. **Given** another Steward owns the site, **When** a Steward attempts to change it, **Then** Jenkins denies the change.

### User Story 4 - Correct a vendor link (Priority: P2)

A requester verifies a vendor plugin before reviewers decide.

**Why this priority**: Link diagnostics reduce repeated support exchanges.

**Independent Test**: Submit a portal link and replace it with a valid plugin link.

**Acceptance Scenarios**:

1. **Given** a login page, **When** preview completes, **Then** the requester sees the response status, type and bounded text excerpt.
2. **Given** a corrected archive link, **When** the requester saves, **Then** the preview identifies the plugin, version, core requirement, dependencies and size for review.

### User Story 5 - Recover and audit a change (Priority: P2)

A Steward restores working notifications and an auditor reconstructs the change.

**Why this priority**: Recovery and attribution make recurring upgrades acceptable to shared teams.

**Independent Test**: Start with a previously upgraded plugin and inspect the recovery record as an auditor.

**Acceptance Scenarios**:

1. **Given** a safe previous version, **When** the Steward selects Roll back now, **Then** Jenkins restores it immediately and waits for running builds before restarting.
2. **Given** no backup, **When** the Steward selects an eligible older site version for scheduled rollback, **Then** it runs at the next window and the auditor can trace the actor, source, time and outcome.

### Edge Cases

- A warning issued after approval blocks the affected version at execution, including a dependency or rollback target. A blocked dependency prevents installation of its parent.
- A missing pinned version, failed source verification, incompatible core or checksum mismatch leaves the affected plugin unchanged and records the reason. Independent eligible work continues.
- A failed preview remains editable but cannot trigger installation. A multi-plugin source requires a single selection before approval.
- Simultaneous final approvals must produce only one approval transition and queue action. Overlapping windows must never execute the same action twice.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01** Only Overall/Administer can switch Plugin catalog on or off in Manage Jenkins → Security. Default off. First enablement imports every installed plugin pinned to its installed version. Disabling suspends catalog actions and preserves state across re-enablement and restarts.
- **FR-02** Only administrators directly add, edit or remove entries and set policies. Pinned selects exactly one version, Latest patch selects the newest compatible release sharing the baseline major and minor, and Latest permits compatible cross-major upgrades.
- **FR-03** Removal blocks all further catalog operations on that plugin, including pending changes, without uninstalling it. Existing administrative Plugin Manager capabilities remain unchanged.
- **FR-04** Approval creates a Latest patch entry based on the requested version unless explicitly pinned. For an existing entry retain its policy and queue the request under that policy. Show any difference between requested and resolved versions.
- **FR-05** Grant Stewards Plugins/Install in a new Plugins group independent of Overall/Manage. Stewards and administrators can register private sites under Plugin Catalog → Sites with display name, metadata URL, PEM signing certificate and optional secret token with configurable query parameter defaulting to token.
- **FR-06** Verify private metadata against that site's registered certificate. Preserve current Jenkins project and mirror trust and the existing controller-wide signature-check override. Use site credentials for that repository's metadata and artifact downloads only. Never redisplay saved tokens.
- **FR-07** Resolve plugins and dependencies from the first site listing the ID, checking private sites in displayed order before the project site. Preserve existing custom site positions and allow administrators to convert them using Manage as private site.
- **FR-08** Test connection must report signature outcome and plugin count when readable, or explain connection failure.
- **FR-09** Administrators may edit, delete and drag to reorder any private site. Registering Stewards may do so only for their own sites. Deletion leaves installed plugins intact.
- **FR-10** Overall/Read users may search registered sites and request one plugin with optional version, or supply a vendor update-site or direct .hpi/.jpi link. Require justification and offer pinning.
- **FR-11** On filing or editing a source request, follow permitted redirects and save a preview of ordinary or wrapped update-site data or a plugin archive. Show ID, version, required Jenkins version, dependencies and size. For unrecognized responses display HTTP status, content type and the first 2 KB as inert text, or the entire body if shorter. Read at most 5 MB and show a result or timeout within 20 seconds.
- **FR-12** Show reviewers the proposed plugin, resolved version, dependencies, source and active warnings. Use the approved vendor source for vendor installs without registering it globally.
- **FR-13** Only the requester may edit a pending request's plugin, version, source and justification. Retain approvals through all edits and record each revision. Closed requests are immutable.
- **FR-14** Only Stewards and administrators may approve or reject. Count two distinct approvers, including an eligible requester. A commented rejection closes a pending request. Provide an exportable chronological approval and revision history.
- **FR-15** On second approval apply FR-04 and enqueue one linked install without further intervention.
- **FR-16** Stewards and administrators may queue Install or Upgrade for catalog entries. Only administrators set a cron maintenance schedule or use Apply now. Without a schedule, ordinary queued work waits for Apply now.
- **FR-17** At each scheduled or manually applied window refresh every site's metadata, resolve queued actions and all Latest patch and Latest entries, and install eligible changes including missing or outdated required dependencies. Required libraries need no separate request. Verify published SHA-512 or SHA-256 checksums under existing Plugin Manager rules.
- **FR-18** Check the current update-center warning feed before every catalog installation. Never install a version with an active warning. Display “Skipped — security warning” and link the advisory.
- **FR-19** After changes perform one safe restart, waiting for running builds. Report completion only after verifying the resulting installed versions.
- **FR-20** Stewards and administrators may restore a catalog plugin's previous backup or, if absent, choose any version still listed by its site. Offer next-window rollback and Roll back now with safe restart. Immediate rollback must leave unrelated work queued.
- **FR-21** Plugin Catalog → Queue must show pending, running and completed actions with all Queue Action fields below. Distinguish installed, skipped and failed outcomes and explain failures.
- **FR-22** Overall/Read grants catalog, site list, queue and history visibility and equivalent JSON queue access at `/plugin-catalog/queue/api/json`. Overall/SystemRead grants read-only visibility across every page including all requests. Additional permissions retain their own grants.
- **FR-23** Retain completed queue actions for 400 days from completion.
- **FR-24** Record actor and timestamp in both the dedicated catalog audit log and Jenkins audit logger for enablement, disablement, entry and site changes including ordering, request submission, edits and decisions, queuing, window start and finish and each action result. Identify automatic work separately and preserve originating users. Log each download at INFO with plugin, version and source.
- **FR-25** Honor controller proxy settings for all outbound traffic. Use existing Plugin Manager interaction patterns and meet WCAG 2.1 AA across catalog pages.
- **FR-26** Support reporting monthly request counts, time to approval and installation, rollback rate and before/after administrator counts at partner controllers.

### Key Entities

- **Catalog Entry** — Unique plugin ID, policy and reference version, notes, creator, creation time and optional originating request.
- **Request** — Sequential ID, requester, plugin, version, pin preference, source, preview or error, justification, pending/approved/rejected state, dated approvals, comments and revision history.
- **Private Site** — ID, display name, address, certificate, protected credential and parameter name, owner, creation time and priority.
- **Queue Action** — ID, plugin, install/upgrade/rollback, resolved version, site, exact download address subject to credential protection, SHA-256 digest, initiator, optional request, status and queued/start/finish times. Mark unavailable fields explicitly for pending work or local restores.
- **Maintenance Window** — Controller schedule, trigger, start, finish and associated outcomes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** Median submission-to-installed time for fulfilled design-partner requests is under one business day during rollout.
- **SC-02** At each design partner, a developer and two Stewards complete a request through installation without a ticket or temporary administrator grant.
- **SC-03** In acceptance trials, zero actively warned versions are installed across direct, dependency, automatic upgrade and rollback cases.
- **SC-04** Every preview trial returns details or a diagnostic within 20 seconds and stays within the 5 MB limit.
- **SC-05** A 40-action window on each partner controller completes downloads and safe restart in under 15 minutes, including build drain time.
- **SC-06** Auditors reconstruct every sampled change from request through outcome without a spreadsheet and identify both reviewers for every approved request.
- **SC-07** Each partner Steward completes a private-site test and a rollback without administrator assistance and confirms the resulting source and version from history.

## Assumptions

- V1 offers Latest by explicit administrator choice. Cron uses controller local time only. Users follow the queue without email or Slack. Each request covers one plugin plus required dependencies.
- An omitted version resolves to the newest compatible version at review. Where major.minor cannot be determined, Latest patch holds the reviewed version until an administrator chooses another policy.
- Explicit rollback takes precedence over automatic updates for that window. Normal policy resumes next window. No changes means no restart.
- For attribution, the final approver creates the entry and queues the request. Prior approvals remain counted after substantive edits as specified in the PRD. The export identifies the revision each reviewer saw.
- Credential confidentiality takes precedence over literal URL reproduction. Queue, exports, diagnostics and logs preserve source details with secret values redacted. Vendor previews use controller-permitted web destinations at every redirect and never receive registered site credentials.
- Partner business calendars govern elapsed business time. Rollback rate counts rollbacks per completed upgrade in the reporting period.
- Existing site trust, advisory data, plugin compatibility checks, backup availability and safe restart behavior are dependencies. Configuration-as-code support belongs to its companion plugin. Rollout documentation includes delegation, Steward onboarding and Artifactory and Nexus setup.
- Scope is controller-wide. Steward uninstall, folder-specific plugins, new signing schemes and changes to dynamic loading are excluded.
