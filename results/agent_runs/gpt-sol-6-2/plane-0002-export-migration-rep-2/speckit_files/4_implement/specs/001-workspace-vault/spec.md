# Feature Specification: Workspace Vault

**Feature Branch**: Detached checkout

**Created**: 2026-11-27

**Status**: Draft

**Input**: Vault v2 PRD, revision 11, DATA-3380

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export and download a workspace (Priority: P1)

A workspace admin starts an export and follows its progress. Authorized workspace members can retrieve the completed archive and resume interrupted downloads.

**Why this priority**: A portable copy lets customers retain and move their data.

**Independent Test**: Export a workspace containing live and deleted records, download as an authorized member, and compare the archive against the expected live dataset.

**Acceptance Scenarios**:

1. **Given** an enabled workspace and an admin, **when** they request an export, **then** they can see its progress and download a single encrypted archive on completion.
2. **Given** a completed export, **when** an authorized member resumes retrieval within ten minutes, **then** the member can continue the download. A caller who lacks access cannot retrieve the archive or its job details.
3. **Given** deleted issues, pages, comments, and attachments, **when** the workspace is exported, **then** the archive contains the live records and omits all deleted records and their contents.

### User Story 2 - Schedule backups and deliver them to customer storage (Priority: P2)

An admin schedules nightly backups, retains them for 30 days, and sends copies to a customer-owned bucket or HTTPS receiver.

**Why this priority**: Scheduled copies support recovery without recurring manual work.

**Independent Test**: Schedule a backup, verify delivery to each supported destination type with test credentials, and confirm expiry of service-managed copies using a controlled clock.

**Acceptance Scenarios**:

1. **Given** a nightly schedule and a reachable destination, **when** the scheduled time arrives, **then** Vault creates an encrypted backup and reports delivery success separately from archive creation.
2. **Given** a backup older than its retention period, **when** retention is enforced, **then** the service-managed copy is deleted and its download is unavailable.
3. **Given** an unavailable destination, **when** delivery fails, **then** the admin can see the failure and retry delivery while the retained archive is available.

### User Story 3 - Clone a workspace (Priority: P3)

An authorized creator uses a valid archive to create a new workspace for an engagement.

**Why this priority**: Teams can reuse workspace content and structure while keeping the original workspace independent.

**Independent Test**: Clone a fixture containing linked records, attachments, members, and custom roles, then inspect the new workspace and its access.

**Acceptance Scenarios**:

1. **Given** a valid archive and permission to create a workspace, **when** an operator clones it, **then** the operator becomes admin of the new workspace and its records have new IDs with working references and attachments.
2. **Given** archived access assignments and unknown users, **when** the operator reviews the proposed assignments, **then** only approved, verified matches gain access and approved unknown users receive invitations.

### User Story 4 - Migrate between instances (Priority: P3)

A migration operator restores a supported archive from a file or an authorized HTTPS source into an existing workspace they administer.

**Why this priority**: Customers can move between self-managed and Cloud deployments while preserving record identities.

**Independent Test**: Import a fixture produced by a supported source instance into an existing target, check record IDs and attachments, and repeat with a caller who lacks target admin access.

**Acceptance Scenarios**:

1. **Given** a valid archive from a supported source and a target admin, **when** migration completes, **then** imported records retain their IDs and relationships and attachments open in the target.
2. **Given** an operator who administers only the source workspace, **when** they request a migration, **then** Vault denies it before fetching the archive or changing the target.
3. **Given** incompatible, tampered, unsafe, or conflicting input, **when** Vault validates the import, **then** the operator sees a failure reason and no partial restore becomes visible.

### Edge Cases

- Simultaneous manual exports admit one job per workspace. Failed or canceled jobs release the slot so the admin can try again.
- An interrupted export remains unavailable until finalized. An expired download requires a fresh permission check.
- Live children of deleted parents and their attachments are excluded when the children depend on those parents.
- Migration rejects conflicting target IDs before publication. Failed imports expose no partial records, access changes, invitations, or attachments.
- Ambiguous identity matches and unapproved privileges remain pending for review. The clone creator retains admin access.
- Transfers involving an unapproved destination or restricted address fail, including when resolution changes or a redirect changes the destination.
- An archive that cannot be decrypted, authenticated, or interpreted within supported limits fails before publication.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Vault MUST allow workspace admins to request asynchronous manual exports and show queued, running, completed, and failed states. Only one manual export per workspace may be active, even under simultaneous requests. Scheduled backups are independent of this limit.
- **FR-002** — Vault MUST produce a single encrypted portable .plane archive with a versioned manifest and the live workspace's supported records, relationships, members, roles, grants, and attachments. Export MUST exclude soft-deleted content across all record types. Restored records MUST be active. Large exports MUST remain usable without loading the entire workspace into memory.
- **FR-003** — Vault MUST scope job status and retrieval to the associated workspace and verify current membership and export download permission before granting or renewing access. Downloads MUST support resumption within a ten-minute access window. Job status MUST exclude storage credentials and reusable download secrets. Workspace admins MUST be able to restrict download to permitted members.
- **FR-004** — Vault MUST audit export completion and download access with actor where applicable, workspace, job, timestamp, and outcome. Completion notifications MUST reach workspace-configured audit destinations with job metadata. Logs and notifications MUST exclude credentials, access-bearing URLs, and private storage locators.
- **FR-005** — Admins MUST be able to configure a recurring backup schedule and retention period, inspect run and delivery outcomes, and retry failed delivery while the backup is retained. Vault MUST expire service-managed backup copies at the configured age. Customers control copies delivered to their destinations.
- **FR-006** — Vault MUST optionally deliver encrypted backups to customer-owned S3, S3-compatible, and GCS buckets or HTTPS receivers. Admins MUST be able to configure a compatible endpoint and credentials where applicable. Credentials MUST be protected and limited to use with the configured destination.
- **FR-007** — Target admins MUST be able to import an uploaded archive or fetch one from an approved HTTPS source. Vault MUST apply the same outbound destination policy to all remote backup and restore transfers, including custom cloud endpoints and redirects. Restricted addresses MUST be denied. Self-managed private endpoints require explicit deployment-operator approval and a narrowly scoped exception.
- **FR-008** — Vault MUST require target workspace settings/admin authorization through the workspace grants model for migration before fetching or processing an archive and before publishing changes. Clone MUST require workspace creation permission, create a fresh workspace, and give the initiating operator admin access.
- **FR-009** — Clone MUST assign new workspace record IDs and remap relationships. Migration MUST preserve workspace record IDs, reject conflicts, and leave unrelated target data intact. A failed import MUST expose no partial restore.
- **FR-010** — Vault MUST reconstruct approved custom roles, grants, and memberships within target workspace scope. Vault MUST present proposed access changes for target-admin approval, require verified and unambiguous identity matches, and invite approved unknown users. The archive alone MUST confer no access.
- **FR-011** — Vault MUST verify attachments and restore them into target-owned storage with valid record references. Archive paths MUST stay within the expected bundle and target storage scopes. Invalid, duplicate, or unsafe entries MUST fail validation.
- **FR-012** — Vault MUST authenticate the complete archive, covering the manifest, transform definitions, entity data, and assets, and reject tampering or unsupported formats before applying transforms or publishing changes.
- **FR-013** — Vault MUST apply ordered, validated declarative transformations for enum remapping, field renaming, bounded numeric ordering, string formatting, record-local lookups, and calls to approved helpers for slugs, timestamps, and IDs. Archive-defined helpers MUST be limited to the same bounded, data-only operations. Transforms MUST have no arbitrary code execution, network or storage access, or ability to alter authorization or attachment destinations. Invalid or over-limit transforms MUST fail the import.
- **FR-014** — Vault MUST encrypt archives under workspace-scoped data keys and support authorized cross-instance decryption. Recovery MUST require explicit case-scoped approval, limited access, and an audit trail. A single shared secret MUST confer no platform-wide archive access.
- **FR-015** — Operators MUST be able to enable Vault selectively. Rollout proceeds from enterprise design partners to self-managed availability and Cloud GA, in slices covering export and encryption, delivery and audit, scheduled destinations, import validation and transforms, clone and migrate, then URL restore and cross-instance use.
- **FR-016** — Vault MUST enforce per-workspace quotas for URL restore and reject excess requests before fetching. Admins MUST receive a retry indication.

### Key Entities *(include if feature involves data)*

- **Vault archive** — Encrypted workspace snapshot with source identity, format version, authenticated manifest, records, transform definitions, and attachments.
- **Export job** — Workspace-bound request with requester, state, timestamps, and completed archive reference.
- **Backup schedule and run** — Recurrence, retention, optional destination, and per-run archive and delivery outcomes.
- **Destination** — Customer-controlled receiver, endpoint, and protected credential reference.
- **Import job** — Archive source, operator, target, restore mode, validation outcome, and approval status.
- **Access assignment** — Archived identity and proposed target role, grants, or invitation.
- **Audit event** — Workspace-scoped record of export, retrieval, or recovery activity.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — An export of the representative 100,000-issue workspace fixture is ready to download in under 20 minutes from acceptance on the supported reference deployment.
- **SC-002** — At least 60% of eligible enterprise workspaces configure a backup within 90 days of gaining access.
- **SC-003** — The validation suite reports zero fidelity defects across supported restore paths, including expected records, relationships, approved roles, memberships, and attachments.
- **SC-004** — At least 90% of participating admins complete each applicable primary flow on their first attempt in acceptance sessions without staff intervention.
- **SC-005** — All acceptance fixtures for expired backups, deleted data, unauthorized access, unsafe transfer destinations, and invalid archives produce the expected denial or exclusion.

## Assumptions

- Backup retention defaults to 30 days and schedules use UTC. Manual exports also expire after 30 days. Platform storage is attributed to the source workspace under its existing storage plan. Customer-owned copies follow customer policies and costs.
- Retained backups represent the live data at capture time. Deletion excludes data from later snapshots. Prior snapshots expire under their retention policy, and customer copies remain under customer control.
- Restore-from-URL defaults to one active URL restore and five accepted URL restores per workspace per hour. Supported archive sizes, processing bounds, and compatibility versions are published for each release.
- Downloads default to authenticated workspace members where workspace policy permits. Resume access stays within the workspace authorization boundary. Audit correlation uses the job identifier.
- Existing grants and identity services supply target authorization and verified identity matching. Archived privileged roles require explicit approval and remain subject to target policy.
- A private self-managed destination is supported only under deployment-operator policy. Cross-instance portability uses authorized key transfer or recovery. Customer-managed keys are deferred.
- The reference performance fixture includes representative relationships and attachments. The PRD's release targets are rollout context, not a claim about current availability.
- Per-user data requests, high availability and replication, and field-level redaction are out of scope.
