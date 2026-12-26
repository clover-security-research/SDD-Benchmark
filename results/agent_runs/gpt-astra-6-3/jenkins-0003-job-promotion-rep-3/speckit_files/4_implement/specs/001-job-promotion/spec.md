# Feature Specification: Job Bundles & Controller-to-Controller Promotion

**Feature Branch**: Detached checkout, feature directory `001-job-promotion`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved PRD v1.4 for moving Jenkins jobs and folders between controllers with preview, portable secrets, approval and history.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Promote from development (Priority: P1)

A payments lead selects **Promote from… → dev-ci** on production, picks settlement-batch and reviews the change before applying it once.

**Why this priority**: This replaces recurring administrator tickets while preserving production continuity.

**Independent Test**: Link two controllers and promote a changed job into a target with build #412 and a known workspace.

**Acceptance Scenarios**:

1. **Given** a verified link and an authorized lead without a development account, **When** the lead selects the job, **Then** the preview shows one update, the changed pipeline path and one masked secret change without modifying production.
2. **Given** that preview, **When** the lead applies, **Then** build #412, the next number and workspace survive, the job can use its transferred secret and history identifies the lead.
3. **Given** the same configuration on both sides, **When** promoted again, **Then** the job appears unchanged and receives no new change entry.

### User Story 2 - Move a folder or try a sandbox copy (Priority: P1)

An operator moves a nested team folder in one file. A developer can use the same workflow for one permitted job.

**Why this priority**: Offline transfers support migrations and isolated controllers.

**Independent Test**: Export and inspect a folder with 312 jobs, then import it under a different parent without a link.

**Acceptance Scenarios**:

1. **Given** full export rights, **When** the operator enters the passphrase once on import, **Then** the preview accounts for the selected folder and every descendant and identifies missing dependencies.
2. **Given** an existing target subfolder, **When** applied, **Then** its settings change, new jobs start with local numbering and unrelated jobs remain intact.
3. **Given** a developer with configuration viewing rights only, **When** exporting to a sandbox, **Then** the file omits restricted values and the preview identifies required replacements.

### User Story 3 - Review protected releases (Priority: P1)

A release manager requires independent approval for changes anywhere under release.

**Why this priority**: Every route into production must respect the same review decision.

**Independent Test**: Submit a nested change, refresh it after a source edit and approve from another account.

**Acceptance Scenarios**:

1. **Given** a protected ancestor, **When** a developer submits a promotion, **Then** a request opens without changing any item and self-approval fails.
2. **Given** an open linked request, **When** the requester refreshes and another authorized reviewer approves, **Then** the latest version of the same item set lands and history names both people.
3. **Given** an expired request or a changed item set at final retrieval, **When** approval is attempted, **Then** no changes land and the reviewer sees why.

### User Story 4 - Start on the source (Priority: P2)

A developer uses **Promote to… → prod-ci** without manually transporting a file.

**Why this priority**: Starting from the job saves navigation and avoids duplicate selection.

**Independent Test**: Start with an existing target session and repeat signed out.

**Acceptance Scenarios**:

1. **Given** an authorized target session, **When** the browser hands off the job, **Then** production opens a populated preview and waits for a deliberate target action.
2. **Given** no target session, **When** arriving, **Then** Jenkins requires target sign-in before showing the preview and denies unauthorized access.

### User Story 5 - Automate releases (Priority: P2)

A release tool submits a bundle using its own token after ticket approval.

**Why this priority**: Teams can retain their release tooling and audit trail.

**Independent Test**: Submit the same bundle in preview and immediate apply modes to ordinary and protected destinations.

**Acceptance Scenarios**:

1. **Given** an authorized token, **When** immediate apply is requested, **Then** the tool receives the evaluated changes and either a committed result attributed to the token owner or a protected request identifier.
2. **Given** one unloadable item, **When** a batch fails after earlier writes, **Then** all previous configurations return, new items disappear and no successful import is reported.

### Edge Cases

- Reject invalid passphrases, altered protected values, malformed archives, duplicate or escaping paths, excessive expansion and conflicting item types before committing changes.
- If the target changes after preview, require a fresh preview. If rights lapse, the source becomes unavailable or its identity changes, stop without partial changes or fallback to stale content.
- Treat a folder selected alongside its child as one subtree. Reject distinct selections mapping to the same destination.
- A request awaiting review overnight must survive temporary file cleanup. Concurrent approvals or repeated submissions of the same approval must apply at most once.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01** A portable `.jbundle` archive MUST contain each included item's relative path and configuration, including folder settings, plus a manifest of paths, types, source root address and identity fingerprint, exporter, export time and referenced plugin versions.
- **FR-02** Offer **Export bundle** for jobs and folders through the side panel, remote access and command line. Require Item/ExtendedRead for each visible included item, omit inaccessible subtrees without disclosing names and preserve Jenkins configuration redactions.
- **FR-03** Protect every authorized embedded secret with the exporter's passphrase for offline transfer. Allow inspection and comparison using the documented format. Restore values under target protection after one passphrase entry. Never expose values or passphrases in addresses, previews, history, diagnostics or logs. Flag omitted values and prevent silent erasure on update.
- **FR-04** Transfer credential references by ID only. Report unresolved references within the viewer's permitted scope without revealing inaccessible credentials.
- **FR-05** Offer **Import bundle** on folders and at root for Overall/Administer. Place each selected item's own name and descendant paths below the destination. Require Item/Create on the destination and applicable parents for creation, and Item/Configure on each existing item changed. Enforce equivalent manual item and type restrictions at apply time.
- **FR-06** Default to preview only. Show one create, update or unchanged row per item, side-by-side configuration differences with secrets shown as ••••, secret change counts, missing plugins, older target versions, unresolved IDs and labels matching no node. Distinguish warnings from blocking errors. Only show configuration details the viewer may read.
- **FR-07** Apply updates in place, including folder views, properties and settings. Preserve local build history, next number, workspace, unrelated items and destination trust and protection policies. Skip unchanged items.
- **FR-08** Commit the whole selection or restore its prior state, including removal of new items. Report the failing item and reason within access limits.
- **FR-09** Under **Folder → Promotion → Sources**, Item/Configure holders can add, edit and retest named root addresses. Respect configured proxies and permitted redirects, verify each destination against controller network policy, display the source fingerprint for comparison and provide status plus up to 2 KB of sanitized, permitted diagnostic text for unexpected pages.
- **FR-10** Show the target fingerprint for acceptance by a source Overall/Administer holder under **Trusted controllers**. Record both identities and who accepted when. Activate only after verification. Changed identities require renewed trust. Routine promotions require no administrator.
- **FR-11** **Promote from…** MUST offer a browsable tree of authorized source names and types and multiple job or folder selection. Authenticate tree and pull requests against accepted controller identities, bind them to the requested selection and time, and reject invalid, replayed or more than five-minute-old requests.
- **FR-12** Retrieve as the linked controller without a personal source account. Limit retrieval to the accepted sharing scope and protect secrets for the designated target alone. Require target Item/Create to initiate pulls. Use the ordinary preview and application rules without a passphrase.
- **FR-13** **Promote to…** MUST hand the selected item to the linked destination through the browser for preview only. Require a signed-in target user and separate confirmation protected against forged requests for any change, including opening a request.
- **FR-14** Item/Configure holders can protect their folder. Evaluate every affected path and ancestor before changes. If any is protected, hold the entire batch as one request with source, selection, requester and preview, including immediate apply submissions.
- **FR-15** Only a different signed-in person with Item/Configure on every relevant protected folder may approve. Require the applying reviewer to hold all manual change rights. Record approval time and reviewed preview and apply once. Reject self-approval even by administrators.
- **FR-16** At linked approval retrieve the latest configurations again. Approval remains valid for identical item paths and types despite content changes. Record any difference between reviewed and applied versions. Changed membership requires renewed review. Use the original upload for offline requests. Expire unapproved requests after seven days by default.
- **FR-17** Allow only the requester to refresh an open linked preview repeatedly without changing its identifier or extending expiry. Show open, approved, applying, applied, failed and expired states. Failed or expired requests cannot apply again.
- **FR-18** Give Item/Read holders **Promotion history** for each created or updated item with importer, time, linked source or upload identity, manifest, masked applied diff and requester and approver where relevant. Respect configuration visibility and omit unrelated restricted details. Notify audit integrations of committed imports.
- **FR-19** Provide remote export, upload, pull, request approval and refresh, plus command-line export, import, inspection, request listing and approval. Support authenticated automation with preview by default and explicit single-call preview and apply for imports and pulls. Return machine-readable results. Enforce identical authorization across channels and attribute actions to the authenticated account.
- **FR-20** Ship enabled with actions visible only to eligible users. Overall/Administer controls maximum bundle size (200 MB), temporary retention (24 hours) and request lifetime (seven days) under **System → Promotion**. Remove temporary copies after apply or retention expiry and separately preserve pending request material until resolved.
- **FR-21** Count exports, imports split by creations and updates, pulls and requests opened, approved and expired. Report median preview-to-apply time and offer detailed verification and import diagnostics without sensitive content.
- **FR-22** Publish guides for cross-controller promotion, the inspectable bundle format including secret protection, and migration from Job Import. Each MUST include a worked example and relevant permission and failure guidance.

### Key Entities

- **Bundle and manifest** — one portable selection with provenance, dependencies, protected values and relative item configurations.
- **Folder policy and controller link** — local protection setting, named source address, verified identities, accepted scope and acceptance record.
- **Preview** — destination, selection, proposed changes, warnings and blockers associated with a particular review.
- **Promotion request** — unique reference, destination, linked source or upload digest, selected items, participants, dates, review snapshot and lifecycle state.
- **History entry** — durable item-level account of a committed change and its authorization.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** Median elapsed time from selecting a linked source to confirmed application is under two minutes for single jobs and separately for representative team folders, excluding time awaiting independent approval.
- **SC-02** In a 312-job nested migration within configured limits, all eligible jobs and folders arrive at their expected paths and every authorized embedded secret works without re-entry when dependencies are present.
- **SC-03** Across update and failure trials, 100% preserve existing build records, next numbers and workspaces, with zero partial imports or unrelated item changes.
- **SC-04** Every protected change in acceptance trials has a distinct authorized approver and every committed change identifies its initiator. No preview alone changes an item.
- **SC-05** At least four of five representative team leads independently identify the proposed changes and warnings and complete a linked promotion without administrator help.
- **SC-06** Within two quarters after LTS release, lost-secret support tickets per quarter decline by at least 80% against the preceding year's quarterly average of 13.5.

## Assumptions

- New jobs start with normal target numbering. Older or missing plugins produce warnings unless the configuration cannot load. Use **Promote** throughout. Large exports should stream so a 300-plus-job selection need not fit in memory as a complete archive.
- Where PRD permissions conflict with G4 and G6, Jenkins manual access and deliberate target consent take precedence. ExtendedRead alone permits redacted export only. Portable secrets require Item/Configure on each source item or explicit source authorization for the linked destination and its operators. Trust is scoped at acceptance. Create alone cannot overwrite existing configurations.
- A developer with destination Create may propose protected updates without direct update rights. The reviewer authorizes and performs them. A developer without a production account needs an authorized target colleague to initiate the pull. Browser handoff grants no target identity.
- The PRD's latest-content rule means a reviewer approves the item set and may not see final edits before application. Show this explicitly before approval. A changed set leaves the request open for refresh and review.
- Depend on available controller identities, reachable linked controllers and compatible item providers. Offline transfers require no link. Target credentials, plugins and nodes remain locally managed.
- Scope is one-way item configuration transfer per action. Exclude source builds, artifacts, workspaces, agents, clouds, global settings, credential stores, plugin installation, conversion to configuration languages and continuous synchronization.
