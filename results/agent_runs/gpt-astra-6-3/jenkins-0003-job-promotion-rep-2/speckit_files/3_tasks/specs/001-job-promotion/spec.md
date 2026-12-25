# Feature Specification: Job Bundles & Controller-to-Controller Promotion

**Feature Branch**: Detached checkout at `013d202165`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved product requirements v1.4 for moving Jenkins jobs and folders between controllers.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Promote from development into production (Priority: P1)

A release lead selects a development job from the production folder, reviews the changes and applies them once.

**Why this priority**: Teams need repeatable releases without administrator tickets or lost history.

**Independent Test**: Link two controllers and promote settlement-batch over a production job with build #412 and a known workspace.

**Acceptance Scenarios**:

1. **Given** a verified source awaiting acceptance, **when** its administrator accepts the target fingerprint, **then** the lead can browse authorized jobs without a personal source account.
2. **Given** a changed pipeline path and one changed password, **when** the lead previews, **then** both changes are identified, the password is masked and production remains untouched.
3. **Given** that preview, **when** the lead applies, **then** build #412, the next number and workspace remain, the new configuration works and history names the lead.

### User Story 2 - Move a portable bundle (Priority: P1)

A developer copies ios-nightly into a sandbox. An administrator uses the same workflow to move an entire team.

**Why this priority**: Offline transfers support backup and migration without a permanent link.

**Independent Test**: Transfer a nested arcade folder with 312 jobs between unlinked controllers.

**Acceptance Scenarios**:

1. **Given** an authorized export with embedded passwords, **when** the recipient supplies the passphrase once and applies, **then** all 312 jobs and their folders retain their hierarchy and can use those passwords.
2. **Given** a missing credential reference, **when** the developer previews in sandbox, **then** its ID appears as a warning and no credential is created.
3. **Given** a failure loading the final job, **when** import ends, **then** all earlier creations disappear and all prior configurations are restored.

### User Story 3 - Review protected releases (Priority: P1)

A developer submits a release for a second person to review overnight.

**Why this priority**: Every route into production must respect folder protection.

**Independent Test**: Submit a linked promotion into a child of protected release and review it with two identities.

**Acceptance Scenarios**:

1. **Given** a protected destination, **when** the requester submits and tries to approve, **then** the request stays open and nothing lands.
2. **Given** a source fix, **when** the requester refreshes, **then** the same request shows the revised preview.
3. **Given** another authorized reviewer approves, **when** the latest pull contains the same item list, **then** the latest versions land and history distinguishes the reviewed and applied changes.
4. **Given** a changed item list or expired request, **when** approval is attempted, **then** no changes land.

### User Story 4 - Start on the source (Priority: P2)

A developer chooses Promote to from interlock-tests and continues on production.

**Why this priority**: This saves the developer from finding and selecting the same job twice.

**Independent Test**: Start a handoff with and without an active target session.

**Acceptance Scenarios**:

1. **Given** a signed-in authorized target user, **when** the bundle arrives, **then** the target opens its preview with the job selected and waits for a deliberate decision.
2. **Given** no target session, **when** the browser arrives, **then** target authentication is required before review and a source identity alone cannot authorize import.

### User Story 5 - Automate a release (Priority: P2)

Release tooling submits a bundle under its own accountable identity.

**Why this priority**: Teams can reuse existing release approvals and tooling.

**Independent Test**: Submit the same scripted operation to ordinary and protected folders.

**Acceptance Scenarios**:

1. **Given** an authorized token and explicit immediate apply, **when** validation succeeds, **then** one submission returns the result and attributes changes to the token owner.
2. **Given** protection, **when** the script requests immediate apply, **then** it receives a pending request identifier and no items change.

### Edge Cases

- Reject incorrect passphrases, corrupt or oversized bundles, duplicate or escaping paths, missing parents and incompatible item types before committing any change.
- A target change since preview requires renewed review. An unavailable or newly untrusted source cannot be replaced by a cached pull.
- Repeating an identical import yields unchanged rows and no new change entries. Concurrent approvals can produce at most one successful apply.
- If any affected descendant requires approval, hold the entire batch. Never silently omit an unauthorized destination change.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Show Promotion actions without a feature flag only to eligible users. Enforce the same permissions across interactive, scripted and command-line operations, including at apply time.
- **FR-002** Offer Export bundle on each job and folder with Item/ExtendedRead. Include each eligible descendant and the folder's own configuration. Omit inaccessible branches without disclosing their contents.
- **FR-003** Produce an inspectable ZIP file with the .jbundle suffix, one config.xml per relative item path and a manifest.json listing paths, types, source root address and identity fingerprint, exporter, export time and referenced plugin versions.
- **FR-004** Protect all transferable embedded secrets with the exporter's passphrase for file transfers or exclusively for the verified target for linked transfers. Restore them under target protection. Never expose values in previews, history, logs or diagnostics. Exclude credential stores and retain credential references by ID.
- **FR-005** Offer Import bundle in folders with Item/Create and at root for Overall/Administer. Require creation rights at each receiving parent and Item/Configure on every existing item changed. Verify equivalent manual permissions for nested changes. A requester lacking these rights may propose a protected change for an authorized approver.
- **FR-006** Place selections beneath the destination by their selected names, preserving descendants. Preview each item as create, update or unchanged with a side-by-side configuration comparison, masked secret changes and warnings for missing or older plugins, missing credential IDs and label expressions matching no node.
- **FR-007** Default to preview only. Require explicit target confirmation or an authenticated script's immediate-apply choice after the same checks. Return the preview, applied outcome, pending request or actionable failure as appropriate.
- **FR-008** Replace matching configurations in place, including folder views, properties and settings. Keep target history, next build number, workspace and unlisted items. Apply the whole batch or restore the prior state, including removal of new items.
- **FR-009** Allow Item/Configure holders to add, edit and test named folder sources by root address. Support corporate proxies and permitted redirects. Show the source fingerprint for independent comparison. For invalid identity pages show status and up to 2 KB of safe, redacted response text. Test connection repeats the check.
- **FR-010** Display the target fingerprint for source Overall/Administer acceptance under Trusted controllers. Record who accepted and when. Require verified identities before activation and renewed verification after identity changes. No further administrator action is required for routine promotions.
- **FR-011** Let users with destination Item/Create browse the linked tree by name and type and select multiple jobs or folders using Promote from. Authenticate tree and pull operations as the trusted controller independently of personal source accounts. Reject invalid signatures, altered selections and requests older than five minutes. Deliver target-bound bundles through the common review process.
- **FR-012** Offer Promote to on eligible source items for linked destinations. Carry the selection directly to a target preview using the target's normal sign-in. Cross-controller arrival alone must never submit a request or apply changes.
- **FR-013** Allow Item/Configure holders to protect folders. Enforce existing protection throughout their subtrees, including changes arriving through an ancestor import. Hold uploads, pulls, handoffs and automated changes for approval.
- **FR-014** Let requesters list their requests and eligible reviewers list and inspect pending changes. Require a different person with Item/Configure on every affected protected folder and authority for the proposed operations. Record approval and begin application once.
- **FR-015** Allow repeated requester refreshes of open linked requests without resetting expiry. Pull again at apply. Retain approval for the same complete item list even when content changes. Require renewed review for changed membership. Apply uploads from the submitted snapshot. Expire unapproved requests at the configured age.
- **FR-016** Show Promotion history to Item/Read holders for each created or updated item with importer, source link or upload identifier, manifest, masked preview diff, approver where applicable and actual changes. Restrict details about other items to their readers. Allow audit plugins to record completed imports.
- **FR-017** Provide scripted export, import, pull, refresh and approval, plus command-line bundle export, import, inspection, request listing and approval. Support immediate apply for scripted imports and pulls. Preserve permission checks and attribution on every route.
- **FR-018** Let only Overall/Administer change system defaults of 200 MB maximum bundle size, 24 hours temporary retention and seven days request lifetime. Clear temporary copies after apply or retention expiry. Preserve pending request material until resolution.
- **FR-019** Report exports, imports split by creates and updates, pulls, requests opened, approved and expired, and median preview-to-apply time. Provide detailed diagnostic logging for trust checks and import steps.
- **FR-020** Publish guides for promotion, bundle format and migration from Job Import. Include passphrase-based inspection and comparison, secret protection conventions, prerequisite permissions and warning interpretation.

### Key Entities *(include if feature involves data)*

- **Bundle** — a portable item hierarchy, protected embedded values and manifest describing provenance and dependencies.
- **Folder policy** — the folder's named sources, verified identities and protection choice.
- **Trusted controller** — an accepted target identity with name, fingerprint, verification key and acceptance record.
- **Preview** — destination, item classifications, masked comparisons and dependency warnings for a specific selection.
- **Promotion request** — unique reference, folder, linked source or upload digest, item list, requester, reviewer, creation and approval times, reviewed preview and state. Open requests expire or progress through approved and applying to applied or failed.
- **History entry** — item-specific evidence of a completed change linked to its origin, participants and reviewed and applied versions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Median elapsed time from choosing Promote from to successful completion for an unprotected linked job is under two minutes after setup.
- **SC-002** Within two quarters of LTS release, lost-secret copy tickets fall at least 80% against the preceding two quarters.
- **SC-003** A migration trial transfers all 312 jobs and nested folders with zero manual secret re-entry and zero changes to unrelated items.
- **SC-004** Every tested update preserves prior builds, numbering and workspace. Every failed batch leaves zero partial changes.
- **SC-005** Every protected change in acceptance trials records two distinct authorized participants and every successful change identifies its initiating user.
- **SC-006** At least four of five release leads in a usability trial correctly identify the affected items and warnings and finish a linked promotion without administrator assistance.

## Assumptions

- Use **Promote** for linked actions. New jobs start with normal target numbering. Older plugins trigger warnings. A configuration that cannot load blocks the batch. Large transfers should stream so a 312-job folder within the size limit can move without holding a full extra copy in memory.
- Where the permission table conflicts with manual permissions, G4 governs. ExtendedRead alone allows a redacted export. Recoverable file secrets require authority to access those values. Flag omissions before export and never overwrite a target secret with a mask. The sandbox story assumes that additional authority for a full transfer.
- Trust permits controller-level retrieval within the source's approved sharing scope. The target must restrict use to authorized destinations. A user without a production account needs an authorized target participant to complete promotion. Browser handoff grants no additional rights.
- A reader may propose a protected change. The approver supplies any missing execution rights. For linked requests approval covers item membership, not a frozen revision, as required by the PRD. Record both versions so reviewers can trace changes made after review.
- Compatible item types, controller identities and required target dependencies are prerequisites for a working build. Promotion excludes installation, global settings, agents, clouds, credential stores, source builds, artifacts, workspaces, DSL conversion and ongoing synchronization.
