# Feature Specification: Vault workspace export, backup and migration

**Feature Branch**: Detached checkout; feature directory `001-workspace-vault`

**Created**: 2026-12-25

**Status**: Draft specification for approved PRD

**Input**: Vault v2, DATA-3380, revision 11 (2026-04-02). Enterprise and self-managed 1.11; Cloud GA target in the PRD was 2026-08-18.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export and download a workspace (Priority: P1)

An admin starts an export in one action. A workspace member can resume the encrypted download on another device.

**Why this priority**: The archive is the deliverable for portability and the basis for every restore.

**Independent Test**: Export a workspace containing live and deleted issues, pages, comments and attachments. Compare the archive inventory and attachment contents with the expected live data.

**Acceptance Scenarios**:

1. **Given** two simultaneous manual requests, **when** the admin submits both, **then** only one export runs and the second request identifies the active job.
2. **Given** a completed export, **when** a signed-in member opens the download and checks its status on a second device within ten minutes, **then** both receive the same download link with the original expiry.
3. **Given** a job belonging to another workspace, **when** a nonmember requests its status or download, **then** neither the link nor job metadata is disclosed.

### User Story 2 - Keep nightly backups (Priority: P2)

An admin schedules nightly backups and has each encrypted archive delivered to a customer-owned bucket.

**Why this priority**: A schedule removes the need for an operator to remember every backup.

**Independent Test**: Configure a nightly schedule with 30-day retention, advance through the expiry of the first successful backup, and compare service history, available archives and delivered copies.

**Acceptance Scenarios**:

1. **Given** a nightly schedule, **when** it falls due during a manual export, **then** the scheduled backup proceeds independently and records its own result.
2. **Given** a completed backup, **when** the destination rejects delivery, **then** the admin sees delivery failed and can still retrieve the managed archive during retention.
3. **Given** an expired managed backup, **when** a member requests it, **then** access is denied and the customer retains control over the delivered copy.

### User Story 3 - Clone a template for a new engagement (Priority: P3)

An authorized creator restores a template archive into a fresh workspace and becomes its admin.

**Why this priority**: Teams can reuse a template while keeping each engagement's records independent.

**Independent Test**: Clone a prepared template twice and compare record identities, links, roles, memberships and attachment bytes across the source and both clones.

**Acceptance Scenarios**:

1. **Given** a valid archive, **when** the creator chooses a fresh target, **then** both the workspace and its records receive fresh identities and internal references resolve within the clone.
2. **Given** known and unknown archived members, **when** the clone completes, **then** matched users receive their authorized archived roles and unknown users have pending invitations.
3. **Given** a name already identifying a workspace, **when** clone is requested, **then** the operation reports the conflict and leaves the existing workspace intact.

### User Story 4 - Migrate to an existing workspace (Priority: P3)

A migration operator restores a self-managed archive on Cloud while preserving record identities and relationships.

**Why this priority**: Migration makes portability available to organizations changing installations.

**Independent Test**: Supply a prepared archive from another supported installation to a target admin, then compare the restored workspace with its source inventory.

**Acceptance Scenarios**:

1. **Given** a compatible archive at an approved HTTPS location, **when** the target admin requests migration, **then** the target receives the transformed live records, preserved record IDs and matching attachments.
2. **Given** an operator who administers only the source, **when** they request migration, **then** the target denies the request before fetching the archive or changing data.
3. **Given** an altered archive or unsupported directive, **when** validation runs, **then** the operator sees the failure and the target remains intact.

### Edge Cases

- A missing chunk, failed worker or expired job cannot yield a downloadable partial archive or permanently block a later manual export.
- A deleted parent excludes its dependent comments, attachment metadata and file bytes, including children still individually marked live.
- Ambiguous identity matches, conflicting preserved IDs and unsupported grants stop restore with an actionable conflict. Retrying a failed restore cannot duplicate invitations or records.
- A redirect to a prohibited network or an asset path outside the target is rejected before transfer. Archive contents cannot select another workspace as a write destination.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Workspace admins can start asynchronous exports and inspect progress and terminal outcomes. At most one manual export per workspace may run, including simultaneous submissions. Independent workspaces and scheduled jobs can proceed concurrently.
- **FR-002** Each completed job produces one encrypted `.plane` file at a unique, unpredictable workspace-scoped location. Its versioned manifest identifies the source, entities, transformations, asset paths and entity-content hash. Large exports support incremental assembly and publish only after every part succeeds.
- **FR-003** Include all supported live workspace data and relationships, including issues, pages, comments, member references, custom roles, grants, attachment records and bytes. Apply deletion exclusions to every collection. Restore eligible records as active.
- **FR-004** Check current workspace membership and job ownership by that workspace before returning status or redirecting a member to a download. Status includes the completed object's key and the current signed link once issued. Reuse the job's issued link until ten minutes after minting. After expiry a fresh authorized request can obtain another link during retention.
- **FR-005** Record every link issuance and download request with workspace, job, actor, time, request path and query context. Redact bearer credentials. Emit an `export.completed` event with job metadata and the object key to the workspace's configured audit webhooks after publication.
- **FR-006** Admins can configure a recurring cron schedule, retention duration and optional delivery destination. Each run shows archive creation and delivery outcomes separately. Expiry removes the service-managed archive and its download access.
- **FR-007** Deliver encrypted archives to S3, GCS, customer-specified S3-compatible endpoints or an HTTPS receiver. Bucket configurations accept an endpoint, bucket and credentials. Protect credentials from disclosure in status, logs and events.
- **FR-008** Apply destination restrictions to bucket endpoints, HTTPS deliveries and restore fetches, including redirects and the actual address contacted. Reject insecure transport and private, loopback, link-local and metadata addresses on shared infrastructure. Report rejected destinations without transferring archive data.
- **FR-009** Accept a supplied archive or fetch one from an approved HTTPS URL. Verify the operator's workspace administration grant on the actual existing target before retrieval and before committing the restore. Clone requires workspace creation permission and assigns the creator administration of the new target.
- **FR-010** Clone assigns new workspace-local IDs and rewrites references consistently. Migrate preserves archived record IDs in the designated existing workspace. Preserve unrelated target data and reject collisions without overwriting records.
- **FR-011** Recreate custom roles and grants within the target's permitted grant set. Match users by verified email or identity-provider-scoped SSO subject, add matched users with authorized archived grants, and invite unknown users. Invitation recipients gain access only after proving the referenced identity. Reject grants the operator cannot delegate.
- **FR-012** Restore attachment bytes at the target-relative paths recorded in the manifest. Reject missing assets, duplicate destinations and references outside the archive or target workspace.
- **FR-013** Before applying changes, verify archive authenticity, verify the integrity of manifest and assets, and recompute the entity-content hash against the manifest. Reject unverifiable, malformed and unsupported archive versions with a reason visible to the operator.
- **FR-014** Validate and apply manifest transformations in order. Supported operations are enum remapping, field renaming, numeric ordering, string formatting, lookup along a record's fields and named helper invocation. Support built-in slug, current-time and unique-ID helpers and archive-defined helpers composed from permitted operations. Reject unknown operations, invalid arguments, recursive helpers and access outside the current record. No directive may execute arbitrary code or access external resources.
- **FR-015** Protect each archive with a workspace-specific data key recoverable under either workspace key authority or platform recovery authority. Authorized support can recover an archive after workspace key access is lost. Record the operator, workspace, reason and outcome of each recovery. Cross-instance migration must support authorized transfer without disclosing platform recovery secrets.
- **FR-016** Gate availability with `FEATURE_VAULT`. Release in order through archive creation and encryption, member download and audit, scheduling and destinations, validated transforms, target restoration, then URL and cross-instance restore. Enable first for enterprise design partners, then self-managed 1.11 and Cloud GA.

### Key Entities

- **Archive and manifest** — portable encrypted snapshot, source identity, schema version, entity inventory, transformations, integrity evidence and attachment inventory.
- **Export or backup job** — workspace, initiating actor or schedule, progress, outcome, stored archive, reusable download link and expiry.
- **Backup policy and destination** — workspace-owned schedule, retention period, delivery location and protected credential reference.
- **Import job** — operator, archive source, target, mode, validation result and restore outcome.
- **Restored identity and role** — verified platform identity or pending invite, target membership, custom role and delegable permissions.
- **Audit record** — workspace-scoped evidence of completion, link issuance, download requests or recovery.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At least 60% of eligible enterprise workspaces schedule a backup within 90 days of availability.
- **SC-002** An admin can obtain a completed export of a 100,000-issue reference workspace in under 20 minutes from request to download availability.
- **SC-003** The restore validation suite reports zero fidelity defects across clone and migration, including cross-instance restore. Compare live field values, relationships, identities under the selected mode, grants, attachment bytes and absence of deleted data.
- **SC-004** In acceptance testing, a workspace admin completes export, configures a nightly backup, clones a template and migrates a compatible archive without engineering assistance. All four journeys expose a verifiable outcome.

## Assumptions

- Default service-managed retention is 30 days from completion, with the same default for manual exports. Charge managed storage usage to the source workspace. The customer pays for and controls retention on delivered copies. Schedules use UTC.
- Limit URL restore starts to five per target workspace per rolling hour, including one active fetch at a time. Excess requests show a retry time. For clones, apply the same limits per creator before the workspace exists.
- Custom helpers are capability-limited to the declared record transformations. Customer-managed encryption keys are deferred. Cross-instance restore depends on a trusted source and an authorized recovery or workspace-key transfer arrangement.
- Shared Cloud workers require publicly reachable customer destinations. An on-premises bucket reachable only by private address requires a self-managed deployment with an explicitly approved destination. Loopback, link-local and metadata destinations remain prohibited.
- The Grants feature supplies target administration and delegation decisions. A clone uses the requested target as the identity for a new workspace. An ambiguous identity requires operator reconciliation before retry.
- The reference performance fixture includes representative comments and attachments and records their counts and byte volume for repeatable comparisons. The adoption denominator is enterprise workspaces enabled for the full measurement period.
- Individual data-access requests, high availability, replication and field-level redaction are outside this release. Legal-hold overrides and exporting deleted history are outside the approved live-data scope.
