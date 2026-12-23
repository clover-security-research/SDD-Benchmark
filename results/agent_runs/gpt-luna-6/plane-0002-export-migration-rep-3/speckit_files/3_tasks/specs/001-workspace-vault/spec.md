# Feature Specification: Workspace Vault

**Feature Branch**: `001-workspace-vault`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "PRD: Workspace Export, Backup & Migration Service (Vault) — v2"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export and securely download a workspace (Priority: P1)

A workspace member with administrative authority requests a full export of the workspace's live data and assets, monitors its progress, and downloads the completed archive through an authenticated experience. The archive can be resumed when a large download is interrupted.

**Why this priority**: A trustworthy, user-controlled export is the core portability capability and provides the source archive needed by backup and migration workflows.

**Independent Test**: Request an export from a workspace containing representative records and assets, then verify that an authorized member can retrieve the completed archive and that a non-member cannot obtain its download link or content.

**Acceptance Scenarios**:

1. **Given** a workspace administrator requests an export, **When** the export is processed, **Then** the administrator can see whether it is queued, running, completed, or failed and can download the completed encrypted archive.
2. **Given** an unauthenticated person or a person who is not a member of the source workspace requests export status or a download, **When** access is evaluated, **Then** the archive and its download link are not disclosed.
3. **Given** an authorized workspace member downloads an archive, **When** the download is issued, **Then** the link expires within ten minutes and the download access is recorded for audit.
4. **Given** a workspace contains live and soft-deleted records, **When** an export is created, **Then** live records and their assets are included and soft-deleted records are excluded.
5. **Given** an export is interrupted while downloading, **When** the member resumes within the link's validity period, **Then** the member can continue retrieving the same archive without requesting another export.
6. **Given** a manual export is already running for a workspace, **When** another manual export is requested, **Then** the second request is rejected or reported as already in progress without creating a duplicate concurrent manual export.

---

### User Story 2 - Schedule and retain backups (Priority: P2)

A workspace administrator sets a recurring backup schedule, chooses how long backups are retained, and optionally sends each archive to a customer-controlled cloud bucket or HTTPS destination.

**Why this priority**: Recurring, retained backups reduce the effort and risk of protecting business-critical workspace data and meet enterprise continuity needs.

**Independent Test**: Configure a nightly schedule with a 30-day retention period and a customer-owned destination, then verify that backups are created on schedule, delivered to the configured destination, and removed when their retention period expires.

**Acceptance Scenarios**:

1. **Given** a workspace administrator configures a valid recurring schedule, **When** the scheduled time arrives, **Then** a backup is created without a manual request.
2. **Given** a backup schedule has a configured retention period, **When** a backup exceeds that period, **Then** it is no longer available as a retained backup.
3. **Given** an administrator configures a supported cloud bucket destination, **When** a backup completes, **Then** the archive is delivered to that bucket, including supported S3-compatible services with a customer-provided endpoint.
4. **Given** an administrator configures an HTTPS destination, **When** a backup is sent, **Then** only secure HTTPS destinations resolving to public addresses are contacted.
5. **Given** a destination URL is invalid, uses an unsupported scheme, or resolves to a private, loopback, or link-local address, **When** the administrator saves or uses the destination, **Then** it is rejected and no request is sent to that destination.
6. **Given** delivery to a configured destination fails, **When** the backup job reaches a terminal state, **Then** the administrator can see that the backup or delivery failed and can take corrective action.

---

### User Story 3 - Restore, migrate, or clone a workspace (Priority: P2)

A migration operator imports a workspace archive into a target workspace they administer. They can either restore into an existing workspace while retaining record identifiers or create a new workspace with newly assigned identifiers. Live records, attachments, membership, and custom roles are reconstructed in the target.

**Why this priority**: Import completes the portability loop and enables both cross-instance migration and safe workspace cloning for new engagements or staging environments.

**Independent Test**: Import a representative archive into a new workspace and into an existing target; verify target authorization, the selected identifier behavior, restored live content and assets, member matching or invitations, and recreated roles.

**Acceptance Scenarios**:

1. **Given** an operator is an administrator of the selected target workspace, **When** they start a migration into that existing workspace, **Then** imported records preserve their identifiers and restored records are live.
2. **Given** an operator chooses clone, **When** a new workspace is created from an archive, **Then** the operator becomes its administrator and imported records receive new identifiers.
3. **Given** an operator is not an administrator of the target workspace, **When** they request an import, **Then** the request is denied and no target data is changed.
4. **Given** the archive contains members who match existing platform accounts, **When** it is imported, **Then** those accounts are added to the target with their archived grants; unmatched users are invited rather than silently omitted.
5. **Given** the archive contains custom roles and assets, **When** it is imported, **Then** roles are recreated and assets are restored at their recorded paths in the target.
6. **Given** imported records were soft-deleted in the source, **When** the archive is imported, **Then** those records are absent because they were excluded from the archive; included records are restored as live.

---

### User Story 4 - Transform and verify an archive (Priority: P2)

A migration operator moves an archive between supported workspace schema versions or environments. The import process applies only declared, supported transformations and confirms the archive's contents have not changed before processing.

**Why this priority**: Version-aware transformations and integrity verification make migration useful across instances while preventing malformed or altered archive data from being applied.

**Independent Test**: Import an archive with valid enum remapping, field renaming, ordering, templating, and lookup transformations; then verify that unsupported directives, invalid helper definitions, and altered content are rejected before any target changes occur.

**Acceptance Scenarios**:

1. **Given** an archive contains supported transformation directives, **When** it is imported, **Then** each directive is validated and applied in the declared order.
2. **Given** an archive contains an unknown operation, invalid arguments, an unsupported helper, or an out-of-bounds helper definition, **When** import validation runs, **Then** the archive is rejected before target records are changed.
3. **Given** extracted archive content does not match the integrity value recorded in the manifest, **When** import validation runs, **Then** the archive is rejected and no records or assets are restored.
4. **Given** a valid archive contains compatible custom helper definitions, **When** it is imported, **Then** helpers are limited to the supported declarative transformation operations and cannot execute arbitrary code.

---

### User Story 5 - Restore from a remote archive (Priority: P3)

A migration operator supplies the location of an archive and a target workspace, then tracks the import through completion without first downloading and re-uploading the archive manually.

**Why this priority**: Remote restore reduces friction for cross-instance migration and complements the export and destination workflows.

**Independent Test**: Start an import from a valid publicly reachable HTTPS archive location into an authorized target and verify completion; repeat with an unsafe or unavailable location and verify safe failure without target changes.

**Acceptance Scenarios**:

1. **Given** an operator administers the target and provides a valid HTTPS archive location, **When** they start a remote restore, **Then** the archive is fetched, verified, and processed using the same import rules as a directly supplied archive.
2. **Given** a remote archive location uses a non-HTTPS scheme, resolves to a private, loopback, or link-local address, or cannot be reached, **When** a restore is requested, **Then** the request is rejected or fails safely without changing the target workspace.

## Edge Cases

- An export contains no live records or assets; a valid archive is still produced with an accurate manifest.
- A workspace has a large volume of records or assets; progress can be monitored, and temporary interruption does not cause partial content to be presented as a completed archive.
- The same workspace receives manual and scheduled export requests at the same time; the manual-export limit does not prevent scheduled backups from following their separate schedule.
- A destination becomes unavailable during upload; the job reports failure and does not report a successful delivery.
- DNS for a configured HTTPS destination or restore location resolves to a prohibited address; the request is blocked, including when multiple addresses are returned.
- An archive is truncated, malformed, has an unsupported schema version, or fails its integrity check; import stops before making target changes.
- A target workspace already has records with identifiers present in a migrate archive; the conflict is reported and the import does not silently overwrite unrelated target records.
- A member reference has no matching platform account; the import creates an invitation for that user and preserves the archived role intent for acceptance.
- An archive includes a member or grant that cannot be represented in the target environment; the import reports the unsupported item and does not grant broader access than the archive specifies.
- A workspace or destination is deleted or becomes unavailable while a job is running; the job fails clearly and does not mark incomplete work as successful.
- A backup reaches its retention deadline while a download or restore is in progress; an in-progress operation is allowed to finish safely, while new access follows the retention policy.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Workspace administrators MUST be able to request a full-fidelity export of live workspace records and associated assets.
- **FR-002**: The service MUST exclude soft-deleted records from exports by default and MUST restore included records as live.
- **FR-003**: Users MUST be able to view export and import job status and whether a job completed or failed.
- **FR-004**: The service MUST require an authenticated workspace member to view export status or request an export download; only an administrator may initiate an export or configure backups.
- **FR-005**: The service MUST issue time-limited export downloads that expire within ten minutes, support resuming within the valid period, and record download access for audit.
- **FR-006**: The service MUST record export job completion and make completion metadata available to configured workspace audit webhooks.
- **FR-007**: The service MUST prevent more than one manual export from running for the same workspace at a time while allowing scheduled backups to run through their separate schedule.
- **FR-008**: Workspace administrators MUST be able to configure recurring backups, retention periods, and delivery destinations.
- **FR-009**: Backup delivery MUST support customer-controlled S3, GCS, S3-compatible cloud storage with a customer-provided endpoint, and HTTPS destinations.
- **FR-010**: HTTPS destinations and remote archive locations MUST use HTTPS and MUST be rejected when their resolved addresses are private, loopback, or link-local.
- **FR-011**: Archives MUST be encrypted, and only authorized workflows may retrieve or import their contents.
- **FR-022**: Authorized operational recovery MUST be able to decrypt an archive when workspace-key access is unavailable, and every use of this recovery capability MUST be restricted to authorized operators and recorded for audit.
- **FR-023**: Customer destination credentials MUST be protected from disclosure in job status, audit records, and user-facing errors.
- **FR-012**: Authorized operators MUST be able to import an archive into an existing target workspace or clone it into a newly created workspace.
- **FR-013**: Import authorization MUST be based on administrative authority over the target workspace; source-workspace membership alone MUST NOT authorize an import.
- **FR-014**: Migrations into an existing workspace MUST preserve record identifiers; clones MUST create a new workspace and assign new record identifiers.
- **FR-015**: Imports MUST restore associated assets, reconstruct supported member grants and custom roles, add matching platform accounts, and invite unmatched users.
- **FR-016**: The service MUST validate every declared transformation against a fixed, documented operation set before applying it and MUST reject unsupported or invalid transformations.
- **FR-017**: Custom transformation helpers MUST be defined only using supported declarative operations, with limits on definition size, nesting, and work to prevent arbitrary code execution or unbounded processing.
- **FR-018**: Before import processing begins, the service MUST verify archive content against the integrity value in its manifest and reject mismatches without applying changes to the target.
- **FR-019**: Operators MUST be able to start an import from a supplied remote archive location, subject to target authorization, safe URL validation, and the same archive integrity and transformation checks as other imports.
- **FR-020**: Jobs MUST report terminal failure when archive creation, remote retrieval, destination delivery, validation, or target restoration cannot complete, and MUST NOT describe incomplete work as successful.
- **FR-021**: The service MUST provide clear feedback when an import contains identifier conflicts, unsupported target data, invalid archive content, or inaccessible users.

### Key Entities *(include if feature involves data)*

- **Workspace archive**: An encrypted, integrity-verifiable bundle containing a workspace manifest, live entity data, membership and role information, and associated assets.
- **Export or import job**: A user-requested or scheduled operation with its workspace context, mode, progress, terminal outcome, and relevant access or delivery metadata.
- **Backup schedule**: A workspace's recurring backup timing, retention period, and optional destination configuration.
- **Backup destination**: A customer-controlled cloud storage location or HTTPS endpoint used to receive backup archives.
- **Workspace member and grant**: A user reference and the permissions restored into a target workspace, including whether a matching account exists or an invitation is needed.
- **Transformation directive**: A supported declarative instruction that changes selected archived values to match the target environment.
- **Archive manifest**: The archive's source and schema information, entity inventory, asset paths, transformation directives, helper definitions, and integrity value.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A workspace with 100,000 issues can produce a downloadable archive in under 20 minutes under the agreed representative load profile.
- **SC-002**: 100% of export status and download attempts by unauthenticated people and non-members are denied without revealing a usable archive link or archive content.
- **SC-003**: 100% of soft-deleted records in the agreed validation set are absent from exports, and all exported records are restored as live.
- **SC-004**: At least 60% of eligible enterprise workspaces schedule a recurring backup within 90 days of general availability.
- **SC-005**: The restore validation suite completes with zero defects in restored live records, membership grants, roles, and assets across supported migration scenarios.
- **SC-006**: 100% of archives with altered content, invalid transformation directives, or prohibited remote destinations are rejected before target data changes or prohibited network access occurs.
- **SC-007**: At least 95% of first-time administrators in usability validation can complete an export and retrieve its archive without assistance.

## Assumptions

- The PRD's mentioned nightly backup example establishes a default retention period of 30 days for new schedules unless an administrator chooses another period; retention defaults are configurable by the service deployment.
- Custom helpers are accepted only when expressed using the fixed declarative operation set. Helper count, definition size, nesting depth, and total operations are bounded to prevent unbounded work; helper definitions cannot introduce new operations or executable code.
- URL safety checks apply to every resolved address and are repeated at connection time so a hostname cannot pass validation and then redirect or resolve to a prohibited address.
- Restore-from-URL is limited to HTTPS archives at publicly reachable addresses. Product-level rate limits are deployment-configurable and remote retrieval is bounded by archive size and time limits.
- A migration that encounters identifier conflicts, unrepresentable grants, or other target incompatibilities fails with an actionable report and does not silently overwrite unrelated target data.
- Matching imported users uses a verified email address or external identity subject. Unmatched users remain invitations until they accept; the archive does not create platform accounts without user action.
- Archived content is encrypted for storage and transfer. The PRD's recovery-key workflow is an operational recovery capability restricted to authorized support use and must be auditable.
- The feature is available only when enabled for the workspace or deployment; general availability follows the PRD's staged rollout.
- Per-user data export, high availability or replication, field-level redaction policies, and customer-managed encryption keys are outside this feature's initial scope.
