# Feature Specification: Vault — Workspace Export, Backup & Migration

**Feature Branch**: `001-vault-workspace-export` (no branch created: no `before_specify` hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Workspace Export, Backup & Migration Service (Vault) — v2' (doc rev 11, 2026-04-02)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export a workspace and download it securely (Priority: P1)

A workspace admin requests a full export of their workspace. The export runs in the background, and when it finishes the admin downloads an encrypted archive of the workspace's live data (issues, pages, comments, members, roles, and attachments). Only authorized people can download the archive, and every download is recorded.

**Why this priority**: Export is the foundation of the whole feature. Backup, clone, and migration all reuse the same archive. It also carries the most security-sensitive behavior (who can get the data), so it must be correct first.

**Independent Test**: An admin starts an export on a workspace with known content, waits for completion, downloads the archive, and confirms it can be decrypted and contains every live record and attachment, and no soft-deleted record. A non-admin member and an anonymous caller both fail to download it.

**Acceptance Scenarios**:

1. **Given** a workspace with no export currently running, **When** an admin requests an export, **Then** the system accepts the request, returns a job identifier with status "running", and the export completes without blocking the workspace's other activity.
2. **Given** an export job has completed, **When** an authorized admin opens the job's download, **Then** the download starts and the archive contains all live records and attachments of the workspace.
3. **Given** an export job has completed, **When** a workspace member who is not an admin requests the download, **Then** the request is refused and nothing about the archive is revealed.
4. **Given** an export job has completed, **When** an anonymous caller (no signed-in session) requests the download, **Then** the request is refused and the caller is directed to sign in.
5. **Given** a workspace already has a manual export in progress, **When** a second manual export is requested, **Then** the request is refused with a message that an export is already running.
6. **Given** an export job has completed, **When** the download is requested, **Then** each download attempt (successful or refused) is recorded in the workspace's activity log, and a completed export emits an audit webhook to the workspace's configured webhooks.
7. **Given** a download was interrupted, **When** the admin resumes it within the access window, **Then** the admin can resume without the export being re-run.

---

### User Story 2 - Schedule nightly backups with retention and push to our own storage (Priority: P2)

A workspace admin configures a recurring backup schedule (cron expression), a retention period (default 30 days), and optionally a customer-owned destination: a cloud bucket (S3, GCS, or any S3-compatible service such as MinIO, Wasabi, or on-prem storage) or an HTTPS endpoint. Each scheduled run produces an encrypted archive and delivers it to the destination. Admins can see when backups last succeeded or failed.

**Why this priority**: Scheduled backups with customer-owned storage are the most-requested enterprise capability and a success metric (60% of enterprise workspaces schedule a backup within 90 days), but they depend on the export engine from User Story 1.

**Independent Test**: An admin sets a backup with a 2 a.m. cron, 30-day retention, and a test destination. After the scheduled time, an encrypted archive appears in the destination. Archives older than 30 days are removed by the retention rule. A destination pointing at a private network address is rejected at configuration time.

**Acceptance Scenarios**:

1. **Given** an admin saves a valid cron expression and a valid destination, **When** the schedule is saved, **Then** the destination is verified and the schedule is active.
2. **Given** a scheduled backup is due, **When** it runs, **Then** it produces an encrypted archive and delivers it to the configured destination, and the run result (success or failure, time, size) is visible to the admin.
3. **Given** a backup run has passed its retention period, **When** the retention job runs, **Then** archives created by Vault that are past retention are deleted from Vault-managed storage and from any destination Vault is permitted to modify.
4. **Given** an admin submits an HTTPS destination whose host resolves to a private, loopback, or link-local address, **When** the destination is validated, **Then** the destination is rejected with a clear reason.
5. **Given** a destination with a stored credential, **When** any admin views the backup settings, **Then** the credential is never displayed again after it is saved.
6. **Given** a backup run fails at delivery, **When** the failure is recorded, **Then** the admin is notified and the run is retried according to the retry policy before being marked failed.

---

### User Story 3 - Clone a template workspace into a fresh workspace (Priority: P2)

An admin of a workspace (for example, a "Template" workspace) starts a clone: Vault exports the template and creates a new workspace from the archive. The new workspace receives all the content with new identifiers, the caller becomes its admin, and members of the template are carried over where their accounts already exist, or invited where they do not.

**Why this priority**: Cloning for new engagements and sandboxes is a frequent use case (Vantage Mobility clones often; Northwind Labs clones from production for staging). It depends on export and archive handling from User Story 1.

**Independent Test**: An admin clones a template containing issues, pages, comments, attachments, two members with known roles, and one custom role. The new workspace has equal live content with new identifiers, the caller is its admin, the two members are present with matching roles, and the custom role exists in the new workspace.

**Acceptance Scenarios**:

1. **Given** an admin of a source workspace and a valid archive, **When** the admin starts a clone with a new workspace name, **Then** a new workspace is created, the admin is its admin, and the content is written with new identifiers.
2. **Given** the archive contains a member whose email matches an existing platform user, **When** the clone completes, **Then** that user is added to the new workspace with the archived roles, capped as described in the Assumptions section.
3. **Given** the archive contains a member with no matching platform account, **When** the clone completes, **Then** an invitation is sent to that address and the member's roles are recorded as pending until the invitation is accepted.
4. **Given** the archive contains custom roles, **When** the clone completes, **Then** the custom roles exist in the new workspace with the same permissions.
5. **Given** an import fails at any point, **When** the failure is detected, **Then** no partial workspace content is left visible; the import is either complete or fully rolled back, and the admin sees the failure reason.
6. **Given** the archive has been altered after export, **When** the clone starts, **Then** the import is rejected before any content is written.

---

### User Story 4 - Migrate a self-managed workspace to Cloud, or restore from a URL (Priority: P3)

A migration operator on a Cloud instance imports an archive that was exported on a self-managed instance, or starts an import by giving a URL to an archive. Import runs into a target workspace the operator administers, preserves identifiers (migrate mode), reconstructs members and roles, restores attachments, and applies the archive's declared transformations (for example, mapping old state names to new ones).

**Why this priority**: This closes the loop for self-managed → Cloud migrations (Atlas Manufacturing) and restore-from-URL. It is the most complex flow and depends on every earlier story.

**Independent Test**: An archive exported from a self-managed test instance is imported into an empty Cloud target in migrate mode. Identifiers are preserved, a state value is remapped by a declared transform, attachments open correctly, and a tampered copy of the same archive is rejected.

**Acceptance Scenarios**:

1. **Given** an operator who is an admin of an existing empty target workspace and a valid archive, **When** the operator starts a migrate import, **Then** records keep their original identifiers and appear in the target.
2. **Given** an archive whose processing section remaps an enum value, **When** the import runs, **Then** each affected record carries the new value and records not matched by the mapping are unchanged.
3. **Given** an archive whose processing section contains a directive outside the supported set, **When** it is validated, **Then** the import is refused before any content is written.
4. **Given** an operator who is not an admin of the target workspace, **When** the operator starts an import into it, **Then** the request is refused.
5. **Given** an admin gives a URL to an archive, **When** the URL points to a private or loopback address, or uses a scheme other than https, **Then** the import is refused before any content is fetched.
6. **Given** a restore-from-URL import, **When** the archive downloads successfully, **Then** the same integrity and decryption checks apply as for an uploaded archive.

---

### Edge Cases

- What happens when a workspace is deleted or archived while an export is running? The export is cancelled, no archive is published, and the requester is notified.
- What happens when the export's storage write fails part-way through chunked assembly? The job is marked failed, partial chunks are removed, and no download link is issued.
- What happens when a download link expires during a large transfer? The admin can request a new link from the same job without re-running the export.
- What happens when a soft-deleted record is referenced by a live record (for example, a comment on a deleted issue)? The live record is exported, and the reference to the deleted record is cleared rather than exporting the deleted record.
- What happens when an archive was created before a record was deleted and the retention period has not ended? The archive still contains the record until its retention expires. This is an open compliance risk (see Assumptions).
- What happens when a member in the archive is also the importing admin? Their role is not lowered by the import; the higher of the two grants applies, within the caps in the Assumptions section.
- What happens when a custom helper (from an archive's helper map) is malformed or attempts to call something outside the allowed set? The import is refused during validation.
- What happens when a migrate import targets a workspace that already contains records with the same identifiers? The import is refused before any writes, with the conflicting count reported.
- What happens when the platform's recovery capability is used to decrypt an archive? The use is recorded in an audit log that the workspace admin can see.
- What happens when two scheduled backups for the same workspace are due at the same moment? Only one runs; the other is skipped and logged.
- What happens when a destination endpoint becomes unreachable for a day? Retries follow the retry policy; the admin is notified; the next scheduled run still starts on time.

## Requirements *(mandatory)*

### Functional Requirements

**Export & download**

- **FR-001**: System MUST allow a workspace admin to start a full export of the workspace's live data, covering issues, pages, comments, members, roles and custom roles, and attachments.
- **FR-002**: System MUST exclude soft-deleted records from every export entity type, including comments and attachments, by default.
- **FR-003**: System MUST allow at most one manual export in progress per workspace. A second request while one is running MUST be refused with a clear message.
- **FR-004**: System MUST run exports in the background and report job status (running, completed, failed, cancelled) to the requester.
- **FR-005**: System MUST store each completed archive so that only authorized callers can obtain it, and it MUST NOT be reachable by a publicly guessable or unauthenticated address.
- **FR-006**: System MUST allow only workspace admins, and the user who started the export, to download an archive. Ordinary members, guests, and anonymous callers MUST be refused.
- **FR-007**: System MUST issue download links that expire after 10 minutes. A download that is interrupted MAY be resumed by requesting a new link for the same job while the job remains valid; the system MUST NOT store a usable download link on the job record or return it from the job-status view.
- **FR-008**: System MUST record every download attempt (successful or refused) in the workspace's activity log, showing who, when, which job, and the outcome, without recording the download link itself.
- **FR-009**: System MUST emit an `export.completed` audit webhook to the workspace's configured webhooks when an export finishes. The payload MUST contain job metadata and the archive's storage reference, and MUST NOT contain download links, encryption keys, or destination credentials.
- **FR-010**: Large exports MUST be produced in chunks and finalized into a single archive only after all chunks are assembled. Exports of 100,000 issues MUST complete within 20 minutes.

**Archive format & integrity**

- **FR-011**: Each archive MUST be a single encrypted bundle containing a manifest, one data file per entity type, and an attachments section.
- **FR-012**: The manifest MUST include a content hash over the entity data files and over the manifest's processing and helper sections. The importer MUST verify this hash before processing and MUST reject the archive on mismatch.
- **FR-013**: Archives MUST be encrypted at rest with a per-workspace data key. Decryption MUST succeed with the workspace key, or with the platform recovery key.
- **FR-014**: Every use of the platform recovery key MUST be recorded in an audit log visible to the workspace's admins.

**Scheduled backups & destinations**

- **FR-015**: Workspace admins MUST be able to configure a recurring backup schedule (cron expression), a retention period (default 30 days, allowed range 1 to 365 days), and an optional destination.
- **FR-016**: Supported destinations MUST be: an S3-compatible bucket (including AWS S3, GCS, MinIO, Wasabi, and on-prem S3-compatible services), and an HTTPS endpoint that receives the archive by upload.
- **FR-017**: For cloud-bucket destinations, the admin MUST supply the bucket, credentials, and endpoint. Vault MUST verify write access when the destination is saved.
- **FR-018**: Destination credentials MUST be stored encrypted, MUST never be displayed again after saving, and MUST NOT appear in exports, webhooks, activity logs, or error messages.
- **FR-019**: Every customer-supplied outbound address (destination endpoint, HTTPS destination, and restore-from-URL source) MUST pass the outbound-request guard in FR-027 before any connection is made.
- **FR-020**: Vault MUST retry failed scheduled deliveries (up to 3 attempts over 2 hours), notify the admin on final failure, and show each run's outcome, time, and size.
- **FR-021**: Vault MUST prevent overlapping runs for the same workspace's schedule and MUST skip and log a run that is still in progress when the next is due.
- **FR-022**: Vault MUST remove archives it created that are past their retention period from Vault-managed storage, and from destinations it is permitted to modify.

**Import: clone & migrate**

- **FR-023**: Import MUST require an archive, a target workspace, and a mode (clone or migrate).
- **FR-024**: In clone mode, Vault MUST create a new workspace, make the requesting admin its admin, and write the archive's content with new identifiers. Clone mode MUST NOT modify any existing workspace.
- **FR-025**: In migrate mode, Vault MUST write into an existing target workspace, preserve the archive's identifiers, and refuse the import before any write if any identifier conflicts with existing content in the target.
- **FR-026**: The requesting user MUST be an admin of the target workspace for migrate mode, and, for clone mode, MUST also hold the archive's workspace key (or the import is performed by platform support under FR-014). Import MUST be refused otherwise.
- **FR-027**: Outbound-request guard: Vault MUST resolve the hostname, reject any destination whose resolved address is loopback, private (RFC 1918 and equivalent IPv6 ranges), link-local (including 169.254.169.254), unspecified, multicast, or otherwise non-public, and MUST connect only to the address it validated, re-checking on every redirect. Only the https scheme is allowed for HTTPS destinations and restore-from-URL. A narrow exception for named on-prem hosts MAY be granted by the platform operator (not by workspace admins).
- **FR-028**: Import MUST be all-or-nothing: if any step fails, no partial content from that job is visible to users, and the job's failure reason is reported.
- **FR-029**: Import MUST reconstruct members from the archive. Each member record identifies a user by email or external SSO subject. Existing platform users matching the identifier MUST be added to the target with the archived roles, capped per the Assumptions. Unmatched users MUST receive an invitation, with their roles held pending until acceptance.
- **FR-030**: Import MUST recreate custom roles and their grants in the target workspace.
- **FR-031**: Import MUST restore attachments into the target workspace's storage using the paths recorded in the manifest, and MUST verify each attachment against the recorded content hash.
- **FR-032**: On import, every record MUST be written as live; restored records MUST NOT carry a deletion marker.

**Transform directives**

- **FR-033**: Archives MAY declare an ordered list of transform directives drawn only from this fixed set: `remap_enum(field, table)`, `rename_field(from, to)`, `set_order(field, expr)`, `template(field, format, args)`, `lookup(field, path)`, and `call(field, helper, args)`.
- **FR-034**: Transform directives MUST NOT contain or execute arbitrary code. Every directive MUST be validated against its schema before any record is changed. An invalid directive MUST cause the import to be refused.
- **FR-035**: `set_order` MUST accept only numeric arithmetic over record fields and literal constants (for example, `index * 1000`); no other expression forms are allowed.
- **FR-036**: `call` MUST invoke either a built-in helper (`slugify`, `now`, `uuid`) or a helper declared in the archive's helper map. Declared helpers MUST be composed only of the directives in FR-033 and built-in helpers, MUST NOT perform network or file access, MUST NOT call other declared helpers, and MUST be limited to 50 directives each.

**Authorization & audit**

- **FR-037**: Every workspace-scoped action in this feature (export, download, schedule change, destination change, import, restore) MUST be authorized against the workspace the action targets, not the workspace named in the archive.
- **FR-038**: Every export, download, schedule, destination, import, and recovery-key use MUST be recorded in the workspace's activity log.

**Concurrency & rollout**

- **FR-039**: The manual-export concurrency limit MUST be enforced atomically, so that two simultaneous requests cannot both start an export. A running marker MUST expire automatically if its job stops without completing.
- **FR-040**: Scheduled backups MUST NOT count against the manual-export limit.
- **FR-041**: The feature MUST be available only when a platform feature flag for Vault is enabled, and MUST roll out in this order: enterprise design partners, self-managed 1.11, then Cloud general availability (target 2026-08-18).

### Key Entities *(include if feature involves data)*

- **Export Job**: One export request. Attributes: workspace, requester, status (running, completed, failed, cancelled), start and finish times, archive reference, and size. One workspace has at most one running manual job.
- **Archive**: The encrypted bundle produced by an export or scheduled backup. Attributes: source workspace, schema version, content hash, entity counts, encryption key references (workspace-key and recovery-key wrappings), and creation time. Relates to exactly one export job or backup run.
- **Manifest**: The index inside an archive. Attributes: schema version, source workspace identity, content hash, entity list, the transform directives, and the helper map.
- **Backup Schedule**: A workspace's recurring backup configuration. Attributes: cron expression, retention period, destination (optional), active flag, and last-run status.
- **Backup Run**: One scheduled execution. Attributes: schedule, start and end times, outcome, attempts, and resulting archive.
- **Destination**: A customer-owned storage target. Attributes: type (S3-compatible, GCS, HTTPS), endpoint, bucket (if applicable), and a stored credential that is write-only.
- **Import Job**: One import request. Attributes: source archive (upload or URL), target workspace, mode (clone or migrate), status, failure reason, and the member and conflict summary.
- **Member Reference**: An archived member record. Attributes: user identifier (email or external SSO subject), archived roles, and outcome on import (added, invited, skipped).
- **Activity Record**: An entry recording who did what, when, and with what outcome, for auditing.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An admin can start an export and download the resulting archive in one session, with the export of a 100,000-issue workspace completing within 20 minutes.
- **SC-002**: In the security test suite, 100% of download attempts by non-admin members, guests, and anonymous callers are refused, and 100% of refused and successful attempts appear in the activity log.
- **SC-003**: In the fidelity validation suite, 100% of live records in the source workspace match in the restored workspace (fields, relationships, and attachments), and 0 soft-deleted records appear in any restored or exported result.
- **SC-004**: 100% of archives whose contents or manifest have been altered are rejected before any content is written.
- **SC-005**: In the outbound-request guard test suite, 0 connections are made to loopback, private, or link-local addresses by any destination or restore-from-URL feature, including through redirects.
- **SC-006**: 60% of enterprise workspaces have a scheduled backup configured within 90 days of Cloud general availability.
- **SC-007**: 99% of scheduled backups deliver their archive to the destination within 1 hour of the scheduled time, excluding destination outages longer than the retry window.
- **SC-008**: Admins can determine the outcome of any backup or import within 1 minute of it finishing, from the feature's status views alone.

## Assumptions

The PRD left the following points open or underspecified. Each was resolved with the following decision, which should be revisited at planning if an owner disagrees.

- **Download is limited to admins and the requester, not all members.** The PRD (§6.2) says "workspace member", but the design partner notes say who can download is a contractual matter (Harbor Legal) and the archive contains the full workspace. Decision: workspace admins plus the user who started the export. This is a tightening of the PRD.
- **Download links are not stored or returned by the job-status view.** The PRD (§6.2) stores the minted link on the job row and returns it from the status endpoint. A stored link is a bearer credential valid for 10 minutes to anyone who can read the status. Decision: the status view returns status and metadata only; resume is by minting a new link from the authenticated download endpoint. This is a deviation from the PRD and needs Identity review.
- **Members and roles on import are capped.** An archive from another workspace or instance cannot grant more than the importing admin already holds on the target. Grants above that cap are downgraded to the highest role the importer holds and listed in the import report.
- **Migrate mode refuses conflicts.** Migrate never overwrites existing content. Any identifier conflict fails the import before writes (FR-025).
- **Archive decryption key access.** The importing admin must hold the workspace key (supplied as part of the export handover), or support must use the platform recovery key under FR-014. Key handover for restore-from-URL and cross-instance imports is a dependency on the Identity and Infra teams and is listed as a planning blocker.
- **Manifest integrity.** The PRD's content hash covers entity files only, so a manifest with a recomputed hash could carry altered processing directives. Decision: the hash covers the processing and helper sections as well (FR-012), and the archive's encryption is authenticated so that tampering is detected at decryption.
- **Custom helpers are capability-limited.** This resolves the PRD's open question in §9: helpers may compose only declarative directives and built-in helpers, with no network or file access, no nesting, and a 50-directive cap (FR-036).
- **Restore-from-URL rate limit.** Default of 10 import starts per workspace per hour, to be tuned by Infra. Resolves PRD §9.
- **Retention default.** 30 days per user story 2, configurable from 1 to 365 days, applied to archives Vault creates. Storage cost attribution is out of scope for this spec and is handled by Finance/Infra (PRD §9).
- **Customer-managed keys (CMK) are out of scope for v1.** Resolves PRD §9.
- **Retry policy for backups.** 3 attempts over 2 hours, then the run is marked failed and the admin is notified (FR-020). Default chosen to meet SC-007 without retrying indefinitely.
- **Deletion guarantee gap (compliance risk, not resolved in this spec).** Archives created before a deletion keep the deleted record until their retention expires. Caldera Health's deletion guarantees are contractual, so Enterprise/Compliance must either accept a retention window equal to the backup retention or require purge of existing archives on deletion. This must be decided before Cloud GA; it is not decided here.
- **Outbound allowlist for on-prem storage.** Grid Finance needs an on-prem S3-compatible endpoint, which resolves to a private address. Decision: such hosts are allowed only through an allowlist configured by the platform operator (FR-027), never by a workspace admin.
- **Feature flag.** Vault is behind a single platform feature flag. Rollout follows the PRD's phase order (Appendix D).
- **Scope of the phases.** Appendix D phases map to the user stories: Phase 0 (streaming export and encryption) and Phase 1 (authorized download, job status, audit webhook) support User Story 1; Phase 2 (scheduler, destinations, outbound guard) supports User Story 2; Phases 3 and 4 (transform directives, integrity, migrate/clone, member and role import, attachment restore) support User Stories 3 and 4; Phase 5 (restore-from-URL and cross-instance) completes User Story 4.
- **Existing platform capabilities are reused.** Workspace membership and roles, the Grants model (from the sibling PRD), the activity log, outgoing webhooks, and the existing exporter are assumed to exist and be extendable.
- **Concurrency marker expiry.** A running marker for a manual export expires automatically after the export's maximum duration (default 6 hours), so a crashed job cannot block the workspace indefinitely. This is a default chosen here; the PRD does not specify it.
