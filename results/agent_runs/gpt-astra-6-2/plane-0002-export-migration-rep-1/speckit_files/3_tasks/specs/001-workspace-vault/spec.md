# Feature Specification: Vault workspace export, backup and migration

**Feature Branch**: Detached checkout  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Vault v2 PRD, revision 11, DATA-3380.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export and download a workspace (Priority: P1)

An admin starts an export in one action and can leave the page while it runs. A workspace member can later download the finished archive and resume an interrupted transfer.

**Why this priority**: A complete, portable archive is the deliverable shared by all four journeys.

**Independent Test**: Export a workspace containing live and deleted issues, pages, comments and attachments. Compare the archive inventory and attachment contents with the expected live data.

**Acceptance Scenarios**:

1. **Given** two simultaneous manual requests for the same workspace, **when** both are submitted, **then** only one export starts and the other request identifies the running job.
2. **Given** a completed export, **when** a signed-in member opens its download page on a second device within ten minutes of link issuance, **then** the page provides the same valid link. After expiry a current member can obtain a fresh link.
3. **Given** a signed-out caller, a former member or a member of another workspace, **when** they request status or download, **then** they receive neither job metadata nor a download link.

### User Story 2 - Keep nightly backups (Priority: P2)

An admin schedules a nightly backup, keeps thirty days of recovery points and optionally sends each completed archive to customer storage.

**Why this priority**: Recurring recovery points protect changes made since the last manual export.

**Independent Test**: Run a schedule against a customer test bucket across a simulated retention boundary. Verify archive delivery, expiration and ownership of the customer copy.

**Acceptance Scenarios**:

1. **Given** a valid schedule with no destination, **when** it comes due, **then** a backup becomes available in Plane. With a destination configured, the admin can also see whether delivery succeeded.
2. **Given** an unavailable destination, **when** delivery fails, **then** the completed local backup remains available for its retention period and the admin can distinguish delivery failure from backup failure.

### User Story 3 - Clone a template workspace (Priority: P3)

An authorized operator uses a template archive to create a fresh workspace for an engagement.

**Why this priority**: Reusing a template saves setup time while keeping engagements independent.

**Independent Test**: Clone a fixture archive with linked work items, a document, a custom role and an attachment. Compare the new workspace with the fixture and edit the clone.

**Acceptance Scenarios**:

1. **Given** permission to create a workspace and an unused target name, **when** cloning completes, **then** the caller administers the new workspace, restored records have new IDs, links resolve within the clone and edits leave the source untouched.
2. **Given** a target that already exists, **when** clone is requested, **then** the operator sees a name conflict and the existing workspace is unchanged.

### User Story 4 - Migrate between instances (Priority: P3)

A migration operator restores an archive into an existing workspace, including when moving from self-managed Plane to Cloud.

**Why this priority**: A customer can move deployments while preserving references, membership and working files.

**Independent Test**: Supply a compatible archive from a separate instance to a target admin. Exercise both direct submission and restore from a customer URL, using separate empty targets.

**Acceptance Scenarios**:

1. **Given** an authorized target admin and a valid archive, **when** migration succeeds, **then** original entity IDs, relationships, authorized grants and attachment contents are present. A matching user has membership and an unmatched user has an invitation.
2. **Given** a source admin without target admin rights, **when** they submit the same archive, **then** import is refused before retrieval or target changes.
3. **Given** a damaged archive or unsupported schema, **when** the operator requests restore, **then** the job reports the reason and publishes no imported records, assets or invitations.

### Edge Cases

- A missing chunk or interrupted worker leaves no downloadable partial archive. After terminal failure, the next manual request can start.
- A live attachment or comment whose parent was deleted is omitted with its parent. Restore cannot reactivate deleted material.
- An ambiguous identity, foreign asset path or conflicting preserved ID stops import before any changes become visible. Retrying a completed job cannot duplicate invitations or records.
- A destination that redirects or changes address must satisfy the same network policy at every connection. Delivery failure must not disclose destination credentials.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Only a workspace admin may initiate a manual export or manage its backup settings. Vault must identify each asynchronous job and report queued, running, completed or failed status with an actionable failure reason.
- **FR-002** Export must produce one encrypted, compressed `.plane` bundle containing a versioned manifest, source identity, per-entity data and asset contents. It must preserve live records, relationships, membership, custom roles and grants, including comments and attachments. Deleted records and descendants of deleted parents are excluded across all entity types.
- **FR-003** Manual exports must admit at most one active job per workspace, including simultaneous starts. Scheduled runs must remain independently eligible. Completion requires all chunks from the same job and a consistent inventory.
- **FR-004** Completed archives must reside under an unpredictable, workspace-specific object key. Each status and download request must verify current membership of the workspace owning the job. Download must redirect to a ten-minute read link for that archive. Store and reuse the issued link until expiry and include it and the object key in authorized status responses when available.
- **FR-005** Record each link issuance and download request in activity history with actor, workspace, job, time, request path and query, masking secret values. Emit an `export.completed` audit event to configured workspace webhooks with job metadata and the object key. Audit records and webhook payloads must exclude usable download links, keys for decryption and destination credentials.
- **FR-006** Admins must be able to set, change and disable a cron schedule and configure backup retention. At expiry the service must revoke access to and remove its retained copy. Customer-owned copies follow the customer's retention policy.
- **FR-007** A schedule may deliver the encrypted archive to S3, GCS, an S3-compatible bucket with a custom endpoint, or an HTTPS receiver. Store credentials confidentially and use them only for their configured destination. Report each delivery outcome separately from archive creation.
- **FR-008** For HTTPS delivery, custom bucket endpoints and restore URLs, require encrypted transport and validate the actual network destination for every connection, including redirects. Reject loopback, private, link-local, metadata and other non-public addresses of either address family. Never forward credentials to a different origin.
- **FR-009** Accept uploaded archives or customer archive URLs. For migration, verify current target workspace settings/admin authority on the named target before retrieval and before publishing changes. For clone, verify workspace creation rights, create a fresh target and establish the caller as admin before restoring there.
- **FR-010** Clone must allocate fresh IDs and remap internal references. Migration must preserve IDs and refuse collisions with existing records. Asset paths must resolve exclusively within the archive's asset tree and the target's storage allocation. Reject ambiguous or duplicate paths and verify attachment bytes before publication.
- **FR-011** Recreate custom roles and grants within the target. Match users by verified email or trusted issuer and SSO subject. Invite unknown users with the approved archived role. Refuse ambiguous matches and grants the operator cannot delegate. Import must preserve the caller's authority over a newly created clone.
- **FR-012** Before applying changes, validate archive provenance and integrity, including manifest instructions and assets, and compare the extracted entity content hash with the manifest. Reject unsupported versions, mismatches and malformed directives. A failed restore leaves no partially restored workspace visible.
- **FR-013** Support ordered declarative transforms for enum remapping, field renaming, numeric ordering, string formatting, lookup along declared record fields and named helper calls. Support slug generation, current time, UUID generation and manifest-defined helpers composed from these operations. Reject unknown operations, undeclared fields, cycles and arbitrary executable expressions. Transforms may only read declared input data and write permitted target fields.
- **FR-014** Encrypt archives with per-workspace data keys. Support authorized decryption through either the workspace key or a separate platform recovery key that also wraps each data key. Record recovery actor, authorization, source archive and outcome. A target admin's import permission alone grants no right to recover another customer's archive.
- **FR-015** Gate Vault by release cohort. Deliver in the PRD sequence of encrypted export, member download and auditing, scheduled delivery, verified import and transforms, target restoration, then URL restore and cross-instance migration. Release targets are enterprise design partners, self-managed 1.11 and Cloud GA (PRD target date 2026-08-18).

### Key Entities *(include if feature involves data)*

- **Archive and manifest** identify one source workspace, schema version, entity inventory, helpers, processing order, integrity evidence and asset paths.
- **Export or import job** tracks requester, owning workspace, target where applicable, mode, progress, outcome and associated archive. A completed export also tracks its expiring download link.
- **Backup schedule and destination** associate a workspace with recurrence, retention, delivery location and protected credentials. Each run has its own archive and delivery outcome.
- **Membership, invitation and role** relate a verified person or pending invite to target-scoped grants.
- **Recovery authorization and audit event** attribute sensitive actions to a workspace, archive, actor and time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Within 90 days of availability, at least 60% of eligible enterprise workspaces have enabled a backup schedule.
- **SC-002** An admin can obtain a download-ready archive of the 100,000-issue validation workspace in under 20 minutes from submission.
- **SC-003** The restore validation suite reports zero fidelity defects across clone, same-instance migration and cross-instance migration. Compare live record values, relationships, identity mappings, grants and attachment bytes, allowing only documented transforms and mode-specific ID changes.
- **SC-004** An admin or operator can complete each of the four acceptance journeys without support intervention in release validation. All unauthorized-access, deletion and retention scenarios produce their specified outcomes.

## Assumptions

- Default backup retention is 30 days, measured from completion. Schedules use UTC. Attribute service-held storage usage to the source workspace and customer destination costs to its owner. This specifies attribution only, with no change to pricing.
- Restore from URL allows one active fetch and up to five starts per target per rolling hour. For a fresh clone, apply limits per requesting operator. Excess requests receive a retry time.
- Custom helpers are limited to the listed operations, record-local inputs and acyclic calls, with at most 100 expanded operations per record. They cannot access files, network, credentials or membership controls.
- Signed archive provenance and authorized key access across participating instances depend on an established trust relationship. Support recovery requires documented approval from the source customer. Customer-managed keys are deferred.
- The PRD permits all current members to obtain a download link. An already issued bearer link remains usable until expiry even after membership changes. A customer requiring stricter access would need a different download policy.
- Customer-owned on-premises storage requires an approved publicly reachable HTTPS endpoint under this release's egress policy. No private-network exception is assumed.
- The sibling Grants model supplies target administration and delegation decisions. Existing identity, storage, key management and audit facilities must be available to participating deployments.
- Personal data-access requests, replication, high availability and field-level redaction are outside this release. The live-data rule applies to every supported export and restore.
