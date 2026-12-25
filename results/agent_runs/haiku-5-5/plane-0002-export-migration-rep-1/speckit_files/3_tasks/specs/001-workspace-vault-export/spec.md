# Feature Specification: Workspace Vault — Export, Backup & Migration

**Feature Branch**: `001-workspace-vault-export` (no branch created by this step; no `before_specify` hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Workspace Export, Backup & Migration Service ("Vault") — v2, PRD doc rev 11 (2026-04-02), Jira epic DATA-3380. Unified workspace data service: full-fidelity export, scheduled backup with optional push to customer-owned destinations, and migrate/clone of a workspace into another workspace on the same or a different instance."

## User Scenarios & Testing *(mandatory)*

<!--
  IMPORTANT: User stories are prioritized as user journeys ordered by importance.
  Each story is independently testable: implementing only that story still yields a usable slice.
  Priorities follow the PRD phases (Appendix D): P1 = Phases 0–1, P2 = Phases 2 and 4 (clone), P3 = Phases 3–5 (migrate, restore-from-URL, cross-instance).
-->

### User Story 1 - Export a workspace and download it securely (Priority: P1)

A workspace admin starts a full export of their workspace, waits for it to finish, and downloads the resulting encrypted archive. Only authorized people can download it, and the download is recorded.

**Why this priority**: Every other capability (backup, clone, migrate) depends on a trustworthy, access-controlled archive. It is also the first deliverable for enterprise design partners.

**Independent Test**: As a workspace admin, start an export of a seeded workspace, poll its status until it completes, download the archive, and confirm it contains the live issues, pages, comments, members, roles, and attachments of that workspace and none of its soft-deleted records. Repeat the download as a non-admin member and as a non-member and confirm both are refused.

**Acceptance Scenarios**:

1. **Given** a workspace admin and a workspace with live and soft-deleted issues, **When** the admin starts an export and it completes, **Then** the archive contains every live issue and none of the soft-deleted issues.
2. **Given** an export is already running for a workspace, **When** a second manual export is requested, **Then** the request is refused with a message that an export is already in progress, and no second export starts.
3. **Given** two manual export requests arrive at the same moment for the same workspace, **When** both are processed, **Then** exactly one export starts.
4. **Given** a completed export, **When** an admin requests the job status, **Then** the status shows the state and completion details but does not contain a download link.
5. **Given** a completed export, **When** a workspace admin requests the download, **Then** the admin is sent to a short-lived link valid for no more than 10 minutes, and the download is recorded in the activity log without any credential in the log entry.
6. **Given** a completed export, **When** a non-admin workspace member requests the download, **Then** the request is refused and nothing is recorded as a successful download.
7. **Given** a completed export, **When** a user who is not a member of the workspace requests the download, **Then** the request is refused in the same way as for a non-existent job, so the existence of the job is not revealed.
8. **Given** a completed export and a workspace with an enabled completion webhook, **When** the export completes, **Then** the webhook receives an `export.completed` notification with the job identifier, workspace identifier, completion time, archive size, and integrity checksum.

---

### User Story 2 - Schedule nightly backups with retention and push to our own storage (Priority: P2)

A workspace admin configures a recurring backup schedule, a retention period of 30 days, and an optional customer-owned destination (a cloud bucket, an S3-compatible endpoint, or an HTTPS endpoint). Backups run on schedule without manual action, and expired backups are removed.

**Why this priority**: Scheduled backup is the main compliance and resilience use case (Caldera Health, Grid Finance) and the target of the 60%-adoption success metric, but it relies on the export engine from User Story 1.

**Independent Test**: Configure a daily schedule with a 30-day retention and a test destination. Advance the schedule by one cycle and confirm that a new archive arrives at the destination. Advance time past the retention period and confirm the archive is removed.

**Acceptance Scenarios**:

1. **Given** a workspace admin, **When** they set a recurring schedule and no destination, **Then** backups are kept in platform-managed storage for the configured retention period and are downloadable under the rules of User Story 1.
2. **Given** a workspace admin, **When** they set a recurring schedule and a customer-owned cloud bucket destination with credentials and an endpoint, **Then** each scheduled run delivers the encrypted archive to that bucket.
3. **Given** a backup delivered to a destination, **When** it is older than the retention period, **Then** it is removed from the platform and from the destination the platform controls.
4. **Given** a destination whose credentials are wrong or whose endpoint is unreachable, **When** a scheduled run fails, **Then** the run is retried, the admin is notified, and the failure is shown in the backup history.
5. **Given** an admin enters an HTTPS endpoint destination that resolves to a private, loopback, or link-local address, **When** they save it, **Then** the save is rejected with a reason and nothing is stored.
6. **Given** a saved destination, **When** any user views the configuration, **Then** stored credentials are never shown again in full.

---

### User Story 3 - Clone a template workspace into a fresh workspace (Priority: P2)

A workspace admin clones an existing "Template" workspace into a brand-new workspace for a new engagement. The clone has the template's content with new identifiers, and the person who started the clone becomes its admin.

**Why this priority**: Template cloning is a frequent, high-value use (Vantage Mobility, Northwind Labs staging) and exercises the full import pipeline without the complexity of migrating into an existing workspace.

**Independent Test**: Export a template workspace, clone it into a new workspace, and confirm the new workspace has the same issues, pages, comments, roles, and attachments with new identifiers, the caller is its admin, and the original workspace is unchanged.

**Acceptance Scenarios**:

1. **Given** an archive of a template workspace and a user allowed to create workspaces, **When** the user starts a clone, **Then** a new workspace is created, all archived content is written into it with new identifiers, and the user is its admin.
2. **Given** an archive that fails integrity verification, **When** a clone is attempted, **Then** no workspace is created and no content is written.
3. **Given** an archive that contains a transform directive with an unknown operation, **When** a clone is attempted, **Then** the import is rejected before any content is written.
4. **Given** a completed clone, **When** the clone's report is viewed, **Then** it lists counts per entity type, every skipped item with its reason, and every role or member grant that was reduced (see FR-029).

---

### User Story 4 - Migrate an archive into an existing workspace (Priority: P3)

A migration operator who is an admin of an existing target workspace imports an archive into it, keeping the original identifiers so people, links, and attachments resolve as before. Members are reconstructed from the archive.

**Why this priority**: Required for enterprise self-managed → Cloud moves and for keeping people in a migrated workspace, but it carries the highest authorization and data-integrity risk, so it follows the safer clone path.

**Independent Test**: Export a source workspace, import it into an empty target workspace where the operator is admin, and confirm record identifiers are preserved, members with matching accounts are added with their archived grants, unknown members receive invitations, and custom roles exist in the target.

**Acceptance Scenarios**:

1. **Given** a caller who is admin of the target workspace and an archive, **When** the caller starts a migration into that target, **Then** records are written with their original identifiers.
2. **Given** a caller who is not an admin of the target, **When** the caller starts a migration into that target, **Then** the request is refused and no content is read into the target.
3. **Given** a target workspace that already contains records of an entity type present in the archive, **When** a migration is attempted, **Then** the migration is refused with the conflicting entity types listed.
4. **Given** an archive member whose email matches an existing platform user, **When** the migration runs, **Then** that user is added to the target with the archived grants, reduced as required by FR-029.
5. **Given** an archive member with no matching platform user, **When** the migration runs, **Then** an invitation is issued to that address and no account is created automatically.
6. **Given** an archive with attachments, **When** the migration completes, **Then** each attachment is present in the target at the location implied by the target workspace, and no attachment is placed outside the target workspace.

---

### User Story 5 - Restore from a URL and migrate across instances (Priority: P3)

A migration operator starts an import by giving the platform a URL of an archive, possibly exported from a different instance (self-managed to Cloud). The platform fetches the archive, verifies it, and imports it into the target.

**Why this priority**: Cross-instance migration (Atlas Manufacturing) and disaster restore depend on every earlier story. The URL path is the highest-risk ingress and is therefore last.

**Independent Test**: Host an archive at an HTTPS URL, start a restore into a target workspace, and confirm it is fetched, verified, and imported with the same result as User Story 4. Give a URL that resolves to a private address and confirm it is refused.

**Acceptance Scenarios**:

1. **Given** a valid archive at a public HTTPS URL and an admin of the target, **When** a restore from that URL is started, **Then** the archive is fetched, verified, and imported with the same outcome as a file-based import.
2. **Given** a URL that is not HTTPS, **When** a restore is started, **Then** it is refused before any network request is made.
3. **Given** a URL that resolves to a private, loopback, or link-local address (including the cloud metadata address), **When** a restore is started or a redirect points there, **Then** the request is refused.
4. **Given** an archive exported on another instance, **When** it is imported, **Then** the importer must supply the archive's decryption key for this import, and the key is not stored.
5. **Given** a workspace that has already started five restores from URLs in the last 24 hours, **When** another restore is started, **Then** it is refused with the time at which the limit resets.

---

### Edge Cases

- What happens when an export is interrupted after some chunks are written? The archive is not finalized and is not downloadable; the job is marked failed and can be retried, and a retry never exposes a partial archive.
- What happens when the workspace is changed during a long export? The export reflects a single consistent point in time captured at job start; changes made during the export appear in the next export.
- What happens when a download link expires mid-download? The client re-requests the download and receives a new link after re-authorization; the 10-minute validity is never extended by status polling.
- What happens when a user's membership or admin role is removed after an export was started? Download authorization is checked at each download request, not only when the export was started.
- What happens when the archive's content hash does not match its contents? The import is rejected before any transform or write occurs.
- What happens when a transform directive references a field that does not exist in the record? The directive is rejected at validation, before any write, with the field and directive named.
- What happens when a custom helper calls itself, or calls another custom helper in a cycle? The archive is rejected at validation.
- What happens when a custom helper tries to use a name reserved for a built-in helper? The archive is rejected at validation.
- What happens when an archived member's email matches a user, but that user is already a member of the target with a higher role? The existing higher role is kept; the archived role is not applied as a downgrade.
- What happens when an archived custom role has the same name as an existing target role? The archived role is imported under a suffixed name and listed in the report.
- What happens when an archive contains records marked as soft-deleted? Those records are not restored; the report lists their count.
- What happens when an asset path in the manifest points outside the target workspace (for example with parent-directory segments)? The archive is rejected at validation before any asset is copied.
- What happens when a destination's endpoint redirects to a private address? The redirect is refused and the run fails with a clear reason.
- What happens when the platform recovery credential is unavailable? Decryption with the workspace key still works; recovery-only access is unavailable until the credential is restored.
- What happens when a scheduled backup and a manual export overlap? Both run; the one-manual-export limit applies only to manual exports, and scheduled runs do not count against it.
- What happens when a 100,000-issue workspace is exported? It completes in chunks without the request holding the connection open, and the admin can poll status until completion.

## Requirements *(mandatory)*

### Functional Requirements

**Export engine and archive**

- **FR-001**: The platform MUST let a workspace admin start a full export of that workspace, which produces a single archive containing the workspace's live entities (issues, pages, comments, members, roles and custom grants, and attachments) and a manifest describing them.
- **FR-002**: Exports MUST exclude soft-deleted records of every entity type, including comments and attachments. No soft-deleted record may appear in any export, even though some entity types are read through different query paths.
- **FR-003**: Each export MUST reflect one consistent point in time captured when the export job starts.
- **FR-004**: A workspace MUST have at most one manually started export in progress at any time. Two simultaneous requests MUST NOT both start an export; the check and the start MUST be atomic.
- **FR-005**: Large exports MUST be produced in chunks, and the archive MUST NOT be available for download until all chunks are assembled and verified.
- **FR-006**: Each archive MUST be encrypted at rest with authenticated encryption, using a per-workspace data key. The data key MUST be stored only in wrapped form.
- **FR-007**: Each per-workspace data key MUST also be wrapped under a single platform recovery key, so that an archive can be decrypted with either the workspace key or the platform recovery key. Use of the recovery key MUST be restricted to named platform operators and every use MUST be audit-logged (see Assumptions).
- **FR-008**: The archive MUST carry an integrity checksum over its entity data, computed at export time and verified by the importer before any content is processed.

**Download and job status**

- **FR-009**: Downloading an export MUST require an authenticated session and MUST be restricted to workspace admins. Non-members and non-admin members MUST be refused. A refused request MUST look the same whether the job exists or not.
- **FR-010**: A successful download request MUST return a link valid for no more than 10 minutes. The link MUST be issued per request, so that access is re-checked each time it is issued. A client MAY re-request a link to resume a large download.
- **FR-011**: The job-status view MUST show the job's state (running, completed, failed), timestamps, and archive size and checksum once complete. It MUST NOT contain any download link or storage location.
- **FR-012**: Every download request, whether it succeeds or is refused, MUST be recorded in the activity log with the path and the outcome. Recorded entries MUST NOT contain any signature, token, or link credential.
- **FR-013**: When an export completes, the platform MUST send an `export.completed` notification to every webhook the workspace has configured. The notification MUST include the job identifier, workspace identifier, completion time, archive size, and integrity checksum. It MUST NOT include internal storage locations.

**Scheduled backups and destinations**

- **FR-014**: A workspace admin MUST be able to configure a recurring backup schedule (for example, nightly at a chosen UTC time) and a retention period. The default retention period is 30 days.
- **FR-015**: A backup MUST be stored either in platform-managed storage (the default) or delivered to one customer-owned destination. The supported destination types are: a cloud object storage bucket, an S3-compatible endpoint, and an HTTPS endpoint that receives the archive by POST.
- **FR-016**: A destination's credentials MUST be stored encrypted, MUST never be displayed again in full after being saved, and MUST be replaceable but not readable.
- **FR-017**: Saving a destination MUST validate it. A destination that fails validation MUST NOT be saved, and the reason MUST be shown to the admin.
- **FR-018**: Each backup run MUST be retried on failure a bounded number of times (default: three attempts with backoff), after which the admin is notified and the failure appears in the backup history.
- **FR-019**: Backups older than their retention period MUST be removed from platform-managed storage and from any destination the platform controls, and the removal MUST be recorded.
- **FR-020**: An admin MUST be able to list and delete backups and archives that belong to their workspace on demand.

**Outbound destination safety (SSRF guard)**

- **FR-021**: Every outbound destination URL (HTTPS endpoint, S3-compatible endpoint, and the URL of a restore-from-URL import) MUST be validated before any request is made. The platform MUST resolve the hostname and reject the request if any resolved address is private, loopback, link-local (including the cloud metadata address 169.254.169.254), or otherwise non-public, for both IPv4 and IPv6.
- **FR-022**: Redirects MUST NOT be followed to a destination that fails the check in FR-021, and each redirect target MUST be checked again.
- **FR-023**: The address that passed the check MUST be the address actually connected to, so that a changing DNS answer cannot redirect the request to a private address.
- **FR-024**: All outbound destination and restore URLs MUST use `https`.
- **FR-025**: A private-network destination (for example, an on-premises S3-compatible endpoint) MUST be allowed only when the platform operator of a self-managed instance has explicitly allowlisted that host. Cloud tenants MUST NOT be able to add such an allowlist entry.

**Transform directives and import validation**

- **FR-026**: An archive MAY include an ordered list of declarative transform directives drawn only from this fixed set: `remap_enum`, `rename_field`, `set_order`, `template`, `lookup`, and `call`. No other operation, no code, and no evaluated expression is permitted.
- **FR-027**: Before any content is written, the importer MUST validate every directive against its operation's schema, including field names, parameter types, and value bounds. A single invalid directive MUST reject the whole import with the directive identified.
- **FR-028**: `set_order` expressions MUST be limited to arithmetic on the record's position and numeric constants. `lookup` paths MUST be dotted paths over the record's own related fields and MUST NOT traverse outside the workspace.
- **FR-029**: Built-in helpers (`slugify`, `now`, `uuid`) MUST always be available. An archive MAY declare custom helpers, each defined only with the same declarative operations, and MUST NOT: use a name reserved for a built-in helper; call a network, filesystem, or other external resource; call another custom helper in a cycle; nest beyond a fixed depth of 3.
- **FR-030**: Custom helpers MUST be bounded by a per-helper time and output-size limit. An archive whose helpers exceed a limit MUST be rejected.

**Members, roles, and grants on import**

- **FR-031**: Members in an archive MUST be identified by email or external SSO subject. An existing platform user matching the identifier MUST be added to the target with the archived grants, except that the grants applied MUST NOT exceed the importing admin's own grants on the target. Any reduction MUST be listed in the import report.
- **FR-032**: An archived member with no matching platform user MUST receive an invitation to the target workspace. No account MUST be created automatically.
- **FR-033**: Custom roles and grants in the archive MUST be recreated in the target. If a name clashes with an existing target role, the imported role MUST be renamed with a suffix and the rename listed in the report.

**Import authorization and modes**

- **FR-034**: Starting an import MUST require one of: (a) for clone, a user who is allowed to create workspaces, who becomes admin of the new workspace; (b) for migrate or restore, a user who is an admin of the named target workspace. The check MUST be made against the target, not the source.
- **FR-035**: A clone MUST assign new identifiers to every record and MUST preserve relationships between records.
- **FR-036**: A migrate MUST preserve record identifiers and MUST be refused if the target already contains records of any entity type present in the archive.
- **FR-037**: Imports MUST be all-or-nothing: if any step fails after writing begins, every change made by that import MUST be rolled back, and the job MUST be reported as failed with a reason.
- **FR-038**: Records in an archive that are marked soft-deleted MUST NOT be restored. Restored live records MUST be active in the target with no deleted marker.
- **FR-039**: Attachments MUST be restored from the archive's asset paths into the target workspace's storage. Any asset path that would resolve outside the target workspace MUST cause rejection of the archive before any asset is copied.
- **FR-040**: Every import MUST end with a report listing counts per entity type, skipped records with reasons, reduced grants, renamed roles, and invitations issued.

**Restore from URL and cross-instance**

- **FR-041**: A restore from URL MUST fetch the archive under the outbound safety rules in FR-021 to FR-024, enforce a maximum archive size, verify the integrity checksum in FR-008 before any processing, and then import it under the same rules as a file-based import.
- **FR-042**: Each workspace MUST be limited to five restores from URL in any rolling 24-hour period.
- **FR-043**: An archive from another instance MUST be decryptable on import only by key material supplied by the importing admin for that import. Supplied key material MUST NOT be stored by the platform.

**Rollout and general rules**

- **FR-044**: All Vault capabilities MUST be available only when the platform feature flag is enabled. With the flag off, all Vault endpoints and scheduled jobs MUST be inactive.
- **FR-045**: Every Vault action (export start, download, backup configuration change, import start, import completion, recovery-key use) MUST be recorded in an audit trail that identifies the actor and the workspace.

### Key Entities *(include if feature involves data)*

- **Export Job**: A single full-workspace export run. Attributes: job identifier, workspace, requesting admin, state (running, completed, failed), start and end time, archive size, integrity checksum. Has at most one archive.
- **Archive**: The encrypted, self-describing bundle produced by an export or backup. Contains a manifest, per-entity data, and attachments. Attributes: identifier, source workspace and instance, schema version, creation time, checksum, data-key reference, retention expiry.
- **Manifest**: The archive's index. Lists entities, asset paths, the ordered transform directives, and any custom helper definitions. Its checksum is verified before import.
- **Backup Schedule**: A recurring plan for a workspace. Attributes: recurrence, retention period, destination (or platform-managed storage), enabled flag, last run and next run.
- **Backup Destination**: A customer-owned or platform-managed location. Attributes: type (cloud bucket, S3-compatible endpoint, HTTPS endpoint, or platform-managed), endpoint, container name, credentials (write-only), validation status.
- **Backup Run**: One execution of a schedule. Attributes: scheduled time, attempts, result, failure reason, archive reference, deletion time if retention removed it.
- **Import Job**: One import, clone, or restore. Attributes: mode (clone, migrate, restore-from-URL), source archive reference, target workspace, initiating user, state, report.
- **Transform Directive**: One declarative operation within the manifest's ordered processing list. Attributes: operation name, parameters, target field.
- **Custom Helper**: A named, declarative transform sequence defined in an archive, subject to the limits in FR-029 and FR-030.
- **Member Record (archived)**: A person in the source workspace. Attributes: identifier (email or external SSO subject), archived role and grants.
- **Role / Grant (custom)**: A workspace-defined permission set. Recreated on import, subject to FR-031 and FR-033.
- **Audit Entry**: A record of a Vault action. Attributes: actor, workspace, action, time, outcome. Never contains credentials.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An export of a workspace with 100,000 issues completes in under 20 minutes, and the admin can see progress without waiting on the request.
- **SC-002**: In the validation suite, 100% of archived records are restored with every field value equal to the source, except identifiers in clone mode. Restore-fidelity defects: zero.
- **SC-003**: In the validation suite, 100% of exports exclude soft-deleted records across all entity types, including comments and attachments.
- **SC-004**: In the validation suite, 100% of download requests from non-admins and non-members are refused, and no refused request is recorded as a successful download.
- **SC-005**: When two manual exports are requested at the same moment, exactly one export starts in 100% of trials.
- **SC-006**: In the validation suite, 100% of archives whose contents have been changed are rejected before any record is written.
- **SC-007**: In the validation suite, 100% of destination or restore addresses that resolve to private, loopback, link-local, or metadata addresses are refused, including addresses reached through redirects.
- **SC-008**: 60% of enterprise workspaces configure a scheduled backup within 90 days of Cloud general availability.
- **SC-009**: No credential, signature, or download link appears in any activity log entry, webhook payload, or job-status response in the validation suite.

## Assumptions

Where the PRD left a choice open, or where two PRD requirements conflict or leave a gap, the decision below was made without a stakeholder answer. Each one should be confirmed by the named owner before the release it affects.

**Decisions on PRD conflicts and gaps**

- **Who may download (PRD §6.2 says "member"; §9 and Appendix A say the download is contractual).** Downloads are restricted to workspace admins. A full-fidelity export bypasses project-level visibility, so letting any member download it would expose data that member cannot see in the product. Owner to confirm: Harbor Legal (legal-hold exports) and Sofia Reyes.
- **Presigned link never exposed by status (PRD §6.2 and Appendix B).** The PRD stores the minted link on the job row and returns it from the job-status endpoint. That would let anyone who can read job status use the link, which bypasses the download authorization. The spec keeps the link only behind the authorized download endpoint (FR-010, FR-011).
- **Link reuse.** Reuse within the 10-minute window is not required for resumable downloads; each download request is re-authorized and issues a link, which satisfies resumption. Owner: Daniel Kim.
- **Webhook payload excludes the storage object key.** The PRD includes it for SIEM. The key is an internal storage location, and webhook receivers are third parties; metadata and checksum are enough for observability. Owner: Sofia Reyes.
- **Recovery key scope (PRD §6.9).** The spec keeps the platform recovery key as designed, because support must be able to decrypt archives during customer migrations. It is a platform-wide decryption capability, so FR-007 restricts its use to named operators and FR-045 audits every use. Owner: Enterprise/Compliance — the recovery key is a single point of trust and should be reviewed against the deletion and privacy commitments before GA.
- **Cloud-bucket endpoints are subject to the SSRF guard (PRD §6.8 covers only HTTPS destinations).** The S3-compatible endpoint is also an admin-supplied URL, so FR-021 applies to it. Private on-premises endpoints (for example, Grid Finance) are allowed only through an operator allowlist (FR-025), so they keep working without giving cloud tenants access to internal addresses.
- **Restore-from-URL is also guarded (PRD §6.8 says "where applicable").** The guard applies to every URL the platform fetches. Restore URLs must be HTTPS (FR-024).
- **Custom helpers (PRD §9 open question).** Custom helpers are capability-limited to the declarative operations, may not reach the network or filesystem, may not reuse built-in names, may not be cyclic, are limited to nesting depth 3, and have time and size limits (FR-029, FR-030). This answers the open question on capability limits.
- **Member grants are capped (PRD §6.4 does not say).** An archive can carry an admin grant for a user, so an admin importing into a target could otherwise grant more than they hold. FR-031 caps archived grants at the importer's own grants and reports reductions.
- **Migrate refuses non-empty targets (PRD §6.4 says "preserve ids" without a conflict rule).** Preserving identifiers into a target that already holds records would corrupt it. FR-036 refuses such migrations.
- **Imports are all-or-nothing (PRD does not say).** A partially imported workspace is harder to recover than a failed import, so FR-037 rolls back on failure.
- **Soft-deleted records in archives are not restored (PRD §6.7 says "deleted_at is cleared").** Exports never include soft-deleted records, so this only matters for archives created outside the exporter. Restoring them would resurrect deleted data, which conflicts with the deletion guarantees. FR-038 skips them.
- **Cross-instance decryption key (PRD does not address).** An archive from another instance is encrypted under that instance's per-workspace key, which the importing instance does not hold. The spec requires the importing admin to supply key material for that import, which is not stored (FR-043). Owner: Daniel Kim — this is a real gap in the PRD and must be settled before Phase 5.
- **Integrity checksum is not a signature (PRD §1 mentions "signing"; §6.5 describes only a hash).** A checksum detects corruption and accidental change; it does not prove who produced an archive, because whoever can rewrite the archive can recompute it. Authenticated encryption (FR-006) gives tamper detection for archives the platform created. Adding signatures is an open item.
- **Retention and deletion (PRD §8 and Appendix A: deletion guarantees are contractual).** Retention is a maximum: backups are removed after their retention period (default 30 days, FR-014, FR-019), and admins can delete backups on demand (FR-020). Until a backup expires, it can still contain data deleted after the backup was taken. Caldera Health must confirm this window satisfies its contract; a shorter default or purge-on-deletion is the alternative.
- **Restore-from-URL rate limit (PRD §9 open question).** Five restores per workspace in any rolling 24 hours (FR-042). Owner: Infra.

**Other defaults**

- Only workspace admins may start exports, configure backups and destinations, and run imports into their workspace. Clone creation requires permission to create workspaces, as already defined by the platform.
- Scheduled backup runs do not count against the one-manual-export-in-progress limit (FR-004).
- Backup retention default is 30 days; the admin may choose a different value within a range set by the platform operator.
- Failed backup runs retry three times with backoff before notifying the admin.
- The maximum archive size for restore-from-URL is set by the platform operator per instance; the default is the instance's existing upload limit.
- The export is point-in-time at job start (FR-003).
- Rollout is controlled by the Vault feature flag (FR-044) and follows the PRD sequence: enterprise design partners, then self-managed 1.11, then Cloud GA.
- Target dates in the PRD (self-managed 1.11, Cloud GA on 2026-08-18) are in the past relative to this specification's date (2026-12-24). The dates are not used here; the release plan should be re-confirmed by the PRD owner.
- Dependency: the sibling Grants model PRD must provide the grant checks used in FR-031 and FR-034, and the custom role storage used in FR-033.
- Dependency: the existing workspace exporter and object copy capability are reused; this spec does not change their user-facing behavior.
