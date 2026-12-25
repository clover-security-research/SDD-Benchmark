# Feature Specification: Job Bundles & Controller-to-Controller Promotion

**Feature Branch**: Detached checkout at `013d202165`  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved PRD v1.4, Job Bundles & Controller-to-Controller Promotion

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Promote a release from production (Priority: P1)

A release lead in production selects **Promote from… → dev-ci**, chooses settlement-batch and reviews the changes before applying them.

**Why this priority**: Teams need repeatable releases without administrator tickets or lost builds.

**Independent Test**: Link two controllers and promote a changed job into payments with build #412 already present.

**Acceptance Scenarios**:

1. **Given** an unaccepted link, **When** the owner tests it, **Then** identity details are available but browsing and pulling are unavailable until the source administrator accepts the target.
2. **Given** an accepted link and a lead without a source account, **When** the lead selects the job, **Then** the preview shows one update, the changed script path and one masked secret change without changing production.
3. **Given** that preview, **When** the authorized lead applies it, **Then** payments/settlement-batch keeps #412, its next number and workspace, and the next build can use the transferred secret.

### User Story 2 - Move a job or team folder offline (Priority: P1)

A developer tries a job in a sandbox. An administrator uses the same workflow to move a nested team folder.

**Why this priority**: Offline transfer supports isolated controllers and configuration backups.

**Independent Test**: Export a folder with 312 jobs and import it into an unlinked controller with some matching items.

**Acceptance Scenarios**:

1. **Given** an authorized export of ios-nightly, **When** the developer enters the passphrase once on import, **Then** sandbox/ios-nightly can use its embedded secrets and missing credential references are identified.
2. **Given** a mixed destination, **When** the administrator applies arcade, **Then** its hierarchy, folder views and properties match the bundle, unchanged jobs retain their state and target-only jobs remain.
3. **Given** a failure loading the last job, **When** the import ends, **Then** all previous configurations are restored and no new items or successful history entries remain.

### User Story 3 - Require independent release review (Priority: P1)

A developer submits a promotion into release and a release manager reviews it the next morning.

**Why this priority**: Protected destinations require an accountable second person.

**Independent Test**: Use two identities and a protected parent with a nested job.

**Acceptance Scenarios**:

1. **Given** a protected descendant destination, **When** the requester submits and then attempts self-approval, **Then** the request stays open and production remains unchanged.
2. **Given** a source fix, **When** the requester refreshes, **Then** the same request shows the revised preview with its original deadline.
3. **Given** an independent authorized approval, **When** the latest pull has the approved item list, **Then** the latest configurations land and history distinguishes reviewed and applied changes.
4. **Given** changed membership or an expired request, **When** approval is attempted, **Then** no changes land and Jenkins explains whether new review or resubmission is required.

### User Story 4 - Start on the source (Priority: P2)

A developer chooses **Promote to… → prod-ci** while viewing interlock-tests.

**Why this priority**: Source-side selection removes manual file handling.

**Independent Test**: Start from dev with and without a production session.

**Acceptance Scenarios**:

1. **Given** a signed-in authorized target user, **When** the browser arrives, **Then** the selected bundle is loaded into preview and no change has been committed.
2. **Given** no target session, **When** the browser arrives, **Then** Jenkins requires target sign-in and checks destination rights before showing the preview.

### User Story 5 - Automate and audit releases (Priority: P2)

Release tooling submits a bundle after ticket approval. An item reader verifies the outcome.

**Why this priority**: Automation needs the same controls and attribution as interactive releases.

**Independent Test**: Submit the same file to ordinary and protected folders using a named automation account.

**Acceptance Scenarios**:

1. **Given** explicit immediate application, **When** automation submits, **Then** it receives the applied result for the ordinary folder and an open request identifier for the protected folder.
2. **Given** a completed update, **When** a reader opens Promotion history, **Then** the automation identity, origin, changes and any approver are visible with secrets masked.

### Edge Cases

- Reject wrong passphrases, tampered secret data, oversized archives, duplicate or escaping paths, conflicting item types and manifest mismatches before changing items.
- If the destination changes after preview, require a fresh preview and renewed confirmation. Recheck rights and protection at commit.
- A broken link, changed identity or failed refresh cannot substitute stale data. Retain the last successful preview marked stale until refreshed.
- An import spanning protected and ordinary items waits as one unit. Repeated approvals cannot apply it twice.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01** Jenkins MUST offer Export bundle on jobs and folders. Require Item/ExtendedRead or equivalent on each included item, omit inaccessible branches without revealing names and include eligible descendants and the selected folder itself.
- **FR-02** A .jbundle MUST be a ZIP containing each item's config.xml by relative path and a manifest.json listing paths, types, source root URL and identity fingerprint, exporter, export time and referenced plugin versions.
- **FR-03** File exports MUST protect every transferable embedded Jenkins Secret with the exporter's passphrase. One passphrase entry on import MUST restore those values under destination protection. Never expose plaintext through previews, history, diagnostics or logs. Exclude credential store contents and retain credential IDs.
- **FR-04** Jenkins MUST offer Import bundle on folders and at root for Overall/Administer. Place selected roots by local name beneath the destination, retaining their descendants. Reject ambiguous mappings.
- **FR-05** Before mutation Jenkins MUST classify every item as create, update or unchanged, show side-by-side configuration differences with secrets displayed as ••••, count secret changes and flag missing or older plugins, missing credential IDs and label expressions matching no node.
- **FR-06** Interactive imports MUST require explicit target confirmation. Scripts authenticated with their own API token MAY request preview and application in one operation. Default to preview only. Return the preview, applied summary, request identifier or actionable failure as appropriate.
- **FR-07** Jenkins MUST require Item/Create on the destination for submission and enforce ordinary creation rights at each affected parent and Item/Configure for existing changes at application. Deny unauthorized batches in full. Apply the same rules across interfaces.
- **FR-08** Replace matching configurations in place, including folder settings, views and properties. Preserve destination build records, next numbers and workspaces. Leave unchanged and unlisted items untouched. Apply the entire batch or restore its prior state.
- **FR-09** Item/Configure on a folder MUST allow adding, editing and testing named sources by root URL and setting protection. Follow permitted redirects through configured proxies, show the source fingerprint for comparison and show the target fingerprint for acceptance. For invalid identity pages show HTTP status and up to 2 KB of sanitized response text.
- **FR-10** Only a source Overall/Administer user MAY accept a target fingerprint under Trusted controllers. Record who accepted it and when. Require verified matching identities for browsing and pulls. Reject unsigned, invalid or over-five-minute-old requests.
- **FR-11** Authorized destination creators MUST be able to browse linked item names and types and select jobs or folders. Authenticate the controller independently of personal source accounts, bind signed pulls to timestamp and selection, and protect embedded secrets exclusively for the accepted target without a passphrase.
- **FR-12** Promote to… MUST hand the current selection to the linked target through the browser for preview using the target's normal session. Cross-controller submission alone MUST never authorize application or approval.
- **FR-13** Every submission touching a protected folder or descendant MUST create an open request for the whole batch. Only a different user with Item/Configure on every applicable protected folder and the necessary change rights MAY approve and trigger application.
- **FR-14** Only the requester MAY refresh an open linked preview repeatedly without resetting expiry. At approval retain the reviewed preview and pull again before applying. Use latest content for identical item paths and types, even when values changed. Changed membership MUST return to review. Uploaded requests MUST retain the original submission.
- **FR-15** Track open, approved, applying, applied, failed and expired states with identities and times. Expire unapproved requests at the configured deadline. Prevent expired or completed requests from applying again.
- **FR-16** Each created or updated item MUST expose Promotion history to Item/Read users showing importer, source or upload digest, manifest, masked preview and applied differences, time and applicable approver. Audit plugins MUST be able to receive successful import events.
- **FR-17** Provide command-line export, import, inspection, request listing and approval, plus scripted export, import, linked browsing, pull, approval and refresh. Document promotion, independently inspecting and comparing bundles including protected fields, and migration from Job Import.
- **FR-18** Ship enabled with actions shown only to eligible users. Only Overall/Administer MAY change the default 200 MB bundle limit, 24-hour temporary retention and seven-day request lifetime. Remove staging after application or retention expiry while preserving pending request material separately until resolution.
- **FR-19** Report exports, imports with create/update totals, pulls, requests opened, approved and expired, and median preview-to-apply time. Provide optional detailed diagnostics for signature checks and import steps.

### Key Entities *(include if feature involves data)*

- **Bundle** groups relative item configurations, protected values and a manifest describing provenance and dependencies.
- **Folder policy** associates protection and named source identities with a destination. **Controller trust** records the source administrator's acceptance of a target identity.
- **Preview** associates each destination path with its proposed action, masked differences and warnings.
- **Promotion request** links a unique identifier, destination, source link or upload digest, selection, participants, timestamps, state and reviewed preview.
- **History entry** ties a committed item change to its import, participants and actual outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** Median elapsed time from starting a single-job linked promotion to successful application is under two minutes for unprotected destinations.
- **SC-02** Within two quarters of LTS release, lost-secret copy tickets fall at least 80% against the equivalent pre-release two-quarter period.
- **SC-03** A 312-job nested migration within the size limit preserves every eligible path and embedded secret without re-entry. All updated jobs retain their destination history and next number.
- **SC-04** Across acceptance trials, zero failed batches leave partial changes and every protected change has a distinct authorized approver recorded.
- **SC-05** At least four of five trial release leads can identify affected items and warnings from preview and complete a linked promotion without administrator help after setup.

## Assumptions

- New jobs start with normal target numbering. Older or missing plugins produce warnings, with unloadable configurations failing the batch. Use “Promote” throughout. Stream large exports so the entire archive need not fit in memory.
- To reconcile G4 with the PRD permission table, configuration visibility alone cannot release recoverable secrets. Require Item/Configure for secret-bearing file exports and explain any refusal. Trusted pulls use the administrator's controller grant. A protected requester may propose changes with Create alone, with the approver supplying ordinary change rights.
- G6 requires a deliberate destination action. Browser handoff permits preview only. Developers without target accounts rely on a target-side lead pulling their work. Imported folder settings cannot silently change local trust or protection.
- FR-16 of the PRD explicitly permits same-list content changes after review. Approval covers that selection, including subsequent secret changes. Show this scope before approval and retain both versions of the masked diff.
- Linked operation depends on available controller identities and connectivity. Builds depend on compatible plugins, credentials and nodes supplied separately by the target.
- Scope excludes source build records, artifacts, workspaces, agents, clouds, global configuration, credential stores, plugin installation, DSL conversion and ongoing synchronization.
