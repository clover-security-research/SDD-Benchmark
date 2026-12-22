# Feature Specification: Vault Workspace Export, Backup & Migration

**Feature Branch** — Unassigned (current checkout is detached)  
**Created** — 2026-11-27  
**Status** — Draft  
**Input** — Vault v2 PRD, revision 11 (DATA-3380)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export and securely download a workspace (Priority: P1)

A workspace admin requests a portable copy of live workspace data, follows its progress, and downloads or resumes the completed archive.

**Why this priority** — On-demand export provides immediate portability and supplies the archive used by the other flows.

**Independent Test** — Export a workspace with live and deleted content, interrupt the transfer, resume it, and inspect the archive and audit events.

**Acceptance Scenarios**

1. **Given** an eligible workspace with live and soft-deleted issues, pages, comments and attachments, **when** its admin exports it, **then** the job reports progress and produces one encrypted archive containing live data and relationships only.
2. **Given** a completed export, **when** its admin resumes downloading within or after the 10-minute access window, **then** Vault rechecks permission and resumes through valid access. A former admin or caller from another workspace is denied.
3. **Given** simultaneous manual export requests for one workspace, **when** Vault accepts them, **then** only one runs, and the admin can start another after completion or failure.
4. **Given** configured audit recipients, **when** an export completes or download access is issued or used, **then** the corresponding audit events identify the workspace and job without exposing access credentials.

### User Story 2 - Schedule and retain workspace backups (Priority: P2)

An admin schedules nightly backups, keeps them for 30 days, and optionally sends encrypted copies to a customer-owned destination.

**Why this priority** — Recurring backups provide recovery points without manual exports.

**Independent Test** — Run a due backup with each supported destination type, simulate a delivery failure, and verify expiry using a controlled clock.

**Acceptance Scenarios**

1. **Given** a nightly schedule and reachable S3, GCS, S3-compatible or HTTPS destination, **when** the scheduled time arrives, **then** Vault creates one encrypted backup for that occurrence, delivers it, and reports both outcomes.
2. **Given** a failed push or a destination outside the approved network boundary, **when** delivery is attempted, **then** Vault reports the failure separately and retains the completed managed backup for its normal retention period.
3. **Given** managed backups older than their configured retention, **when** their retention expires, **then** they become unavailable through Vault and are removed from Plane-managed storage.

### User Story 3 - Clone a workspace into a new workspace (Priority: P3)

A migration operator creates a separate workspace from a template archive and becomes its admin.

**Why this priority** — Teams can reuse workspace contents and structure without sharing source records.

**Independent Test** — Clone a fixture with linked records, attachments, custom roles, known users and unknown identities into a new workspace.

**Acceptance Scenarios**

1. **Given** a valid archive and permission to create a workspace, **when** the operator clones it, **then** the new workspace contains new record IDs, working internal references and target-owned attachments, and the operator is its admin.
2. **Given** archived members and custom roles, **when** the clone is prepared, **then** the operator can review resolved identities, pending invites and effective grant changes before publication.

### User Story 4 - Migrate or restore across instances (Priority: P3)

A target workspace admin imports a compatible archive from a file or approved URL, preserving portable record IDs and restoring live workspace data.

**Why this priority** — Administrators can move between deployments and recover workspace data into an existing target.

**Independent Test** — Export a fixture on a self-managed instance and restore it to an existing target on another instance using both input methods.

**Acceptance Scenarios**

1. **Given** a compatible archive, validated identity mappings and an existing target, **when** its admin approves migration, **then** its imported records retain their IDs and relationships and assets are readable from the target.
2. **Given** a caller who administers only the source, a collision with existing records, invalid archive integrity, or an unsafe source URL, **when** migration is requested, **then** it fails before publishing records, assets or grants and reports the applicable error.
3. **Given** a supported older archive schema, **when** an authorized operator restores it, **then** validated declarative transformations adapt the data and unsupported directives are rejected before publication.

### Edge Cases

- An expired access window can be renewed by a still-authorized admin. A revoked role prevents new access and further authorized transfers.
- Failed, cancelled or interrupted jobs release their manual slot once terminal or recovered. An incomplete archive is never published as ready.
- Repeated dispatch of one scheduled occurrence produces one backup. A concurrent manual export does not suppress scheduled work.
- Incomplete uploads, unsupported schemas, wrong keys, malformed archives and missing or inconsistent attachments produce explicit failures and leave target state unpublished.
- Ambiguous identities, conflicting roles or IDs, and archive paths outside the target namespace require rejection or explicit authorized resolution before publication.
- Destination or source redirects are subject to the same egress policy as the original request. Permission changes before import publication cause the job to fail closed.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Vault MUST let a workspace admin start an asynchronous manual export, see progress and terminal status, and retrieve a completed archive. Concurrent requests MUST result in at most one active manual export per workspace. Scheduled backups MUST remain independent.
- **FR-002** — Vault MUST produce one versioned encrypted .plane archive with a manifest, entity records, and attachments. Live workspace data MUST retain relationships, memberships, custom roles and grants. Deleted records and their exclusively associated children and assets MUST be excluded across all entity types. Imported records MUST be live.
- **FR-003** — Vault MUST check current workspace-scoped admin authorization for status and download. It MUST support resumable retrieval with a renewable access window of at most 10 minutes and enforce current authorization when access is renewed or reused.
- **FR-004** — Vault MUST record download authorization, transfers and completion for audit, and emit an export completion event to authorized configured audit webhooks. Audit and status data MUST exclude credentials and storage locators. Audit records MUST identify the workspace, job, actor where applicable, time and outcome.
- **FR-005** — Vault MUST let workspace admins configure, change or disable a recurring backup and set retention. The service MUST make one recovery point per due occurrence and remove expired managed copies. The admin MUST see archive and delivery status separately.
- **FR-006** — Optional backup delivery MUST support customer-owned S3, GCS, S3-compatible and HTTPS destinations, including configured compatible endpoints and scoped credentials. All deliveries and URL restores MUST enforce destination authorization and network restrictions throughout the connection, including redirects. Public HTTPS is the default. Self-managed operators MAY explicitly approve a customer-controlled private backup endpoint within an isolated egress policy. Loopback and infrastructure control endpoints MUST remain blocked.
- **FR-007** — Vault MUST accept a compatible archive by file or approved HTTPS URL and support same-instance and cross-instance restore. It MUST check the existing target workspace's Grants admin permission before ingest and again before publication. Clone MUST check workspace creation authority and assign the caller as admin.
- **FR-008** — Clone MUST assign new record IDs and rewrite references. Migration MUST preserve portable record IDs and reject collisions before publication. Restored attachments MUST be confined to target-owned storage. A failed or retried import MUST leave the target unchanged or produce exactly one complete result.
- **FR-009** — Vault MUST present an import preview of membership additions, invites, custom roles and effective grant changes. It MUST resolve existing users by a verified identity scoped to its issuer where applicable, require resolution of ambiguous matches, and prepare invites for unknown identities. Publication MUST require explicit approval and MUST reject grants outside the approver's delegation authority.
- **FR-010** — Vault MUST verify archive authenticity and integrity for the manifest, entity records and all assets before publishing. It MUST validate ordered declarative operations before applying them, supporting enum remapping, field rename, numeric ordering, string formatting, field lookup and calls to approved helpers. Built-ins include slugification, current time and unique identifier generation. Custom helper definitions MUST use validated, bounded compositions of supported operations and have access only to authorized input fields and approved built-ins.
- **FR-011** — Vault MUST encrypt and authenticate every archive with workspace-isolated key material, including pushed copies, and support an authorized cross-instance key transfer workflow. Any service-assisted recovery MUST require workspace-specific authorization and be auditable. A single platform-wide recovery secret MUST confer no decryption authority.
- **FR-012** — Vault MUST process large workspaces asynchronously, report job progress, and make a complete archive available only after successful finalization. It MUST be controlled by the Vault feature flag and support staged enablement for enterprise design partners, self-managed customers and Cloud.

### Key Entities

- **Vault archive** — Portable encrypted workspace snapshot containing a versioned manifest, records, attachments and integrity information.
- **Vault job** — Workspace-scoped export, backup or restore operation with actor, progress, outcome and, where applicable, delivery or import review status.
- **Backup schedule and recovery point** — Recurring workspace policy and its dated output, with retention expiry and optional destination.
- **Destination** — Customer-controlled provider or endpoint, scoped credentials where needed, and network authorization policy.
- **Import preview** — Target workspace, import mode, validation results, identity matches, invitations and proposed access changes.
- **Audit event and key authorization** — Job or recovery activity and the workspace-scoped authority to decrypt an archive.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Within 90 days of Cloud availability, at least 60% of eligible enterprise workspaces have configured one backup schedule.
- **SC-002** — A representative workspace of 100,000 issues with live comments and attachments produces a downloadable archive in under 20 minutes from request acceptance on the release benchmark environment.
- **SC-003** — The release validation suite records zero fidelity defects across supported clone, migrate and cross-instance fixtures, including relationships, attachments, membership and custom grant mappings.
- **SC-004** — All release acceptance cases for expired access, revoked authorization, deleted records, failed integrity checks, unauthorized grant changes and disallowed network destinations pass.
- **SC-005** — At least 90% of participating admin and migration operators complete their assigned export, schedule, clone or migrate task on the first attempt without facilitator intervention.

## Assumptions

- Scheduled retention defaults to 30 days and schedules use UTC unless an admin chooses a time zone. Manual archives also expire after 30 days. Expiry applies to Plane-managed copies. Customers manage retention and cost in their own destinations. Managed copies are attributed to the source workspace.
- URL restores allow one active fetch per target and up to five starts per target per rolling hour. Rejected attempts receive a clear status and, where applicable, a retry time.
- Archive helpers compose the fixed declarative operations with bounded evaluation and field access. Customer-managed keys are deferred beyond initial delivery.
- Full workspace export uses the administrator boundary because an archive contains membership and grant data. Status exposes safe job metadata and download eligibility. Audit recipients receive job references, and resumability requires current authorization.
- Migration rejects collisions instead of overwriting or merging. Preview approval and verified identity matching apply to access changes in both modes.
- Restore and destination checks use the same network policy, with the isolated private endpoint exception limited to explicitly approved self-managed backup destinations. Recovery authority is workspace-scoped.
- Existing workspace identity, Grants, auditing, storage and key-management capabilities are dependencies. Delivery follows the PRD order from export and encryption through download, backup, import, clone and migration, and URL restore across instances. Calendar dates in the PRD are historical targets pending release scheduling.
- Per-user data access requests, high availability or replication, field-level redaction and restoration of soft-deleted data are outside initial scope.
