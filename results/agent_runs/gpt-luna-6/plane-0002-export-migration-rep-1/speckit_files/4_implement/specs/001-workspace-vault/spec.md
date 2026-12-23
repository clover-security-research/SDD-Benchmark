# Feature Specification: Workspace Vault

**Feature Branch**: `not created`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Create the feature specification from the approved Workspace Export, Backup & Migration Service (Vault) v2 PRD."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export and securely download a workspace (Priority: P1)

A workspace admin creates a full-fidelity archive of the workspace's live data and attachments. A workspace member can retrieve that archive through an authenticated download experience, with access available for a short period so a large download can be resumed.

**Why this priority**: An export is the foundation of portability and is useful even before scheduled backups or imports are available.

**Independent Test**: Create an export for a workspace containing representative live records, attachments, and deleted records; verify the archive contains the live content and attachments, excludes soft-deleted records, and can only be downloaded by an authenticated member of that workspace.

**Acceptance Scenarios**:

1. **Given** an authorized workspace admin and a workspace with live content, **When** the admin requests an export, **Then** the admin can track the export until it completes and receives a downloadable archive.
2. **Given** a completed export, **When** an authenticated workspace member opens the download experience, **Then** the member can download or resume the archive during its short access window.
3. **Given** a user who is not authenticated or is not a member of the workspace, **When** that user requests the archive, **Then** access is denied.
4. **Given** workspace content that includes soft-deleted records, **When** an export is created, **Then** those records are omitted while live records and their attachments are included.
5. **Given** a completed export, **When** its completion event is sent to configured workspace webhooks, **Then** the event identifies the export and its outcome without exposing credentials or download secrets.

---

### User Story 2 - Schedule and retain backups (Priority: P2)

A workspace admin schedules recurring backups, chooses how long backups are retained, and may send copies to a customer-controlled S3, GCS, S3-compatible, or HTTPS destination.

**Why this priority**: Recurring, retained backups reduce operational risk and support enterprise compliance needs after the core export capability exists.

**Independent Test**: Configure a recurring backup with a retention period and each supported destination type; verify backups run on schedule, expire according to the configured policy, and delivery failures are visible to the admin.

**Acceptance Scenarios**:

1. **Given** an authorized workspace admin, **When** the admin configures a recurring backup and retention period, **Then** backups are created on the configured schedule and older backups expire according to that period.
2. **Given** valid customer-owned storage details, **When** a scheduled backup runs, **Then** the encrypted archive is delivered to the selected supported destination.
3. **Given** an HTTPS destination that resolves to a private, loopback, or link-local address, or uses a non-HTTPS scheme, **When** an admin saves or runs the destination, **Then** the destination is rejected without sending workspace data.
4. **Given** invalid credentials or an unavailable destination, **When** a scheduled backup runs, **Then** the backup failure is reported and does not silently appear successful.
5. **Given** a customer destination is configured, **When** its credentials are stored or used, **Then** they are protected from disclosure to other workspace members and omitted from status, audit, and webhook details.

---

### User Story 3 - Restore, migrate, or clone a workspace (Priority: P3)

A migration operator who is an admin of the target workspace imports an archive to restore data into an existing workspace or clone it into a new workspace. The operator can move archives between compatible instances, including self-managed and cloud environments.

**Why this priority**: Import turns a backup into a practical recovery and migration path and enables teams to create working copies of templates.

**Independent Test**: Import a valid archive into a new target and an existing target; verify that clone creates distinct record identities, migration preserves identities where possible, attachments are restored, and only a target-workspace admin can perform the operation.

**Acceptance Scenarios**:

1. **Given** a valid archive and an existing target workspace, **When** an admin of that target chooses migration, **Then** the archive's content is restored into the target with record identities preserved where possible.
2. **Given** a valid archive and an authorized operator choosing clone, **When** the operator creates a new workspace, **Then** the operator becomes its admin and imported records receive new identities.
3. **Given** an import that includes members and custom roles, **When** it is restored, **Then** matching platform users are added with their archived grants, unknown users are invited, and custom roles and grants are recreated.
4. **Given** an archive with attachments, **When** it is imported, **Then** the attachments are restored at their recorded workspace-relative locations.
5. **Given** a caller who is not an admin of the selected target workspace, **When** the caller starts an import, **Then** the import is denied regardless of their access to the source workspace.
6. **Given** an import archive containing soft-deleted records, **When** it is restored, **Then** restored records are active and do not retain deleted status.

---

### User Story 4 - Restore from a URL and safely reconcile versions (Priority: P4)

A workspace admin can start an import from a URL and move an archive across supported versions or environments. The archive's integrity is checked and only declared, supported transformations are applied.

**Why this priority**: URL-based restore and version reconciliation make cross-instance migration practical while preserving the safety and integrity of imported data.

**Independent Test**: Provide valid and invalid archive URLs and archives with supported, unsupported, and altered content; verify safe fetch behavior, integrity rejection, and deterministic application of supported transformations.

**Acceptance Scenarios**:

1. **Given** an authorized target admin and an archive URL that passes destination safety checks, **When** the admin starts an import, **Then** the archive is fetched and processed through the same integrity and authorization checks as a directly supplied archive.
2. **Given** a URL that resolves to a private, loopback, or link-local address, changes to such an address during retrieval, redirects to an unsafe address, or uses a disallowed scheme, **When** an import is started, **Then** the fetch is rejected without contacting the unsafe destination.
3. **Given** an archive whose content does not match its declared integrity value, **When** an import is processed, **Then** the archive is rejected before its records are imported.
4. **Given** an archive with valid supported transformations, **When** the archive is imported, **Then** those transformations are applied in their declared order and produce the documented field changes.
5. **Given** an archive with an unknown, malformed, or unsupported transformation, **When** it is imported, **Then** the import is rejected with a clear error and no arbitrary code is executed.

---

### Edge Cases

- A workspace already has a manual export in progress; a second manual export is refused with a clear indication that the existing export is still running.
- An export, upload, or import is interrupted; its status makes clear whether it can resume, has failed, or must be restarted, and incomplete archives are not offered as successful exports.
- A download access window expires; the user must authenticate and request a fresh authorized download link.
- A user's workspace membership or target-workspace admin grant is revoked before a new download or import request; the latest authorization state is enforced.
- A scheduled destination becomes unavailable, credentials expire, or an HTTPS endpoint resolves to a different address between validation and connection; no unsafe request is made and the backup is reported as failed.
- An archive is corrupt, has an unsupported schema version, has an integrity mismatch, or contains an invalid transform; import stops before partial content is presented as restored.
- A target already contains conflicting identifiers or records; the import reports the conflict and does not silently overwrite unrelated target data.
- An imported member email or external identity matches no platform user; an invitation is created rather than an unrelated account being selected.
- An archive references an attachment that is missing or unreadable; the import reports the affected attachment and does not report full fidelity.
- A workspace is empty or contains only soft-deleted records; export succeeds with an accurate empty live-data archive.
- Recovery access is used to decrypt an archive; the operation is restricted to authorized recovery personnel and recorded for audit.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Workspace admins MUST be able to request an asynchronous export of workspace content and track its status through completion or failure.
- **FR-002**: An export MUST include live workspace records and their attachments and MUST exclude soft-deleted records by default.
- **FR-003**: Each completed export MUST be a single encrypted archive with a manifest identifying its source workspace, schema version, included entities, and attachment locations.
- **FR-004**: A user MUST authenticate and be a current member of the source workspace to download an export. Download access MUST expire after 10 minutes, and the user MUST be able to resume a large download during that access window.
- **FR-005**: Export status and download access MUST be limited to authorized workspace members. Download attempts and completed-export events MUST be auditable; audit and webhook details MUST NOT expose credentials or reusable download secrets.
- **FR-006**: No more than one manual export per workspace may run at a time. A rejected duplicate request MUST identify that an export is already in progress.
- **FR-007**: Workspace admins MUST be able to configure recurring backups, a retention period, and a customer-owned destination of S3, GCS, S3-compatible storage, or HTTPS.
- **FR-008**: Backup destinations MUST be validated before workspace data is sent. HTTPS destinations MUST use HTTPS and resolve only to public addresses; unsafe schemes, private, loopback, and link-local destinations, including cloud metadata addresses, MUST be rejected. URL retrieval MUST revalidate destinations and redirects before connecting.
- **FR-009**: Destination credentials MUST be protected and MUST NOT appear in status information, audit records, or webhook events.
- **FR-010**: Backup outcomes, including delivery and retention failures, MUST be visible to workspace admins.
- **FR-011**: An import MUST identify a target workspace and MUST require the caller to be an admin of that target. Source-workspace permissions alone MUST NOT authorize an import.
- **FR-012**: Clone mode MUST create a new workspace administered by the importing caller and assign new identities to imported records. Migration mode MUST restore into an existing authorized target and preserve record identities where possible.
- **FR-013**: Import MUST restore live records and attachments, clear deleted status on restored records, and report any content or attachment it cannot restore.
- **FR-014**: Import MUST reconstruct archived members and grants by matching users through their email or external identity; unmatched users MUST be invited. Archived custom roles and grants MUST be recreated in the target.
- **FR-015**: Archives MUST support cross-instance import, including movement between self-managed and cloud environments, when the archive schema is supported.
- **FR-016**: An archive MUST declare its schema version and content integrity value. Import MUST verify archive integrity before applying transformations or importing records and MUST reject mismatches.
- **FR-017**: Version reconciliation MUST use a fixed set of validated declarative transformations, applied in order. Custom helpers MUST be declarative and limited to supported operations; archives MUST NOT be able to execute arbitrary code.
- **FR-018**: Invalid, malformed, or unsupported transformations and archive versions MUST produce a clear import failure without presenting a partial import as successful.
- **FR-019**: A workspace admin MUST be able to start an import from a URL, subject to the same target authorization, URL safety, archive integrity, and transformation rules as other imports.
- **FR-020**: Archives MUST be encrypted at rest. Authorized recovery personnel MUST have a controlled, auditable recovery path for decrypting archives when workspace-key access is unavailable.

### Key Entities *(include if feature involves data)*

- **Workspace archive**: An encrypted, portable snapshot of a workspace's live records, members, roles, grants, and attachments, together with source, schema, integrity, and content-location metadata.
- **Export job**: A user-requested or scheduled operation with a workspace, status, creation and completion times, and time-limited download access.
- **Backup policy**: A workspace's recurring schedule, retention period, and optional customer-owned destination configuration.
- **Destination**: Customer-owned storage or HTTPS endpoint settings, including protected access credentials and validation outcome.
- **Import job**: An operation that processes an archive for a specific target workspace, with a clone or migration mode, status, and outcome details.
- **Transform directive**: A validated, ordered declaration describing a supported field or value change needed to reconcile an archive with its import environment.
- **Audit event**: A record of export, download, backup, recovery, or import activity with actor, workspace, operation, outcome, and time, excluding reusable secrets.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A workspace containing 100,000 issues can be exported in under 20 minutes.
- **SC-002**: At least 60% of enterprise workspaces configure a recurring backup within 90 days of availability.
- **SC-003**: All archives in the migration validation suite restore with zero fidelity defects across records, membership and grants, and attachments.
- **SC-004**: In usability validation, at least 90% of workspace admins complete an export and secure download without assistance on their first attempt.
- **SC-005**: All tested unauthorized download and target-import attempts are denied, and all tested unsafe destination and URL cases are blocked before workspace data is sent or an unsafe destination is contacted.
- **SC-006**: Every export, download, backup, import, and recovery operation has an auditable outcome, with no credentials or reusable download secrets present in audit or webhook records.

## Assumptions

- Retention is configurable by workspace; until an administrator chooses another value, scheduled backups are retained for 30 days. This resolves the PRD's open question about the default.
- Export initiation, backup configuration, import initiation, and recovery are administrative actions. Download access is available to authenticated current workspace members, as stated in the PRD.
- Supported imports are version-aware. Archives with unsupported schema versions fail clearly rather than being imported with guessed mappings.
- Unknown users in imported membership data are invited and are not automatically granted access until they accept the invitation.
- The fixed transform operation set and helper definitions are treated as untrusted archive input and are validated before use; helper definitions cannot introduce operations outside that set.
- Existing platform identity, workspace membership, grants, asset storage, and configured workspace webhooks are available to support Vault's user-facing behavior.
- Customer-managed encryption keys and per-field redaction are outside this release; exported archives contain all live workspace data covered by the archive manifest.
- Recovery-key access is limited to designated operational personnel, requires an auditable recovery action, and is not available to workspace members through ordinary export or import flows.
