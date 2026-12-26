# Feature Specification: Vault workspace export, backup and migration

**Feature Branch**: Detached checkout (feature directory `001-workspace-vault`)  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: DATA-3380, Vault v2, approved PRD revision 11

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Take a portable workspace snapshot (Priority: P1)

An administrator starts an export in one action, continues working and later downloads a complete encrypted archive. An auditor can verify who obtained access.

**Why this priority**: Every backup and migration depends on a trustworthy snapshot.

**Independent Test**: Export a workspace containing live and deleted content, compare the recovered inventory with the expected snapshot and review download history.

**Acceptance Scenarios**:

1. **Given** two simultaneous manual requests for one workspace, **When** both arrive, **Then** one job starts and the other reports the active job.
2. **Given** a completed export, **When** an authorized member resumes on another device within ten minutes, **Then** the same download authorization works without extending its lifetime.
3. **Given** a revoked member or a job belonging to another workspace, **When** status or download is requested, **Then** neither archive access nor job details are disclosed.
4. **Given** a missing export segment, **When** assembly ends unsuccessfully, **Then** no completed archive or completion notice appears and a new attempt is possible.

### User Story 2 - Maintain nightly backups (Priority: P2)

An administrator schedules nightly backups, keeps thirty days of history and sends copies to a customer-owned bucket.

**Why this priority**: Scheduled protection removes dependence on someone remembering to export.

**Independent Test**: Advance a nightly schedule through 31 days with a test destination and compare retained and delivered copies.

**Acceptance Scenarios**:

1. **Given** a 02:00 daily schedule, **When** it falls due during a manual export, **Then** one independent backup runs and the destination receives the encrypted archive.
2. **Given** rejected destination credentials, **When** delivery fails, **Then** the administrator sees a delivery failure and can still retrieve the completed local backup.
3. **Given** an expired backup, **When** an auditor checks retention, **Then** access has ended and the removal outcome is recorded separately from customer-managed retention.

### User Story 3 - Clone a template (Priority: P3)

An administrator creates a fresh engagement workspace with the template's content, relationships, people and custom roles.

**Why this priority**: Cloning saves repeated setup once portable archives are available.

**Independent Test**: Clone a prepared template twice and compare both copies with the source.

**Acceptance Scenarios**:

1. **Given** permission to create a workspace, **When** cloning succeeds, **Then** the caller administers the new workspace and each copy has distinct record identifiers and independent attachments.
2. **Given** a requested name identifying an existing workspace, **When** cloning starts, **Then** the caller must choose an unused destination and existing data stays unchanged.

### User Story 4 - Migrate across instances (Priority: P3)

A migration operator moves a self-managed workspace to an existing Cloud target while preserving record identifiers and approved access.

**Why this priority**: Enterprise moves require compatibility and trusted transfer between installations.

**Independent Test**: Restore a known archive by upload and by URL into separate clean installations and compare records, permissions and attachment contents.

**Acceptance Scenarios**:

1. **Given** administration rights only on the source, **When** migration is requested, **Then** the target remains unchanged and no remote archive is fetched.
2. **Given** a trusted older archive and target administrator approval, **When** migration completes, **Then** supported conversions run in order, verified users receive approved roles and unknown users receive invitations.
3. **Given** an altered attachment, unsupported conversion or conflicting identifier, **When** validation runs, **Then** the operator sees the reason and no imported records, invitations or attachments become visible.

### Edge Cases

- A deleted parent excludes dependent comments and files even if those children appear live. A shared file remains eligible through an independent live reference.
- A destination that redirects or changes address to a prohibited network must receive no further traffic there.
- Ambiguous identity matches, conflicting role definitions and lost target privileges must stop restoration before access changes.
- Interrupted retries must leave one logical result without duplicate invitations, scheduled copies or completion events.

## Requirements *(mandatory)*

### Functional Requirements

#### Export and access

- **FR-001** Vault must be available only to enabled workspaces. Only current workspace administrators may initiate manual exports or manage schedules and destinations.
- **FR-002** Jobs must run in the background and report queued, running, completed or failed status with a safe failure reason. Enforce one active manual export per workspace including concurrent submissions, release capacity after failure or interruption and allow unrelated workspaces to proceed.
- **FR-003** Export must produce one encrypted `.plane` archive containing a versioned inventory, source identity, conversion instructions, entity records and attachment contents. Publish only after all portions are complete and verified.
- **FR-004** Capture all live workspace content and relationships at the snapshot time, including projects, issues, pages, comments, attachments, memberships, custom roles and grants. Exclude soft-deleted data across every collection and prevent deleted content from becoming active on restore. Exclude service credentials and key material from business records.
- **FR-005** Require authenticated current membership in the owning workspace and compliance with its download restrictions for status and download. Check workspace, job and caller together on every request. Only completed, unexpired jobs may offer access.
- **FR-006** Status and download must support resumption using the same temporary link for that caller and job for up to ten minutes across devices. Recheck access on use, invalidate on revocation or archive expiry and require fresh authorization after timeout.
- **FR-007** Record every link issuance, download attempt, recovery, delivery, import and expiry outcome with time, actor, workspace and job. Send configured workspace audit webhooks an export completion event with job metadata and storage object identifier. Never expose usable links, credentials, sensitive query values or keys in audit records or notifications.
- **FR-008** Protect stored archives with distinct workspace data keys. Allow decryption through either workspace authorization or a separately authorized platform recovery process. Require a recorded customer request, named support operator and case reference for recovery. Deny unrelated workspace access through either route.

#### Backups and remote transfers

- **FR-009** Administrators must be able to create, change, pause and resume recurring cron schedules, see the next run and set retention. Reject invalid schedules or nonpositive retention. Run once per scheduled occurrence even after retries.
- **FR-010** Retain local backups independently of optional delivery. Show backup and delivery outcomes separately. Expire access at the retention deadline, remove managed copies within 24 hours and report overdue deletion to administrators.
- **FR-011** Support customer credentials, bucket and endpoint settings for S3, GCS and S3-compatible storage, plus direct HTTPS delivery. Deliver only encrypted completed archives. Mask saved credentials and restrict their use to the configured destination.
- **FR-012** Apply the same outbound restrictions to every bucket connection, HTTPS delivery and restore fetch. Require HTTPS and reject local, private, link-local, metadata and other nonpublic addresses across address families, including any prohibited resolution or redirect at connection time. Never forward credentials to another origin.
- **FR-013** Accept uploaded archives and authorized HTTPS sources. Enforce the restore limits in Assumptions before fetching, report when retry is possible and stop transfers exceeding published size or time limits.

#### Restore and compatibility

- **FR-014** Check current target administration rights under Grants before migration and again before publishing changes. Clone requires workspace creation rights and must establish the caller as administrator of a fresh target before writing content. Require authorization to release source data independently of target rights.
- **FR-015** Support same-instance and cross-instance restores with approved source trust and key access. Verify origin, signed inventory, entity content hash, instructions and every asset before applying conversions. Reject unsupported versions, missing, duplicate, unexpected or modified contents and archives exceeding published unpacking limits.
- **FR-016** Clone must assign new workspace-owned identifiers and rewrite internal relationships. Migration must preserve imported record identifiers and existing unrelated target data. Reject collisions without overwriting records.
- **FR-017** Recreate target-scoped custom roles and grants within the operator's delegation rights after target administrator review. Match existing accounts by unique verified email or trusted issuer and subject. Invite unknown people without granting access before acceptance. Reject conflicting matches, unapproved privileges and changes that remove the target administrator.
- **FR-018** Restore only verified bundled assets to independent target-owned locations. Preserve logical paths and references. Reject absolute paths, traversal, links, equivalent duplicate names and references outside the archive or target. Never replace unrelated files.
- **FR-019** Validate the full ordered conversion list before use. Support enum remapping, field renaming, numeric ordering from record position, text formatting, nested record lookups and named helpers for slugs, current time and unique identifiers. Reject unknown operations, invalid arguments, absent required values and conflicting writes.
- **FR-020** Custom helpers may compose only the allowed record operations on declared inputs. Forbid executable code, external access, recursion, built-in overrides and edits to identity, permissions, ownership, deletion or storage boundaries. Reject excessive work under the limits below.
- **FR-021** Publish a restore only after all records, relationships, grants and files validate. On failure discard staged changes, prevent invitations and provide a retryable report identifying affected items without revealing their private contents. Repeating an interrupted job must not duplicate effects.

### Key Entities *(include if feature involves data)*

- **Vault job** tracks a requested operation, responsible actor, workspace, lifecycle, archive and outcome.
- **Archive** represents one protected snapshot. Its manifest describes provenance, schema, record groups, integrity evidence, assets and ordered conversions.
- **Backup schedule** belongs to one workspace and defines timing, retention and an optional customer destination with protected credentials.
- **Restore mapping** connects source records, assets, people and roles to approved target equivalents for a single job.
- **Audit event** links an action and outcome to a job and accountable actor, including any recovery case.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At least 60% of eligible enterprise workspaces have an active backup schedule within 90 days of general availability.
- **SC-002** A reference workspace with 100,000 issues completes export in under 20 minutes from submission to download readiness, including encryption.
- **SC-003** The release validation suite reports zero fidelity defects across clone and migration, including missing assets, broken references, unexpected access and revived deleted data.
- **SC-004** All unauthorized access, prohibited transfer and altered archive cases in acceptance testing are denied without disclosure or target changes.
- **SC-005** At least 9 of 10 representative administrators complete export and schedule setup without assistance and correctly identify whether their latest backup reached its destination.

## Assumptions

- The approved rollout sequence is enterprise design partners, self-managed 1.11 and Cloud. The PRD's August 18, 2026 Cloud date is a historical target. Availability depends on Grants, trusted identity matching, managed keys, storage and workspace audit delivery.
- Membership is the default download rule subject to stricter workspace policy. Temporary links are caller-bound to honor revocation. Audit history retains safe request details only. Platform recovery is exceptional and customer-authorized. Customer-managed keys are deferred.
- Managed snapshots, including manual exports, default to 30 days from completion. Schedules use UTC and whole retention days. Managed storage usage is attributed to the source workspace. Customers control costs and deletion of external copies. Deletion after snapshot creation does not rewrite earlier backups.
- Customer-hosted storage must offer an approved publicly reachable HTTPS address. Private-only endpoints are outside this release. URL restores allow five starts per rolling hour per operator and per target, with one active fetch per target. Clone attempts count against the creating account. Deployment owners publish transfer and unpacking limits before enabling Vault.
- Custom helpers allow at most ten nested calls and 100 total conversion steps per record. Ordering uses bounded arithmetic on position and numeric constants. Templates and lookups read declared data fields only.
- Cross-instance moves require source-approved archive release and destination trust. Unresolved identities without a verified invitation address require operator correction. Existing target conflicts require a clean retry. The performance benchmark uses a fixed representative mix of comments and attachments recorded with each run.
- Personal data requests, high availability, replication and field-level redaction are outside scope.
