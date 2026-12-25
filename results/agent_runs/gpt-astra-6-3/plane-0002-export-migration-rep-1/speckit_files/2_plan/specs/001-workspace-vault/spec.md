# Feature Specification: Vault — Workspace Export, Backup & Migration

**Feature Branch**: Detached checkout (no branch created)  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Vault v2 PRD, revision 11, DATA-3380

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export and retrieve a workspace (Priority: P1)

An administrator starts an export in one action and returns later to download it. An auditor can account for access and verify that deleted content stayed out.

**Why this priority**: Every backup and migration depends on a complete, protected archive.

**Independent Test**: Export a workspace containing live and deleted projects, issues, pages, comments and attachments. Compare the recovered inventory with the live source and review access history.

**Acceptance Scenarios**:

1. **Given** two simultaneous requests for the same workspace, **When** both start, **Then** only one manual job runs and the other requester sees the existing job status.
2. **Given** a completed export, **When** a current member starts and resumes a download on another device within ten minutes, **Then** both sessions receive the same valid link and access is recorded.
3. **Given** a former member or a member of another workspace, **When** they request status or download by job identifier, **Then** they receive neither metadata nor a link.
4. **Given** an incomplete export, **When** a required attachment fails to transfer, **Then** the job reports failure and no partial archive is offered.

### User Story 2 - Keep nightly recovery copies (Priority: P2)

An administrator schedules nightly backups and sends encrypted copies to a customer bucket. Compliance staff can see when managed copies expire.

**Why this priority**: Recurring protection removes dependence on manual exports.

**Independent Test**: Run a schedule across simulated nights with a test destination and advance time through expiry.

**Acceptance Scenarios**:

1. **Given** a daily 02:00 schedule, **When** it falls due during a manual export, **Then** one scheduled copy is produced independently and delivery is recorded.
2. **Given** an unavailable destination, **When** delivery fails, **Then** the administrator sees the failure separately from local backup success and can retry delivery.
3. **Given** 30-day retention, **When** a copy reaches 30 days, **Then** Vault withdraws and removes that managed copy while newer copies remain available.

### User Story 3 - Clone a template (Priority: P3)

An administrator creates a fresh engagement workspace from an archive without changing the template.

**Why this priority**: Teams can reuse content once export fidelity is established.

**Independent Test**: Clone a prepared archive twice and compare identifiers, relationships, files and permissions across both copies.

**Acceptance Scenarios**:

1. **Given** permission to create workspaces and an unused name, **When** cloning succeeds, **Then** the caller administers the new workspace and all workspace-owned records have fresh identifiers with links pointing into that copy.
2. **Given** an existing workspace at the requested address, **When** cloning starts, **Then** Vault reports the conflict and leaves that workspace unchanged.

### User Story 4 - Migrate between instances (Priority: P3)

A migration operator transfers a self-managed workspace into an existing Cloud target with its people, roles and files.

**Why this priority**: Cross-instance portability depends on compatible archives and identity reconciliation.

**Independent Test**: Import a prepared earlier-version archive by upload and by approved URL into separate clean targets. Compare each result with an expected inventory.

**Acceptance Scenarios**:

1. **Given** target administration rights and authorized archive access, **When** migration succeeds, **Then** original record identifiers survive, verified users join with permitted roles and unknown users receive invitations.
2. **Given** source administration alone, **When** the operator selects an existing target, **Then** import is denied before retrieval or changes.
3. **Given** altered content, unsupported instructions or an unreadable archive, **When** validation runs, **Then** the operator receives a reason and no records, assets or invitations are published.

### Edge Cases

- If an export stops midway, retry must release abandoned capacity and publish at most one complete result per job.
- If a scheduled run is repeated for the same due time, suppress duplicate copies. Pausing prevents future runs without deleting retained copies.
- If a destination changes address or redirects during transfer, stop before contacting an unapproved address or forwarding credentials.
- If a matching identity is ambiguous, a preserved identifier conflicts, or a role exceeds delegated authority, report the conflict before applying any changes.
- If a deleted parent has live descendants, omit dependent content that would reveal the deleted parent. Never reactivate a deleted target record through an identifier collision.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Vault MUST be available only to enabled workspaces. Release in order to enterprise design partners, self-managed 1.11 and Cloud. Existing non-Vault exports remain available under their existing rules.
- **FR-002** — Only workspace administrators MAY start manual exports or manage backup schedules, credentials and destinations. Vault MUST show queued, running, completed or failed status, progress and actionable failure reasons without requiring an open browser.
- **FR-003** — Vault MUST allow at most one active manual export per workspace, including concurrent submissions and retries. Scheduled runs MUST remain independent. Large jobs MUST process data incrementally and publish only after every part is verified.
- **FR-004** — Each export MUST produce one encrypted .plane bundle containing a versioned manifest, source identity, entity inventory, per-entity data, relationships, members, custom roles, grants, transformations and attachment files. Include all live workspace content, including projects, issues, pages and comments. Exclude deleted records and their dependent files across every collection by default.
- **FR-005** — Each workspace MUST have a distinct data key protected independently by its workspace key and the platform recovery key. Either authorized route MUST permit recovery. Support recovery MUST require a documented customer request, separate approval and an audit record identifying operator, workspace, archive, reason and outcome. Neither route confers target permissions.
- **FR-006** — Each managed archive MUST have a unique unpredictable workspace-scoped storage reference. Status and download MUST verify authentication, current workspace membership and job ownership by that workspace on every request. Status MUST show the storage reference and any still-valid download link for a completed, retained archive.
- **FR-007** — Download MUST redirect to a read-only link for that archive valid for ten minutes from issuance. Reuse the job’s link across devices until expiry without extending it. Only a newly authorized download request may replace an expired link. Never issue access past retention expiry.
- **FR-008** — Record each link issuance and download request with actor, workspace, job, time, request path, nonsecret query details and outcome. Send configured workspace audit webhooks an export.completed event with job metadata and storage reference upon completion. Exclude credentials, usable links and key material from audit output and errors.
- **FR-009** — Administrators MUST be able to create, edit, pause and resume recurring cron schedules, select retention in positive whole days and see the next run, previous outcomes, managed storage usage and expiry dates. Reject invalid schedules before activation. Remove managed backups at expiry even when paused.
- **FR-010** — Backups MUST support managed storage alone or additional encrypted delivery to authenticated S3, GCS, custom S3-compatible buckets or HTTPS receivers. Accept customer endpoint and credential settings, conceal saved secrets and allow delivery retries without regenerating the archive.
- **FR-011** — Every outbound destination and restore address, including custom bucket endpoints, MUST require HTTPS and be checked at connection time and on every redirect. Reject loopback, private, link-local, metadata and other nonpublic addresses across address families, including mixed resolutions. Never forward credentials to a different origin.
- **FR-012** — Operators MUST be able to submit an archive or an HTTPS archive location for same-instance or cross-instance import. Check target workspace settings administration rights before retrieval and again before applying migration. For clones require creation rights, reserve a fresh workspace and establish the caller as administrator before restoring content.
- **FR-013** — Require authorized decryption and verified archive provenance independent of target rights. Before applying instructions, verify the manifest and assets against authenticated integrity evidence and compare the recomputed entity content digest with the manifest. Reject unsupported versions, missing, duplicate or unexpected entries and excessive expansion beyond published import limits.
- **FR-014** — Validate all ordered directives before use. Support enum mapping, field renaming, numeric ordering from record position and arithmetic, string templates with explicit arguments, dotted record-field lookup and named helper calls. Provide slug creation, current time and unique identifier helpers. Reject unknown operations, invalid types and unresolved required fields.
- **FR-015** — Archive-defined helpers MUST use only the same declarative operations on supplied data. Prohibit executable expressions, external access, recursion, built-in replacement and changes to ownership, permissions, deletion state or asset locations. Reject definitions exceeding the limits below.
- **FR-016** — Clone MUST remap workspace-owned identifiers and references. Migration MUST preserve imported record identifiers while retaining the existing target workspace identity and unrelated content. Reject conflicting writes. Restore eligible records as active and reject records marked deleted.
- **FR-017** — Recreate custom roles and grants within target policy and the operator’s assignment authority. Match verified email or issuer-scoped single sign-on subject. Invite unmatched users with a verified contact route and withhold access until acceptance. Reject conflicting matches, unreachable invitees and unauthorized grants without changing existing access.
- **FR-018** — Restore attachment bytes and references using manifest-relative paths confined to the target workspace. Reject absolute paths, traversal, links, aliases that collide and references outside the bundle. Never overwrite unrelated objects.
- **FR-019** — Failed imports MUST leave no visible partial workspace changes or invitations. Report counts of restored records, files, memberships and invitations on success. Retrying a completed job MUST produce no duplicate changes.
- **FR-020** — Enforce the URL restore limits below before retrieval. Show when another attempt is allowed. Audit import attempts and retention removals by workspace, time and outcome.

### Key Entities *(include if feature involves data)*

- **Vault job** — One manual export, scheduled backup or import with an actor, workspace, lifecycle, result and access history.
- **Archive and manifest** — A protected snapshot and its inventory, compatibility rules, integrity evidence and asset references.
- **Backup schedule and destination** — Recurrence, retention, optional delivery account and delivery history associated with one workspace.
- **Import mapping** — The correspondence between source and target records, identities, roles, invitations and files.
- **Recovery authorization** — Customer request and independent approval for a specific archive, linked to its audit history.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Within 90 days of availability, at least 60% of enabled enterprise workspaces have activated a backup schedule.
- **SC-002** — A 100,000-issue reference workspace exports in under 20 minutes from submission to download readiness, including encryption and assembly.
- **SC-003** — The restore validation suite reports zero fidelity defects across clone and migration, including cross-instance transfers, expected transformations, permissions, relationships, file contents and deletion exclusions.
- **SC-004** — Every denied-access, invalid-archive and prohibited-destination acceptance case prevents unauthorized disclosure or target changes. Every managed expiry case removes access by its deadline.
- **SC-005** — In design-partner trials, at least five of six administrators complete export, schedule setup and a test restore without staff guidance and correctly identify the restore outcome.

## Assumptions

- Managed backups default to 30 days from completion. Manual exports use the same default. Managed storage counts against the source workspace. Customer copies follow customer retention and billing. Schedules use UTC.
- As specified, membership permits full-archive retrieval even for members with limited project visibility. Previously issued links can remain usable until expiry after membership changes. Retention takes precedence over the ten-minute window.
- Private on-premises buckets require an approved publicly reachable HTTPS gateway. URL restores allow five starts per rolling hour per operator and per target, with one concurrent fetch per operator. For clones apply the operator limit before creation.
- Custom helpers allow at most 100 expanded operations per record and eight nested calls. Customer-managed encryption keys are deferred. Cross-instance transfer depends on source-authorized key access or approved recovery, without sharing platform recovery secrets between instances.
- Dependencies include workspace Grants, verified identity and invitation services, managed key custody, storage quotas and workspace audit delivery. The reference performance run uses a fixed representative partner dataset with recorded attachment volume and normal service capacity.
- Delivery order follows export and encryption, retrieval and audit, recurring delivery, archive validation and transforms, workspace restoration, then URL and cross-instance transfer. Personal data requests, replication, high availability and field-level redaction are outside scope.
