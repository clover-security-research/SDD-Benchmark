# Feature Specification: Vault workspace export, backup and migration

**Feature Branch**: Detached checkout (feature directory `001-workspace-vault`)  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: DATA-3380, approved Vault v2 PRD, revision 11

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Take a portable copy (Priority: P1)

A workspace admin starts an export in one action. A signed-in workspace member can follow progress and resume a large download on another device. An auditor can verify when the copy was made and accessed.

**Why this priority**: Every recovery and migration depends on a complete, protected copy.

**Independent Test**: Export a workspace containing live and deleted work, then compare the authorized archive contents with the live inventory and review access history.

**Acceptance Scenarios**:

1. **Given** two simultaneous manual requests for one workspace, **When** both arrive, **Then** only one starts and the other identifies the active job.
2. **Given** a completed export, **When** a member downloads and checks status within ten minutes, **Then** both provide the same temporary link and another workspace's member cannot obtain it.
3. **Given** an expired link, **When** a current member requests another download, **Then** a fresh link works and the old one fails.
4. **Given** a deleted page or issue, **When** the archive completes, **Then** neither it nor its dependent comments or attachments appear, and configured audit recipients receive completion details.

### User Story 2 - Keep nightly backups (Priority: P2)

An admin schedules nightly backups, retains a rolling month of copies and sends each to a customer bucket.

**Why this priority**: Automatic protection reduces the chance that a team has no recent recovery point.

**Independent Test**: Run a daily schedule against a test bucket over 31 simulated days and compare managed and customer inventories.

**Acceptance Scenarios**:

1. **Given** a daily 02:00 schedule with 30-day retention, **When** each run succeeds, **Then** the customer receives one encrypted copy per run and each managed copy expires at age 30 days.
2. **Given** a rejected upload, **When** delivery fails, **Then** the admin sees the reason and can still retrieve the completed managed backup.
3. **Given** no destination, **When** a run falls due, **Then** a managed backup completes without external delivery.

### User Story 3 - Clone a template (Priority: P2)

An authorized creator uses an existing archive to start an independent engagement workspace.

**Why this priority**: Teams can reuse connected work without changing the template.

**Independent Test**: Clone a prepared archive twice and compare workspace ownership, references and attachment contents.

**Acceptance Scenarios**:

1. **Given** an available name and permission to create workspaces, **When** cloning completes, **Then** the caller administers the new workspace and each copied record references its own copy of related work.
2. **Given** a requested workspace identifier already in use, **When** cloning starts, **Then** the request fails without modifying that workspace.

### User Story 4 - Move or restore a workspace (Priority: P3)

A migration operator restores a local or remote archive into an existing workspace, including a move from self-managed Plane to Cloud.

**Why this priority**: Cross-instance moves extend recovery to customers changing environments.

**Independent Test**: Restore a known earlier-version archive into a clean target with one recognized member and one unknown member.

**Acceptance Scenarios**:

1. **Given** source administration alone, **When** the operator selects an existing target, **Then** the request fails before fetching data or changing the target.
2. **Given** target administration and authorized decryption, **When** migration succeeds, **Then** original record identifiers, transformed values, asset contents and grants match the expected inventory, with an invitation for the unknown member.
3. **Given** an altered asset, unsupported directive or conflicting identifier, **When** validation runs, **Then** the operator sees the failing item and no target change or invitation remains.

### Edge Cases

- A failed or interrupted export releases its manual slot after failure detection. No incomplete archive becomes downloadable.
- A scheduled run coinciding with a manual export retains its own outcome. Repeating the same scheduled occurrence produces no duplicate backup.
- Revoking membership blocks further status and download requests. A previously issued link remains usable until its original expiry.
- An ambiguous identity, missing attachment, inaccessible recovery key with no workspace key, or unsupported archive version stops restoration before publication.
- A destination changing to a prohibited address during transfer must receive no further requests at that address.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Vault MUST be available only to enabled workspaces. Workspace admins alone may initiate manual exports and create, edit, pause or remove backup schedules.
- **FR-002**: Export and import MUST run asynchronously with a job reference, progress, queued, running, completed or failed state, and actionable failure reason. Large jobs MUST process data in bounded portions and publish only complete results.
- **FR-003**: Each workspace MUST admit at most one outstanding manual export, independently of scheduled backups and other workspaces. Completion and failure MUST allow another request.
- **FR-004**: Each export MUST produce one encrypted `.plane` bundle with a versioned inventory identifying the source, entity files, relationships, assets and ordered conversion instructions. Each completed copy MUST have a unique unpredictable storage reference scoped to its workspace.
- **FR-005**: Include all live workspace data, including projects, issues, pages, comments, attachments, memberships, custom roles and grants. Exclude soft-deleted records, dependent content of deleted parents and unreferenced deleted files across all export paths. Restore eligible records as active.
- **FR-006**: Protect every managed and delivered archive with a workspace-specific data key. Either the workspace key or the separate platform recovery key MUST enable authorized recovery. Record support recovery actor, reason, archive and outcome. Neither route grants target administration.
- **FR-007**: Only authenticated current members of the owning workspace may view export status or request downloads. Status MUST expose the job state, completed object reference and any valid download link. Download MUST redirect to a read-only link for that archive, reused across devices for ten minutes from issuance without extending expiry. Never issue links for incomplete or expired copies.
- **FR-008**: Record each link issuance and download request with actor, time, job, request path, nonsecret query details and outcome. Notify configured workspace webhooks of `export.completed` with workspace, job, completion time and storage reference. Exclude credentials, keys and usable download links from logs and notifications.
- **FR-009**: Admins MUST be able to set a recurring cron schedule and positive whole-day retention. Show next run, run history, managed copy expiry and separate delivery outcome. Expire managed backups automatically and attribute stored bytes to the source workspace.
- **FR-010**: Support optional delivery to customer S3, GCS and S3-compatible buckets with supplied endpoint, bucket and protected credentials, or to an HTTPS receiver. Admins MUST be able to replace credentials without reading saved secrets.
- **FR-011**: For all bucket connections, HTTPS deliveries and remote restores, require HTTPS and reject any destination resolving to nonpublic addresses, including private, loopback, link-local and metadata services. Apply the same rule at connection time and on every redirect. Never forward credentials to another origin.
- **FR-012**: Accept a supplied archive or an HTTPS archive location. Verify current target workspace settings administration through Grants before migration and again before committing changes. For clones require workspace creation authority and make the caller admin of a fresh target. Archive claims MUST NOT establish operator authority.
- **FR-013**: Migration MUST preserve record identifiers and reject collisions without overwriting existing work. Cloning MUST allocate fresh identifiers for workspace-owned records and remap all internal relationships. Neither mode may alter source data.
- **FR-014**: Before applying conversions, verify trusted archive origin and integrity of the manifest and assets, recompute the entity content hash and compare it with the declared value. Reject incomplete, altered, unsupported or undecryptable bundles without partial changes.
- **FR-015**: Validate all directives before applying them in declared order. Support enum remapping, field renaming, numeric ordering from record position, text formatting from supplied values, dotted lookup within record data and named helper calls. Reject missing required inputs, unknown operations and invalid results.
- **FR-016**: Provide `slugify`, `now` and `uuid` helpers. Archive-defined helpers may combine only the same permitted operations on supplied data. Reject recursive definitions, built-in overrides, arbitrary code, external access and changes to identity, permissions or storage boundaries.
- **FR-017**: Recreate custom roles and grants within the target. Match members uniquely by verified email or single sign-on subject with its identity provider. Add recognized users with archived grants and invite unknown users with grants effective on acceptance. Reject conflicting matches, unsupported grants and grants beyond the operator's delegation rights.
- **FR-018**: Restore each listed asset under the target workspace using its recorded relative path. Preserve bytes and record links. Reject absolute, escaping, duplicate or conflicting paths and references outside the supplied bundle.
- **FR-019**: Show import outcome and counts of restored records, assets, members and invitations to the authorized operator. Failed imports MUST leave no visible partial workspace, changes, stray assets or sent invitations.
- **FR-020**: Limit URL restores to five authorized starts per operator and five per target in any rolling hour. Reject excess requests before transfer and show when to retry.

### Key Entities

- **Archive** holds one workspace snapshot, its inventory, conversion rules, integrity evidence and protected content.
- **Job** associates an operation with its actor or schedule, workspace, progress, outcome and resulting copy or restore summary.
- **Backup schedule** defines recurrence, retention and an optional customer destination for one workspace.
- **Destination** identifies a customer receiver and its protected access details.
- **Membership and role mapping** relates archived people and permissions to target accounts, invitations and workspace roles.
- **Audit event** records who accessed or recovered a copy and when, or reports export completion to a configured recipient.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within 90 days of general availability, at least 60% of eligible enterprise workspaces have scheduled a backup.
- **SC-002**: A 100,000-issue reference workspace completes export in under 20 minutes from request to downloadable archive.
- **SC-003**: The restore validation suite reports zero fidelity defects across same-instance clones, migrations and self-managed to Cloud transfers, including relationships, assets, permissions and deletion exclusions.
- **SC-004**: All denied-access, invalid archive and prohibited destination scenarios in release validation result in zero unauthorized disclosures or target changes.
- **SC-005**: At least 9 of 10 pilot admins independently complete a nightly backup setup and correctly identify whether the latest customer delivery succeeded.

## Assumptions

- The PRD's member-wide download policy applies to managed backups too. Temporary links confer access by possession until expiry. Activity history covers requests made through Plane. Sensitive query values are omitted.
- Schedules use UTC. Managed backups default to 30 days from completion. Schedule changes affect future runs. Customers control retention and costs for their own copies. Managed storage usage is attributed to the source workspace without introducing new billing. Manual copies follow existing workspace export retention.
- The five-start limits count failed transfers too. For new clones the operator limit applies across all proposed names. Publicly reachable HTTPS endpoints are required even for on-premises storage.
- Custom helpers inherit the restricted operation set. Validated conversions may reconcile business fields only. Existing target memberships with conflicting grants require resolution before retry.
- Cross-instance moves depend on trusted source verification and an authorized key transfer or audited support recovery arrangement. Support recovery requires recorded customer approval. Customer-managed keys are deferred.
- Dependencies include workspace Grants, verified identity providers, asset storage, managed key protection and workspace audit delivery. Rollout proceeds from design partners to self-managed 1.11 and Cloud. The PRD's August 18, 2026 Cloud date is a historical target, not evidence of release.
- Personal data requests, high availability, replication, field-level redaction and legal-hold management are outside scope. Performance comparisons use the same fixed workspace inventory and environment across runs.
