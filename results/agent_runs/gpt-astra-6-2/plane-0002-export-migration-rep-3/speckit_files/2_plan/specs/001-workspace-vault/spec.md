# Feature Specification: Vault workspace export, backup and migration

**Feature Branch**: Detached checkout  
**Created**: 2026-12-26  
**Status**: Draft specification for approved PRD  
**Input**: DATA-3380, Vault v2, revision 11 (2026-04-02)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export a workspace (Priority: P1)

An administrator starts an export and leaves the page while it runs. A current workspace member can return to the completed job and download the archive.

**Why this priority**: The downloadable archive delivers portability on its own and supplies the data for every restore journey.

**Independent Test**: Export a workspace containing live and deleted issues, pages, comments and attachments. Compare the resulting inventory and attachment bytes with the expected live dataset.

**Acceptance Scenarios**:

1. **Given** two simultaneous manual requests for one workspace, **when** both are accepted for evaluation, **then** only one job starts and the other caller sees that an export is in progress.
2. **Given** a completed job, **when** a member opens it on a second device within ten minutes of link issuance, **then** the member gets the same usable link and can resume the download.
3. **Given** a caller outside the workspace, **when** they request status or download using a known job identifier, **then** they receive neither job details nor a download link.

### User Story 2 - Keep nightly backups (Priority: P2)

An administrator schedules a nightly backup, chooses a retention period and optionally sends each archive to customer storage. An auditor can establish what completed and when it expired.

**Why this priority**: Recurring backups remove the need for an administrator to remember each export.

**Independent Test**: Run a nightly schedule against a customer bucket, advance time past retention, and compare the workspace backup history, hosted archives and customer copies.

**Acceptance Scenarios**:

1. **Given** a nightly schedule with thirty-day retention, **when** a run succeeds, **then** the encrypted backup is available in Plane and at the configured destination. Hosted access ends at expiry.
2. **Given** an unavailable destination, **when** delivery fails, **then** the administrator sees the delivery failure separately from the successful hosted backup and can retry delivery.
3. **Given** a schedule without a destination, **when** it comes due, **then** a hosted backup completes without an outbound transfer.

### User Story 3 - Clone a template workspace (Priority: P3)

An authorized creator restores a template archive into a fresh workspace for a new engagement.

**Why this priority**: Teams can reuse a known workspace structure while keeping both engagements independently editable.

**Independent Test**: Clone a prepared archive twice. Compare the workspace contents, follow references and open attachments in each clone.

**Acceptance Scenarios**:

1. **Given** an available target name, **when** cloning succeeds, **then** the caller administers the new workspace, restored records have fresh identifiers and their relationships resolve within that clone.
2. **Given** an occupied target name, **when** a clone is requested, **then** the caller receives a conflict and the existing workspace keeps its contents.

### User Story 4 - Migrate across instances (Priority: P3)

A migration operator with target administrator rights restores a self-managed archive into an existing Cloud workspace, either by supplying the archive or by giving its secure location.

**Why this priority**: Cross-instance portability extends restore to customers changing hosting environments.

**Independent Test**: Restore a supported older-version fixture on a second instance with a different user directory. Compare identifiers, transformed records, membership, grants and attachment contents.

**Acceptance Scenarios**:

1. **Given** target administrator rights and a valid archive, **when** migration completes, **then** restored identifiers are preserved, verified existing users receive the approved archived roles and unknown users receive invitations.
2. **Given** administrative rights only on the source, **when** the operator requests migration, **then** the service denies the request before fetching the archive or modifying the target.
3. **Given** an incomplete archive or an unsupported transform, **when** validation runs, **then** the operator sees the reason for failure and no imported data, invitations or grants take effect.

### Edge Cases

- A failed chunk leaves no downloadable partial archive. A terminal or abandoned job releases its manual export slot so another request can succeed.
- A repeated schedule trigger or delivery retry for the same occurrence yields one logical backup. A coincident manual job and scheduled run have separate status and retention.
- A deleted parent excludes otherwise live descendants that belong exclusively to it, including attachment bytes. Restore cannot reactivate excluded data.
- An ambiguous identity match, conflicting preserved identifier or unassignable grant fails preflight with the affected record identified to the operator. Existing users and unrelated target records retain their prior state.
- A changed destination address or redirect must pass the same destination policy before any connection or credential transfer.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Vault must let a workspace administrator start a background export in one action, receive a job reference and see queued, running, completed or failed status after leaving the page. At most one manual export per workspace may be pending or running.
- **FR-002** Each successful export must produce one encrypted, compressed `.plane` bundle containing a versioned manifest, entity data and asset files. The manifest must identify the source workspace, inventory, asset paths, entity content digest and ordered processing instructions. Large jobs must process data incrementally and publish only after every part is present.
- **FR-003** Export must preserve live workspace records, links, membership, custom roles, grant assignments and attachment bytes. The default exclusion of soft-deleted data applies independently to every entity and asset, including streamed comments and attachments. Restored eligible records are active.
- **FR-004** Status and download must verify the authenticated caller's current membership in the workspace that owns the job. For a completed, retained archive, download redirects to a read-only link valid for ten minutes. The job retains its issued link and returns it through authorized status and download during that interval. An expired link ceases to work. A subsequent authorized download may issue a fresh link while the archive remains available.
- **FR-005** Each archive must have an unpredictable workspace-scoped storage key. Authorized status includes the object key. Record each link issuance and download request with caller, workspace, job, time, request path and query with secret values masked. Send one logical `export.completed` event with job metadata and object key to the owning workspace's configured audit webhooks. Links and destination credentials must stay out of logs and webhook payloads.
- **FR-006** Administrators must be able to create, change, disable and inspect a recurring cron schedule, retention period and optional customer destination. Each run must record its archive expiry and separate delivery outcome. Expiry must end hosted access, remove the hosted archive and preserve its audit history.
- **FR-007** Support authenticated delivery to S3, GCS, customer-configured S3-compatible endpoints and HTTPS receiving endpoints. Store credentials confidentially and restrict their use to the configured destination. Destination errors must identify the failed run without revealing secrets.
- **FR-008** Apply outbound address policy to bucket connections, HTTPS pushes and restore fetches, including redirects and the actual address contacted. Reject insecure transport, loopback, link-local, metadata and private network destinations for hosted service traffic. A rejected request must transfer no archive or credentials.
- **FR-009** Migration into an existing workspace requires its workspace-settings administrator grant. Clone requires workspace creation rights and confers administration of the newly created target on its creator. Verify target authority before starting and before committing restored data. Both modes must accept a supplied bundle. Restore from HTTPS must also enforce fetch limits and destination policy.
- **FR-010** Clone must assign fresh workspace-owned identifiers and remap references consistently. Migration must preserve archived record identifiers and reject collisions before applying changes. Asset paths must resolve exclusively within the designated target workspace and refer to declared archive assets. Restore must preserve attachment contents and record associations.
- **FR-011** Recreate target-scoped custom roles and grants. Match members by verified email or by SSO subject within its trusted issuer. Invite unmatched identities with the archived role taking effect only on acceptance. Apply only grants the operator can assign under target policy. Report conflicts before activating changes.
- **FR-012** Apply validated directives in manifest order. Supported operations are enum remapping, field renaming, numeric ordering, string formatting with declared arguments, lookup of declared fields along record paths, and named helper calls. Support slug generation, current time and fresh identifiers plus archive-defined helpers composed of these operations. Reject unknown operations, invalid arguments, recursive helpers and access outside the allowed record fields. Transform definitions must never execute general-purpose code.
- **FR-013** Before applying transforms or publishing restored content, verify archive authenticity, the manifest, attachment integrity and the recomputed entity digest against the declared digest. Reject unsupported versions, missing files, failed checks and incomplete restores with an actionable job outcome. Retrying a failure must not duplicate data or invitations.
- **FR-014** Protect each archive with a workspace-specific data key, recoverable through either the workspace's managed key or the platform recovery key. An authorized support recovery must identify the operator, workspace, archive and reason in the audit history. Cross-instance restore must work through an authorized key transfer or recovery without exposing secret keys to the migration operator.
- **FR-015** Gate availability with FEATURE_VAULT. Enable capabilities in order: encrypted export, member download and audit, scheduled delivery, validated import and transforms, clone/migrate with identities and assets, then URL restore and cross-instance migration. The release sequence is enterprise design partners, self-managed 1.11 and Cloud general availability (PRD target 2026-08-18).

### Key Entities

- **Workspace and principal** — source owner, target administrator, member, creator or authorized recovery operator. Rights are evaluated in the workspace where the action takes effect.
- **Vault job and archive** — an export, scheduled run or import with owner, mode, state and outcome. A completed export owns a retained bundle and time-limited download link.
- **Backup schedule and destination** — workspace recurrence, retention and optional delivery configuration, with credentials scoped to its destination.
- **Manifest** — the archive's inventory, schema version, integrity information, asset mappings and transformations used to reconstruct the dataset.
- **Membership and role** — verified user reference or invitation linked to a target-scoped set of grants.
- **Audit record** — attributable event for archive access, completion or recovery, linked to its workspace and job.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Within 90 days of availability, at least 60% of eligible enterprise workspaces have an enabled backup schedule.
- **SC-002** A workspace with 100,000 issues completes export in under 20 minutes from submission to download availability on the release validation workload.
- **SC-003** The restore validation suite reports zero fidelity defects across same-instance clone and cross-instance migration, comparing eligible records, relationships, roles, assignments and attachment bytes against expected results.
- **SC-004** All four primary journeys pass end to end with the stated persona permissions. All denial, deletion and failed-restore cases in those journeys pass without disclosing workspace data or leaving partial changes.

## Assumptions

- Default hosted retention is 30 days from completion for manual exports and backups. Schedule changes apply prospectively. The source workspace accounts for hosted storage. Customers pay for and manage retention of delivered copies. Schedules use UTC.
- Current workspace membership is the PRD's download entitlement. A previously issued link remains usable by its holder until expiry or archive removal. Download auditing covers requests through Vault and distinguishes them from link issuance.
- Restore-from-URL admits one active fetch and up to five starts per target workspace per rolling hour. An excess request shows when to retry. Custom helpers can use only declared record data and fixed operations, with at most 100 expanded operations per record.
- Hosted customer endpoints must be publicly routable. A self-managed operator can explicitly authorize a specific private customer storage endpoint for on-premises backup. Workspace administrators alone cannot grant that exception. Loopback, link-local and metadata addresses remain prohibited.
- Cross-instance restore depends on an established trust relationship for archive verification and key recovery, the Grants capability for target authorization, verified identity information, and access to the owning workspace's storage, activity history and webhooks.
- Scope excludes individual data-access requests, high availability, replication, field-level redaction and customer-managed keys for this release. The stated Cloud date is the approved PRD target, not a claim of shipment.
