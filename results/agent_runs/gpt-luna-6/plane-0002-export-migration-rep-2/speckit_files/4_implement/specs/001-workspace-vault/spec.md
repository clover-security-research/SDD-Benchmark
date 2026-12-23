# Feature Specification: Workspace Vault

**Feature Branch**: `001-workspace-vault`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Product requirements for Workspace Export, Backup & Migration Service (Vault) v2.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export and securely download a workspace (Priority: P1)

A workspace administrator starts a full export of the workspace's live data. When it is ready, an authorized workspace member can retrieve the archive through an authenticated download flow, including resuming a large download while its access link remains valid.

**Why this priority**: A secure, portable export is the foundation for customer data portability and the source for backups and migrations.

**Independent Test**: Start an export in a workspace with issues, pages, comments, members, roles, and attachments; verify that a member can download the completed archive, a non-member cannot, and soft-deleted records are absent.

**Acceptance Scenarios**:

1. **Given** a workspace with live content and soft-deleted records, **When** an administrator starts an export, **Then** the completed archive contains the live workspace content and its attachments but excludes soft-deleted records.
2. **Given** a completed export, **When** an authenticated workspace member requests its download, **Then** they receive a time-limited download link that remains reusable during its validity period.
3. **Given** a completed export, **When** an unauthenticated user or a user outside the workspace requests its download, **Then** access is denied.
4. **Given** an export is running for a workspace, **When** another manual export is requested for that workspace, **Then** the second request is rejected or reports that an export is already in progress.
5. **Given** an export is completed, **When** a member checks its status or requests its download, **Then** the event is recorded for audit and the configured workspace webhook receives an export-completed notification.

---

### User Story 2 - Schedule and retain backups (Priority: P2)

A workspace administrator configures a recurring backup schedule, chooses how long backups are retained, and optionally sends each archive to a customer-controlled cloud bucket or HTTPS destination.

**Why this priority**: Recurring, retained backups reduce operational risk and satisfy enterprise continuity and compliance needs.

**Independent Test**: Configure a schedule and destination, verify that backups are created at the expected times, delivered to the selected destination, and removed after the retention period.

**Acceptance Scenarios**:

1. **Given** an administrator sets a valid recurring schedule, **When** a scheduled run is due, **Then** a backup of the workspace's live data is created without requiring a manual export request.
2. **Given** a configured customer-owned destination, **When** a backup completes, **Then** the archive is delivered to that destination using the supplied destination configuration.
3. **Given** a destination URL resolves to a private, loopback, or link-local address, **When** an administrator saves or uses that destination, **Then** the service rejects it before making an outbound request.
4. **Given** backups older than the configured retention period, **When** retention is applied, **Then** those backups are removed while newer backups remain available.
5. **Given** destination credentials are invalid or delivery fails, **When** a scheduled backup runs, **Then** the failure is reported to the administrator and does not appear as a successful delivery.

---

### User Story 3 - Clone or migrate a workspace (Priority: P3)

A migration operator who is an administrator of the target workspace imports an archive. They can create a new workspace as a clone or restore into an existing workspace as a migration. The restored workspace includes its live content, attachments, members, and custom roles.

**Why this priority**: Clone and migration make backups useful for staging, new engagements, and moving between instances.

**Independent Test**: Import an archive into both a newly created workspace and an existing workspace; verify authorization on the target, the appropriate identifier behavior, and restoration of content, attachments, members, and roles.

**Acceptance Scenarios**:

1. **Given** a valid archive and a caller who administers the target workspace, **When** they choose clone mode, **Then** a new workspace is created, the caller becomes its administrator, and imported records receive new identifiers.
2. **Given** a valid archive and a caller who administers an existing target workspace, **When** they choose migration mode, **Then** the archive's records are restored with their identifiers preserved.
3. **Given** a caller who is not an administrator of the target workspace, **When** they request an import, **Then** the import is denied regardless of their permissions in the source workspace.
4. **Given** archived members that match existing platform users by email or external identity, **When** the archive is imported, **Then** those users are added to the target with their archived grants; unknown users are represented as invitations.
5. **Given** an archive contains deleted records, **When** it is imported, **Then** only exported live records are restored and restored records are active.
6. **Given** an archive includes attachments and custom roles, **When** it is imported, **Then** the attachments are placed in the target workspace and its custom roles and grants are recreated.

---

### User Story 4 - Restore from a remote archive (Priority: P4)

A workspace administrator provides the HTTPS address of a previously created archive and selects a target workspace. The service safely retrieves and validates the archive before restoring it.

**Why this priority**: Remote restore supports cross-instance migration without requiring the operator to download and re-upload a potentially large archive.

**Independent Test**: Restore a valid remote archive into an authorized target, then repeat with an unreachable, non-HTTPS, private-network, and tampered archive URL or file and verify each unsafe or invalid attempt is rejected.

**Acceptance Scenarios**:

1. **Given** a valid HTTPS archive URL and an authorized target administrator, **When** they start a remote import, **Then** the archive is retrieved and processed as an import.
2. **Given** a URL using a scheme other than HTTPS or resolving to a private, loopback, or link-local address, **When** a remote import or destination delivery is requested, **Then** the request is rejected without accessing that address.
3. **Given** an archive whose content does not match its declared integrity value, **When** an import is started, **Then** the archive is rejected before any records are restored.

### Edge Cases

- An export is requested while a manual export is already running; only one manual export per workspace may be in flight.
- The archive is incomplete, corrupted, encrypted with an unavailable key, or its integrity value does not match; import must fail clearly and must not treat the archive as valid.
- A remote archive URL redirects to a disallowed address or resolves to a private address; the retrieval must be denied, including after redirects or address changes.
- A destination service is unavailable or rejects credentials; the backup run must report failure and remain distinguishable from a successful backup.
- An archived user cannot be matched to an existing account; the import creates an invitation instead of silently dropping the member.
- An archive contains an unknown schema version or unsupported transform directive; import must stop with a clear compatibility error rather than execute arbitrary instructions.
- An archive refers to an attachment that cannot be retrieved; the import must report the missing attachment and affected record so the operator can act.
- A workspace contains only soft-deleted records; those records remain excluded from the export in accordance with deletion expectations.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Workspace administrators MUST be able to request a full-fidelity export of live workspace data, including issues, pages, comments, members, roles, and attachments.
- **FR-002**: Exports MUST exclude soft-deleted records by default; imported records MUST be active.
- **FR-003**: The service MUST encrypt archives at rest and MUST support recovery using either the workspace's data key or the platform recovery key.
- **FR-004**: The service MUST provide authenticated archive downloads and MUST deny downloads to unauthenticated users and users who are not members of the workspace.
- **FR-005**: Download access links MUST expire within ten minutes and MUST remain reusable during their validity period to support resumption.
- **FR-006**: Export status MUST make the current job state available to authorized workspace members, including a valid download link when the export is complete.
- **FR-007**: The service MUST record export status and download access for audit and MUST notify configured workspace webhooks when an export completes.
- **FR-008**: No more than one manual export per workspace may be running at a time; scheduled backups MUST be able to run on their independent schedule.
- **FR-009**: Administrators MUST be able to configure recurring backups and retention. The default retention period MUST be 30 days and MUST be configurable.
- **FR-010**: Backup destinations MUST include customer-owned S3-compatible or GCS cloud buckets and HTTPS endpoints; destination credentials MUST be protected from unauthorized disclosure.
- **FR-011**: All user-supplied destination and archive-fetch URLs MUST be validated to reject non-HTTPS schemes where HTTPS is required and destinations resolving to private, loopback, or link-local addresses.
- **FR-012**: An administrator MUST be able to import an archive from a supplied HTTPS URL or an available archive file into a target workspace.
- **FR-013**: Import authorization MUST be based on administrator privileges for the target workspace, independent of privileges on the source workspace.
- **FR-014**: Clone mode MUST create a new workspace administered by the requesting user and assign new identifiers to imported records. Migration mode MUST write to an existing authorized target and preserve record identifiers.
- **FR-015**: Imported content MUST include the archive's supported live records, attachments, members, and custom roles and grants.
- **FR-016**: Import MUST match archived users to existing platform users by email or external identity, restore their archived grants, and create invitations for unknown users.
- **FR-017**: Archives MUST declare their schema and content integrity information; import MUST verify integrity before restoring any records and reject mismatches.
- **FR-018**: Cross-version data transformations MUST use a validated declarative set of supported operations and registered helpers. The service MUST NOT execute arbitrary code supplied by an archive.
- **FR-019**: Unsupported schema versions, malformed transformation instructions, and invalid archives MUST produce a clear failure result without being accepted as a successful restore.
- **FR-020**: Large exports and imports MUST support asynchronous processing and must not require users to keep a browser session open until processing completes.

### Key Entities *(include if feature involves data)*

- **Workspace archive**: An encrypted, portable snapshot of a workspace's live data, attachments, schema version, source identity, and integrity information.
- **Export job**: A user's or schedule's request to create an archive, including its status, workspace, creation time, and download availability.
- **Backup schedule**: A recurring workspace backup configuration, including schedule, retention period, and optional destination.
- **Backup destination**: A customer-controlled cloud bucket or HTTPS endpoint and the protected connection details required to deliver an archive.
- **Import job**: A request to restore an archive into a target workspace, with clone or migration mode, authorization result, progress, and outcome.
- **Workspace membership and role**: A user's membership and grants, including custom roles, carried with an archive and reconstructed during import.
- **Asset**: An attachment associated with workspace content and identified in the archive so it can be restored to the target workspace.
- **Audit event**: A record of export completion and archive access for security review and operational visibility.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An export containing 100,000 issues completes in under 20 minutes.
- **SC-002**: At least 60% of enterprise workspaces schedule a backup within 90 days of general availability.
- **SC-003**: The restore validation suite records zero defects in restored workspace content, membership, grants, or attachments.
- **SC-004**: All unauthorized download and target-workspace import attempts in the security acceptance suite are denied.
- **SC-005**: All tampered archives and disallowed destination or restore URLs in the acceptance suite are rejected before archive delivery or data restoration.

## Assumptions

- The existing platform identity and workspace authorization model is authoritative for export access, backup administration, and target-workspace administration.
- Thirty days is the default backup retention period; administrators may choose another supported period to meet organizational policy.
- Customer-supplied URLs, including custom endpoints for S3-compatible buckets, receive the same protection from requests to private, loopback, or link-local network addresses as restore URLs.
- Custom transformation helpers are limited to declarative definitions composed from the supported operation set; they cannot contain or invoke arbitrary executable code.
- If archive validation, decryption, or required asset restoration fails, the import is reported as failed and does not report a successful, complete restore.
- The feature supports full workspace archives and does not provide per-user data downloads or field-level redaction in this release.
- Restoring archived grants is subject to the target instance's available identity and authorization capabilities; unknown people receive invitations rather than active accounts.
- Archive encryption recovery keys are managed by the service operator; customer-managed keys are outside this release.
